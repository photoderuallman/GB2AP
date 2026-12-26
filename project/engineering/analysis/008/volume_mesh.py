"""Generate the outer tetrahedral mesh and insert graded triangular prisms."""
from collections import defaultdict
import numpy as np
import gmsh
from avl_geometry import parts
from process_status import phase,status,progress


def core(surfaces, args, cref):
    occ, model = gmsh.model.occ, gmsh.model
    with phase("Build closed CAD lifting surfaces"):
        solids, owners, expected = parts(occ, surfaces, args.metres_per_unit,
                                         args.incidence == "rotate")
    bounds = np.array([occ.getBoundingBox(*s) for s in solids])
    lo, hi = bounds[:,:3].min(axis=0), bounds[:,3:].max(axis=0)
    margin = args.farfield_chords*cref if args.farfield_spans is None else args.farfield_spans*max(hi-lo)
    # For verified bilateral source geometry mesh a half-domain, then mirror
    # every tetrahedron and marker. Preserve original full geometry CAD labels.
    planes={s.mirror*args.metres_per_unit for s in surfaces if s.mirror is not None}
    plane=next(iter(planes)) if len(planes)==1 else None
    if plane is not None:
        for s in surfaces:
            if s.mirror is None:
                # A centerline vertical fin may be mirrored only if its
                # thickness profile is symmetric about that plane.
                from avl_geometry import branches
                for st in s.sections:
                    upper,lower=branches(st.profile)
                    u=np.unique(np.r_[upper[:,0],lower[:,0]])
                    ordinates=np.interp(u,*upper.T)+np.interp(u,*lower.T)
                    if abs((st.data[1]*s.scale[1]+s.translate[1])*args.metres_per_unit-plane)>1.e-10*cref or np.max(abs(ordinates))>1.e-9 or (args.incidence=="rotate" and (s.incidence or st.data[4])):
                        plane=None
                        break
                if plane is None:
                    break
    boxlo=lo-margin
    boxhi=hi+margin
    if plane is not None:
        boxlo[1]=plane
    box=occ.addBox(*boxlo,*(boxhi-boxlo))
    with phase("Fragment fluid domain and assign wall markers"):
        _, mapping = occ.fragment([(3,box)], solids)
    solid_labels = defaultdict(set)
    for label, fragments in zip(owners, mapping[1:]):
        for ent in fragments:
            solid_labels[ent].add(label)
    exterior = set(mapping[0])-solid_labels.keys()
    if len(exterior)!=1:
        raise ValueError(f"expected one connected exterior fluid volume, found {len(exterior)}")
    fluid, = exterior
    occ.synchronize()
    fluid_faces = {t for d,t in model.getBoundary([fluid], oriented=False)}
    labels = defaultdict(set)
    for solid, names in solid_labels.items():
        for d,t in model.getBoundary([solid], oriented=False):
            if t in fluid_faces:
                labels[t].update(names)
    if any(len(names)!=1 for names in labels.values()):
        raise ValueError("ambiguous coincident skins from different AVL surfaces")
    face_groups = {t:next(iter(names)) for t,names in labels.items()}
    far = fluid_faces - labels.keys()
    sym=set()
    if plane is not None:
        sym={tag for tag in far if abs(occ.getCenterOfMass(2,tag)[1]-plane)<1e-8*cref
             and occ.getBoundingBox(2,tag)[4]-occ.getBoundingBox(2,tag)[1]<1e-5*cref}
        far-=sym
    covered=set(face_groups.values())
    def flipped(label):
        if label.endswith("_source"):
            return label[:-7]+"_mirror"
        if label.endswith("_mirror"):
            return label[:-7]+"_source"
        return label
    if plane is not None:
        covered|={flipped(v) for v in covered}
    if len(far)!=(6 if plane is None else 5) or covered!=expected:
        raise ValueError("missing CAD markers or invalid far-field box")
    face_groups.update(dict.fromkeys(far,"farfield"))
    face_groups.update(dict.fromkeys(sym,"symmetry_plane"))
    occ.remove(list(solid_labels), recursive=True)
    occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    # Resolve the curvature around airfoil noses on the CAD skin.
    # Limit the smallest size so tiny intersection curves cannot control the entire mesh.
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 28)
    gmsh.option.setNumber("Mesh.MeshSizeMin", cref/(args.chord_cells*12))
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    gmsh.option.setNumber("Mesh.Algorithm3D", 10)
    gmsh.option.setNumber("Mesh.MeshOnlyVisible", 1)
    model.setVisibility(model.getEntities(), 0)
    model.setVisibility([fluid], 1, recursive=True)
    # Use nested distance thresholds so a small leading-edge radius can be resolved
    # without propagating its spacing to the outer domain.
    field = model.mesh.field
    wall = sorted(labels)
    distance = field.add("Distance")
    field.setNumbers(distance,"SurfacesList",wall)
    field.setNumber(distance,"Sampling",50)
    size = cref/args.chord_cells
    growth = field.add("MathEval")
    field.setString(growth,"F", f"{size:.16g} + {args.core_growth:.16g}*F{distance}")
    field.setAsBackgroundMesh(growth)
    gmsh.option.setNumber("Mesh.MeshSizeMax", margin/3)
    from wall_resolution import panels, configure_te, shock_fields
    frame_list=list(panels(surfaces,args.metres_per_unit,args.incidence=="rotate"))
    configure_te(model, wall, frame_list,size)
    from revised_surface import wake_bounds, configure_surface
    configure_surface(model,wall,frame_list)
    lo_w,hi_w=wake_bounds(frame_list,cref,args.wake_box)
    wake=field.add("Box")
    for axis,lower,upper in zip("XYZ",lo_w,hi_w):
        field.setNumber(wake,axis+"Min",lower)
        field.setNumber(wake,axis+"Max",upper)
    field.setNumber(wake,"VIn",.015*cref)
    field.setNumber(wake,"VOut",margin)
    background=field.add("Min")
    field.setNumbers(background,"FieldsList",[growth,wake])
    field.setAsBackgroundMesh(background)
    shock_fields(field,background,frame_list,args.shock_targets or {n:[.4,.75] for n,_,_,_ in frame_list if "wing" in n.lower()},margin,face_groups)
    with phase("Generate surface mesh"):
        model.mesh.generate(2)
    with phase("Generate tetrahedral core"):
        model.mesh.generate(3)
    types, _, connectivity = model.mesh.getElements(*fluid)
    if list(types)!=[4]:
        raise ValueError(f"expected linear tetrahedra, got Gmsh types {types}")
    tet_tags = connectivity[0].reshape(-1,4)
    del connectivity, _
    node_ids = np.unique(tet_tags)
    ids, coords, _ = model.mesh.getNodes()
    order = np.argsort(ids)
    xyz = coords.reshape(-1,3)[order[np.searchsorted(ids[order],node_ids)]]
    del coords,order,ids
    dtype=np.int32 if len(node_ids)<=np.iinfo(np.int32).max//2 else np.int64
    tet=np.empty(tet_tags.shape,dtype)
    for i in range(0,len(tet),65536):
        tet[i:i+65536]=np.searchsorted(node_ids,tet_tags[i:i+65536])
    del tet_tags
    groups = defaultdict(list)
    for tag,label in sorted(face_groups.items()):
        types, _, conn = model.mesh.getElements(2,tag)
        if list(types)!=[2]:
            raise ValueError(f"expected triangles on {label}")
        ids2 = conn[0].reshape(-1,3)
        idx = np.searchsorted(node_ids,ids2)
        if idx.max()>=len(node_ids) or not np.array_equal(node_ids[idx],ids2):
            raise ValueError("detached marker nodes")
        groups[label].append(idx)
    boundaries = {k:np.vstack(v) for k,v in sorted(groups.items())}
    if plane is not None:
        status("Reflect half-domain nodes, cells and markers")
        cut=np.unique(boundaries.pop("symmetry_plane"))
        off=np.ones(len(xyz),bool)
        off[cut]=False
        xyz[cut,1]=plane
        mirrored_count=int(off.sum())
        idx=np.arange(len(xyz),dtype=dtype)
        idx[off]=len(xyz)+np.arange(mirrored_count)
        from memory_budget import require_allocation
        require_allocation((len(xyz)+mirrored_count)*24+2*tet.nbytes,"reflected core")
        full=np.empty((len(xyz)+mirrored_count,3))
        full[:len(xyz)]=xyz
        for start in range(0,len(xyz),65536):
            sub=np.flatnonzero(off[start:start+65536])+start
            full[idx[sub]]=xyz[sub]
            full[idx[sub],1]=2*plane-xyz[sub,1]
        xyz=full
        reflected=np.empty((2*len(tet),4),dtype)
        reflected[:len(tet)]=tet
        for start in range(0,len(tet),65536):
            block=tet[start:start+65536]
            reflected[len(tet)+start:len(tet)+start+len(block)]=idx[block[:,[0,2,1,3]]]
        tet=reflected
        for key,rows in list(boundaries.items()):
            dest=flipped(key)
            extra=idx[rows[:,[0,2,1]]]
            boundaries[dest]=np.vstack([boundaries[dest],extra]) if dest in boundaries else extra
    return xyz,tet,boundaries,{"CAD_bounds_m":[lo.tolist(),hi.tolist()],
                              "farfield_clearance_m":margin,
                              "nominal_wall_edge_m":size}


