"""Bounded synthetic one-prism-layer path regression; dimensions are fixture metres."""
import tempfile
from pathlib import Path

from avl_geometry import load_avl
from volume_mesh import core,inflate
from su2_mesh import write,read,validate_arrays
from revised_surface import surfaces as measure
from wall_resolution import panels
from types import SimpleNamespace
import numpy as np
import gmsh
def run(wdir):
    (wdir/'test.avl').write_text('Synthetic bilateral stabilizer mesh verification in metres\n0.2\n0 0 0\n0.1 1 0.1\n0 0 0\nSURFACE\nStab\n8 1 8 1\nYDUPLICATE\n0\nSECTION\n0 0 0 1 0\nNACA\n0012\nCONTROL\ntab 1 .73 0 0 0 1\nSECTION\n0 .05 0 1 0\nNACA\n0012\nCONTROL\ntab 1 .6 0 0 0 1\n')
    args=SimpleNamespace(metres_per_unit=1.,incidence='avl',layers=1,max_cells=120000,farfield_spans=None,farfield_chords=.15,chord_cells=8.,core_growth=.65,wake_box=[1,-.005,-.005,1.012,.005,.005],shock_targets=None)
    title,mach,ref,origin,surfs,sources=load_avl(wdir/'test.avl')
    gmsh.initialize()
    gmsh.option.setNumber('General.Verbosity',2)
    gmsh.option.setNumber('General.NumThreads',1)
    try:
     p,t,g,meta=core(surfs,args,1.)
    finally: gmsh.finalize()
    p,t,w,g,meta=inflate(p,t,g,1.e-6,1.18,1)
    write(wdir/'test.su2',p,t,w,g)
    p,t,w,g=read(wdir/'test.su2')
    top=validate_arrays(p,t,w,g)
    metrics=measure(p,t,w,g,list(panels(surfs,1.,False)),1.,surfs,args.wake_box)
    print(top)
    print({k:metrics[k] for k in ('section_points','span_stations','leading_spacing','full_symmetry')})
    assert top["status"]=="PASS" and all(metrics[key]["status"]=="PASS" for key in ("section_points","span_stations","leading_spacing","full_symmetry"))

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as work:
        run(Path(work))
