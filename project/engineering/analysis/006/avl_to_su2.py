#!/usr/bin/env python3
"""Convert a supported AVL lifting-surface model to a native SU2 fluid volume."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import subprocess
import sys
import time

# Start numerical libraries with one thread in the supervised worker.
for variable in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[variable]="1"
import numpy as np
import gmsh
from avl_geometry import load_avl
from volume_mesh import core,inflate
from su2_mesh import write,read,validate_arrays
from mesh_quality import NAMES,sha,result,dual,cell_skew,layers_and_neighbors,farfield
from flow_evidence import read_flow
from wall_resolution import panels,measure_walls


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
    p.add_argument("--max-cells",type=int,help="lower the generation or audit cell budget")
    return p.parse_args()


def measure(mesh,a,source):
    out={name:result(None,None,None,"TODO: no admissible measurement") for name in NAMES}
    report={"solver_executed":False,"quality":out,"mesh_sha256":sha(mesh),"errors":[]}
    def update(fn):
        try:
            out.update(fn())
        except (ValueError,TypeError,KeyError,IndexError,OSError,ArithmeticError,np.linalg.LinAlgError) as err:
            report["errors"].append(str(err))
    arrays=read(mesh,a.max_cells)
    p,t,w,g=arrays
    if not np.isfinite(p).all() or not len(t) or not len(w) or any(not len(v) or v.min()<0 or v.max()>=len(p) for v in (t,w,*g.values())):
        raise ValueError("invalid point table or cell connectivity")
    try:
        topology=validate_arrays(*arrays)
        report["topology"]=topology
        out["positive_volumes"]=result(True,True,"m³","all tetra volumes and wedge Jacobians strictly positive",minimum_tet_m3=topology["minimum_tetrahedron_volume_m3"],minimum_prism_jacobian_m3=topology["minimum_prism_jacobian_m3"])
    except ValueError as err:
        if "inverted tetrahedron" in str(err) or "degenerate triangular prism" in str(err):
            out["positive_volumes"]=result(False,False,"m³",str(err))
        report["errors"].append(str(err))
        report["status"]="FAIL"
        return report
    update(lambda:dual(p,(t,w),g))
    update(lambda:{"skewness":cell_skew(p,(t,w))})
    update(lambda:layers_and_neighbors(p,t,w,g))
    update(lambda:{"farfield":farfield(p,g,source[2][1] if source else None)})
    if source:
        title,mach,ref,origin,surfaces,sources=source
        source_digests=[sha(x) for x in sources]
        geometry_id=hashlib.sha256(json.dumps([source_digests,a.metres_per_unit,a.incidence]).encode()).hexdigest()
        reference_case=case_text(a.case,"MODEL.su2",ref,origin,mach,g) if a.case else None
        case_id=hashlib.sha256(reference_case.encode()).hexdigest() if reference_case else None
        report.update(input_title=title,source_sha256=dict(zip(map(str,sources),source_digests)),geometry_id=geometry_id,case_sha256=case_id,reference_chord_m=ref[1])
        try:
            y,grid,band=read_flow(a.evidence,report["mesh_sha256"],case_id,geometry_id,len(t)+len(w),g,
                                 fine_arrays=arrays,reference_case=reference_case,fine_name=mesh.name,chord=ref[1])
            out.update(wall_y_plus=y,mesh_independence=grid)
        except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration) as err:
            report["errors"].append(f"flow evidence: {err}")
            band=None
        if band and not set(band)<=set(x.name for x in surfaces):
            report["errors"].append("shock band names do not match AVL surfaces")
            band=None
        update(lambda:measure_walls(p,g,list(panels(surfaces,a.metres_per_unit,a.incidence=="rotate")),band))
        if "task 003" in title and a.metres_per_unit==1 and a.incidence=="avl":
            from check_sweptjet import check
            try:
                report["fixture_geometry"]=check(sources[0],mesh,arrays=arrays,details=False)
                if report["fixture_geometry"]["status"]!="PASS":
                    report["errors"].append("source-to-marker error exceeds 1% of local chord")
            except ValueError as err:
                report["errors"].append(str(err))
    states=[x["status"] for x in out.values()]
    report["status"]="FAIL" if "FAIL" in states or report["errors"] else ("UNVERIFIED" if "UNVERIFIED" in states else "PASS")
    return report


def publish(dest,files):
    installed=[]
    try:
        for path in files:
            os.link(dest/path.name,path)
            installed.append(path)
    except BaseException:
        for path in installed:
            path.unlink()
        raise


def work(a,scratch):
    cap=1200000 if a.validate_only else 120000
    a.max_cells=cap if a.max_cells is None else a.max_cells
    if not 1<=a.max_cells<=cap:
        raise ValueError(f"--max-cells must be in [1,{cap}] for this operation")
    a.shock_targets=json.loads(a.shock_bands.read_text()) if a.shock_bands else None
    avl=a.source_avl if a.validate_only else a.input
    opts=[a.metres_per_unit,a.farfield_chords,a.chord_cells,a.core_growth,a.layer_growth]
    if a.farfield_spans is not None:
        opts.append(a.farfield_spans)
    if min(opts)<=0 or not np.isfinite(opts).all() or a.layers<1 or a.layer_growth<1:
        raise ValueError("invalid mesh or scale parameters")
    source=None
    if avl:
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
        if not (30<=a.layers<=40 and a.layer_growth<=1.2):
            raise ValueError("layer settings violate task 006 criteria")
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
            p,t,w,g,layer_meta=inflate(p,t,g,first,a.layer_growth,a.layers)
        except ValueError as err:
            failure={"status":"UNVERIFIED","solver_executed":False,"errors":[str(err)],"quality":{
                name:result(None,None,None,"TODO: no valid prism stack was produced") for name in NAMES}}
            (scratch/info.name).write_text(json.dumps(failure,indent=2)+"\n")
            publish(scratch,[info])
            print(json.dumps({"status":"UNVERIFIED","report":str(info),"reason":str(err)}))
            return 2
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
    publish(scratch,files)
    print(json.dumps(dict(status=report["status"],files=[str(p) for p in files])))
    return 0 if report["status"]=="PASS" else 2


def main():
    args=arguments()
    if "GB2AP_MESH_SCRATCH" in os.environ:
        return work(args,Path(os.environ["GB2AP_MESH_SCRATCH"]))
    out=args.output or args.input
    out.parent.mkdir(parents=True,exist_ok=True)
    # Limit Gmsh and validation on complex inputs. The supervisor owns scratch
    # so a killed worker leaves no candidate behind. RSS is in KiB on macOS/Linux.
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        env=dict(os.environ,GB2AP_MESH_SCRATCH=tmp)
        proc=subprocess.Popen([sys.executable,__file__,*sys.argv[1:]],env=env)
        deadline=time.monotonic()+120
        try:
            while proc.poll() is None:
                rss=subprocess.run(["ps","-o","rss=","-p",str(proc.pid)],capture_output=True,text=True,check=False).stdout.strip()
                if time.monotonic()>deadline or (rss and int(rss)>768*1024):
                    raise ValueError("worker exceeded 120 s or 768 MiB budget")
                time.sleep(.15)
            return proc.returncode
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,OSError,KeyError,IndexError,RuntimeError,OverflowError) as err:
        raise SystemExit(f"avl_to_su2: {err}")
