"""Small regressions for disk face joins, exact SU2 readback, and memory refusal."""
import os
from pathlib import Path
import tempfile
import numpy as np
from memory_budget import require_allocation
from su2_mesh import read,write,validate_arrays,bounded_face_pairs
from test_refinement_evidence import fixture


def run():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"candidate.su2"
        supplied=fixture(True)
        write(path,*supplied)
        p,t,w,g=read(path)
        assert all(np.array_equal(a,b) for a,b in zip(supplied[:3],(p,t,w)))
        assert all(np.array_equal(supplied[3][k],v) for k,v in g.items())
        assert validate_arrays(p,t,w,g)["status"]=="PASS"
        for size in (3,4):
            def edges(parts):
                x,y=bounded_face_pairs(t,w,g,size,bucket_faces=parts)
                return sorted(map(tuple,np.sort(np.column_stack([x,y]),axis=1)))
            assert edges(12)==edges(250000)
        wrong=dict(g,wall=g["wall"][:-1])
        try:
            bounded_face_pairs(t,w,wrong,3,bucket_faces=12)
        except ValueError:
            pass
        else:
            raise AssertionError("an undeclared boundary was accepted")
        os.environ["_GB2AP_WORKER_MEMORY_BYTES"]="1"
        try:
            require_allocation(128,"fixture")
        except MemoryError:
            pass
        else:
            raise AssertionError("an over-budget allocation was accepted")
        finally:
            del os.environ["_GB2AP_WORKER_MEMORY_BYTES"]
    print("PASS exact wire ordering, partitioned face neighbors, missing boundary rejection and allocation preflight")

if __name__=="__main__":
    run()
