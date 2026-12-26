"""Measure surface spacing in source-section coordinates and trace blunt TE skins."""
import math
import re
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import shortest_path
from avl_geometry import branches
from mesh_quality import norm, dot, result


def panels(surfaces,units,rotate):
    """Station frames used by the converter, after incidence, scale and mirror."""
    for surf in surfaces:
        sec=surf.sections
        span=np.diff([s.data[1:3] for s in sec],axis=0)
        span/=norm(span)[:,None]
        station=np.vstack((span[0],span[:-1]+span[1:],span[-1]))
        station/=norm(station)[:,None]
        normal=np.c_[np.zeros(len(sec)),-station[:,1],station[:,0]]
        for k in (0,len(sec)-1):
            if surf.mirror is not None and abs(sec[k].data[1]*surf.scale[1]+surf.translate[1]-surf.mirror)<=1e-12:
                normal[k]=[0.,0.,np.sign(normal[k,2])]
        name=re.sub(r"[^a-zA-Z0-9_]+","_",surf.name)
        for mirrored in ([False,True] if surf.mirror is not None else [False]):
            stations=[]
            for st,n in zip(sec,normal):
                a=math.radians(surf.incidence+st.data[4]) if rotate else 0.
                scale=np.array(surf.scale)*units
                origin=(np.array(st.data[:3])*surf.scale+surf.translate)*units
                ex=np.array([1.,0.,0.])
                chord=(math.cos(a)*ex-math.sin(a)*n)*scale*st.data[3]
                thick=(math.sin(a)*ex+math.cos(a)*n)*scale*st.data[3]
                if mirrored:
                    origin[1]=2*surf.mirror*units-origin[1]
                    chord[1]*=-1; thick[1]*=-1
                top,low=branches(st.profile)
                rails=[origin+chord+thick*x[-1,1] for x in (low,top)]
                stations.append((origin,chord,thick,*rails,[st.profile[:,1].min(),st.profile[:,1].max(),0.]))
            suffix=("_mirror" if mirrored else "_source") if surf.mirror is not None else ""
            for j,(left,right) in enumerate(zip(stations,stations[1:])):
                yield name,suffix,j,np.array([left,right])


def trailing_uv(points,panel):
    """Invert the ruled quadrilateral joining lower and upper TE rails."""
    a,b=panel[:,3]
    c,d=panel[:,4]
    ds=b-a; dt=c-a; warp=(d-b)-dt
    s=np.full(len(points),.5); t=s.copy()
    for _ in range(7):
        x=a+s[:,None]*ds+t[:,None]*dt+(s*t)[:,None]*warp
        u=ds+t[:,None]*warp; v=dt+s[:,None]*warp
        e=points-x
        uu,uv,vv=dot(u,u),dot(u,v),dot(v,v)
        denom=uu*vv-uv*uv
        if np.any(denom<=0):
            raise ValueError("degenerate trailing-edge panel")
        ue,ve=dot(u,e),dot(v,e)
        s+=(ue*vv-ve*uv)/denom
        t+=(ve*uu-ue*uv)/denom
    err=norm(points-(a+s[:,None]*ds+t[:,None]*dt+(s*t)[:,None]*warp))
    return np.column_stack((s,t)),err


def configure_te(model, wall_faces, panel_list, nominal):
    """Put nine intervals along CAD thickness curves and triangulate ruled strips."""
    for tag in wall_faces:
        edges=model.getBoundary([(2,tag)],oriented=False)
        if len(edges)!=4:
            continue
        ends=[model.getBoundary([edge],oriented=False) for edge in edges]
        if any(len(pair)!=2 for pair in ends):
            continue
        pts=np.array([model.getValue(0,node,[]) for pair in ends for _,node in pair])
        for _,_,_,panel in panel_list:
            span=norm(panel[1,3]-panel[0,3])
            if min(norm(panel[:,4]-panel[:,3]))<=0:
                continue
            lo=panel[:,3:5].min(axis=(0,1)); hi=panel[:,3:5].max(axis=(0,1))
            eps=1e-7*span
            if (pts<lo-eps).any() or (pts>hi+eps).any():
                continue
            uv,error=trailing_uv(pts,panel)
            if error.max()>eps or np.max(np.abs(uv-uv.round()))>1e-5:
                continue
            if len(np.unique(uv.round(),axis=0))!=4:
                continue
            for edge,pair in zip(edges,uv.reshape(4,2,2)):
                thickness=abs(pair[1,1]-pair[0,1])>.5
                count=4 if thickness else max(2,math.ceil(span/nominal)+1)
                model.mesh.setTransfiniteCurve(edge[1],count)
            model.mesh.setTransfiniteSurface(tag)
            break


