"""Audit a matching existing SU2 steady history without invoking a flow solver."""
import csv
import json
from collections import deque
import numpy as np
from mesh_quality import result,sha
from refinement_evidence import _run_config


def measure(path,mesh,report,reference_case,groups,zero_limit):
    bundle=json.loads(path.read_text())
    for name in ("fine_mesh_sha256","geometry_id","case_sha256"):
        expected=report["mesh_sha256" if name=="fine_mesh_sha256" else name]
        if expected is None or expected!=bundle.get(name):
            raise ValueError("history bundle does not match the mesh, geometry and case")
    run=bundle.get("fine_run")
    if run is None:
        return {}
    if "refinement" in bundle:
        for field in ("history","config"):
            if run[field]["sha256"] != bundle["refinement"]["fine_"+field]["sha256"]:
                raise ValueError("fine run and refinement comparison use different "+field)
    def artifact(key):
        entry=run[key]
        target=path.parent/entry["path"]
        if sha(target)!=entry["sha256"]:
            raise ValueError("history artifact digest mismatch")
        return target
    _run_config(artifact("config"),reference_case,mesh.name)
    tail=deque(maxlen=500)
    initial=None
    worst_dt=0.
    previous=None
    with artifact("history").open() as stream:
        r=csv.reader(stream,skipinitialspace=True)
        headers=[x.strip() for x in next(r)]
        if len(set(headers))!=len(headers):
            raise ValueError("duplicate history field")
        residual=[k for k in headers if k.startswith("rms[")]
        if not {"rms[Rho]","rms[RhoU]","rms[RhoV]","rms[RhoW]","rms[RhoE]","rms[k]","rms[w]"}<=set(residual):
            raise ValueError("need complete 3-D compressible SST equation residuals")
        for raw in r:
            row=dict(zip(headers,map(float,raw),strict=True))
            if not np.isfinite(list(row.values())).all():
                raise ValueError("nonfinite solver history")
            step=row["Inner_Iter"]
            if not step.is_integer() or (previous is not None and step!=previous+1):
                raise ValueError("need consecutive inner iterations")
            previous=step
            if row["Min DT"]<=0 or row["Max DT"]<row["Min DT"]:
                raise ValueError("invalid timestep extrema")
            worst_dt=max(worst_dt,row["Max DT"]/row["Min DT"])
            if initial is None:
                initial=row
            tail.append(row)
    if initial is None:
        return {}
    out={"dt_ratio":result(worst_dt,worst_dt<1.e6,"1","largest within-iteration maximum/minimum timestep ratio")}
    final=tail[-1]
    drops={k:initial[k]-final[k] for k in residual}
    out["residual_drop"]=result(drops,min(drops.values())>=4,"orders","initial to final log10 RMS residual drop on every transported equation",ideal=6)
    if len(tail)==500:
        change={k:100*np.ptp([row[k] for row in tail])/abs(final[k]) if final[k] else None for k in ("CL","CD","CMy")}
        passed=all(v<.1 for v in change.values()) if None not in change.values() else None
        out["force_stability"]=result(change,passed,"%","peak-to-peak change relative to final magnitude over 500 consecutive iterations")
    mirrored=[k for k in groups if k.endswith("_mirror")]
    if mirrored and zero_limit is not None and zero_limit>0 and np.isfinite(zero_limit):
        diff={}
        for coeff in ("CL","CD"):
            left=sum(final[f"{coeff}({k})"] for k in mirrored)
            right=sum(final[f"{coeff}({k[:-7]}_source)"] for k in mirrored)
            scale=(abs(left)+abs(right))/2
            if all(k.endswith(("_mirror","_source")) for k in groups if k!="farfield") and not np.isclose(left+right,final[coeff],rtol=1.e-7,atol=1.e-10):
                raise ValueError("paired marker contributions do not sum to "+coeff)
            diff[coeff]=100*abs(left-right)/scale if scale else None
        near_zero={k:abs(final[k]) for k in ("CSF","CMx","CMz")}
        # An unpartitioned centerline fin contributes to both sides. A full
        # left/right force certificate needs the actual side integrals.
        complete=all(k.endswith(("_mirror","_source")) for k in groups if k!="farfield")
        if "CL_left" in final and all(k+"_"+side in final for k in ("CL","CD") for side in ("left","right")):
            for k in ("CL","CD"):
                l,r=final[k+"_left"],final[k+"_right"]
                if not np.isclose(l+r,final[k],rtol=1.e-7,atol=1.e-10):
                    raise ValueError("whole-side coefficients do not sum to "+k)
                if complete:
                    source=sum(final[f"{k}({v[:-7]}_source)"] for v in mirrored)
                    mirror=sum(final[f"{k}({v})"] for v in mirrored)
                    if not np.allclose(sorted([l,r]),sorted([source,mirror]),rtol=1.e-7,atol=1.e-10):
                        raise ValueError("side integrals disagree with marker sums")
                diff[k]=200*abs(l-r)/(abs(l)+abs(r)) if abs(l)+abs(r)>0 else None
            complete=True
        verdict=all(v<.1 for v in diff.values()) and max(near_zero.values())<=zero_limit if complete and None not in diff.values() else None
        out["force_symmetry"]=result(diff,verdict,"%","terminal left/right differences relative to side mean",absolute_coefficients=near_zero,zero_limit=zero_limit)
    return out
