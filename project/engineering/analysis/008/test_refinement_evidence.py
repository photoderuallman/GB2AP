"""Small manufactured grid-pair regression. No CFD or aircraft data."""
import csv
import json
import tempfile
from pathlib import Path
import numpy as np
from mesh_quality import sha
from su2_mesh import read, write, validate_arrays
from flow_evidence import read_flow


def fixture(fine=False):
    # Two homothetic tetrahedral shells. Split each triangular skin four ways
    # on the fine mesh, preserving the exact same planar wall and farfield.
    base=[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]]
    faces=[(1,2,3),(0,3,2),(0,1,3),(0,2,1)]
    if fine:
        mid={}
        original=faces
        faces=[]
        def midpoint(a,b):
            key=tuple(sorted((a,b)))
            if key not in mid:
                mid[key]=len(base); base.append(((np.array(base[a])+base[b])/2).tolist())
            return mid[key]
        for a,b,c in original:
            ab,bc,ca=midpoint(a,b),midpoint(b,c),midpoint(c,a)
            faces.extend(((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)))
    base=np.array(base)-.25
    scales=[1.,1.125,1.25,2.,3.] if fine else [1.,1.25,3.]
    count=len(base)
    p=np.vstack([base*r for r in scales])
    first_core=2 if fine else 1
    w=[];t=[]
    for k in range(len(scales)-1):
        for face in faces:
            tri=np.array(face)+count*k
            if k<first_core:
                w.append(np.r_[tri,tri+count])
            else:
                a,b,c=sorted(tri); A,B,C=a+count,b+count,c+count
                for item in ([a,b,c,C],[a,b,B,C],[a,A,B,C]):
                    x,y,z,d=p[item]
                    if np.dot(np.cross(y-x,z-x),d-x)<0:
                        item[0],item[1]=item[1],item[0]
                    t.append(item)
    g={"wall":np.array(faces)[:,::-1],"farfield":np.array(faces)+(len(scales)-1)*count}
    return p,np.array(t),np.array(w),g


def run_tests():
    with tempfile.TemporaryDirectory() as work:
        d=Path(work); medium_path=d/'medium.su2'; fine_path=d/'fine.su2'
        for file,is_fine in ((medium_path,False),(fine_path,True)):
            arrays=fixture(is_fine)
            validate_arrays(*arrays)
            write(file,*arrays)
        arrays=read(fine_path)
        def entry(file):
            return dict(path=file.name,sha256=sha(file))
        ref_text='SOLVER= RANS\nMESH_FILENAME= MODEL.su2\n'
        ref=dict(converged_same_case=True,medium_mesh=entry(medium_path))
        bundles=dict(case_sha256='example-case',geometry_id='example-geometry',fine_mesh_sha256=sha(fine_path),refinement=ref)
        record=dict(schema='gb2ap-grid-pair-v1',geometry_id='example-geometry',case_sha256='example-case',reviewer='test',refinement_method='uniform triangular refinement and additional radial divisions')
        for role,mesh,cl,cd in (('fine',fine_path,.5,.04),('medium',medium_path,.504,.04024)):
            cfg=d/(role+'.cfg'); cfg.write_text(ref_text.replace('MODEL.su2',mesh.name))
            hist=d/(role+'.csv')
            with hist.open('w') as stream:
                writer=csv.writer(stream)
                writer.writerow(['Inner_Iter','CL','CD','rms[Rho]','CMy'])
                for i in range(501):
                    writer.writerow([i,cl,cd,-1. if i==0 else -5.,.04])
            ref[role+'_config']=entry(cfg);ref[role+'_history']=entry(hist)
            record[role]=dict(mesh_sha256=sha(mesh),history_sha256=sha(hist),config_sha256=sha(cfg))
        review=d/'review.json';bundle=d/'bundle.json'
        def evaluate():
            review.write_text(json.dumps(record))
            ref['refinement_and_convergence_record']=entry(review)
            bundle.write_text(json.dumps(bundles))
            return read_flow(bundle,sha(fine_path),'example-case','example-geometry',len(arrays[1])+len(arrays[2]),arrays[3],
                             fine_arrays=arrays,reference_case=ref_text,fine_name=fine_path.name,chord=1.)[1]
        ref['drag_count_limit']=3.
        assert evaluate()['status']=='PASS'
        ref['drag_count_limit']=2.
        assert evaluate()['status']=='FAIL'
        del ref['drag_count_limit']
        record['fine']['history_sha256']='unbound'
        assert evaluate()['status']=='UNVERIFIED'
        record['fine']['history_sha256']=ref['fine_history']['sha256']
        cfg=d/'fine.cfg'; archived=cfg.read_text();cfg.write_text(archived+'MACH_NUMBER= 0.9\n')
        ref['fine_config']=entry(cfg);record['fine']['config_sha256']=sha(cfg)
        assert evaluate()['status']=='UNVERIFIED'
        cfg.write_text(archived);ref['fine_config']=entry(cfg);record['fine']['config_sha256']=sha(cfg)
        h=d/'fine.csv';archived=h.read_text();h.write_text(archived.replace('24,0.5,','24,0.40,'))
        ref['fine_history']=entry(h);record['fine']['history_sha256']=sha(h)
        assert evaluate()['status']=='UNVERIFIED'
        h.write_text(archived.replace('-5.0','-1.0'))
        ref['fine_history']=entry(h);record['fine']['history_sha256']=sha(h)
        assert evaluate()['status']=='UNVERIFIED'
        h.write_text(archived);ref['fine_history']=entry(h);record['fine']['history_sha256']=sha(h)
        h.write_text("Inner_Iter,CL,CD,rms[Rho]\n0,9,.9,-1\n1,.504,.04024,-5\n")
        ref['fine_history']=entry(h);record['fine']['history_sha256']=sha(h)
        assert evaluate()['status']=='UNVERIFIED'
        h.write_text(archived);ref['fine_history']=entry(h);record['fine']['history_sha256']=sha(h)
        medium_path.write_text('NDIME= 3\nNELEM= 2\n')
        ref['medium_mesh']=entry(medium_path);record['medium']['mesh_sha256']=sha(medium_path)
        assert evaluate()['status']=='UNVERIFIED'
        write(medium_path,*fixture())
        ref['medium_mesh']=entry(medium_path);record['medium']['mesh_sha256']=sha(medium_path)
        review.write_text('')
        ref['refinement_and_convergence_record']=entry(review)
        bundle.write_text(json.dumps(bundles))
        assert read_flow(bundle,sha(fine_path),'example-case','example-geometry',len(arrays[1])+len(arrays[2]),arrays[3],
                         fine_arrays=arrays,reference_case=ref_text,fine_name=fine_path.name,chord=1.)[1]['status']=='UNVERIFIED'
        record.clear()
        assert evaluate()['status']=='UNVERIFIED'
        print('PASS: valid pair, drag-count rejection, artifact mismatch, case mismatch, terminal force jump, unconverged residual, header-only medium, empty record')
if __name__=='__main__':
    run_tests()
