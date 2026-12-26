"""Measure the serialized, linear SU2 mesh. All coordinates are in metres."""
import hashlib
import json
from pathlib import Path
import numpy as np
from su2_mesh import TET_FACES, WEDGE_FACES, read, validate_arrays
from volume_mesh import det, tetra_det

SHAPES = (TET_FACES, WEDGE_FACES)
from mesh_schema import NAMES,result


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()




def norm(a):
    return np.linalg.norm(a, axis=-1)


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def dual(p, cells, groups):
    """SU2 median dual: oriented edge-face areas, marker areas, sub-tetra volumes."""
    n = len(p)
    # Pack undirected edge endpoint pairs. Mesh reader restricts indices to int32.
    def key(a, b):
        return np.minimum(a,b).astype(np.int64)*n + np.maximum(a,b)
    edge_keys = np.empty(0, np.int64)
    for elem, faces in zip(cells, SHAPES):
        edges = sorted({tuple(sorted((v, face[j-1]))) for face in faces for j,v in enumerate(face)})
        for a,b in edges:
            edge_keys = np.union1d(edge_keys, key(elem[:,a], elem[:,b]))
    area_vec = np.zeros((len(edge_keys),3))
    vmin, vmax = np.full(n,np.inf), np.zeros(n)
    for elem, faces in zip(cells, SHAPES):
        for start in range(0,len(elem),8192):
            c = elem[start:start+8192]
            centroid = p[c].mean(axis=1)
            for face in faces:
                f = c[:,face]
                fc = p[f].mean(axis=1)
                for i in range(len(face)):
                    a, b = f[:,i-1], f[:,i]
                    mid = (p[a]+p[b])*0.5
                    # Outward face winding fixes the signed orientation.
                    vec = 0.5*np.cross(centroid-mid, fc-mid)
                    vec *= np.where(a<b, 1., -1.)[:,None]
                    ids = np.searchsorted(edge_keys,key(a,b))
                    np.add.at(area_vec,ids,vec)
                    sub = np.abs(dot(vec,p[b]-p[a]))/6
                    for nodes in (a,b):
                        np.minimum.at(vmin,nodes,sub)
                        np.maximum.at(vmax,nodes,sub)
    if np.any(vmin<=0):
        raise ValueError("degenerate median dual sub-volume")
    total, moment=np.zeros(n),np.zeros(n)
    amin,amax=np.full(n,np.inf),np.zeros(n)
    for start in range(0,len(edge_keys),65536):
        keys=edge_keys[start:start+65536]
        lo,hi=keys//n,keys%n
        vec=area_vec[start:start+len(keys)]
        area=norm(vec)
        if np.any(area<=0):
            raise ValueError("degenerate median dual face")
        edges=p[hi]-p[lo]
        angle=np.degrees(np.arcsin(np.clip(dot(vec,edges)/(area*norm(edges)),-1.,1.)))
        for nodes in (lo,hi):
            np.add.at(total,nodes,area)
            np.add.at(moment,nodes,area*angle)
            np.minimum.at(amin,nodes,area)
            np.maximum.at(amax,nodes,area)
    del area_vec,edge_keys,vec
    for tri in groups.values():
        idx,inv = np.unique(tri.ravel(), return_inverse=True)
        a,b,c = np.moveaxis(p[tri],1,0)
        third_face = np.cross(b-a,c-a)/6
        vec = np.zeros((len(idx),3))
        for j in inv.reshape(-1,3).T:
            np.add.at(vec,j,third_face)
        a = norm(vec)
        amin[idx] = np.minimum(amin[idx],a)
        amax[idx] = np.maximum(amax[idx],a)
    if np.any(amin<=0):
        raise ValueError("zero marker area for a median dual boundary vertex")
    regions = dict(domain=np.arange(n), prism_nodes=np.unique(cells[1]),
                   tetrahedron_nodes=np.unique(cells[0]), farfield_nodes=np.unique(groups["farfield"]))
    regions["outside_prisms"] = np.setdiff1d(regions["tetrahedron_nodes"],regions["prism_nodes"])
    out = {}
    for name,values,extreme,limit,unit in (
        ("orthogonality",moment/total,np.argmin,20,"degree"),
        ("cv_subvolume_ratio",vmax/vmin,np.argmax,200,"1"),
        ("cv_face_area_ratio",amax/amin,np.argmax,500,"1"),
    ):
        details = {}
        for region,ids in regions.items():
            if not len(ids):
                continue
            i = int(ids[extreme(values[ids])])
            details[region] = {"value":float(values[i]),"node_id":i}
        value = details.get("outside_prisms" if name=="cv_face_area_ratio" else "domain",{}).get("value")
        passed = None if value is None else (value>limit if name=="orthogonality" else value<limit)
        out[name] = result(value,passed,unit,"SU2 vertex-centered median dual",regions=details,limit=limit)
    return out


