#!/usr/bin/env python3
"""Convert a supported AVL lifting-surface model to a native SU2 fluid volume."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import sys

# The supervisor stays small. Load native numerical libraries only in the worker.
if __name__ != "__main__":
    import numpy as np
    import gmsh
    from avl_geometry import load_avl
    from volume_mesh import core,inflate
    from su2_mesh import write,read,validate_arrays
    from mesh_quality import NAMES,sha,result,dual,cell_skew,layers_and_neighbors,farfield
    from flow_evidence import read_flow
    from wall_resolution import panels,measure_walls
from process_status import phase,status


def case_text(condition,mesh,refs,origin,mach,groups):
    data = json.loads(condition.read_text())
    required = ("temperature_K","pressure_Pa","alpha_deg","beta_deg",
                "turbulence_intensity","turbulent_to_laminar_viscosity")
    vals = {k:float(data[k]) for k in required}
    mach = float(data.get("mach",mach))
    if (not all(math.isfinite(x) for x in [*vals.values(),mach]) or
        min(mach,vals["pressure_Pa"],vals["temperature_K"],vals["turbulence_intensity"],
            vals["turbulent_to_laminar_viscosity"])<=0 or vals["turbulence_intensity"]>=1):
        raise ValueError("invalid dimensional flow condition")
    walls = sorted(k for k in groups if k!="farfield")
    pairs = ", ".join(f"{wall}, 0.0" for wall in walls)
    return f"""% Fixed, neutral, sealed lifting surfaces. SI units. SU2 8.6.0.
