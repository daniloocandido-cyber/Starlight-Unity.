import numpy as np, fbxparse as F
from rig import GLB, m2q
from fbxanim import FBXAnim
MAP={'Hips':'Hip','Spine':'Waist','Spine1':'Spine01','Spine2':'Spine02','Neck':'NeckTwist01','Head':'Head'}
for s,d in (('Left','L_'),('Right','R_')):
    MAP.update({s+'Shoulder':d+'Clavicle',s+'Arm':d+'Upperarm',s+'ForeArm':d+'Forearm',s+'Hand':d+'Hand',s+'UpLeg':d+'Thigh',s+'Leg':d+'Calf',s+'Foot':d+'Foot',s+'ToeBase':d+'ToeBase'})
def nrm(M):
    U,_,Vt=np.linalg.svd(M[:3,:3]); return U@Vt
def bindpose(path):
    top=F.parse(path); objs=F.find(top,'Objects')[0][2]
    pose=[o for o in objs if o[0]=='Pose'][0]; b={}
    for pn in F.find(pose[2],'PoseNode'):
        b[F.find(pn[2],'Node')[0][1][0]]=F.find(pn[2],'Matrix')[0][1][0].reshape(4,4).T
    return b
def retarget_fbx(g,path,fps=30):
    a=FBXAnim(path); bind=bindpose(path)
    Wr=g.world(); restR={i:nrm(Wr[i]) for i in Wr}
    for k,jn in enumerate(g.joints): restR[jn]=nrm(np.linalg.inv(g.ibm[k]))
    src={g.idx[d]:a.byname[s] for s,d in MAP.items()}
    sbind={i:nrm(bind[m]) for i,m in src.items()}
    ids=list(src); PA=np.array([np.linalg.inv(g.ibm[g.joints.index(i)])[:3,3] for i in ids]); PS=np.array([bind[src[i]][:3,3] for i in ids])
    PA=PA-PA.mean(0); PS=PS-PS.mean(0); PS*=np.linalg.norm(PA)/np.linalg.norm(PS)
    U,_,Vt=np.linalg.svd(PS.T@PA); dd=np.sign(np.linalg.det(U@Vt)); K=U@np.diag([1,1,dd])@Vt
    print('align deg',np.degrees(np.arccos(np.clip((np.trace(K)-1)/2,-1,1))).round(2),'resid',np.linalg.norm(K@PA.T-PS.T,axis=0).mean().round(4))
    n=int(round(a.dur*fps))+1; times=np.arange(n)/fps
    rot={i:[] for i in g.joints}
    for t in times:
        cache={}; Rw={}
        for i in g.order:
            p=g.parent.get(i)
            if i in src:
                Rw[i]=nrm(a.world(src[i],t,cache))@sbind[i].T@K@restR[i]
            elif p is not None: Rw[i]=Rw[p]@(restR[p].T@restR[i])
            else: Rw[i]=restR[i]
            if i==g.idx.get('Root'): pass
            if i in rot:
                L=Rw[p].T@Rw[i] if p is not None else Rw[i]
                rot[i].append(m2q(L))
    return times,{i:np.array(v) for i,v in rot.items()}
