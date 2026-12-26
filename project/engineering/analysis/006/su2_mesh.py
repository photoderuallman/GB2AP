"""Write/read native SU2 meshes and independently check the on-disk topology."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from volume_mesh import TET_FACES, tetra_det, prism_min_det, det

WEDGE_FACES = ((2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5))


def write(path,p,t,w,groups):
    with path.open("w",encoding="ascii") as f:
        f.write(f"NDIME= 3\nNELEM= {len(t)+len(w)}\n")
        np.savetxt(f,t,fmt="10 "+"%d "*3+"%d")
        # Native SU2 uses inward-pointing marker normals and negative prism
        # triple products relative to the isoparametric wedge used internally.
        np.savetxt(f,w[:,[0,2,1,3,5,4]],fmt="13 "+"%d "*5+"%d")
        f.write(f"NPOIN= {len(p)}\n")
        np.savetxt(f,p,fmt="%.17g")
        f.write(f"NMARK= {len(groups)}\n")
        for marker,tri in groups.items():
            f.write(f"MARKER_TAG= {marker}\nMARKER_ELEMS= {len(tri)}\n")
            np.savetxt(f,tri[:,[0,2,1]],fmt="5 %d %d %d")


def read(path, max_cells=None):
    with path.open(encoding="ascii") as f:
        def key(name):
            lhs, sep, rhs = f.readline().strip().partition("=")
            if lhs.strip()!=name or not sep or not rhs.strip():
                raise ValueError(f"expected {name}")
            return rhs.strip()
        def positive(name):
            v=int(key(name))
            if v<=0:
                raise ValueError(f"invalid {name}")
            return v
        if positive("NDIME")!=3:
            raise ValueError("expected 3-D native mesh")
        n = positive("NELEM")
        if max_cells is not None and n>max_cells:
            raise ValueError(f"cell budget {max_cells} exceeded by declared {n} cells")
        tet,wed = np.empty((n,4),np.int32), np.empty((n,6),np.int32)
        counts = {10:0,13:0}
        for _ in range(n):
            code,*ids = map(int,f.readline().split())
            if code not in counts:
                raise ValueError(f"unexpected cell type {code}")
            arr = tet if code==10 else wed
            arr[counts[code]] = ids
            counts[code] += 1
        point_count = positive("NPOIN")
        if point_count>6*n:
            raise ValueError("excessive point count")
        p = np.empty((point_count,3))
        for row in p:
            row[:] = tuple(map(float,f.readline().split()))
        groups={}
        for _ in range(positive("NMARK")):
            name = key("MARKER_TAG")
            if name in groups:
                raise ValueError("repeated marker")
            count=positive("MARKER_ELEMS")
            if count>5*n:
                raise ValueError("excessive marker count")
            tri = np.empty((count,3),np.int32)
            for v in tri:
                code,*ids = map(int,f.readline().split())
                if code!=5:
                    raise ValueError("expected triangular marker facet")
                v[:] = ids
            groups[name] = tri[:,[0,2,1]]
        if f.read().strip():
            raise ValueError("unexpected data at mesh end")
    return p,tet[:counts[10]],wed[:counts[13]][:,[0,2,1,3,5,4]],groups


def keyrows(arr):
    a = np.ascontiguousarray(arr)
    return a.view(np.dtype((np.void,a.dtype.itemsize*a.shape[1]))).ravel()


def cyclic_sign(rows):
    # A face's lexicographically minimal cyclic orientation (rotation invariant).
    idx = np.argmin(rows,axis=1)
    n = rows.shape[1]
    inds = np.arange(len(rows))
    return np.sign(rows[inds,(idx+1)%n]-rows[inds,(idx-1)%n])


def face_pairs(chunks,owners,boundary=None):
    f = np.vstack(chunks).astype(np.int32)
    own = np.concatenate(owners)
    order = np.argsort(keyrows(np.sort(f,axis=1)))
    keys = keyrows(np.sort(f[order],axis=1))
    first = np.r_[True,keys[1:]!=keys[:-1]]
    starts = np.flatnonzero(first)
    counts = np.diff(np.r_[starts,len(order)])
    if max(counts)>2:
        raise ValueError("non-manifold volume face")
    idx = order[starts[counts==2]]
    jdx = order[starts[counts==2]+1]
    if np.any(cyclic_sign(f[idx]) == cyclic_sign(f[jdx])):
        raise ValueError("cell faces with inconsistent winding")
    singles = f[order[starts[counts==1]]]
    if boundary is None:
        if len(singles):
            raise ValueError("exposed quadrilateral: open wall layer")
    else:
        orig = keyrows(np.sort(singles,axis=1))
        marked = keyrows(np.sort(boundary.astype(f.dtype),axis=1))
        a,b = np.argsort(orig),np.argsort(marked)
        if not np.array_equal(orig[a],marked[b]):
            raise ValueError("boundary declarations do not match every exterior face exactly once")
        if np.any(cyclic_sign(singles[a]) != cyclic_sign(boundary[b])):
            raise ValueError("inverted boundary winding")
    return own[idx],own[jdx]


def shells(tri):
    edges = np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    key = keyrows(np.sort(edges,axis=1))
    order = np.argsort(key)
    if len(key)%2 or not np.array_equal(key[order[::2]],key[order[1::2]]) or np.any(key[order[1:-1:2]]==key[order[2::2]]):
        raise ValueError("boundary shell has an open or non-manifold edge")
    left,right = edges[order[::2]],edges[order[1::2]]
    if np.any(left[:,0]!=right[:,1]):
        raise ValueError("shell edge has inconsistent orientation")
    nodes = np.unique(edges)
    i,j = np.searchsorted(nodes,edges).T
    return connected_components(coo_matrix((np.ones(len(i),bool),(i,j)),shape=(len(nodes),)*2),
                                directed=False,return_labels=False)


def validate(path):
    return validate_arrays(*read(path))


def validate_arrays(p,t,w,g):
    if "farfield" not in g or len(g)<2 or min(len(w),len(t))==0:
        raise ValueError("missing farfield, wall markers, tetrahedra or prisms")
    if len(p)>=2**31 or not np.all(np.isfinite(p)):
        raise ValueError("invalid point table or unsupported index width")
    for a in (t,w,*g.values()):
        if a.min()<0 or a.max()>=len(p) or np.any(np.diff(np.sort(a,axis=1),axis=1)==0):
            raise ValueError("invalid or repeated vertex index")
    if len(np.unique(np.r_[t.ravel(),w.ravel()]))!=len(p):
        raise ValueError("unused nodes")
    if len(np.unique(keyrows(p)))!=len(p):
        raise ValueError("duplicate node coordinates")
    jt = tetra_det(p,t)
    if not np.isfinite(jt).all() or jt.min() <= 0:
        raise ValueError("inverted tetrahedron")
    # Bound temporary allocations while checking every prism.
    jw = np.concatenate([prism_min_det(p,w[i:i+20000]) for i in range(0,len(w),20000)])
    if not np.all(np.isfinite(jw)) or jw.min()<=0:
        raise ValueError("inverted/degenerate triangular prism")
    i,j = np.arange(len(t),dtype=np.int32), np.arange(len(w),dtype=np.int32)+len(t)
    pairs = []
    for sides in (3,4):
        rows,ids = [],[]
        for cells,faces,owner in ((t,TET_FACES,i),(w,WEDGE_FACES,j)):
            for face in faces:
                if len(face)==sides:
                    rows.append(cells[:,face].astype(np.int32))
                    ids.append(owner)
        pairs.append(face_pairs(rows,ids,np.vstack(list(g.values())) if sides==3 else None))
    a,b = [np.concatenate(v) for v in zip(*pairs)]
    n = len(t)+len(w)
    nc = connected_components(coo_matrix((np.ones(len(a),bool),(a,b)),shape=(n,n)),
                              directed=False,return_labels=False)
    if nc!=1:
        raise ValueError("disconnected fluid domain")
    wall = np.vstack([v for k,v in g.items() if k!="farfield"])
    if shells(g["farfield"])!=1:
        raise ValueError("outer boundary has multiple shells")
    nwall = shells(wall)
    def signed_volume(tri):
        a,b,c = np.moveaxis(p[tri],1,0)
        return det(a,b,c).sum()/6
    solid_v = -signed_volume(wall)
    outer_v = signed_volume(g["farfield"])
    if not 0<solid_v<outer_v:
        raise ValueError("incorrect interior/exterior boundary orientation")
    edge2 = sum(np.sum((p[t[:,a]]-p[t[:,b]])**2,axis=1) for a,b in
                ((0,1),(0,2),(0,3),(1,2),(1,3),(2,3)))
    quality = 12*(jt/2)**(2/3)/edge2  # 1 for a regular tetrahedron
    return {"status":"PASS","points":len(p),"tetrahedra":len(t),"prisms":len(w),
            "connected_fluid_regions":int(nc),"closed_inner_wall_shells":int(nwall),
            "enclosed_solid_volume_m3":float(solid_v),"outer_domain_volume_m3":float(outer_v),
            "minimum_tetrahedron_volume_m3":float(jt.min()/6),
            "minimum_prism_jacobian_m3":float(jw.min()),
            "tetrahedron_mean_ratio_min_p01_median":np.percentile(quality,[0,1,50]).tolist(),
            "triangles_per_marker":{k:len(v) for k,v in g.items()}}
