"""Section and volume measurements for the task 008 converter."""
import numpy as np
from scipy.spatial import cKDTree
from mesh_quality import norm, result, facekeys
from wall_resolution import section_coordinates


def wake_bounds(frames,chord,override):
    if override is not None:
        lo,hi=np.asarray(override,float).reshape(2,3)
        if not (np.isfinite([lo,hi]).all() and (hi>lo).all()):
            raise ValueError("invalid dimensional wake box")
        return lo,hi
    tail=[f for name,_,_,f in frames if any(k in name.lower() for k in ("tail","stab","fin"))]
    if not tail:
        tail=[f for _,_,_,f in frames]
    rails=np.vstack([f[:,3:5].reshape(-1,3) for f in tail])
    # Explicit default sampling policy: one chord downstream of the aftmost rail.
    lo,hi=rails.min(axis=0),rails.max(axis=0)
    lo[0]=hi[0]
    return lo-[0,.01*chord,.01*chord],hi+[chord,.01*chord,.01*chord]


def configure_surface(model,faces,frames):
    """Prescribe edge counts on quadrilateral CAD skin strips."""
    faces_to_mesh=[]
    connected={}
    targets={}
    def root(edge):
        while edge!=connected.get(edge,edge):
            edge=connected[edge]
        return edge
    for face in faces:
        edges=model.getBoundary([(2,face)],oriented=False)
        if len(edges)!=4:
            continue
        ends=[model.getBoundary([edge],oriented=False) for edge in edges]
        if any(len(pair)!=2 for pair in ends):
            continue
        xyz=np.array([model.getValue(0,v,[]) for pair in ends for _,v in pair])
        for name,suffix,j,frame in frames:
            s,u,z=section_coordinates(xyz,frame).reshape(4,2,3).transpose(2,0,1)
            if s.min() < -1e-6 or s.max()>1+1e-6 or u.min()< -1e-6 or u.max()>1+1e-6:
                continue
            if np.ptp(s)<.99 or np.ptp(u)<.0002:
                continue
            spans=[norm(f[1,0]-f[0,0]) for n,sf,_,f in frames if (n,sf)==(name,suffix)]
            stations=80 if "wing" in name.lower() else 40
            pairs={"span":[],"chord":[]}
            suggestions={}
            for k,(_,edge) in enumerate(edges):
                if np.ptp(s[k])>.99:
                    pairs["span"].append(edge)
                    count=round((stations-1)*spans[j]/sum(spans))+1
                elif np.ptp(s[k])<1e-6:
                    pairs["chord"].append(edge)
                    mid=float(u[k].mean())
                    if mid<.015:
                        step=.00075
                    elif .4<=mid<=.75 and "wing" in name.lower():
                        # Upper and lower CAD branches use the same local
                        # thickness frame; upper branch lies above its mate.
                        step=.0045 if z[k].mean()>0 else .03
                    else:
                        step=.024 if "wing" in name.lower() else .016
                    count=max(1,round(np.ptp(u[k])/step))+1
                else:
                    break
                suggestions[edge]=max(2,count)
            else:
                if all(len(pair)==2 for pair in pairs.values()):
                    for first,second in pairs.values():
                        connected[root(first)]=root(second)
                    targets.update(suggestions)
                    faces_to_mesh.append(face)
            break
    classes={}
    for edge,target in targets.items():
        classes.setdefault(root(edge),[]).append(target)
    for edge in targets:
        model.mesh.setTransfiniteCurve(edge,max(classes[root(edge)]))
    for face in faces_to_mesh:
        model.mesh.setTransfiniteSurface(face)


def symmetry(p,t,w,g,chord,plane):
    mirrored=p.copy()
    mirrored[:,1]=2*plane-mirrored[:,1]
    d,idx=cKDTree(p).query(mirrored)
    identical=bool(d.max()<=1.e-9*chord and len(np.unique(idx))==len(p))
    if identical:
        for cells in (t,w):
            if not np.array_equal(np.sort(facekeys(cells)),np.sort(facekeys(idx[cells]))):
                identical=False
                break
    return result(identical,identical,"boolean","bijection of reflected volume nodes and cell vertex sets",max_node_error_m=float(d.max()))