def section_coordinates(points,panel):
    # Invert the interpolated section frame. u is x/c, s is segment fraction,
    # and z is the airfoil ordinate. This removes spanwise sweep from spacing.
    origin,chord,thick=panel[0,:3]
    do,dc,dn=panel[1,:3]-panel[0,:3]
    q=np.zeros((len(points),3)); q[:,0]=.5
    for _ in range(7):
        s,u,z=q.T
        ex=chord+s[:,None]*dc; ez=thick+s[:,None]*dn
        err=points-(origin+s[:,None]*do+u[:,None]*ex+z[:,None]*ez)
        mat=np.stack((do+u[:,None]*dc+z[:,None]*dn,ex,ez),axis=2)
        q+=np.linalg.solve(mat,err[:,:,None])[:,:,0]
    return q


def te_rows(tri,uv):
    # At any span, moving wall-tangentially from lower to upper rail must
    # cross at least this many triangles (shortest edge-connected route).
    n=len(tri)
    if n==0:
        return None
    bottom=np.flatnonzero((np.abs(uv[:,:,1])<1e-7).sum(axis=1)>=2)
    top=np.flatnonzero((np.abs(uv[:,:,1]-1)<1e-7).sum(axis=1)>=2)
    if not len(bottom) or not len(top):
        return None
    edges=np.sort(np.vstack([tri[:,[j-1,j]] for j in range(3)]),axis=1)
    order=np.lexsort(edges.T)
    match=np.all(edges[order[1:]]==edges[order[:-1]],axis=1)
    a=order[1:][match]%n; b=order[:-1][match]%n
    i=np.r_[a,b,np.full(len(bottom),n)]
    j=np.r_[b,a,bottom]
    graph=coo_matrix((np.ones(len(i)),(i,j)),shape=(n+1,n+1)).tocsr()
    distances=shortest_path(graph,indices=n,unweighted=True)
    count=distances[top].min()
    return int(count) if np.isfinite(count) else None


