"""Mobile cast prototypes from the CC BY Rain rig; real textures and skin tracks."""
import copy, io, json, math, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

source, out = map(Path, sys.argv[1:3])
raw = source.read_bytes()
assert struct.unpack_from('<4sII',raw)==(b'glTF',2,len(raw))
n,t=struct.unpack_from('<II',raw,12); assert t==0x4e4f534a
base=json.loads(raw[20:20+n]); bn,bt=struct.unpack_from('<II',raw,20+n); assert bt==0x004e4942
old=memoryview(raw)[28+n:28+n+bn]; data=bytearray()
def add(buf,b):
    buf.extend(b'\0'*((-len(buf))%4)); o=len(buf); buf.extend(b); return o,len(b)
images={im['bufferView']:im for im in base['images']}
report=[]
for i,v in enumerate(base['bufferViews']):
    o=v.get('byteOffset',0); blob=old[o:o+v['byteLength']]
    if i in images:
        im=images[i]; label=im.get('name','')
        limit=4096 if 'body_diffuse.1003' in label else (2048 if any(x in label for x in ('body_diffuse','body_roughness','hair_diffuse','hair_normal','TEX-rain_eyes','jeans_normal','jeans_diffuse','top_diffuse','top_normal')) else 1024)
        with Image.open(io.BytesIO(blob)) as p:
            before=p.size; p=p.convert('RGBA' if 'A' in p.getbands() else 'RGB'); p.thumbnail((limit,limit),Image.Resampling.LANCZOS)
            stream=io.BytesIO(); p.save(stream,format='PNG'); blob=stream.getvalue()
            report.append([label,list(before),list(p.size)])
        im['mimeType']='image/png'
    v['byteOffset'],v['byteLength']=add(data,blob)
assert any(x[0]=='TEX-rain_body_diffuse.1003' and min(x[2])>=2048 for x in report)

def qm(a,b):
    a,b=np.asarray(a),np.asarray(b); q=np.r_[a[3]*b[:3]+b[3]*a[:3]+np.cross(a[:3],b[:3]),a[3]*b[3]-np.dot(a[:3],b[:3])]; return q/np.linalg.norm(q)
def qi(q):return np.asarray(q)*[-1,-1,-1,1]
def axis(i,deg):
    a=math.radians(deg)/2; q=np.zeros(4); q[i]=math.sin(a); q[3]=math.cos(a); return q
def rotate(q,v):
    q=np.asarray(q); v=np.asarray(v); return v+2*np.cross(q[:3],np.cross(q[:3],v)+q[3]*v)
def around(q,v,p):return p+rotate(q,v-p)
# Different looks, expression and timing, not just the same static actor.
profiles={
 'rain_trial':((1,1,1),(.83,.30,.46),(.69,.56,.82),(.79,.49,.39),None,0,.13,0),
 'cartoon_bianca':((1,.94,.86),(.98,.42,.36),(.62,.74,.92),(.98,.86,.40),((32,12,6),(212,122,65)),1.1,.22,0),
 'cartoon_helena':((.70,.58,.55),(.50,.10,.28),(.17,.16,.22),(.75,.65,.89),((8,7,13),(94,77,108)),2.2,.06,0)}
out.mkdir(parents=True,exist_ok=True)

