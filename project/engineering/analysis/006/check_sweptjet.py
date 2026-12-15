"""Station and marker spot checks specific to the task 003 sweptjet AVL input."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from avl_geometry import load_avl
from su2_mesh import read


def nearest(p,tri):
    """Minimum distance to triangle interiors or their edges."""
    a,b,c = np.moveaxis(tri,1,0)
    n = np.cross(b-a,c-a)
    n /= np.linalg.norm(n,axis=1)[:,None]
    dist = np.einsum("ij,ij->i",p-a,n)
    foot = p-dist[:,None]*n
    inside = np.ones(len(a),bool)
    edge_dist=[]
    for u,v in ((a,b),(b,c),(c,a)):
        d=v-u
        along=np.clip(np.sum((p-u)*d,axis=1)/np.sum(d*d,axis=1),0,1)
        edge_dist.append(np.linalg.norm(p-u-along[:,None]*d,axis=1))
        inside &= np.sum(np.cross(d,foot-u)*n,axis=1)>=0
    return float(np.min([*edge_dist,np.where(inside,np.abs(dist),np.inf)]))


def check(avl,mesh):
    title,_,_,_,surfaces,_=load_avl(avl)
    if "task 003" not in title:
        raise ValueError("fixture requires task 003 sweptjet")
    p,_,_,groups=read(mesh)
    coords={k:p[v] for k,v in groups.items() if k!="farfield"}
    trees={k:cKDTree(v.mean(axis=1)) for k,v in coords.items()}
    # Expected labels in order of increasing AVL station. Sample source geometry
    # supplies the chord and ordinates, independently of CAD topology labels.
    aft={"Wing":[None,"flap","aileron",None],"HorizontalTail":["elevator"],"VerticalTail":["rudder"]}
    rows=[]
    for s in surfaces:
        stations=s.sections
        delta=np.diff([st.data[1:3] for st in stations],axis=0)
        v=delta/np.linalg.norm(delta,axis=1)[:,None]
        v=np.vstack((v[0],v[1:]+v[:-1],v[-1]))
        v/=np.linalg.norm(v,axis=1)[:,None]
        for j,(aa,bb) in enumerate(zip(stations,stations[1:])):
            chord=(aa.data[3]+bb.data[3])/2
            for frac,label in ((.33,None),(.90,aft[s.name][j])):
                for side in ("upper","lower"):
                    pair=[]
                    for k,st in ((j,aa),(j+1,bb)):
                        foil=st.profile
                        nose=np.argmin(foil[:,0])
                        branch=foil[:nose+1][::-1] if side=="upper" else foil[nose:]
                        z=np.interp(frac,branch[:,0],branch[:,1])
                        n=np.array([0,-v[k,1],v[k,0]])
                        pair.append(st.data[:3]+st.data[3]*(np.array([frac,0,0])+z*n))
                    pt=(pair[0]+pair[1])/2
                    for mirror in ([False,True] if s.mirror is not None else [False]):
                        point=pt.copy()
                        marker="wall_"+s.name+("_"+label if label else "")
                        if s.mirror is not None:
                            marker+= "_mirror" if mirror else "_source"
                        if mirror:
                            point[1]=2*s.mirror-point[1]
                        _,found=trees[marker].query(point,k=32)
                        error=nearest(point,coords[marker][found])
                        rows.append({"marker":marker,"interval_from_zero":j,"side":side,
                                     "x_over_chord":frac,"distance_m":error,
                                     "distance_over_local_chord":error/chord})
    worst=max(x["distance_over_local_chord"] for x in rows)
    # Geometric representation tolerance chosen for this diagnostic sample only.
    if worst>.01:
        raise ValueError(f"source-to-marker error {worst:.4g} exceeds 0.01 local chord")
    return {"status":"PASS","sample_points":len(rows),"worst_distance_m":max(x["distance_m"] for x in rows),
            "worst_fraction_local_chord":worst,"tolerance_fraction_local_chord":.01,
            "samples":rows}


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("avl",type=Path)
    a.add_argument("mesh",type=Path)
    args=a.parse_args()
    print(json.dumps(check(args.avl,args.mesh),indent=2))