def surfaces(p,t,w,g,frames,chord,surfs,wake_box):
    leading=[]; shock=[]; loops=[]; counts={}; tips=[]; complete=True
    for name,suffix,j,f in frames:
        labels=[k for k in g if (k=="wall_"+name or k.startswith("wall_"+name+"_")) and k.endswith(suffix)]
        tri=np.vstack([g[k] for k in labels])
        ids,index=np.unique(tri,return_inverse=True)
        index=index.reshape(-1,3)
        q=section_coordinates(p[ids],f)
        s,u,z=q.T
        s3,u3,z3=(a[index] for a in (s,u,z))
        valid=(s3.min(axis=1)>=-1e-6)&(s3.max(axis=1)<=1+1e-6)
        skin=valid&(np.ptp(s3,axis=1)>1e-7)
        le=skin&(u3.min(axis=1)<1e-7)&(u3.max(axis=1)>1e-7)
        leading.extend(np.ptp(u3[le],axis=1))
        if "wing" in name.lower():
            # Positive upper-side normal in the local station frame, even on cambered sections.
            xyz=p[tri]
            area=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
            outward=area@f[:,2].mean(axis=0)
            zone=skin&(outward<0)&(u3.min(axis=1)<.75-1e-10)&(u3.max(axis=1)>.4+1e-10)
            shock.extend(np.ptp(u3[zone],axis=1))
        stations=np.unique(np.round(s[(abs(u)<1.e-7)&(s>=-1e-6)&(s<=1+1e-6)],7))
        counts.setdefault((name,suffix),set()).update(np.round(stations+j,6))
        for st in stations:
            rows=valid & np.any(abs(s3-st)<2e-6,axis=1) & skin
            # A resolved mesh ring has wall edges at the station. An isolated
            # nose vertex in a free triangulation does not constitute a ring.
            edges=index[rows]
            links=[e[abs(s[e]-st)<2e-6] for e in edges]
            pairs=np.unique(np.sort([v for v in links if len(v)==2],axis=1),axis=0) if any(len(v)==2 for v in links) else []
            nodes=np.unique(pairs)
            if len(nodes):
                # A cross-section is one connected contour. Allow two ends
                # only at the opposite rails of a blunt trailing edge.
                adj={i:set() for i in nodes}
                for a,b in pairs:
                    adj[a].add(b)
                    adj[b].add(a)
                seen=set()
                todo=[nodes[0]]
                while todo:
                    v=todo.pop()
                    if v not in seen:
                        seen.add(v)
                        todo.extend(adj[v]-seen)
                ends=[k for k,touch in adj.items() if len(touch)==1]
                if (len(seen)!=len(nodes) or any(len(v)>2 for v in adj.values())
                        or len(ends) not in (0,2) or any(u[k]<.999 for k in ends)):
                    complete=False
            if not len(nodes) or u[nodes].min()>.001 or u[nodes].max()<.999:
                complete=False
            loops.append(len(nodes))
        if j==max(k for n,sf,k,_ in frames if (n,sf)==(name,suffix)):
            cap=index[valid&(abs(s3-1)<2e-6).all(axis=1)]
            # Cross the cap at mid-chord and count intersected facets.
            tips.append(int(np.count_nonzero((u[cap].min(axis=1)<.5)&(u[cap].max(axis=1)>=.5))))
    def interval(vals,lo,hi,unit,desc):
        if not len(vals):
            return result(None,None,unit,desc)
        low,high=map(float,(min(vals),max(vals)))
        return result([low,high],lo<=low and high<=hi,unit,desc)
    out={}
    out["leading_spacing"]=interval(leading,.0005,.001,"local chord","x/c extent of leading-edge incident skin facets")
    out["shock_spacing"]=interval(shock,.002,.005,"local chord","upper wing facet x/c extent over 40–75% chord")
    out["section_points"]=interval(loops,150,250,"nodes","mesh nodes on section skin-edge rings")
    if not complete:
        out["section_points"]["status"]="FAIL"
    sizes={n+sf:len(v) for (n,sf),v in counts.items()}
    out["span_stations"]=result(sizes,all((60<=n<=100 if "wing" in key.lower() else 30<=n<=50) for key,n in sizes.items()),"stations","LE mesh stations per modeled surface side")
    out["tip_caps"]=result(tips,bool(tips) and min(tips)>=3,"facets","exterior tip cap facets across mid-chord; several interpreted as at least three")
    controls={c for surf in surfs for st in surf.sections for c in st.controls}
    # A sealed control shares an edge with its fixed skin. Native topology
    # already requires each wall edge to have exactly two incident wall faces.
    seal=[]
    for surf in surfs:
        for name in {c for st in surf.sections for c in st.controls}:
            for suffix in (["_source","_mirror"] if surf.mirror is not None else [""]):
                marker="wall_"+surf.name+"_"+name+suffix
                fixed="wall_"+surf.name+suffix
                if marker not in g or fixed not in g:
                    seal.append(False)
                    continue
                def edges(tr):
                    return facekeys(np.vstack([tr[:,[i-1,i]] for i in range(3)]))
                seal.append(bool(np.intersect1d(edges(g[marker]),edges(g[fixed])).size))
    out["control_gaps"]=result("sealed shared skins" if controls else "no controls",all(seal),"topology","neutral sealed CAD policy, closed shell and shared fixed/control edges")
    planes={float(s.mirror) for s in surfs if s.mirror is not None}
    out["full_symmetry"]=symmetry(p,t,w,g,chord,0.) if not planes else None
    if planes:
        # Mirrored coordinates have already been converted to metres.
        mid=(p[g["farfield"]][:,:,1].max()+p[g["farfield"]][:,:,1].min())/2
        out["full_symmetry"]=symmetry(p,t,w,g,chord,mid)
    out["half_symmetry"]=dict(status="NOT_APPLICABLE",value=None,units="model",definition="converter generates the full external domain")
    lo,hi=wake_bounds(frames,chord,wake_box)
    lengths=[]
    for start in range(0,len(t),8192):
        xyz=p[t[start:start+8192]]
        keep=((xyz.mean(axis=1)>=lo)&(xyz.mean(axis=1)<=hi)).all(axis=1)
        if keep.any():
            sub=xyz[keep]
            lengths.extend(np.maximum.reduce([norm(sub[:,i]-sub[:,j]) for i in range(4) for j in range(i)])/chord)
    out["wake_size"]=interval(lengths,.01,.02,"mean chord","maximum tetra edge per centroid inside wake box")
    out["wake_size"]["bounds_m"]=[lo.tolist(),hi.tolist()]
    return out
