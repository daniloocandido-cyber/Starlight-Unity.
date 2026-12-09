import json, struct, io, numpy as np
from PIL import Image, ImageDraw

def q2m(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def m2q(m):
    t=np.trace(m)
    if t>0:
        s=np.sqrt(t+1)*2; w=.25*s; x=(m[2,1]-m[1,2])/s; y=(m[0,2]-m[2,0])/s; z=(m[1,0]-m[0,1])/s
    elif m[0,0]>m[1,1] and m[0,0]>m[2,2]:
        s=np.sqrt(1+m[0,0]-m[1,1]-m[2,2])*2; w=(m[2,1]-m[1,2])/s; x=.25*s; y=(m[0,1]+m[1,0])/s; z=(m[0,2]+m[2,0])/s
    elif m[1,1]>m[2,2]:
        s=np.sqrt(1+m[1,1]-m[0,0]-m[2,2])*2; w=(m[0,2]-m[2,0])/s; x=(m[0,1]+m[1,0])/s; y=.25*s; z=(m[1,2]+m[2,1])/s
    else:
        s=np.sqrt(1+m[2,2]-m[0,0]-m[1,1])*2; w=(m[1,0]-m[0,1])/s; x=(m[0,2]+m[2,0])/s; y=(m[1,2]+m[2,1])/s; z=.25*s
    q=np.array([x,y,z,w]); return q/np.linalg.norm(q)
def axang(axis,deg):
    a=np.asarray(axis,float); a=a/np.linalg.norm(a); t=np.radians(deg)/2
    return np.array([*(a*np.sin(t)),np.cos(t)])
def qmul(a,b):
    x1,y1,z1,w1=a; x2,y2,z2,w2=b
    return np.array([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2])
def slerp(a,b,t):
    d=np.dot(a,b)
    if d<0: b=-b; d=-d
    if d>0.9995: r=a+(b-a)*t; return r/np.linalg.norm(r)
    th=np.arccos(d); return (np.sin((1-t)*th)*a+np.sin(t*th)*b)/np.sin(th)
def trs(t,r,s):
    M=np.eye(4); M[:3,:3]=q2m(r)*np.asarray(s); M[:3,3]=t; return M

class GLB:
    def __init__(s,path):
        raw=open(path,'rb').read(); n=struct.unpack_from('<I',raw,12)[0]
        s.j=json.loads(raw[20:20+n]); bn=struct.unpack_from('<I',raw,20+n)[0]; s.bin=raw[28+n:28+n+bn]
        j=s.j; s.names=[nd.get('name') for nd in j['nodes']]
        s.parent={c:i for i,nd in enumerate(j['nodes']) for c in nd.get('children',[])}
        s.T=[np.array(nd.get('translation',[0,0,0]),float) for nd in j['nodes']]
        s.R=[np.array(nd.get('rotation',[0,0,0,1]),float) for nd in j['nodes']]
        s.S=[np.array(nd.get('scale',[1,1,1]),float) for nd in j['nodes']]
        if 'skins' in j:
            sk=j['skins'][0]; s.joints=sk['joints']; s.ibm=s.acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        s.order=[]; seen=set()
        def visit(i):
            s.order.append(i)
            for c in j['nodes'][i].get('children',[]): visit(c)
        for r in j['scenes'][j.get('scene',0)]['nodes']: visit(r)
        s.idx={nm:i for i,nm in enumerate(s.names)}
    def acc(s,i):
        a=s.j['accessors'][i]; v=s.j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0)
        comp={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]; dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
        arr=np.frombuffer(s.bin,dtype=dt,count=a['count']*comp,offset=o)
        return arr.reshape(a['count'],comp) if comp>1 else arr
    def mesh(s):
        p=s.j['meshes'][0]['primitives'][0]; at=p['attributes']
        out={k:s.acc(at[k]) for k in ('POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0') if k in at}
        out['INDICES']=s.acc(p['indices']).reshape(-1,3) if 'indices' in p else np.arange(len(out['POSITION'])).reshape(-1,3)
        im=s.j['images'][0]; v=s.j['bufferViews'][im['bufferView']]; o=v.get('byteOffset',0)
        out['TEX']=s.bin[o:o+v['byteLength']]
        return out
    def world(s,R=None,T=None):
        R=R or {}; T=T or {}; W={}
        for i in s.order:
            M=trs(T.get(i,s.T[i]),R.get(i,s.R[i]),s.S[i])
            W[i]=W[s.parent[i]]@M if i in s.parent else M
        return W
    def anim(s,name):
        for an in s.j['animations']:
            if an['name']==name: break
        ch={}
        for c in an['channels']:
            sm=an['samplers'][c['sampler']]
            ch[(c['target']['node'],c['target']['path'])]=(s.acc(sm['input']),s.acc(sm['output']),sm.get('interpolation','LINEAR'))
        return ch
    def sample(s,ch,t):
        R={};T={}
        for (node,path),(ti,vo,interp) in ch.items():
            if path=='scale': continue
            k=np.searchsorted(ti,t)-1; k=min(max(k,0),len(ti)-1)
            if interp=='STEP' or k==len(ti)-1: v=vo[k]
            else:
                f=(t-ti[k])/(ti[k+1]-ti[k]); f=min(max(f,0),1)
                v=slerp(vo[k],vo[k+1],f) if path=='rotation' else vo[k]*(1-f)+vo[k+1]*f
            (R if path=='rotation' else T)[node]=np.array(v,float)
        return R,T

def skin(g,m,W):
    J=np.stack([W[g.joints[k]]@g.ibm[k] for k in range(len(g.joints))])
    P=np.c_[m['POSITION'],np.ones(len(m['POSITION']))]
    w=m['WEIGHTS_0'].astype(float); jj=m['JOINTS_0'].astype(int)
    out=np.zeros((len(P),3))
    for k in range(4):
        Mk=J[jj[:,k]]
        out+=w[:,k:k+1]*np.einsum('nij,nj->ni',Mk[:,:3,:],P)
    return out

def render(V,F,col,yaw=0.0,W=360,H=520,box=None):
    c,s_=np.cos(yaw),np.sin(yaw); R=np.array([[c,0,s_],[0,1,0],[-s_,0,c]])
    q=V@R.T; tri=q[F]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    vis=n[:,2]>0
    lo,hi=box if box is not None else (q.min(0),q.max(0))
    sc=min((W-20)/(hi[0]-lo[0]),(H-20)/(hi[1]-lo[1])); cx=(lo[0]+hi[0])/2; cy=(lo[1]+hi[1])/2
    xy=np.stack([(tri[...,0]-cx)*sc+W/2,-(tri[...,1]-cy)*sc+H/2],-1)
    L=np.array([-.4,.5,.75]); L/=np.linalg.norm(L); sh=np.clip(n@L,0,1)*.7+.35
    im=Image.new('RGB',(W,H),(38,38,44)); d=ImageDraw.Draw(im)
    idx=np.nonzero(vis)[0]; idx=idx[np.argsort(tri[idx,:,2].mean(1))]
    cc=np.clip(col*sh[:,None],0,255).astype(int)
    for i in idx: d.polygon([tuple(p) for p in xy[i]],fill=tuple(cc[i]))
    return im

def facecolors(m):
    tex=np.asarray(Image.open(io.BytesIO(m['TEX'])).convert('RGB')).astype(float); h,w=tex.shape[:2]
    uv=m['TEXCOORD_0'][m['INDICES']].mean(1)
    return tex[np.clip((uv[:,1]*h).astype(int),0,h-1),np.clip((uv[:,0]*w).astype(int),0,w-1)]
