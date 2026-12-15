#!/usr/bin/env python3
"""Convert a supported AVL lifting-surface model to a native SU2 fluid volume."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import numpy as np
import gmsh
from avl_geometry import load_avl
from volume_mesh import core,inflate
from su2_mesh import write,validate


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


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
    p.add_argument("--farfield-spans",type=float,default=5,help="box clearance / largest CAD extent")
    p.add_argument("--chord-cells",type=float,default=22,help="reference chord / nominal wall edge length")
    p.add_argument("--core-growth",type=float,default=.32,help="core target edge size increase per unit distance")
    p.add_argument("--first-height-m",type=float,help="target first wall extrusion (default: 1.2e-6 * reference chord)")
    p.add_argument("--layers",type=int,default=26,help="prism layers per wall triangle")
    p.add_argument("--layer-growth",type=float,default=1.35,help="successive prism height ratio")
    return p.parse_args()


def main():
    a=arguments()
    if a.validate_only:
        print(json.dumps(validate(a.input),indent=2))
        return
    opts = (a.metres_per_unit,a.farfield_spans,a.chord_cells,a.core_growth,a.layer_growth)
    if min(opts)<=0 or not all(map(math.isfinite,opts)) or a.layers<1 or a.layer_growth<1:
        raise ValueError("invalid positive mesh size, scale or layer parameters")
    title,mach,ref,origin,surfaces,sources = load_avl(a.input)
    ref = np.array(ref)*[a.metres_per_unit**2,a.metres_per_unit,a.metres_per_unit]
    origin = np.array(origin)*a.metres_per_unit
    first = a.first_height_m if a.first_height_m is not None else 1.2e-6*ref[1]
    if not math.isfinite(first) or first<=0:
        raise ValueError("invalid first prism height")
    out = a.output or a.input.with_suffix(".su2")
    if out.suffix.lower()!=".su2" or any(c in out.name for c in "%\n\r"):
        raise ValueError("choose a native .su2 output filename safe for a configuration")
    report = out.with_suffix(".mesh.json")
    outputs = [out,report]
    cfg = out.with_suffix(".cfg")
    if a.case:
        outputs.append(cfg)
    if any(p.exists() for p in outputs):
        raise FileExistsError("choose a new basename; one or more output files already exist")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        dest=Path(temp)
        gmsh.initialize()
        try:
            gmsh.option.setNumber("General.NumThreads",1)
            gmsh.option.setNumber("General.Verbosity",2)
            gmsh.logger.start()
            p,t,g,meta=core(surfaces,a,ref[1])
            mesher_warnings=[s for s in gmsh.logger.get() if s.startswith(("Warning","Error"))]
        finally:
            gmsh.finalize()
        p,t,w,g,layers=inflate(p,t,g,first,a.layer_growth,a.layers)
        write(dest/out.name,p,t,w,g)
        check=validate(dest/out.name)
        if a.case:
            (dest/cfg.name).write_text(case_text(a.case,out.name,ref,origin,mach,g))
            sources.append(a.case)
        controls=[{"surface":s.name,"YDUPLICATE":s.mirror,"ANGLE_deg":s.incidence,
                   "station_Ainc_deg":[sec.data[4] for sec in s.sections],
                   "controls_per_station":[sec.controls for sec in s.sections]} for s in surfaces]
        evidence={"input_title":title,"source_sha256":{str(x):sha(x) for x in sources},
                  "mesh_sha256":sha(dest/out.name),"gmsh":gmsh.__version__,
                  "metres_per_AVL_unit":a.metres_per_unit,"reference_area_m2":ref[0],
                  "reference_chord_m":ref[1],"reference_span_m":ref[2],
                  "moment_origin_m":origin.tolist(),"incidence_policy":a.incidence,
                  "controls":"neutral, sealed skin patches","surfaces":controls,
                  "mesh_settings":{"clearance_ratio":a.farfield_spans,"chord_cells":a.chord_cells,
                                   "core_growth":a.core_growth},**meta,**layers,"validation":check,
                  "gmsh_messages":mesher_warnings,
                  "solver_executed":False,"RANS_resolution":"requires y+, mesh and far-field studies"}
        (dest/report.name).write_text(json.dumps(evidence,indent=2)+"\n")
        # Hard linking publishes only completed files and never clobbers a concurrent export.
        installed=[]
        try:
            for path in outputs:
                os.link(dest/path.name,path)
                installed.append(path)
        except BaseException:
            for path in installed:
                path.unlink()
            raise
    print(json.dumps({"mesh":str(out),"report":str(report),"cfg":str(cfg) if a.case else None,
                      "validation":check},indent=2))


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,KeyError,IndexError,RuntimeError,OverflowError) as err:
        raise SystemExit(f"avl_to_su2: {err}")