def measure_walls(p, groups, panel_list, shock_region=None):
    """Default shock certificate checks the full lifting surfaces on both sides."""
    expected={k for k in groups if k!="farfield"}
    visited={k:np.zeros(len(groups[k]),bool) for k in expected}
    shock_max=0.; te_counts=[]; incomplete=False; sharp=False; band_seen=False
    for name,suffix,j,panel in panel_list:
        prefix="wall_"+name
        labels=[k for k in expected if (k==prefix or k.startswith(prefix+"_")) and k.endswith(suffix)]
        te_tri=[]; te_uv=[]
        requested=(0.,1.) if shock_region is None else shock_region.get(name)
        for k in labels:
            tri=groups[k]
            nodes,inv=np.unique(tri,return_inverse=True)
            index=inv.reshape(-1,3)
            q=section_coordinates(p[nodes],panel)
            s,u=q[:,:2].T
            in_panel=((s[index]>=-2e-6)&(s[index]<=1+2e-6)).all(axis=1)
            if not in_panel.any():
                continue
            visited[k]|=in_panel
            utri=u[index[in_panel]]
            if requested is not None:
                low,high=requested
                within=(utri.min(axis=1)<=high)&(utri.max(axis=1)>=low)
                if within.any():
                    band_seen=True
                    shock_max=max(shock_max,float(np.ptp(utri[within],axis=1).max()))
            if min(norm(panel[:,4]-panel[:,3]))<=0:
                sharp=True
                continue
            # Bound expensive inversions to the TE skin's physical bounding box.
            eps=1e-7*max(norm(panel[1,3]-panel[0,3]),norm(panel[0,1]))
            lo=panel[:,3:5].min(axis=(0,1))-eps; hi=panel[:,3:5].max(axis=(0,1))+eps
            box=((p[nodes]>=lo)&(p[nodes]<=hi)).all(axis=1)
            close=box[index].all(axis=1)
            if not close.any():
                continue
            subset=tri[close]
            distinct,idx=np.unique(subset,return_inverse=True)
            uv,error=trailing_uv(p[distinct],panel)
            idx=idx.reshape(-1,3)
            valid=((error<=eps)&(uv>=-1e-6).all(axis=1)&(uv<=1+1e-6).all(axis=1))[idx].all(axis=1)
            te_tri.append(subset[valid]); te_uv.append(uv[idx[valid]])
        if te_tri:
            uv=np.concatenate(te_uv); faces=np.vstack(te_tri)
            if len(faces):
                d1=uv[:,1]-uv[:,0]; d2=uv[:,2]-uv[:,0]
                area=.5*np.abs(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]).sum()
                rows=te_rows(faces,uv)
                if rows is not None:
                    te_counts.append(rows)
                if rows is None or abs(area-1)>1e-5:
                    incomplete=True
                continue
        incomplete=True
    count=min(te_counts) if te_counts else None
    enough=(None if incomplete else True) if count is not None and 4<=count and max(te_counts)<=8 else (False if count is not None else None)
    if sharp:
        enough=False
    te=result(count,enough,"triangular wall cells","minimum edge-connected TE crossing from lower to upper rail, 4 to 8 cells; full blunt strips required",strip_shortest_crossings=te_counts,sharp_section=sharp,incomplete_strips=incomplete)
    coverage=all(v.all() for v in visited.values())
    passed=None if not coverage or not band_seen else (True if shock_max<=.006 else (False if shock_region else None))
    shock=result(shock_max if band_seen else None,passed,"local chord","largest per-facet x/c span over supplied shock bands, or whole-surface sufficient bound",complete_surface_mapping=coverage,
                 band_source="external, condition-specific" if shock_region else "entire lifting surface")
    return dict(trailing_edge=te,shock_spacing=shock)

def shock_fields(field,growth,panel_list,bands,margin,face_groups):
    """Apply the chordwise size target on named CAD skin faces only."""
    if not bands:
        return
    names={x[0] for x in panel_list}
    if not set(bands)<=names or not all(len(v)==2 and 0<=v[0]<v[1]<=1 for v in bands.values()):
        raise ValueError("invalid design shock bands or surface names")
    local=[]
    for name,_,_,panel in panel_list:
        if name not in bands:
            continue
        low,high=bands[name]
        # Include the entire airfoil ordinate envelope from source stations.
        # Box bounds at the two station frames enclose their ruled interpolation.
        corners=[station[0]+x*station[1]+z*station[2] for station in panel
                 for x in (low,high) for z in station[5,:2]]
        lo,hi=np.min(corners,axis=0),np.max(corners,axis=0)
        size=.005*min(norm(panel[:,1]))
        box=field.add("Box")
        for i,axis in enumerate("XYZ"):
            field.setNumber(box,axis+"Min",lo[i]-size)
            field.setNumber(box,axis+"Max",hi[i]+size)
        field.setNumber(box,"VIn",size)
        field.setNumber(box,"VOut",margin)
        field.setNumber(box,"Thickness",6*size)
        restrict=field.add("Restrict")
        field.setNumber(restrict,"InField",box)
        marker="wall_"+name
        surfaces=[tag for tag,label in face_groups.items() if label==marker or label.startswith(marker+"_")]
        if not surfaces:
            raise ValueError(f"no CAD faces for shock target {name}")
        field.setNumbers(restrict,"SurfacesList",surfaces)
        local.append(restrict)
    background=field.add("Min")
    field.setNumbers(background,"FieldsList",[growth,*local])
    field.setAsBackgroundMesh(background)