def det(a,b,c):
    return np.einsum("...i,...i->...",np.cross(a,b),c)


def tetra_det(xyz,tet):
    values=np.empty(len(tet))
    for start in range(0,len(tet),32768):
        a,b,c,d=np.moveaxis(xyz[tet[start:start+32768]],1,0)
        values[start:start+len(a)]=det(b-a,c-a,d-a)
    return values


def prism_min_det(xyz,wedge):
    # For a linear wedge the Jacobian determinant is affine on the triangular
    # base and quadratic through the layer. Check vertices and quadratic minima.
    a,b,c,d,e,f = np.moveaxis(xyz[wedge],1,0)
    minima = []
    for edge in (d-a,e-b,f-c):
        v0 = det(b-a,c-a,edge)
        v1 = det(e-d,f-d,edge)
        mid = det(((b-a)+(e-d))/2,((c-a)+(f-d))/2,edge)
        qa = 2*(v0+v1-2*mid)
        qb = v1-v0-qa
        at = np.clip(np.divide(-qb,2*qa,out=np.zeros_like(qa),where=qa>0),0,1)
        minima.append(np.minimum(np.minimum(v0,v1),v0+at*(qb+at*qa)))
    return np.min(minima,axis=0)


TET_FACES = ((1,2,3),(0,3,2),(0,1,3),(0,2,1))


