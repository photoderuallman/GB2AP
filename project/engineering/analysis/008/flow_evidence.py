"""Consume attributed exports from existing solutions. No solver is invoked."""
import csv
import json
import math
from pathlib import Path
import numpy as np
from mesh_quality import result, sha
from refinement_evidence import compare


def read_flow(path, mesh_hash, case_hash, geometry_hash, cells, groups, *,
              fine_arrays=None, reference_case=None, fine_name=None, chord=None):
    missing_y=result(None,None,"1","TODO: first off-wall y+ at every wall sample from the matching solution")
    missing_grid=result(None,None,"%","TODO: comparable converged medium/fine CL and CD histories and refinement evidence")
    if path is None:
        return missing_y,missing_grid,None
    bundle=json.loads(path.read_text())
    if not case_hash or not geometry_hash or bundle["case_sha256"]!=case_hash or bundle["geometry_id"]!=geometry_hash or bundle["fine_mesh_sha256"]!=mesh_hash:
        raise ValueError("evidence belongs to a different or unspecified case, geometry or fine mesh")
    def artifact(entry):
        p=path.parent/entry["path"]
        if not p.is_file() or sha(p)!=entry["sha256"]:
            raise ValueError(f"unverified evidence artifact {p}")
        return p
    if "wall_y_plus" in bundle:
        entry=bundle["wall_y_plus"]
        if entry.get("location")!="first_off_wall" or not entry.get("provenance"):
            raise ValueError("identify first off-wall sampling and its provenance")
        expected={(k,int(i)) for k,v in groups.items() if k!="farfield" for i in np.unique(v)}
        maximum=0.
        with artifact(entry).open() as f:
            for row in csv.DictReader(f):
                key=(row["marker"],int(row["wall_node_id"]))
                value=float(row["y_plus"])
                if key not in expected or not math.isfinite(value) or value<0:
                    raise ValueError("duplicate, invalid or unexpected y+ sample")
                expected.remove(key)
                maximum=max(maximum,value)
        if expected:
            raise ValueError("incomplete y+ wall-node coverage")
        missing_y=result(maximum,maximum<=2.,"1","maximum achieved first off-wall y+ in supplied wall export",limit=2.,source=entry["sha256"])
    if "refinement" in bundle:
        try:
            if "fine_run" in bundle and any(
                bundle["fine_run"][key]["sha256"] != bundle["refinement"]["fine_"+key]["sha256"]
                for key in ("history","config")
            ):
                raise ValueError("refinement and fine-run evidence differ")
            missing_grid=compare(bundle["refinement"],artifact,mesh_hash,geometry_hash,case_hash,
                                 fine_arrays,reference_case,fine_name,chord)
        except (ValueError,TypeError,KeyError,IndexError,OSError,ArithmeticError,StopIteration) as err:
            missing_grid=result(None,None,"%","mesh-independence evidence is insufficient",reason=str(err))
    band=None
    if "shock_bands" in bundle:
        desc=bundle["shock_bands"]
        artifact(desc["source"])
        band=desc["surface_x_over_c"]
        if not band or any(len(v)!=2 or not 0<=v[0]<v[1]<=1 for v in band.values()):
            raise ValueError("invalid shock bands")
        if desc.get("covers_all_shocks") is not True:
            raise ValueError("shock evidence must cover all shocks at this condition")
    return missing_y,missing_grid,band