def cell_skew(p, cells):
    # Equiangle skewness for tetrahedra and prisms: include triangular face
    # angles (60 deg), quadrilateral corner angles (90 deg) and dihedral
    # angles (regular tet 70.53 deg, right equilateral prism 60 or 90 deg).
    regions = {}
    for elem, faces, label in zip(cells,SHAPES,("tetrahedra","prisms")):
        worst, index = -1., -1
        for start in range(0,len(elem),8192):
            c = p[elem[start:start+8192]]
            scores = np.zeros(len(c))
            normals = []
            def compare(cosine, ideal):
                angle = np.degrees(np.arccos(np.clip(cosine,-1.,1.)))
                np.maximum(scores, np.maximum((angle-ideal)/(180-ideal),(ideal-angle)/ideal), out=scores)
            for f in faces:
                pts = c[:,f]
                left = np.roll(pts,1,axis=1)-pts
                right = np.roll(pts,-1,axis=1)-pts
                corner_normals = np.cross(right,left)
                for k in range(len(f)):
                    compare(dot(left[:,k],right[:,k])/(norm(left[:,k])*norm(right[:,k])),60 if len(f)==3 else 90)
                normals.append(corner_normals/norm(corner_normals)[:,:,None])
            for i, face in enumerate(faces):
                for j, other in enumerate(faces[:i]):
                    shared = set(face)&set(other)
                    if len(shared)!=2:
                        continue
                    ideal = np.degrees(np.arccos(1/3)) if label=="tetrahedra" else (60 if len(face)==len(other) else 90)
                    for v in shared:
                        compare(-dot(normals[i][:,face.index(v)],normals[j][:,other.index(v)]),ideal)
            k = int(np.argmax(scores))
            if scores[k]>worst:
                worst, index = float(scores[k]), start+k
        regions[label] = dict(value=worst,index_within_type=index)
    val = max(x["value"] for x in regions.values())
    return result(val,val<.85,"1","maximum normalized face and dihedral angular deviation",regions=regions,limit=.85)


def facekeys(rows):
    a=np.ascontiguousarray(np.sort(rows.astype(np.int32),axis=1))
    return a.view(np.dtype((np.void,4*a.shape[1]))).ravel()


def pairing(ref, seek):
    keys = facekeys(ref)
    order = np.argsort(keys)
    target = facekeys(seek)
    k = np.searchsorted(keys[order],target)
    match = (k<len(keys)) & (keys[order[np.minimum(k,len(keys)-1)]]==target)
    return match,order[np.minimum(k,len(keys)-1)]


def mixed_neighbor_ratio(prism_height,tet_height):
    ratios=prism_height/tet_height
    return float(np.maximum(ratios,1/ratios).max())