def oriented_boundary(tet,groups):
    """Match only the boundary keys, carrying the tetrahedron's outward winding."""
    wanted = {tuple(sorted(face)):None for faces in groups.values() for face in faces}
    for face_ids in TET_FACES:
        for face in tet[:,face_ids]:
            key = tuple(sorted(face))
            if key in wanted:
                if wanted[key] is not None:
                    raise ValueError("interior facet marked as boundary")
                wanted[key] = face
    if any(x is None for x in wanted.values()):
        raise ValueError("orphaned boundary facet")
    return {k:np.array([wanted[tuple(sorted(face))] for face in faces]) for k,faces in groups.items()}


def inflate(xyz,tet,groups,first,ratio,count):
    if np.min(tetra_det(xyz,tet))<=0:
        raise ValueError("inverted base tetrahedron")
    groups = oriented_boundary(tet,groups)
    triangles = np.vstack([v for k,v in groups.items() if k!="farfield"])
    # Outward normal of the fluid points into the solid. Stack from wall into air.
    triangles = triangles[:,[0,2,1]]
    nodes = np.unique(triangles)
    local = np.searchsorted(nodes,triangles)
    p = xyz[triangles]
    normals = np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    direction = np.zeros((len(nodes),3))
    for j in range(3):
        v,w = p[:,(j+1)%3]-p[:,j], p[:,(j+2)%3]-p[:,j]
        ang = np.arctan2(np.linalg.norm(np.cross(v,w),axis=1),np.sum(v*w,axis=1))
        np.add.at(direction,local[:,j],normals*ang[:,None])
    direction /= np.linalg.norm(direction,axis=1)[:,None]
    # At sharp convex/concave joints, project normals into the shared
    # admissible half-spaces. Report an error if no outward extrusion exists.
    for _ in range(250):
        worst = 1.
        for j in range(3):
            idx = local[:,j]
            dot = np.einsum("ij,ij->i",direction[idx],normals)
            worst = min(worst,dot.min())
            bad = dot < .045
            if np.any(bad):
                np.add.at(direction,idx[bad],(.05-dot[bad,None])*normals[bad])
        direction /= np.linalg.norm(direction,axis=1)[:,None]
        if worst >= .04:
            break
    if worst<=0:
        # Accumulated projections can oscillate at tight seams. Find a common
        # direction by solving the small incident-normal cone at each bad node.
        from scipy.optimize import linprog
        dots=np.einsum("tji,ti->tj",direction[local],normals)
        unresolved=np.unique(local[dots<=0.])
        for node in unresolved:
            incident=normals[np.any(local==node,axis=1)]
            constraints=np.column_stack((-incident,np.ones(len(incident))))
            solved=linprog([0.,0.,0.,-1.],A_ub=constraints,b_ub=np.zeros(len(incident)),
                           bounds=[(-1.,1.)]*3+[(None,None)],method="highs")
            if not solved.success or solved.x[3]<=1.e-10:
                raise ValueError(f"no common outward wall extrusion at node {nodes[node]}")
            direction[node]=solved.x[:3]/np.linalg.norm(solved.x[:3])
    base = xyz[nodes].copy()
    # Clip only columns that would invert a prism or consume a core tetrahedron.
    # A full-height wedge bounds the Jacobian of every subdivision of that wedge.
    h = sum(first*ratio**k for k in range(count))
    scale = np.ones(len(nodes))
    to_local = np.full(len(xyz), -1)
    to_local[nodes] = np.arange(len(nodes))
    adjacent = tet[np.any(to_local[tet]>=0, axis=1)]
    original_det = tetra_det(xyz,adjacent)
    trial=xyz.copy()
    for _ in range(48):
        cap = base + (h*scale)[:,None]*direction
        trial[nodes] = cap
        failed_tets = tetra_det(trial,adjacent) <= .05*original_det
        full = np.c_[local,local+len(nodes)]
        failed_prisms = prism_min_det(np.vstack((base,cap)),full) <= 0
        if not (failed_tets.any() or failed_prisms.any()):
            break
        ids = np.r_[to_local[adjacent[failed_tets]].ravel(),local[failed_prisms].ravel()]
        scale[np.unique(ids[ids>=0])] *= .6
    else:
        raise ValueError("could not insert nonintersecting wall prisms")
    direction *= scale[:,None]
    del trial,adjacent,original_det,full
    point_count=len(xyz)+count*len(nodes)
    dtype=np.int32 if point_count<=np.iinfo(np.int32).max else np.int64
    from memory_budget import require_allocation
    require_allocation(point_count*24+(count*len(local)*6+tet.size)*np.dtype(dtype).itemsize,"prism stack and reflected core output")
    out=np.empty((point_count,3))
    out[:len(xyz)]=xyz
    wedge=np.empty((count*len(local),6),dtype)

    previous = nodes
    start = len(xyz)
    h = 0.
    for k in range(count):
        h += first * ratio**k
        out[start:start+len(nodes)]=base+direction*h
        next_nodes = np.arange(start,start+len(nodes),dtype=dtype)
        slab=wedge[k*len(local):(k+1)*len(local)]
        slab[:,:3]=previous[local]
        slab[:,3:]=next_nodes[local]
        start += len(nodes)
        previous = next_nodes
        progress("Prism layers",k+1,count)
    mapping = np.arange(len(xyz),dtype=dtype)
    mapping[nodes] = previous
    outer = mapping[tet]
    spacing = np.einsum("tji,ti->tj",direction[local],normals)*first
    return out,outer,wedge,groups,{"prism_layers":count,"growth_ratio":ratio,
            "requested_first_extrusion_m":first,"requested_total_extrusion_m":h,
            "clipped_columns":int(np.sum(scale<1)),
            "actual_total_extrusion_m":[float(h*scale.min()),float(h*scale.max())],
            "first_normal_spacing_m":[float(spacing.min()),float(spacing.max())]}
