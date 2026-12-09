import numpy as np, fbxparse as F
from rig import m2q
def euler_xyz(deg):
    x,y,z=np.radians(deg)
    Rx=np.array([[1,0,0],[0,np.cos(x),-np.sin(x)],[0,np.sin(x),np.cos(x)]])
    Ry=np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]])
    Rz=np.array([[np.cos(z),-np.sin(z),0],[np.sin(z),np.cos(z),0],[0,0,1]])
    return Rz@Ry@Rx
class FBXAnim:
    def __init__(s,path):
        top=F.parse(path); objs=F.find(top,'Objects')[0][2]; conns=F.find(top,'Connections')[0][2]
        s.models={}; s.cn={}; s.curves={}
        for o in objs:
            if o[0]=='Model':
                pr={p[1][0]:p[1][4:] for p in F.find(o[2],'Properties70')[0][2]} if F.find(o[2],'Properties70') else {}
                s.models[o[1][0]]=dict(name=o[1][1].split('\x00')[0],type=o[1][2],props=pr)
            elif o[0]=='AnimationCurveNode': s.cn[o[1][0]]=dict(name=o[1][1].split('\x00')[0],curves={})
            elif o[0]=='AnimationCurve':
                kt=F.find(o[2],'KeyTime')[0][1][0]; kv=F.find(o[2],'KeyValueFloat')[0][1][0]
                s.curves[o[1][0]]=(kt.astype(np.float64)/46186158000.0,kv.astype(float))
        s.parent={}; s.mprop={}
        for c in conns:
            kind,a,b=c[1][0],c[1][1],c[1][2]
            if kind=='OO' and a in s.models and b in s.models: s.parent[a]=b
            if kind=='OP' and a in s.curves and b in s.cn: s.cn[b]['curves'][c[1][3]]=a
            if kind=='OP' and a in s.cn and b in s.models: s.mprop[(b,c[1][3])]=a
        s.byname={v['name']:k for k,v in s.models.items()}
        s.dur=max(t[-1] for t,_ in s.curves.values())
    def local(s,mid,t):
        m=s.models[mid]; pr=m['props']
        T=np.array(pr.get('Lcl Translation',[0,0,0]),float); R=np.array(pr.get('Lcl Rotation',[0,0,0]),float); S=np.array(pr.get('Lcl Scaling',[1,1,1]),float)
        for prop,arr in (('Lcl Translation',T),('Lcl Rotation',R),('Lcl Scaling',S)):
            cn=s.mprop.get((mid,prop))
            if cn is None: continue
            for ax,k in (('d|X',0),('d|Y',1),('d|Z',2)):
                cid=s.cn[cn]['curves'].get(ax)
                if cid is None: continue
                kt,kv=s.curves[cid]; arr[k]=np.interp(t,kt,kv)
        pre=np.array(pr.get('PreRotation',[0,0,0]),float)
        M=np.eye(4); M[:3,:3]=euler_xyz(pre)@euler_xyz(R)*S; M[:3,3]=T
        return M
    def world(s,mid,t,cache):
        if mid in cache: return cache[mid]
        M=s.local(mid,t)
        if mid in s.parent: M=s.world(s.parent[mid],t,cache)@M
        cache[mid]=M; return M
