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
        for i in range(0,len(w),32768):
            np.savetxt(f,w[i:i+32768,[0,2,1,3,5,4]],fmt="13 "+"%d "*5+"%d")
        f.write(f"NPOIN= {len(p)}\n")
        np.savetxt(f,p,fmt="%.17g")
        f.write(f"NMARK= {len(groups)}\n")
        for marker,tri in groups.items():
            f.write(f"MARKER_TAG= {marker}\nMARKER_ELEMS= {len(tri)}\n")
            np.savetxt(f,tri[:,[0,2,1]],fmt="5 %d %d %d")


def read(path, max_cells=None):
    """Read all cells; max_cells is retained only for source compatibility."""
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
        cell_start=f.tell()
        counts={10:0,13:0}
        for _ in range(n):
            line=f.readline()
            tag=line.split(None,1)[0] if line.strip() else ""
            if tag not in ("10","13"):
                raise ValueError("unexpected or incomplete element table")
            counts[int(tag)]+=1
        point_count=positive("NPOIN")
        if point_count>6*n:
            raise ValueError("excessive point count")
        dtype=np.int32 if point_count<=np.iinfo(np.int32).max else np.int64
        from memory_budget import require_allocation
        require_allocation((4*counts[10]+6*counts[13])*np.dtype(dtype).itemsize+24*point_count,"native point and cell tables")
        tet=np.empty((counts[10],4),dtype)
        wed=np.empty((counts[13],6),dtype)
        f.seek(cell_start)
        it=iw=0
        for _ in range(n):
            code,*ids=map(int,f.readline().split())
            if min(ids)<0 or max(ids)>=point_count:
                raise ValueError("invalid point index")
            if code==10:
                tet[it]=ids
                it+=1
            else:
                a,b,c,d,e,h=ids
                wed[iw]=(a,c,b,d,h,e)
                iw+=1
        if positive("NPOIN")!=point_count:
            raise ValueError("mesh changed during read")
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
            tri = np.empty((count,3),dtype)
            for v in tri:
                code,*ids = map(int,f.readline().split())
                if code!=5:
                    raise ValueError("expected triangular marker facet")
                v[:] = ids
            groups[name] = tri[:,[0,2,1]]
        if f.read().strip():
            raise ValueError("unexpected data at mesh end")
    return p,tet,wed,groups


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
    f = np.vstack(chunks)
    own = np.concatenate(owners)
    canonical=keyrows(np.sort(f,axis=1))
    order=np.argsort(canonical)
    keys=canonical[order]
    del canonical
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


