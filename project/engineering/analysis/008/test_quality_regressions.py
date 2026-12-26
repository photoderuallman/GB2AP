"""Small regressions for mixed neighbors and cross-artifact consistency."""
import csv
import json
import tempfile
from pathlib import Path
import numpy as np
from mesh_quality import mixed_neighbor_ratio,sha
from history_quality import measure


def run():
    assert mixed_neighbor_ratio(np.ones(3),1.)==1.
    assert mixed_neighbor_ratio(np.full(3,1.3),1.)>1.2
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        f=d/"fine.csv"
        cfg=d/"fine.cfg"
        cfg.write_text("MESH_FILENAME= MODEL.su2\n")
        tags=["wall_Wing_source","wall_Wing_mirror"]
        groups={k:[] for k in ["farfield",*tags]}
        row={"Inner_Iter":0,"Min DT":.01,"Max DT":1,"CL":.5,"CD":.02,"CMy":.01,
             "CSF":0,"CMx":0,"CMz":0}
        for field in ("Rho","RhoU","RhoV","RhoW","RhoE","k","w"):
            row[f"rms[{field}]"]=-5
        for k in ["CL","CD"]:
            for tag in tags:
                row[f"{k}({tag})"]=row[k]/2
            row[k+"_left"]=row[k+"_right"]=row[k]/2
        report={"mesh_sha256":"mesh","geometry_id":"geom","case_sha256":"case"}
        def check(mismatch=False):
            with f.open("w") as out:
                wr=csv.DictWriter(out,fieldnames=row)
                wr.writeheader()
                wr.writerow(row)
            h=sha(f)
            bundle={"fine_run":{"history":{"path":f.name,"sha256":h},"config":{"path":cfg.name,"sha256":sha(cfg)}},
                    "refinement":{"fine_history":{"sha256":"other" if mismatch else h},"fine_config":{"sha256":sha(cfg)}},
                    "fine_mesh_sha256":"mesh","geometry_id":"geom","case_sha256":"case"}
            path=d/"bundle.json"
            path.write_text(json.dumps(bundle))
            return measure(path,d/"MODEL.su2",report,cfg.read_text(),groups,1.e-5)
        assert check()["force_symmetry"]["status"]=="PASS"
        for mismatch in (True,False):
            if not mismatch:
                row["CL_left"]=row["CL_right"]=2.
            try:
                check(mismatch)
            except ValueError:
                continue
            raise AssertionError("contradictory force evidence accepted")

if __name__=="__main__":
    run()
    print("PASS mixed transition, consistent force evidence, mismatched history and impossible side totals")
