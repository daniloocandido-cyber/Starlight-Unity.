"""Starlight 3.7: new skinned hairstyles, fashion geometry and character morphs.
Derived from the CC BY 4.0 Rain cast. Preserves bind matrices and animation clips.
"""
import json, math, struct, sys
from pathlib import Path
import numpy as np

ROOT=Path(sys.argv[1])
PI=math.pi
TAU=2*PI

def process(path, actor):
    raw=path.read_bytes()
    size,kind=struct.unpack_from("<II",raw,12); assert kind==0x4e4f534a
    g=json.loads(raw[20:20+size]); buf=bytearray(raw[28+size:])
    nodes=g["nodes"]; names={n["name"]:i for i,n in enumerate(nodes)}
    rig=names["RIG-rain"]; skin=g["skins"][0]
    joints={nodes[j]["name"]:i for i,j in enumerate(skin["joints"])}
    head=joints["DEF-Head"]; pelvis=joints["DEF-Pelvis"]; spine=joints["DEF-Spine2"]
    def read(i):
        a=g["accessors"][i]
        types={5126:"<f4",5125:"<u4",5123:"<u2",5121:"u1"}
        dtype=np.dtype(types[a["componentType"]])
        w={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        result=np.zeros((a["count"],w),dtype=dtype)
        if "bufferView" in a:
            v=g["bufferViews"][a["bufferView"]]
            result=np.ndarray((a["count"],w),dtype=dtype,buffer=buf,offset=v.get("byteOffset",0)+a.get("byteOffset",0),strides=(v.get("byteStride",w*dtype.itemsize),dtype.itemsize)).copy()
        if "sparse" in a:
            s=a["sparse"]; i=s["indices"]; v=s["values"]
            indices=np.frombuffer(buf,dtype=types[i["componentType"]],count=s["count"],offset=g["bufferViews"][i["bufferView"]].get("byteOffset",0)+i.get("byteOffset",0)).copy()
            values=np.frombuffer(buf,dtype=dtype,count=s["count"]*w,offset=g["bufferViews"][v["bufferView"]].get("byteOffset",0)+v.get("byteOffset",0)).copy().reshape(-1,w)
            result[indices]=values
        return result
    def acc(a,typ,ct=5126,bounds=False,target=None):
        a=np.asarray(a,dtype={5126:"<f4",5123:"<u2",5125:"<u4"}[ct])
        buf.extend(b"\0"*((-len(buf))%4));o=len(buf); data=a.tobytes();buf.extend(data)
        v={"buffer":0,"byteOffset":o,"byteLength":len(data)}
        if target:v["target"]=target
        vi=len(g["bufferViews"]);g["bufferViews"].append(v)
        x={"bufferView":vi,"componentType":ct,"count":len(a),"type":typ}
        if bounds:x.update(min=a.min(axis=0).reshape(-1).tolist(),max=a.max(axis=0).reshape(-1).tolist())
        i=len(g["accessors"]);g["accessors"].append(x);return i
    def prim(label):return g["meshes"][nodes[names[label]]["mesh"]]["primitives"]
    def hide(label):
        for k in ("mesh","skin","weights"):nodes[names[label]].pop(k,None)
    def material(label,col,rough=.65,metal=0):
        i=len(g["materials"])
        g["materials"].append({"name":label,"doubleSided":True,"pbrMetallicRoughness":{"baseColorFactor":[*col,1],"roughnessFactor":rough,"metallicFactor":metal}})
        return i
    def coat(label,mat):
        for pr in prim(label):pr["material"]=mat
    def normalize(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
    created=[]
    quad_sources=[]
    refinements=[]
    def add_mesh(label,v,f,mat,joint=head,skin_weights=None,normals=None):
        v=np.array(v,dtype=float);f=np.array(f,dtype=int).reshape(-1,3)
        assert np.isfinite(v).all() and f.min()>=0 and f.max()<len(v)
        if normals is None:
            n=np.zeros_like(v);cross=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
            for k in range(3):np.add.at(n,f[:,k],cross)
            normals=normalize(n)
        if skin_weights is None:
            j=np.zeros((len(v),4),dtype=int);j[:,0]=joint
            w=np.zeros((len(v),4));w[:,0]=1
        else:j,w=skin_weights
        assert np.max(j)<len(skin["joints"]) and np.allclose(w.sum(1),1,atol=.003)
        a={"POSITION":acc(v,"VEC3",bounds=True,target=34962),"NORMAL":acc(normals,"VEC3",target=34962),"JOINTS_0":acc(j,"VEC4",5123,target=34962),"WEIGHTS_0":acc(w,"VEC4",target=34962)}
        mi=len(g["meshes"]);g["meshes"].append({"name":label,"primitives":[{"attributes":a,"indices":acc(f.flatten(),"SCALAR",5125,target=34963),"material":mat}]})
        ni=len(nodes);nodes.append({"name":label,"mesh":mi,"skin":0});nodes[rig]["children"].append(ni)
        created.append({"mesh":label,"vertices":len(v),"triangles":len(f)})
    def rings(label,rows,mat,joint=head,weights=None):
        v=np.array(rows,dtype=float)
        # Quad control cages: periodic circumference, open length. Refine smooth
        # hair and clothing strips before choosing the final triangle diagonals.
        if weights is None and (any(k in label.lower() for k in ("wave","twist","chignon","skirt","waist belt"))):
            # Cubic periodic midpoint interpolation on the circumference.
            around=(-np.roll(v,1,axis=1)+9*v+9*np.roll(v,-1,axis=1)-np.roll(v,-2,axis=1))/16
            q=np.empty((v.shape[0],v.shape[1]*2,3));q[:,::2]=v;q[:,1::2]=around
            p=np.pad(q,((1,1),(0,0),(0,0)),mode="edge")
            between=(-p[:-3]+9*p[1:-2]+9*p[2:-1]-p[3:])/16
            v=np.empty((2*len(q)-1,q.shape[1],3));v[::2]=q;v[1::2]=between
        nr,nc,_=v.shape;f=[];quads=[]
        for i in range(nr-1):
            for j in range(nc):
                a=i*nc+j;b=i*nc+(j+1)%nc;c=(i+1)*nc+j;d=(i+1)*nc+(j+1)%nc
                quads.append((a,b,d,c))
                if np.linalg.norm(v.reshape(-1,3)[b]-v.reshape(-1,3)[c])<=np.linalg.norm(v.reshape(-1,3)[a]-v.reshape(-1,3)[d]):
                    f.extend(((a,b,c),(b,d,c)))
                else:f.extend(((a,b,d),(a,d,c)))
        quad_sources.append((label,v.reshape(-1,3).copy(),quads))
        add_mesh(label,v.reshape(-1,3),f,mat,joint,weights)
    def tube(label,points,radii,mat,joint=head,depth=.8,sides=12):
        pts=np.array(points,dtype=float); tang=normalize(np.gradient(pts,axis=0)); rows=[]
        for i,(pt,t,r) in enumerate(zip(pts,tang,radii)):
            ref=np.array([0,0,1.]) if abs(t[2])<.90 else np.array([1.,0,0])
            u=normalize(np.cross(t,ref));v=normalize(np.cross(t,u))
            is_hair=any(k in label.lower() for k in ("wave","twist","strand"))
            rows.append([pt+r*(1+(.042*math.cos(5*a+.5*i/max(1,len(pts)-1)) if is_hair else 0))*(u*math.cos(a)+v*math.sin(a)*depth) for a in np.arange(sides)*TAU/sides])
        rings(label,rows,mat,joint)
    def ellipsoid(label,c,s,mat,joint=head):
        rows=[]
        for theta in np.linspace(.015,PI-.015,17):
            rows.append([np.array(c)+np.array(s)*[math.sin(theta)*math.cos(a),math.cos(theta),math.sin(theta)*math.sin(a)] for a in np.arange(28)*TAU/28])
        rings(label,rows,mat,joint)
    def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
    def face_warp(a):
        x,y,z=a.T; r=a.copy()
        chin=np.exp(-((y-1.398)/.043)**2); cheeks=np.exp(-((y-1.453)/.049)**2); forehead=smooth((y-1.50)/.10)
        if actor=="cartoon_bianca":
            r[:,0]*=1-.15*chin+.10*cheeks+.045*forehead
            r[:,1]-=.009*chin
            r[:,2]+=.009*np.exp(-((x/.038)**2+((y-1.446)/.024)**2))*smooth((z-.10)/.06)
        elif actor=="cartoon_helena":
            r[:,0]*=1+.14*chin-.10*cheeks-.035*forehead
            r[:,1]+= .012*chin-.007*forehead
            r[:,2]+=.014*np.exp(-((x/.025)**2+((y-1.449)/.023)**2))*smooth((z-.10)/.06)
        return r
    def morph(pr,fn):
        a=read(pr["attributes"]["POSITION"]);v=fn(a)
        pr["attributes"]["POSITION"]=acc(v,"VEC3",bounds=True,target=34962)
        eps=.0001
        if "NORMAL" in pr["attributes"]:
            jac=np.stack([(fn(a+np.eye(3)[i]*eps)-fn(a-np.eye(3)[i]*eps))/(2*eps) for i in range(3)],axis=-1)
            oldn=read(pr["attributes"]["NORMAL"])
            newn=normalize(np.linalg.solve(np.swapaxes(jac,1,2),oldn[...,None])[...,0])
            pr["attributes"]["NORMAL"]=acc(newn,"VEC3",target=34962)
        # Rebuild the tangent frame from the deformed UV surface at import.
        pr["attributes"].pop("TANGENT",None)
        for t in pr.get("targets",[]):
            if "POSITION" in t:
                d=read(t["POSITION"]);t["POSITION"]=acc(fn(a+d)-v,"VEC3",target=34962)
            if "NORMAL" in t and "NORMAL" in pr["attributes"]:
                old_delta=read(t["NORMAL"])
                transformed=normalize(np.linalg.solve(np.swapaxes(jac,1,2),(oldn+old_delta)[...,None])[...,0])
                t["NORMAL"]=acc(transformed-newn,"VEC3",target=34962)
            t.pop("TANGENT",None)
    def refine_surface(pr,label):
        """Normal-guided edge subdivision of imported triangles; interpolate skin and morphs.
        Preserve old vertices and UV seams; bound displacement and the per-primitive cost."""
        at=pr["attributes"];allowed={"POSITION","NORMAL","TANGENT","TEXCOORD_0","TEXCOORD_1","COLOR_0","JOINTS_0","WEIGHTS_0"}
        if not set(at)<=allowed or not {"POSITION","NORMAL","JOINTS_0","WEIGHTS_0"}<=set(at):
            refinements.append({"mesh":label,"status":"preserved_attributes"});return
        if any(g["accessors"][i]["componentType"]!=5126 for k,i in at.items() if k!="JOINTS_0"):
            refinements.append({"mesh":label,"status":"preserved_encoded_attributes"});return
        p=read(at["POSITION"]);n=normalize(read(at["NORMAL"]));f=read(pr["indices"]).reshape(-1,3).astype(np.int64)
        if len(p)>20000 or len(f)>30000 or len(p)*max(1,len(pr.get("targets",[])))>380000:
            refinements.append({"mesh":label,"status":"preserved_mobile_budget","vertices":len(p)});return
        edges=np.stack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1)
        ed,inv=np.unique(np.sort(edges.reshape(-1,2),axis=1),axis=0,return_inverse=True);inv=inv.reshape(-1,3)+len(p)
        a,b=ed.T;mid=(p[a]+p[b])*.5
        delta=p[b]-p[a]
        # Average tangent-plane corrections, capped at sub-millimeter detail.
        corr=(n[b]*(delta*n[b]).sum(1,keepdims=True)-n[a]*(delta*n[a]).sum(1,keepdims=True))*.125
        corr*=np.minimum(1,.0008/np.maximum(np.linalg.norm(corr,axis=1,keepdims=True),1e-9))
        pos=np.concatenate([p,mid+corr]);n2=np.concatenate([n,normalize(n[a]+n[b])])
        j=read(at["JOINTS_0"]).astype(np.int64);w=read(at["WEIGHTS_0"]).astype(float)
        js=np.c_[j[a],j[b]];ws=np.c_[w[a],w[b]]*.5
        for i in range(8):
            for k in range(i+1,8):
                same=js[:,i]==js[:,k];ws[same,i]+=ws[same,k];ws[same,k]=0
        order=np.argsort(-ws,axis=1)[:,:4];newj=np.take_along_axis(js,order,1);neww=np.take_along_axis(ws,order,1)
        neww/=np.maximum(neww.sum(1,keepdims=True),1e-9)
        at["POSITION"]=acc(pos,"VEC3",bounds=True,target=34962);at["NORMAL"]=acc(n2,"VEC3",target=34962)
        at["JOINTS_0"]=acc(np.concatenate([j,newj]),"VEC4",5123,target=34962)
        at["WEIGHTS_0"]=acc(np.concatenate([w,neww]),"VEC4",target=34962)
        at.pop("TANGENT",None)
        for k in ("TEXCOORD_0","TEXCOORD_1","COLOR_0"):
            if k in at:
                i=at[k];v=read(i);at[k]=acc(np.concatenate([v,(v[a]+v[b])*.5]),g["accessors"][i]["type"],target=34962)
        for t in pr.get("targets",[]):
            for k in ("POSITION","NORMAL"):
                if k in t:
                    v=read(t[k]);t[k]=acc(np.concatenate([v,(v[a]+v[b])*.5]),"VEC3",target=34962)
            t.pop("TANGENT",None)
        x,y,z=f.T;u,v,q=inv.T
        faces=np.concatenate([np.c_[x,u,q],np.c_[u,y,v],np.c_[q,v,z],np.c_[u,v,q]])
        pr["indices"]=acc(faces.ravel(),"SCALAR",5125,target=34963)
        assert np.isfinite(pos).all() and np.allclose(neww.sum(1),1,atol=.003)
        refinements.append({"mesh":label,"status":"refined","before_vertices":len(p),"after_vertices":len(pos),"before_triangles":len(f),"after_triangles":len(faces)})
    def offset_cloth(label,amount):
        for pr in prim(label):
            at=pr["attributes"];a=read(at["POSITION"]);n=normalize(read(at["NORMAL"]))
            at["POSITION"]=acc(a+n*amount,"VEC3",bounds=True,target=34962)
            at.pop("TANGENT",None)
    for m in g["materials"]:
        if m.get("name")=="MAT-rain.top":
            m.pop("normalTexture",None)
            m.pop("extensions",None);m["pbrMetallicRoughness"]["roughnessFactor"]=.84
    if actor!="rain_trial":
        for label in ("GEO-rain-head","GEO-rain-eyes","GEO-rain-eyelashes","GEO-rain-gums_upper","GEO-rain-gums_lower","GEO-rain-tongue"):
            for pr in prim(label):morph(pr,face_warp)
        def body_warp(a):
            x,y,z=a.T; w=np.exp(-((y-1.0)/.17)**2)*(1-smooth((abs(x)-.16)/.05))
            b=a.copy();b[:,0]*=1+(-.08 if actor=="cartoon_bianca" else .10)*w
            return b
        for label in ("GEO-rain-body","GEO-rain-top","GEO-rain-jeans"):
            for pr in prim(label):morph(pr,body_warp)
        hide("GEO-rain-eyebrows");hide("GEO-rain-scarf")
        eyebrow=material("Brow "+actor,(.075,.038,.024) if actor=="cartoon_bianca" else (.034,.024,.04),.92)
        for s in (-1,1):
            t=np.linspace(0,1,17); x=s*(.024+.067*t); y=1.50+(.020 if actor=="cartoon_bianca" else .007)*np.sin(PI*t)-.006*t
            z=.155-.038*t*t; pts=face_warp(np.c_[x,y,z]);r=.0006+.0048*np.sin(PI*t)**.6
            tube("Brow "+str(s),pts,r,eyebrow,depth=.48,sides=10)
        def cap_warp(a):
            b=a.copy(); w=smooth((a[:,1]-1.48)/.14)
            b[:,0]*=1+(.14 if actor=="cartoon_bianca" else -.035)*w
            b[:,1]+=(.016 if actor=="cartoon_bianca" else -.007)*w
            return b
        for pr in prim("GEO-rain-hair_main"):morph(pr,cap_warp)
        if actor=="cartoon_bianca":
            colors=[(.24,.092,.032),(.32,.135,.052),(.40,.19,.076)]
            hair=[material("Caramel hair %d"%i,c,.53) for i,c in enumerate(colors)]
            coat("GEO-rain-hair_main",hair[1]);hide("GEO-rain-hair_strand")
            for s in (-1,1):
                for j in range(6):
                    t=np.linspace(0,1,25);a=.42+j*.28
                    x=s*(.095+.067*np.sin(a)+.037*t+.012*np.sin(TAU*t+j*.6)*np.sin(PI*t))
                    y=1.585-.34*t+.012*j/5
                    z=.10-.033*j-.062*t+.021*np.cos(TAU*t+j*.36)
                    radii=(.023+.011*np.sin(PI*t))*(.18+.82*np.sin(PI*(.16+.84*t))**.60)
                    tube("Bianca wave %s %d"%(s,j),np.c_[x,y,z],radii,hair[j%3],depth=.70,sides=16)
            for j in range(7):
                t=np.linspace(0,1,25);x=(j-3)*.032*(.85+.24*t)+.009*np.sin(TAU*t+j)
                y=1.59-.36*t;z=-.082-.042*np.sin(PI*t)-.02*t
                tube("Bianca back wave %d"%j,np.c_[x,y,z],.024*(.2+.8*np.sin(PI*(.12+.88*t))**.5),hair[j%3],sides=14)
            dress=material("Bianca emerald satin",(.035,.39,.32),.47,.04); gold=material("Warm brushed gold",(.72,.43,.11),.37,.55)
            coat("GEO-rain-top",dress);hide("GEO-rain-jeans")
            rows=[];ang=np.arange(96)*TAU/96
            for y,rx,rz,pleat in [(1.01,.114,.084,0),(.95,.146,.102,.002),(.86,.177,.117,.006),(.73,.205,.135,.009),(.59,.229,.155,.014),(.43,.251,.18,.020)]:
                rows.append([[(rx+pleat*math.cos(12*a))*math.cos(a),y,.025+(rz+pleat*math.cos(12*a))*math.sin(a)] for a in ang])
            rings("Bianca tailored A-line skirt",rows,dress,pelvis)
            belt=[[[.121*math.cos(a),y,.025+.087*math.sin(a)] for a in ang] for y in (1.014,.99)]
            rings("Bianca gold waist belt",belt,gold,pelvis)
            ellipsoid("Bianca clasp",(0,1.002,.119),(.019,.013,.006),gold,pelvis)
            for s in (-1,1):ellipsoid("Bianca earring "+str(s),(s*.122,1.421,.033),(.010,.019,.009),gold)
            coat("GEO-rain-shoes",material("Bianca dark emerald shoes",(.022,.082,.065),.40))
        else:
            hair=material("Helena polished aubergine hair",(.035,.021,.048),.51)
            highlight=material("Helena soft plum strand",(.048,.029,.061),.53)
            coat("GEO-rain-hair_main",hair);hide("GEO-rain-hair_ponytail");hide("GEO-rain-hairband")
            ellipsoid("Helena low chignon",(0,1.477,-.138),(.095,.079,.098),hair)
            for j in range(7):
                a=np.linspace(-.75*PI,.75*PI,23)
                pts=np.c_[.085*np.sin(a),1.477+(.060-j*.009)*np.cos(a),-.145-.073*np.cos(a)]
                tube("Helena chignon twist %d"%j,pts,np.full(len(a),.011),highlight if j%3==0 else hair,depth=.7)
            frame=material("Helena tortoiseshell frames",(.07,.033,.025),.36,.05);gold=material("Helena jewelry",(.78,.54,.22),.33,.5)
            for s in (-1,1):
                a=np.linspace(0,TAU,49)
                pts=np.c_[s*.048+.039*np.cos(a),1.47+.027*np.sin(a),.141+.008*np.sin(a)]
                tube("Helena glasses frame "+str(s),pts,np.full(len(a),.0027),frame,sides=10)
                tube("Helena glasses temple "+str(s),[(s*.087,1.477,.143),(s*.105,1.483,.109),(s*.123,1.48,.029)], [.003,.003,.0025],frame,sides=10)
                ellipsoid("Helena pearl earring "+str(s),(s*.121,1.421,.032),(.008,.009,.007),gold)
            tube("Helena glasses bridge",[(-.011,1.475,.146),(0,1.48,.153),(.011,1.475,.146)],[.0027]*3,frame,sides=10)
            jacket=material("Helena plum tailored jacket",(.095,.033,.13),.82); lapel=material("Helena satin lapels",(.18,.075,.21),.53)
            pants=material("Helena charcoal trousers",(.035,.032,.058),.86)
            coat("GEO-rain-top",jacket);coat("GEO-rain-jeans",pants);coat("GEO-rain-shoes",pants)
            for pr in prim("GEO-rain-body"):
                a=read(pr["attributes"]["POSITION"]);n=read(pr["attributes"]["NORMAL"]);f=read(pr["indices"]).reshape(-1,3)
                # Use the full shoulder-to-elbow patch, rather than separated tubes.
                center=a[f].mean(1); xx,yy,zz=center.T
                covered=(abs(xx)>.072)&(abs(xx)<.355)&(yy>1.105)&(yy<1.355)
                keep=f[covered]
                if len(keep):
                    ids,inv=np.unique(keep,return_inverse=True)
                    j=read(pr["attributes"]["JOINTS_0"])[ids];w=read(pr["attributes"]["WEIGHTS_0"])[ids]
                    add_mesh("Helena tailored sleeves "+str(len(created)),a[ids]+n[ids]*.011,inv.reshape(-1,3),jacket,skin_weights=(j,w),normals=n[ids])
                    # Skin under these skinned sleeve faces is redundant and can z-fight.
                    remain=f[~covered]
                    if len(remain):pr["indices"]=acc(remain.ravel(),"SCALAR",5125,target=34963)
            for s in (-1,1):
                verts=[(s*.055,1.288,.053),(s*.101,1.21,.110),(s*.048,1.13,.125),(s*.008,1.065,.120),(s*.031,1.236,.095)]
                add_mesh("Helena lapel "+str(s),verts,[(0,1,4),(1,2,4),(2,3,4)],lapel,spine)
            for y in (1.02,.955,.905):ellipsoid("Helena gold button %.2f"%y,(0,y,.127),(.007,.007,.004),gold,spine)
        anim=g["animations"][0]
        for ch in anim["channels"]:
            tar=ch["target"]; label=nodes[tar["node"]]["name"]
            if label=="DEF-Head" and tar["path"]=="rotation":
                sa=anim["samplers"][ch["sampler"]]; a=read(sa["output"])
                ang=math.radians(-4 if actor=="cartoon_bianca" else 3)/2
                q=np.array([math.sin(ang),0,0,math.cos(ang)])
                v=a[:,3,None]*q[:3]+q[3]*a[:,:3]+np.cross(a[:,:3],q[:3])
                w=a[:,3]*q[3]-a[:,:3]@q[:3]
                sa["output"]=acc(normalize(np.c_[v,w]),"VEC4")
    # Make fabric surfaces clear the original weighted skin. These small offsets
    # do not alter skeleton or facial morph weights.
    offset_cloth("GEO-rain-top",.004)
    if actor!="cartoon_bianca":offset_cloth("GEO-rain-jeans",.003)
    # Improve imported silhouettes without discarding texture UVs or skinning.
    for label in ("GEO-rain-head","GEO-rain-hair_main","GEO-rain-body"):
        for k,pr in enumerate(prim(label)):refine_surface(pr,label+"/"+str(k))
    for m in g["materials"]:
        name=m.get("name","")
        if name=="MAT-rain.hair":m["pbrMetallicRoughness"]["roughnessFactor"]=.56
        if name=="MAT-rain.jeans":
            if "normalTexture" in m:m["normalTexture"]["scale"]=.30
            m["pbrMetallicRoughness"]["roughnessFactor"]=.85
    # Preserve quad authoring surfaces outside the game package.
    qdir=Path("out/quad-source");qdir.mkdir(parents=True,exist_ok=True)
    with (qdir/(actor+".obj")).open("w") as obj:
        obj.write("# Starlight 3.8 generated quad surfaces; imported rigged base remains separate\n")
        first=1
        for label,verts,faces in quad_sources:
            obj.write("o "+label.replace(" ","_")+"\n")
            for x,y,z in verts:obj.write("v %.7f %.7f %.7f\n"%(x,y,z))
            for face in faces:obj.write("f "+" ".join(str(first+i) for i in face)+"\n")
            first+=len(verts)
    assert len(skin["joints"])==392
    buf.extend(b"\0"*((-len(buf))%4));g["buffers"][0]["byteLength"]=len(buf)
    js=json.dumps(g,separators=(",",":")).encode();js+=b" "*((-len(js))%4)
    temp=path.with_suffix(".tmp")
    with temp.open("wb") as f:f.write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(buf))+struct.pack("<II",len(js),0x4e4f534a)+js+struct.pack("<II",len(buf),0x004e4942)+buf)
    temp.replace(path)
    return {"actor":actor,"bytes":path.stat().st_size,"new_meshes":created,"new_triangles":sum(x["triangles"] for x in created),"animation_tracks":len(g["animations"][0]["channels"]),"joints":392,"refinements":refinements,"quad_faces":sum(len(faces) for _,_,faces in quad_sources)}

records=[process(ROOT/(a+".glb"),a) for a in ("rain_trial","cartoon_bianca","cartoon_helena")]
assert len(records[1]["new_meshes"])>=20 and len(records[2]["new_meshes"])>=15
(ROOT/"cartoon-identity-report.json").write_text(json.dumps(records,indent=2))
with (ROOT/"cartoon-cast_LICENSE.txt").open("a") as f:f.write("\n3.7: derived face/torso morphs, custom modeled hairstyles, brows, glasses, skirt, sleeves, lapels and jewelry; animation variation. Original Rain Rig CC BY 4.0 attribution retained.\n3.8: quad surface refinement, bounded skinned mesh subdivision, material and garment clearance adjustments.\n")
print("STARLIGHT_CARTOON_IDENTITY_PASS",json.dumps([{k:v for k,v in r.items() if k!="new_meshes"} for r in records]),flush=True)