% Run from the directory containing this case and mesh.
SOLVER= RANS
KIND_TURB_MODEL= SST
MATH_PROBLEM= DIRECT
RESTART_SOL= NO
SYSTEM_MEASUREMENTS= SI
FLUID_MODEL= STANDARD_AIR
INIT_OPTION= TD_CONDITIONS
FREESTREAM_OPTION= TEMPERATURE_FS
MACH_NUMBER= {mach:.12g}
AOA= {vals['alpha_deg']:.12g}
SIDESLIP_ANGLE= {vals['beta_deg']:.12g}
FREESTREAM_TEMPERATURE= {vals['temperature_K']:.12g}
FREESTREAM_PRESSURE= {vals['pressure_Pa']:.12g}
FREESTREAM_TURBULENCEINTENSITY= {vals['turbulence_intensity']:.12g}
FREESTREAM_TURB2LAMVISCRATIO= {vals['turbulent_to_laminar_viscosity']:.12g}
VISCOSITY_MODEL= SUTHERLAND
MU_REF= 1.716E-5
MU_T_REF= 273.15
SUTHERLAND_CONSTANT= 110.4
CONDUCTIVITY_MODEL= CONSTANT_PRANDTL
PRANDTL_LAM= 0.72
PRANDTL_TURB= 0.90
REF_AREA= {refs[0]:.15g}
REF_LENGTH= {refs[1]:.15g}
REF_ORIGIN_MOMENT_X= {origin[0]:.15g}
REF_ORIGIN_MOMENT_Y= {origin[1]:.15g}
REF_ORIGIN_MOMENT_Z= {origin[2]:.15g}
MARKER_FAR= ( farfield )
MARKER_HEATFLUX= ( {pairs} )
MARKER_MONITORING= ( {', '.join(walls)} )
NUM_METHOD_GRAD= WEIGHTED_LEAST_SQUARES
CONV_NUM_METHOD_FLOW= ROE
MUSCL_FLOW= YES
SLOPE_LIMITER_FLOW= VENKATAKRISHNAN
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
TIME_DISCRE_FLOW= EULER_IMPLICIT
TIME_DISCRE_TURB= EULER_IMPLICIT
CFL_NUMBER= 1.0
ITER= 1000
HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF, AERO_COEFF_SURF, CFL_NUMBER )
MESH_FORMAT= SU2
MESH_FILENAME= {mesh}
"""


def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path,help="AVL configuration, or native mesh with --validate-only")
    p.add_argument("-o","--output",type=Path,help="new .su2 file (default: beside the AVL)")
    p.add_argument("--case",type=Path,help="flow-condition JSON, enables .cfg generation")
    p.add_argument("--validate-only",action="store_true",help="read back and validate an existing converter mesh")
    p.add_argument("--metres-per-unit",type=float,default=1.,help="AVL length conversion (default: SI metres)")
    p.add_argument("--incidence",choices=("avl","rotate"),default="avl",
                   help="avl keeps AVL coordinates; rotate bakes ANGLE+Ainc about the leading edge")
    p.add_argument("--farfield-spans",type=float,default=None,help="legacy box clearance / largest CAD extent")
    p.add_argument("--farfield-chords",type=float,default=101.,help="box clearance in reference chords")
    p.add_argument("--chord-cells",type=float,default=22,help="reference chord / nominal wall edge length")
    p.add_argument("--core-growth",type=float,default=.15,help="core target edge size increase per unit distance")
    p.add_argument("--first-height-m",type=float,help="target first wall extrusion (default: 1.2e-6 * reference chord)")
    p.add_argument("--layers",type=int,default=35,help="prism layers per wall triangle")
    p.add_argument("--layer-growth",type=float,default=1.18,help="successive prism height ratio")
    p.add_argument("--source-avl",type=Path,help="original model for dimensional and section checks in validation mode")
    p.add_argument("--shock-bands",type=Path,help="design mesh refinement: JSON {surface: [low x/c,high x/c]}; achieved coverage checked independently")
    p.add_argument("--evidence",type=Path,help="external solved-flow evidence bundle")
    p.add_argument("--keep-candidate",action="store_true",help="also retain rejected mesh as NAME.candidate.su2")
    p.add_argument("--max-cells",type=int,help="deprecated compatibility option; ignored (no internal resource limits)")
    p.add_argument("--wake-box",type=float,nargs=6,metavar=("XMIN","YMIN","ZMIN","XMAX","YMAX","ZMAX"),help="tail wake sampling box in metres")
    p.add_argument("--symmetry-zero-tolerance",type=float,help="approved absolute dimensionless limit on CSF, CMx and CMz")
    p.add_argument("--memory-gib",type=float,help="optional lower combined process budget in GiB (default two thirds of physical RAM)")
    return p.parse_args()


def measure(mesh,a,source):
    out={name:result(None,None,None,"TODO: no admissible measurement") for name in NAMES}
    report={"requirements":"task 008","solver_executed":False,"quality":out,"mesh_sha256":sha(mesh),"errors":[]}
    def update(fn,label):
        try:
            with phase(label):
                out.update(fn())
        except (ValueError,TypeError,KeyError,IndexError,OSError,ArithmeticError,np.linalg.LinAlgError) as err:
            report["errors"].append(str(err))
    with phase("Read serialized mesh"):
        arrays=read(mesh)
    p,t,w,g=arrays
    if not np.isfinite(p).all() or not len(t) or not len(w) or any(not len(v) or v.min()<0 or v.max()>=len(p) for v in (t,w,*g.values())):
        raise ValueError("invalid point table or cell connectivity")
    try:
        with phase("Validate mesh topology and orientation"):
            topology=validate_arrays(*arrays)
        report["topology"]=topology
        out["positive_volumes"]=result(True,True,"m³","all tetra volumes and wedge Jacobians strictly positive",minimum_tet_m3=topology["minimum_tetrahedron_volume_m3"],minimum_prism_jacobian_m3=topology["minimum_prism_jacobian_m3"])
    except ValueError as err:
        if "inverted tetrahedron" in str(err) or "degenerate triangular prism" in str(err):
            out["positive_volumes"]=result(False,False,"m³",str(err))
        report["errors"].append(str(err))
        report["status"]="FAIL"
        return report
    out["collapsed_prisms"]=result(0,True,"cells","strictly positive prism Jacobian throughout every wedge")
    update(lambda:dual(p,(t,w),g),"Measure dual control-volume quality")
    update(lambda:{"skewness":cell_skew(p,(t,w))},"Measure cell skewness")
    update(lambda:layers_and_neighbors(p,t,w,g),"Measure layers and neighbor transitions")
    update(lambda:{"farfield":farfield(p,g,source[2][1] if source else None)},"Measure far-field clearance")
    if source:
        title,mach,ref,origin,surfaces,sources=source
        source_digests=[sha(x) for x in sources]
        geometry_id=hashlib.sha256(json.dumps([source_digests,a.metres_per_unit,a.incidence]).encode()).hexdigest()
        reference_case=case_text(a.case,"MODEL.su2",ref,origin,mach,g) if a.case else None
        case_id=hashlib.sha256(reference_case.encode()).hexdigest() if reference_case else None
        report.update(input_title=title,source_sha256=dict(zip(map(str,sources),source_digests)),geometry_id=geometry_id,case_sha256=case_id,reference_chord_m=ref[1])
        try:
            status("Read wall and mesh-independence evidence")
            y,grid,band=read_flow(a.evidence,report["mesh_sha256"],case_id,geometry_id,len(t)+len(w),g,
                                 fine_arrays=arrays,reference_case=reference_case,fine_name=mesh.name,chord=ref[1])
            out.update(wall_y_plus=y,mesh_independence=grid)
        except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration) as err:
            report["errors"].append(f"flow evidence: {err}")
            band=None
        from revised_surface import surfaces as measure_surfaces
        frames=list(panels(surfaces,a.metres_per_unit,a.incidence=="rotate"))
        update(lambda: {"trailing_edge":measure_walls(p,g,frames)["trailing_edge"]},"Measure trailing-edge resolution")
        update(lambda: measure_surfaces(p,t,w,g,frames,ref[1],surfaces,a.wake_box),"Measure surface, wake and symmetry resolution")
        if a.evidence and reference_case:
            from history_quality import measure as history_measure
            update(lambda:history_measure(a.evidence,mesh,report,reference_case,g,a.symmetry_zero_tolerance),"Validate flow history evidence")
        if "task 003" in title and a.metres_per_unit==1 and a.incidence=="avl":
            from check_sweptjet import check
            try:
                with phase("Compare source-to-marker geometry"):
                    report["fixture_geometry"]=check(sources[0],mesh,arrays=arrays,details=False)
                if report["fixture_geometry"]["status"]!="PASS":
                    report["errors"].append("source-to-marker error exceeds 1% of local chord")
            except ValueError as err:
                report["errors"].append(str(err))
    states=[x["status"] for x in out.values()]
    report["status"]="FAIL" if "FAIL" in states or report["errors"] else ("UNVERIFIED" if "UNVERIFIED" in states else "PASS")
    return report


def publish(dest,files):
    (dest/"publish.json").write_text(json.dumps([str(p) for p in files]))


def work(a,scratch):
    if a.max_cells is not None:
        status("--max-cells is deprecated and ignored; memory supervision remains active")
    a.shock_targets=json.loads(a.shock_bands.read_text()) if a.shock_bands else None
    avl=a.source_avl if a.validate_only else a.input
    opts=[a.metres_per_unit,a.farfield_chords,a.chord_cells,a.core_growth,a.layer_growth]
    if a.farfield_spans is not None:
        opts.append(a.farfield_spans)
    if min(opts)<=0 or not np.isfinite(opts).all() or a.layers<1 or a.layer_growth<1:
        raise ValueError("invalid mesh or scale parameters")
    source=None
    if avl:
        with phase("Read AVL geometry"):
            title,mach,ref,origin,surfaces,sources=load_avl(avl)
        ref=np.asarray(ref)*[a.metres_per_unit**2,a.metres_per_unit,a.metres_per_unit]
        origin=np.asarray(origin)*a.metres_per_unit
        source=title,mach,ref,origin,surfaces,sources
    if a.validate_only and not a.output:
        report=measure(a.input,a,source)
        print(json.dumps(report,indent=2,allow_nan=False))
        return 0 if report["status"]=="PASS" else 2
    out=a.output or a.input.with_suffix(".su2")
    if out.suffix.lower()!=".su2" or any(c in out.name for c in "%\n\r"):
        raise ValueError("choose a new native .su2 filename")
    info=out.with_suffix(".mesh.json"); cfg=out.with_suffix(".cfg")
    candidate=out.with_suffix(".candidate.su2")
    paths=[info,out]+([cfg] if a.case else [])+([candidate] if a.keep_candidate else [])
    if any(p.exists() for p in paths):
        raise FileExistsError("choose a new output basename")
    mesh=a.input if a.validate_only else scratch/"candidate.stage"
    meta={}
    if not a.validate_only:
        if not (30<=a.layers<=40 and 1.15<=a.layer_growth<=1.2):
            raise ValueError("layer settings violate task 008 criteria")
        first=a.first_height_m if a.first_height_m is not None else 1.2e-6*ref[1]
        if not math.isfinite(first) or first<=0:
            raise ValueError("invalid first prism height")
        gmsh.initialize()
        try:
            gmsh.option.setNumber("General.NumThreads",1)
            gmsh.option.setNumber("General.Verbosity",2)
            try:
                p,t,g,meta=core(surfaces,a,ref[1])
            except ValueError as err:
                failure={"status":"UNVERIFIED","solver_executed":False,"errors":[str(err)],"quality":{
                    name:result(None,None,None,"TODO: no serialized candidate was produced") for name in NAMES}}
                (scratch/info.name).write_text(json.dumps(failure,indent=2)+"\n")
                publish(scratch,[info])
                print(json.dumps({"status":"UNVERIFIED","report":str(info),"reason":str(err)}))
                return 2
        finally:
            gmsh.finalize()
        try:
            with phase("Insert boundary-layer prisms"):
                p,t,w,g,layer_meta=inflate(p,t,g,first,a.layer_growth,a.layers)
        except ValueError as err:
            failure={"status":"UNVERIFIED","solver_executed":False,"errors":[str(err)],"quality":{
                name:result(None,None,None,"TODO: no valid prism stack was produced") for name in NAMES}}
            (scratch/info.name).write_text(json.dumps(failure,indent=2)+"\n")
            publish(scratch,[info])
            print(json.dumps({"status":"UNVERIFIED","report":str(info),"reason":str(err)}))
            return 2
        with phase("Write candidate mesh"):
            write(mesh,p,t,w,g)
        del p,t,w,g
        meta.update(layer_meta,gmsh=gmsh.__version__)
    report=measure(mesh,a,source)
    report["generation"]=meta
    files=[info]
    if report["status"]=="PASS" or (a.keep_candidate and not a.validate_only):
        target=out if report["status"]=="PASS" else candidate
        import shutil
        shutil.copyfile(mesh,scratch/target.name)
        files.append(target)
        if a.case and source and report["status"]=="PASS":
            (scratch/cfg.name).write_text(case_text(a.case,out.name,ref,origin,mach,report["topology"]["triangles_per_marker"]))
            files.append(cfg)
    (scratch/info.name).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    with phase("Publish report and permitted outputs"):
        publish(scratch,files)
    print(json.dumps(dict(status=report["status"],files=[str(p) for p in files])))
    return 0 if report["status"]=="PASS" else 2


def main():
    args=arguments()
    out=args.output or args.input
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        from memory_budget import supervise
        return supervise(Path(__file__),args,Path(tmp))


def worker(tmp):
    from process_status import set_scratch
    set_scratch(tmp)
    args=arguments()
    with phase("Conversion" if not args.validate_only else "Mesh audit"):
        try:
            return work(args,tmp)
        except MemoryError as err:
            (tmp/"memory-error").write_text(str(err) or "allocation failed")
            return 2


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,OSError,KeyError,IndexError,RuntimeError,OverflowError) as err:
        raise SystemExit(f"avl_to_su2: {err}")