def bounded_face_pairs(t,w,g,sides,bucket_faces=250000):
    """Match identical faces in the same disk bucket. Check every orientation."""
    import tempfile
    from pathlib import Path
    from process_status import scratch_directory
    total=4*len(t)+2*len(w) if sides==3 else 3*len(w)
    partitions=max(1,(total+bucket_faces-1)//bucket_faces)
    n=len(t)+len(w)
    dtype=np.result_type(t.dtype,w.dtype,np.int32 if n<2**31 else np.int64)
    if partitions==1:
        faces=[]; owners=[]
        for cells,shape,offset in ((t,TET_FACES,0),(w,WEDGE_FACES,len(t))):
            for face in shape:
                if len(face)==sides:
                    faces.append(cells[:,face])
                    owners.append(np.arange(offset,offset+len(cells),dtype=dtype))
        return face_pairs(faces,owners,np.vstack(list(g.values())) if sides==3 else None)
    a=np.empty(total//2,dtype)
    b=np.empty_like(a)
    k=0
    with tempfile.TemporaryDirectory(dir=scratch_directory()) as tmp:
        paths=[Path(tmp)/str(i) for i in range(partitions)]
        def spill(rows,owner):
            # Integer operations are permutation-invariant. Equality is
            # always checked using the complete sorted face, never this hash.
            key=(rows.min(axis=1).astype(np.int64)*73856093 +
                 rows.max(axis=1).astype(np.int64)*19349663 + rows.sum(axis=1))%partitions
            order=np.argsort(key)
            bucket,starts=np.unique(key[order],return_index=True)
            data=np.column_stack((owner,rows)).astype(dtype,copy=False)[order]
            for i,lo,hi in zip(bucket,starts,np.r_[starts[1:],len(rows)]):
                with paths[i].open("ab") as f:
                    data[lo:hi].tofile(f)
        for cells,shape,offset in ((t,TET_FACES,0),(w,WEDGE_FACES,len(t))):
            for start in range(0,len(cells),65536):
                block=cells[start:start+65536]
                owner=np.arange(offset+start,offset+start+len(block),dtype=dtype)
                for face in shape:
                    if len(face)==sides:
                        spill(block[:,face],owner)
        if sides==3:
            for marker in g.values():
                for start in range(0,len(marker),65536):
                    block=marker[start:start+65536]
                    spill(block,np.full(len(block),-1,dtype))
        for path in paths:
            if not path.exists():
                continue
            rows=np.fromfile(path,dtype=dtype).reshape(-1,sides+1)
            path.unlink()
            intern=rows[:,0]>=0
            if not intern.any():
                raise ValueError("orphaned exterior faces")
            x,y=face_pairs([rows[intern,1:]],[rows[intern,0]],rows[~intern,1:] if sides==3 else None)
            a[k:k+len(x)]=x
            b[k:k+len(y)]=y
            k+=len(x)
    return a[:k],b[:k]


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
    if not np.all(np.isfinite(p)):
        raise ValueError("invalid point table")
    for a in (t,w,*g.values()):
        for i in range(0,len(a),65536):
            block=a[i:i+65536]
            if block.min()<0 or block.max()>=len(p) or np.any(np.diff(np.sort(block,axis=1),axis=1)==0):
                raise ValueError("invalid or repeated vertex index")
    used=np.zeros(len(p),bool)
    used[t]=True
    used[w]=True
    if not used.all():
        raise ValueError("unused nodes")
    del used
    if len(np.unique(keyrows(p)))!=len(p):
        raise ValueError("duplicate node coordinates")
    jt = tetra_det(p,t)
    if not np.isfinite(jt).all() or jt.min() <= 0:
        raise ValueError("inverted tetrahedron")
    # Bound temporary allocations while checking every prism.
    min_wedge=float("inf")
    for start in range(0,len(w),20000):
        j=prism_min_det(p,w[start:start+20000])
        if not np.isfinite(j).all() or j.min()<=0:
            raise ValueError("inverted/degenerate triangular prism")
        min_wedge=min(min_wedge,float(j.min()))
    pairs=[bounded_face_pairs(t,w,g,s) for s in (3,4)]
    a,b=[np.concatenate(v) for v in zip(*pairs)]
    n=len(t)+len(w)
    del pairs
    nc = connected_components(coo_matrix((np.ones(len(a),bool),(a,b)),shape=(n,n)),
                              directed=False,return_labels=False)
    if nc!=1:
        raise ValueError("disconnected fluid domain")
    del a,b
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
    quality=np.empty(len(t))
    for start in range(0,len(t),32768):
        block=t[start:start+32768]
        edge2=sum(np.sum((p[block[:,a]]-p[block[:,b]])**2,axis=1) for a,b in
                  ((0,1),(0,2),(0,3),(1,2),(1,3),(2,3)))
        quality[start:start+len(block)]=12*(jt[start:start+len(block)]/2)**(2/3)/edge2
    return {"status":"PASS","points":len(p),"tetrahedra":len(t),"prisms":len(w),
            "connected_fluid_regions":int(nc),"closed_inner_wall_shells":int(nwall),
            "enclosed_solid_volume_m3":float(solid_v),"outer_domain_volume_m3":float(outer_v),
            "minimum_tetrahedron_volume_m3":float(jt.min()/6),
            "minimum_prism_jacobian_m3":min_wedge,
            "tetrahedron_mean_ratio_min_p01_median":np.percentile(quality,[0,1,50]).tolist(),
            "triangles_per_marker":{k:len(v) for k,v in g.items()}}