def build(name,profile):
    skin,top,jeans,scarf,hair,phase,smile,jaw=profile
    g=copy.deepcopy(base); buf=bytearray(data); nodes=g['nodes']; by={x['name']:i for i,x in enumerate(nodes)}; par={j:i for i,x in enumerate(nodes) for j in x.get('children',[])}
    def view(b):
        o,n=add(buf,b); i=len(g['bufferViews']); g['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':n}); return i
    def acc(v,typ,bounds=False):
        w={'SCALAR':1,'VEC3':3,'VEC4':4}[typ]; a=np.asarray(v,dtype='<f4').reshape(-1,w); assert np.isfinite(a).all()
        x={'bufferView':view(a.tobytes()),'componentType':5126,'count':len(a),'type':typ}
        if bounds:x.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        i=len(g['accessors']);g['accessors'].append(x);return i
    def read(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];assert a['componentType']==5126 and 'sparse' not in a and a['type']=='VEC3'
        return np.ndarray((a['count'],3),dtype='<f4',buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',12),4)).copy()
    def p(i):return np.array(nodes[i].get('translation',[0,0,0]),dtype=float)
    def q(i):return np.array(nodes[i].get('rotation',[0,0,0,1]),dtype=float)
    def hide(label):
        if label not in by:
            print('hide: node not found',label,flush=True);return
        for field in ('mesh','skin','weights'):nodes[by[label]].pop(field,None)
    hide('GEO-rain-eye_cornea');hide('GEO-rain-eye_dots')
    if name=='cartoon_bianca':hide('GEO-rain-hair_ponytail');hide('GEO-rain-hairband')
    if name=='cartoon_helena':
        hide('GEO-rain-hair_strand')
        # 3.11: Helena wears a clean tailored look without the scarf.
        for label in [x['name'] for x in nodes if 'scarf' in x.get('name','').lower() and 'mesh' in x]:hide(label)
    for m in g['materials']:
        label=m.get('name',''); pbr=m.setdefault('pbrMetallicRoughness',{})
        if label.startswith('MAT-rain.body.'):pbr['baseColorFactor']=[*skin,1]
        if label in ('MAT-rain.eyebrows','MAT-rain.eyelashes'):pbr['baseColorFactor']=[.07,.036,.024,1]
        for suffix,color in [('top',top),('jeans',jeans),('scarf',scarf)]:
            if label=='MAT-rain.'+suffix:pbr['baseColorFactor']=[*color,1];pbr['metallicFactor']=.03 if suffix=='scarf' else 0
        if label=='MAT-rain.hair' and hair:
            im=g['images'][g['textures'][pbr['baseColorTexture']['index']]['source']]; v=g['bufferViews'][im['bufferView']]; o=v.get('byteOffset',0)
            with Image.open(io.BytesIO(buf[o:o+v['byteLength']])) as src:
                gray=ImageOps.autocontrast(src.convert('L'),cutoff=1); colored=ImageOps.colorize(gray,*hair); stream=io.BytesIO();colored.save(stream,format='PNG')
            im['bufferView']=view(stream.getvalue())
    head=by['GEO-rain-head']; mesh=g['meshes'][nodes[head]['mesh']]
    # A conservative lower-face variation preserves eye sockets and neck seam.
    if jaw:
        for pr in mesh['primitives']:
            a=read(pr['attributes']['POSITION']); w=np.exp(-((a[:,1]-1.403)/.037)**2)*np.clip((a[:,2]-.025)/.075,0,1); scale=1+jaw*w; a[:,0]*=scale
            pr['attributes']['POSITION']=acc(a,'VEC3',True)
            if 'NORMAL' in pr['attributes']:
                normals=read(pr['attributes']['NORMAL']);normals[:,0]/=scale;normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-9);pr['attributes']['NORMAL']=acc(normals,'VEC3')
    anim={'name':'idle_cast','samplers':[],'channels':[]};g['animations']=[anim]
    times=np.linspace(0,4,17); ti=acc(times,'SCALAR',True)
    def track(i,path,values,typ,clock=ti):
        si=len(anim['samplers']);anim['samplers'].append({'input':clock,'output':acc(values,typ),'interpolation':'LINEAR'});anim['channels'].append({'sampler':si,'target':{'node':i,'path':path}})
    def wave(t):return t*math.tau/4+phase
    # Mild head, gaze and hair follow-through on actual joints.
    for label,ax,amp in [('DEF-Head',1,2.5),('DEF-Eye.L',1,1.4),('DEF-Eye.R',1,1.4),('DEF-Hair_Strand2',2,2.0)]:
        i=by[label];track(i,'rotation',[qm(q(i),axis(ax,amp*math.sin(wave(t)))) for t in times],'VEC4')
    for j in range(2,5):
        i=by['DEF-Hair_Ponytail'+str(j)];pivot=p(by['DEF-Hair_Ponytail1']);angles=[axis(0,1.6*j*math.sin(wave(t)-.22*j)) for t in times]
        track(i,'translation',[around(a,p(i),pivot) for a in angles],'VEC3');track(i,'rotation',[qm(a,q(i)) for a in angles],'VEC4')
    names=mesh['extras']['targetNames']; neutral=mesh.get('weights',[0.]*len(names)); ft=[0,.65,1.25,1.35,1.47,2.25,3.1,3.6,4]; values=[]
    for t in ft:
        w=list(neutral)
        for s in ('L','R'):
            w[names.index('Smile.'+s)]=smile*(.8+.2*math.sin(wave(t)));w[names.index('EyelidsClose.'+s)]=.93 if t==1.35 else 0
        values.extend(w)
    track(head,'weights',values,'SCALAR',acc(ft,'SCALAR',True))
    for side,sign in [('L',-1),('R',1)]:
        shoulder=by['DEF-Upperarm1.'+side];elbow=by['DEF-Forearm1.'+side];hand=by['DEF-Hand.'+side]
        roots=['DEF-Upperarm1.','DEF-Forearm1.','DEF-Hand.','IK-Arm_Stretch.','CTR-COR-Thumb_2.','DEF-COR-Upperarm_Bot.','DEF-COR-Upperarm_Top.','DEF-COR-Upperarm_Front.']
        for label in roots:
            i=by[label+side];assert par[i]==by['RIG-rain']; pos=[];ori=[]
            for t in times:
                ph=wave(t)+(0.6 if side=='R' else 0); a=axis(2,sign*(67+2.5*math.sin(ph))*(.5 if 'COR-Upperarm' in label else 1)); v=around(a,p(i),p(shoulder));r=qm(a,q(i))
                e=around(a,p(elbow),p(shoulder)); bend=axis(0,-(9+3*math.sin(ph+.4)))
                if label in roots[1:5]:v=around(bend,v,e);r=qm(bend,r)
                if label in ('DEF-Hand.','CTR-COR-Thumb_2.'):
                    wrist=around(bend,around(a,p(hand),p(shoulder)),e); b=axis(1,sign*(4+2*math.cos(ph)));v=around(b,v,wrist);r=qm(b,r)
                pos.append(v);ori.append(r)
            if i==hand:assert all(x[1]<p(shoulder)[1]-.30 for x in pos)
            track(i,'translation',pos,'VEC3');track(i,'rotation',ori,'VEC4')
        # Fingers have a mixed flat/hierarchical export. Convert desired hand-space
        # poses back into each actual parent space to keep knuckles connected.
        def rest(i):
            if i==hand:return np.zeros(3),np.array([0.,0.,0.,1.])
            pp,pq=rest(par[i]);return pp+rotate(pq,p(i)),qm(pq,q(i))
        for digit,degrees in [('Index',9),('Middle',12),('Ring',15),('Pinky',18)]:
            ids=[by['DEF-'+digit+str(j)+'.'+side] for j in (2,3,4)]; rs=[rest(i) for i in ids]; tracks={i:([],[]) for i in ids}
            for t in times:
                a=axis(2,sign*(degrees+2*math.sin(wave(t)))); b=axis(2,sign*degrees*.55); k=rs[0][0]; l=around(a,rs[1][0],k); desired={ids[0]:(k,qm(a,rs[0][1])),ids[1]:(l,qm(b,qm(a,rs[1][1]))),ids[2]:(around(b,around(a,rs[2][0],k),l),qm(b,qm(a,rs[2][1])))}
                for i,(v,r) in desired.items():
                    pp,pq=desired.get(par[i],rest(par[i]));tracks[i][0].append(rotate(qi(pq),v-pp));tracks[i][1].append(qm(qi(pq),r))
            for i,(pos,ori) in tracks.items():track(i,'translation',pos,'VEC3');track(i,'rotation',ori,'VEC4')
    keys=[(c['target']['node'],c['target']['path']) for c in anim['channels']];assert len(keys)==len(set(keys)) and len(keys)>=85
    assert len(g['skins'][0]['joints'])==392
    buf.extend(b'\0'*((-len(buf))%4));g['buffers'][0]['byteLength']=len(buf);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
    dst=out/(name+'.glb')
    with dst.open('wb') as f:f.write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf)
    assert dst.stat().st_size<45_000_000
    return {'actor':name,'bytes':dst.stat().st_size,'tracks':len(keys),'joints':392}
result=[build(name,c) for name,c in profiles.items()]
(out/'cartoon-cast_LICENSE.txt').write_text('Rain Rig (CC) Blender Foundation | studio.blender.org\nhttps://studio.blender.org/characters/rain/v3/\nCC BY 4.0 https://creativecommons.org/licenses/by/4.0/\nAdaptations: reduced/restored textures, stylized profiles, hair and facial geometry variants, custom skeletal idle. Shared rig, experimental cast.\n')
(out/'cartoon-cast-report.json').write_text(json.dumps({'actors':result,'textures':report},indent=2))
print('STARLIGHT_CARTOON_CAST_ASSETS_PASS',json.dumps(result),flush=True)