def layers_and_neighbors(p,t,w,g):
    # Trace the converter's bottom/top triangular faces using node IDs.
    # This tolerates arbitrary order of cells or points in the native file.
    wall = np.vstack([v for k,v in g.items() if k!="farfield"])
    tet_faces = np.concatenate([t[:,f] for f in TET_FACES])
    tet_owner = np.tile(np.arange(len(t)),4)
    start_ok,current = pairing(w[:,:3],wall)
    if not start_ok.all():
        raise ValueError("wall triangle without a base prism")
    has_next, child = pairing(w[:,:3],w[:,3:])
    top_ok, cap = pairing(tet_faces,w[~has_next,3:])
    if not top_ok.all():
        raise ValueError("prism stack without a tetrahedron at the cap")
    # Actual normal size = vertex displacement projected onto the local base
    # face normal. Report all three heights for each wedge as it is traversed.
    height = np.empty((len(w),3))
    for k in range(0,len(w),8192):
        pts = p[w[k:k+8192]]
        normal = np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
        normal /= norm(normal)[:,None]
        height[k:k+len(pts)] = dot(pts[:,3:]-pts[:,:3],normal[:,None,:])
    if height.min()<=0:
        raise ValueError("nonpositive normal prism spacing")
    depth=0
    visited=np.zeros(len(w),bool)
    depths=[]
    growth=1.
    min_growth=float("inf")
    while len(current):
        if visited[current].any() or len(np.unique(current))!=len(current):
            raise ValueError("prism stack cycle or overlap")
        visited[current]=True
        depth+=1
        if not has_next[current].all():
            depths.append(depth)
        previous=current[has_next[current]]
        current=child[previous]
        if len(current):
            # Match base vertex IDs rather than assuming matching winding.
            old_ids=w[previous,3:]
            new_ids=w[current,:3]
            permutation=(new_ids[:,:,None]==old_ids[:,None,:]).argmax(axis=2)
            ratio=height[current]/np.take_along_axis(height[previous],permutation,axis=1)
            min_growth=min(min_growth,float(ratio.min()))
            growth=max(growth,float(ratio.max()))
    if not visited.all():
        raise ValueError("detached prism columns")
    cap_faces = w[~has_next,3:]
    cap_points = p[cap_faces]
    n = np.cross(cap_points[:,1]-cap_points[:,0],cap_points[:,2]-cap_points[:,0])
    twice_area=norm(n)
    tn=t[tet_owner[cap]]
    tet_h=tetra_det(p,tn)/twice_area
    # Measure last-layer displacement along the actual interface normal.
    prism_h=dot(cap_points-p[w[~has_next,:3]],(n/twice_area[:,None])[:,None,:])
    if prism_h.min()<=0:
        raise ValueError("nonpositive prism height at the interface")
    trans=float(np.max(prism_h/tet_h[:,None]))
    # Characteristic isotropic cell size V^(1/3); prism directional growth is
    # tested separately above. Compare every interior face, including quads.
    v_t=tetra_det(p,t)/6
    v_w=np.empty(len(w))
    # Integrate signed volumes using oriented flat triangles connecting the
    # centroid and each face edge to its centroid (consistent on shared faces).
    for start in range(0,len(w),8192):
        pts=p[w[start:start+8192]]
        center=pts.mean(axis=1)
        v=np.zeros(len(pts))
        for face in WEDGE_FACES:
            q=pts[:,face]-center[:,None,:]
            fc=q.mean(axis=1)
            for j in range(len(face)):
                v+=det(q[:,j-1],q[:,j],fc)/6
        v_w[start:start+len(v)]=v
    if v_w.min()<=0:
        raise ValueError("nonpositive integrated wedge volume")
    h=np.cbrt(np.r_[v_t,v_w])
    worst=1.
    from su2_mesh import bounded_face_pairs
    for size in (3,4):
        left,right=bounded_face_pairs(t,w,g,size)
        for start in range(0,len(left),65536):
            u,v=left[start:start+65536],right[start:start+65536]
            same=(u<len(t))==(v<len(t))
            if same.any():
                a,b=h[u[same]],h[v[same]]
                worst=max(worst,float(np.maximum(a/b,b/a).max()))
        del left,right
    worst=max(worst,mixed_neighbor_ratio(prism_h,tet_h[:,None]))
    return dict(prism_layers=result([min(depths),max(depths)],min(depths)>=30 and max(depths)<=40,"layers","min/max across all wall-to-tet columns"),
                prism_growth=result([min_growth,growth],1.15<=min_growth and growth<=1.2,"1","largest successive wall-normal height ratio in a stack"),
                prism_to_tet=result([float(np.min(prism_h/tet_h[:,None])),trans],float(np.min(prism_h/tet_h[:,None]))>=1 and trans<=2,"1","last prism height / adjacent tetrahedron altitude over the common face"),
                neighbor_growth=result(worst,worst<1.2,"1","same-type cubic-root-volume ratios; mixed-face normal heights at each vertex, larger/smaller"))


def farfield(p,g,chord):
    walls=p[np.vstack([v for k,v in g.items() if k!="farfield"]).ravel()]
    b=p[g["farfield"]]
    lo=b.min(axis=(0,1)); hi=b.max(axis=(0,1))
    # An AABB clearance is only exact for the converter's axis-aligned box.
    planes=np.concatenate((np.all(b==lo,axis=1),np.all(b==hi,axis=1)),axis=1)
    if not planes.any(axis=1).all() or not planes.any(axis=0).all():
        return result(None,None,"reference chords","TODO: triangulated non-box farfield clearance")
    clearance=float(np.min(np.r_[walls.min(axis=0)-lo,hi-walls.max(axis=0)]))
    if chord is None:
        return result(None,None,"reference chords","TODO: supply source AVL reference chord",clearance_m=clearance)
    value=clearance/chord
    return result(value,value>=100,"reference chords","minimum wall-to-box clearance / AVL reference chord",clearance_m=clearance)
