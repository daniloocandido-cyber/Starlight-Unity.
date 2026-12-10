# Finds Lia's eye openings on the Hunyuan mesh (normalized body space: x,z centred, feet at 0, height 1)
# and stores [cx, cy, cz, rx, ry_top, lid_r, lid_g, lid_b, ry_bottom] per eye in lia_rig.npz ('eyes').
import sys, io, numpy as np
from PIL import Image
from rig import GLB
def rgb2hsv(c):
    mx=c.max(1); mn=c.min(1); d=mx-mn+1e-9
    h=np.where(mx==c[:,0],((c[:,1]-c[:,2])/d)%6,np.where(mx==c[:,1],(c[:,2]-c[:,0])/d+2,(c[:,0]-c[:,1])/d+4))/6
    return np.stack([h,d/(mx+1e-9),mx],1)
g=GLB(sys.argv[1]); m=g.mesh()
P=m['POSITION'].astype(float); UV=m['TEXCOORD_0']
tex=np.asarray(Image.open(io.BytesIO(m['TEX'])).convert('RGB')).astype(float)/255; h,w=tex.shape[:2]
C=tex[np.clip((UV[:,1]*h).astype(int),0,h-1),np.clip((UV[:,0]*w).astype(int),0,w-1)]
lo=P.min(0); hi=P.max(0); H=hi[1]-lo[1]; cen=(lo+hi)/2
N=np.c_[(P[:,0]-cen[0])/H,(P[:,1]-lo[1])/H,(P[:,2]-cen[2])/H]; hsv=rgb2hsv(C)
eyes=[]
for s in (-1,1):
    zone=(np.abs(N[:,1]-0.869)<0.02)&(s*N[:,0]>0.008)&(s*N[:,0]<0.07)&(N[:,2]>0.06)
    pts=N[zone&(hsv[:,1]<0.22)&(hsv[:,2]>0.75)]
    x0,x1=np.percentile(pts[:,0],[2,98]); y0,y1=np.percentile(pts[:,1],[2,98])
    c=np.array([(x0+x1)/2,(y0+y1)/2,np.median(pts[:,2])]); rx=(x1-x0)/2*1.32; ry=(y1-y0)/2*1.02
    above=(np.abs(N[:,0]-c[0])<rx*0.5)&(N[:,1]>c[1]+ry*1.4)&(N[:,1]<c[1]+ry*2.2)&(N[:,2]>c[2]-0.015)&(hsv[:,2]>0.55)&(hsv[:,1]<0.6)
    lid=np.median(C[above],0) if above.sum()>5 else np.array([0.88,0.61,0.49])
    eyes.append([*c,rx,ry,*lid,ry*1.5])
print(np.round(eyes,4))
