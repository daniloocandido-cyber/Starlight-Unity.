"""Original offline 3D item renderer. Orthographic SDF raymarch, studio lighting,
soft contact shadows, procedural surface materials; PNGs only in Android runtime."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageOps, ImageFilter

OUT=Path("game/art")
OUT.mkdir(parents=True,exist_ok=True)
N=256
F=np.float32
def unit(v):
    v=np.asarray(v,dtype=F)
    return v/np.maximum(1e-7,np.linalg.norm(v,axis=-1,keepdims=True))
def rgb(h):
    return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)],dtype=F)**2.2
M={
 "gold":("d7a351",.68,.26,"brass"),"wood":("b98750",.14,.52,"wood"),
 "thread":("b44582",.12,.53,"thread"),"turq":("469b9a",.08,.7,"weave"),
 "mint":("86c6b9",.08,.65,"weave"),"cream":("f3ddc1",.07,.6,"weave"),
 "silk":("ca547f",.23,.32,"silk"),"pink":("f1a9c5",.15,.42,"silk"),
 "purple":("7751a2",.14,.48,"leather"),"lavender":("ad82c4",.13,.4,"leather"),
 "ruby":("8c284c",.15,.55,"leather"),"dark":("552234",.12,.45,"leather"),
 "glass":("c95381",.50,.15,"glass"),"glass2":("e79dbb",.4,.2,"glass"),
 "label":("fff1d8",.05,.57,"none"),"gem":("81cedf",.78,.15,"glass"),
 "box":("b78a60",.05,.76,"paper"),"tape":("e7bd83",.08,.62,"paper"),
 "velvet":("7e2d50",.13,.56,"silk")
}
KEYS=list(M)
PARAM=[(rgb(M[k][0]),*M[k][1:]) for k in KEYS]
class Scene:
    def __init__(self):self.parts=[]
    def add(self,shape,material,p,size,rz=0,axis=1,rounding=.06):
        self.parts.append((shape,KEYS.index(material),np.array(p,dtype=F),np.array(size,dtype=F),math.cos(rz),math.sin(rz),axis,rounding))
    def box(self,m,p,s,r=.09,rz=0):self.add("box",m,p,s,rz,rounding=r)
    def cyl(self,m,p,r,h,axis=1):self.add("cyl",m,p,(r,h),axis=axis)
    def sphere(self,m,p,s,rz=0):self.add("ell",m,p,s,rz)
    def torus(self,m,p,r,t,axis=2):self.add("torus",m,p,(r,t),axis=axis)
    def skirt(self,m,p,r0,r1,h):self.add("skirt",m,p,(r0,r1,h))
    def sdf(self,p,with_id=False):
        best=np.full(p.shape[:-1],1e4,dtype=F)
        ids=np.zeros(p.shape[:-1],dtype=np.int16)
        for shape,mid,center,s,c,si,axis,rr in self.parts:
            q=p-center
            if si:
                x=q[...,0].copy();y=q[...,1].copy()
                q[...,0]=c*x+si*y;q[...,1]=-si*x+c*y
            if shape=="box":
                d=np.abs(q)-(s/2-rr)
                dist=np.linalg.norm(np.maximum(d,0),axis=-1)+np.minimum(np.max(d,axis=-1),0)-rr
            elif shape in ("cyl","torus"):
                rad=np.sqrt(np.sum(q*q,axis=-1)-q[...,axis]**2+1e-10)
                if shape=="torus":
                    dist=np.sqrt((rad-s[0])**2+q[...,axis]**2)-s[1]
                else:
                    a=rad-s[0];b=np.abs(q[...,axis])-s[1]/2
                    dist=np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)+np.minimum(np.maximum(a,b),0)
            elif shape=="ell":
                # Conservative ellipsoid distance for sphere tracing.
                d=q/s
                dist=(np.linalg.norm(d,axis=-1)-1)*np.min(s)
            else:
                # Tapered, draped skirt with radial pleats.
                y=q[...,1];r=np.sqrt(q[...,0]**2+q[...,2]**2)
                frac=np.clip((y+s[2]/2)/s[2],0,1)
                ang=np.arctan2(q[...,2],q[...,0])
                radius=s[0]+(s[1]-s[0])*frac+(.028+.04*(1-frac))*np.cos(10*ang)
                dist=np.maximum((r-radius)*.55,np.abs(y)-s[2]/2)
            if with_id:ids=np.where(dist<best,mid,ids)
            best=np.minimum(best,dist)
        return (best,ids) if with_id else best

def make(name):
    s=Scene()
    if name=="spool":
        s.cyl("wood",(0,.17,0),.65,.23)
        s.cyl("thread",(0,.78,0),.48,1.08)
        s.cyl("wood",(0,1.36,0),.65,.24)
        s.cyl("gold",(0,1.49,0),.32,.035)
        s.cyl("dark",(0,1.515,0),.19,.023)
        for y in (.3,1.25):s.torus("cream",(0,y,0),.48,.023,axis=1)
    elif name=="fabric":
        for y,m,off in ((.22,"turq",0),(.55,"mint",.06),(.88,"cream",-.05)):
            s.box(m,(off,y,0),(1.43,.35,1.12),.15)
            s.box("turq" if m!="turq" else "mint",(off,y-.085,.54),(1.17,.055,.11),.025)
        s.box("silk",(0,.63,.60),(.25,1.1,.10),.045)
        s.box("silk",(0,1.08,0),(.25,.11,1.15),.045)
        s.sphere("pink",(0,1.17,.05),(.25,.12,.20))
    elif name=="bow":
        s.sphere("silk",(-.42,.86,0),(.62,.34,.23),.48)
        s.sphere("silk",(.42,.86,0),(.62,.34,.23),-.48)
        s.box("silk",(-.25,.37,-.05),(.33,.76,.16),.09,-.49)
        s.box("pink",(.25,.37,-.05),(.33,.76,.16),.09,.49)
        s.sphere("pink",(0,.81,.18),(.25,.30,.22))
        s.box("gold",(0,.81,.39),(.21,.14,.05),.025)
    elif name=="kit":
        s.torus("gold",(0,1.20,0),.32,.055)
        s.box("purple",(0,.59,0),(1.65,1.0,.85),.16)
        s.box("lavender",(0,.99,.035),(1.69,.41,.93),.14)
        s.box("gold",(0,.77,.48),(.32,.26,.09),.055)
        s.box("dark",(0,.77,.54),(.12,.09,.035),.016)
        s.box("gold",(0,.22,.44),(1.34,.035,.035),.012)
    elif name=="perfume":
        s.box("glass",(0,.61,0),(1.12,1.04,.72),.21)
        s.box("glass2",(0,.19,0),(1.10,.19,.71),.065)
        s.box("gold",(0,.68,.366),(.79,.43,.055),.06)
        s.box("label",(0,.68,.405),(.69,.35,.035),.04)
        s.sphere("gold",(0,.66,.437),(.13,.10,.024))
        s.cyl("gold",(0,1.19,0),.23,.17)
        s.cyl("gold",(0,1.43,0),.32,.35)
        s.cyl("cream",(0,1.62,0),.29,.035)
        for k in range(10):
            a=k*math.tau/10
            s.cyl("wood",(math.cos(a)*.306,1.43,math.sin(a)*.306),.017,.26)
    elif name=="bag":
        s.torus("gold",(0,1.13,0),.40,.055)
        s.box("ruby",(0,.56,0),(1.59,.99,.77),.18)
        s.box("dark",(0,.94,.31),(1.52,.45,.25),.13)
        s.box("gold",(0,.72,.46),(.26,.18,.07),.036)
        s.box("dark",(0,.72,.51),(.12,.08,.04),.018)
        for x in (-.48,.48):s.box("gold",(x,1.02,.22),(.14,.19,.11),.028)
    elif name=="dress":
        s.skirt("velvet",(0,.53,0),.76,.25,1.0)
        s.sphere("silk",(0,1.17,0),(.34,.37,.22))
        s.box("gold",(0,1.01,0),(.61,.08,.43),.03)
        for x in (-.19,.19):s.box("silk",(x,1.56,0),(.12,.25,.13),.05)
    elif name=="ring":
        s.torus("gold",(0,.68,0),.53,.083)
        s.cyl("gold",(0,1.23,0),.26,.16)
        s.sphere("gem",(0,1.49,0),(.38,.29,.34))
        for x in (-.26,.26):
            s.box("gold",(x,1.43,.12),(.055,.30,.065),.025)
    elif name=="generator":
        s.box("ruby",(0,.6,0),(1.55,1.05,.96),.14)
        s.box("wood",(0,1.03,0),(1.62,.3,1.02),.10)
        for x in (-.39,.39):
            s.box("gold",(x,.6,.50),(.10,.87,.08),.035)
            s.box("gold",(x,1.05,.53),(.20,.18,.09),.035)
        s.box("gold",(0,.60,.54),(.27,.30,.10),.04)
        s.sphere("gem",(0,.61,.61),(.11,.12,.035))
    elif name=="lipstick":
        s.cyl("ruby",(0,.36,0),.27,.66)
        s.cyl("gold",(0,.72,0),.29,.12)
        s.cyl("dark",(0,.91,0),.22,.31)
        s.cyl("silk",(0,1.22,0),.17,.40)
        s.sphere("silk",(0,1.43,0),(.17,.14,.17),.35)
        s.cyl("gold",(.52,.34,.08),.25,.62)
        s.cyl("ruby",(.52,.65,.08),.24,.08)
    elif name=="brush":
        s.cyl("wood",(0,.42,0),.13,.78)
        s.cyl("gold",(0,.84,0),.19,.28)
        s.sphere("dark",(0,1.18,0),(.30,.39,.30))
        s.sphere("pink",(0,1.37,0),(.25,.20,.25))
        for y in (.14,.61):s.torus("gold",(0,y,0),.13,.018,axis=1)
    elif name=="compact":
        s.cyl("ruby",(0,.28,0),.72,.37)
        s.cyl("gold",(0,.48,0),.73,.075)
        s.cyl("pink",(0,.54,0),.60,.09)
        s.cyl("gold",(0,1.02,-.31),.65,.11,axis=2)
        s.cyl("gem",(0,1.02,-.23),.56,.045,axis=2)
        s.box("gold",(0,.63,-.40),(.34,.28,.17),.05)
    elif name=="polish":
        s.box("glass",(0,.43,0),(.88,.79,.75),.18)
        s.box("label",(0,.43,.37),(.50,.29,.045),.04)
        s.sphere("gold",(0,.43,.405),(.095,.095,.018))
        s.cyl("gold",(0,.87,0),.22,.12)
        s.cyl("dark",(0,1.22,0),.25,.58)
        for y in (1.00,1.43):s.torus("gold",(0,y,0),.25,.022,axis=1)
    elif name=="heels":
        for x,z in ((-.35,0),(.35,-.12)):
            s.sphere("ruby",(x,.24,z+.27),(.30,.19,.54))
            s.box("ruby",(x,.52,z-.11),(.51,.62,.55),.16,-.10)
            s.cyl("gold",(x,.22,z-.36),.066,.42)
            s.box("gold",(x,.17,z+.27),(.51,.075,.75),.035)
            s.sphere("gold",(x,.43,z+.40),(.105,.10,.045))
    elif name=="necklace":
        s.torus("gold",(0,.91,0),.61,.045)
        for j in range(13):
            a=math.pi+math.pi*j/12
            x=.60*math.cos(a);y=.91+.60*math.sin(a)
            s.sphere("gem" if j%2==0 else "gold",(x,y,.055),(.075,.083,.055))
        s.sphere("gold",(0,.28,.06),(.21,.25,.095))
        s.sphere("gem",(0,.28,.15),(.15,.19,.08))
    elif name=="crown":
        s.torus("gold",(0,.28,0),.67,.07,axis=1)
        s.cyl("gold",(0,.35,0),.68,.15)
        for j in range(8):
            a=math.tau*j/8
            x=.60*math.cos(a);z=.60*math.sin(a)
            s.cyl("gold",(x,.63,z),.105,.49)
            s.sphere("gem",(x,.92,z),(.13,.15,.13))
        for j in range(12):
            a=math.tau*j/12
            s.sphere("ruby",(.66*math.cos(a),.37,.66*math.sin(a)),(.075,.085,.075))
    elif name=="locked":
        s.box("box",(0,.66,0),(1.35,1.18,1.14),.12)
        s.box("tape",(0,1.26,0),(.28,.09,1.16),.026)
        s.box("tape",(0,.66,.58),(.28,1.18,.08),.026)
        s.torus("gold",(0,.87,.65),.17,.04)
        s.box("gold",(0,.69,.69),(.37,.32,.12),.07)
        s.sphere("dark",(0,.69,.76),(.04,.068,.025))
    return s

def render(name):
    sc=make(name)
    cam=unit((2.7,2.0,5.7))
    right=unit(np.cross(np.array((0,1,0),dtype=F),cam))
    up=unit(np.cross(cam,right))
    coords=(np.arange(N,dtype=F)+.5-N/2)*2.30/N
    xx,yy=np.meshgrid(coords,-coords)
    origins=np.array((0,.83,0),dtype=F)+cam*4.0+xx[...,None]*right+yy[...,None]*up
    orig=origins.reshape(-1,3)
    t=np.zeros(len(orig),dtype=F)
    active=np.ones(len(orig),dtype=bool);hit=np.zeros(len(orig),dtype=bool)
    for _ in range(94):
        idx=np.flatnonzero(active)
        if not len(idx):break
        p=orig[idx]-t[idx,None]*cam
        d=sc.sdf(p)
        found=d<.0035
        hit[idx[found]]=True
        active[idx[found]]=False
        t[idx]+=np.maximum(.002,d)*.88
        active[idx[t[idx]>6.2]]=False
    out=np.zeros((N*N,4),dtype=np.uint8)
    idx=np.flatnonzero(hit)
    if not len(idx):raise RuntimeError("No geometry visible: "+name)
    p=orig[idx]-t[idx,None]*cam
    _,ids=sc.sdf(p,True)
    e=.004
    normals=unit(np.stack([sc.sdf(p+np.eye(3,dtype=F)[j]*e)-sc.sdf(p-np.eye(3,dtype=F)[j]*e) for j in range(3)],axis=-1))
    l1=unit((-3,5,3));l2=unit((4,3,-4));l3=unit((3,1.5,5))
    # Ambient occlusion and a self-shadow probe towards the key light.
    ao=np.ones(len(p),dtype=F)
    for dist in (.04,.09,.18):
        ao-=np.clip((dist-sc.sdf(p+normals*dist))/dist,0,1)*.12
    shadow=np.ones(len(p),dtype=F)
    base=p+normals*.018
    ts=np.full(len(p),.035,dtype=F)
    for _ in range(14):
        d=sc.sdf(base+ts[:,None]*l1)
        shadow=np.minimum(shadow,np.clip(8*d/ts,0,1))
        ts+=np.maximum(d,.025)
        if np.min(ts)>3:break
    shadow=.40+.60*shadow
    colors=np.zeros((len(p),3),dtype=F)
    for mid,(col,metal,rough,pattern) in enumerate(PARAM):
        mask=ids==mid
        if not np.any(mask):continue
        v=p[mask];n=normals[mask]
        diffuse=np.ones(len(v),dtype=F)
        if pattern=="thread":diffuse*=.86+.14*np.cos(v[:,1]*235)
        elif pattern=="weave":diffuse*=.94+.06*np.sin(v[:,0]*125)*np.sin(v[:,2]*125+v[:,1]*125)
        elif pattern=="leather":diffuse*=.95+.05*np.sin(v[:,0]*113+np.cos(v[:,1]*91))*np.cos(v[:,2]*120)
        elif pattern=="wood":diffuse*=.90+.10*np.sin(v[:,0]*27+3*np.sin(v[:,2]*19))
        elif pattern=="brass":diffuse*=.93+.07*np.cos(v[:,1]*146)
        elif pattern=="silk":diffuse*=.92+.08*np.cos(v[:,0]*10+v[:,1]*3)
        base_col=col[None,:]*diffuse[:,None]
        color=base_col*(.30+.22*np.maximum(n[:,1:2],0))*ao[mask,None]
        for light,intensity,tint,vis in ((l1,.95,(1.,.85,.70),shadow[mask]),(l2,.67,(1.,.76,.84),1.),(l3,.27,(.78,.88,1.),1.)):
            nl=np.maximum(n@light,0)
            half=unit(light+cam)
            spec=np.maximum(n@half,0)**(8+75*(1-rough)**2)
            color+=base_col*(nl*intensity*vis*(1-metal*.50))[:,None] if isinstance(vis,np.ndarray) else base_col*(nl*intensity*vis*(1-metal*.50))[:,None]
            color+=(spec*intensity*(.22+.73*metal))[:,None]*np.array(tint,dtype=F)*(base_col if metal>.5 else 1.)
        rim=(1-np.maximum(n@cam,0))**3
        color+=rim[:,None]*np.array([.08,.055,.045],dtype=F)*(1+metal)
        colors[mask]=np.clip(color,0,1)**(1/2.2)
    out[idx,:3]=(colors*255).astype(np.uint8)
    out[idx,3]=255
    image=Image.fromarray(out.reshape(N,N,4),"RGBA")
    # Fit the geometry to the tile without clipping; transparent contact shadow.
    bbox=image.getbbox()
    image=image.crop(bbox)
    image.thumbnail((228,223),Image.Resampling.LANCZOS)
    result=Image.new("RGBA",(N,N))
    sx=(N-image.width)//2;sy=(N-image.height)//2-3
    yy,xx=np.mgrid[0:N,0:N]
    alpha=100*np.exp(-(((xx-N/2)/(max(24,image.width*.36)))**2+((yy-(sy+image.height-1))/7.7)**2)*1.5)
    shadow_image=Image.new("RGBA",(N,N),(48,24,37,0))
    shadow_image.putalpha(Image.fromarray(alpha.astype(np.uint8),"L"))
    result.alpha_composite(shadow_image)
    result.alpha_composite(image,(sx,sy))
    result.save(OUT/(name+".png"),optimize=True)
    print("Rendered original 3D icon:",name,flush=True)

for name in ("spool","fabric","bow","kit","perfume","bag","dress","ring","generator","locked","lipstick","brush","compact","polish","heels","necklace","crown"):
    render(name)

# Seamless marble texture and neutral studio reflection panorama.
rng=np.random.default_rng(42)
y,x=np.mgrid[0:512,0:512].astype(F)
vein=np.sin(x*.038+y*.021+2.4*np.sin(y*.022)+1.15*np.sin(x*.065-y*.029))
vein=np.exp(-np.abs(vein)*12)*.20
noise=rng.normal(0,.018,(512,512))
m=np.clip(np.array([.83,.75,.68])[None,None,:]+(noise-vein)[...,None],0,1)
Image.fromarray((m*255).astype(np.uint8),"RGB").save(OUT/"marble.png")
y,x=np.mgrid[0:256,0:512].astype(F)
env=np.zeros((256,512,3),dtype=F)+np.array([.13,.09,.12],dtype=F)
for cx,cy,w,h,amp,col in ((95,90,25,53,.85,(1,.86,.73)),(360,75,31,39,.70,(.88,.92,1)),(242,37,95,13,.56,(1,.94,.82))):
    dx=np.minimum(np.abs(x-cx),512-np.abs(x-cx))
    soft=np.exp(-((dx/w)**4+((y-cy)/h)**4))*amp
    env+=soft[...,None]*np.array(col,dtype=F)
Image.fromarray((np.clip(env,0,1)*255).astype(np.uint8),"RGB").save(OUT/"studio_env.jpg",quality=95)
