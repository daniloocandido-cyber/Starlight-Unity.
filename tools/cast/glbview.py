import json,struct,sys,numpy as np
from PIL import Image
def load(path):
    raw=open(path,'rb').read();n,_=struct.unpack_from('<II',raw,12);g=json.loads(raw[20:20+n]);bn,_=struct.unpack_from('<II',raw,20+n);b=raw[28+n:28+n+bn]
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0)
        comp={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
        return np.frombuffer(b,dtype=dt,count=a['count']*comp,offset=o).reshape(a['count'],comp) if comp>1 else np.frombuffer(b,dtype=dt,count=a['count'],offset=o)
    p=g['meshes'][0]['primitives'][0]
    return acc(p['attributes']['POSITION']).astype(float),acc(p['attributes']['NORMAL']).astype(float),acc(p['indices']).reshape(-1,3),g,acc
def splat(P,N,C,yaw,W=700,H=1000,crop=None):
    c,s=np.cos(yaw),np.sin(yaw)
    R=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    q=P@R.T;n=N@R.T
    vis=n[:,2]>-0.05;q=q[vis];n=n[:,:][vis];C=C[vis]
    if crop is not None:
        m=(q[:,1]>crop[0])&(q[:,1]<crop[1]);q=q[m];n=n[m];C=C[m]
    lo=q.min(0);hi=q.max(0);sc=min((W-20)/(hi[0]-lo[0]),(H-20)/(hi[1]-lo[1]))
    x=((q[:,0]-(lo[0]+hi[0])/2)*sc+W/2).astype(int);y=((-(q[:,1]-(lo[1]+hi[1])/2))*sc+H/2).astype(int)
    z=q[:,2];L=np.array([-.4,.5,.75]);L/=np.linalg.norm(L)
    sh=np.clip(n@L,0,1)*.75+.3
    img=np.full((H,W,3),40.0);zb=np.full((H,W),-1e9)
    order=np.argsort(z)
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            xx=np.clip(x+dx,0,W-1);yy=np.clip(y+dy,0,H-1)
            img[yy[order],xx[order]]=(C[order]*sh[order,None])
    return Image.fromarray(np.clip(img,0,255).astype('uint8'))
if __name__=='__main__':
    P,N,I,g,acc=load(sys.argv[1]);C=np.full((len(P),3),215.0)
    ims=[splat(P,N,C,a) for a in (0,np.pi/2,np.pi)]
    out=Image.new('RGB',(2100,1000));[out.paste(im,(i*700,0)) for i,im in enumerate(ims)];out.save(sys.argv[2])
    face=splat(P,N,C,0,700,700,crop=(0.55,1.0));face.save(sys.argv[2].replace('.png','_face.png'))
