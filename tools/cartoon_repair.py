"""3.9 single-surface tailored clothing and attribute-aware geometry refinement.
Original Rain Rig: Blender Foundation, CC BY 4.0. Do not alter bind matrices.
"""
import copy, json, struct, sys, math, io
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(sys.argv[1]); SOURCE=Path(sys.argv[2]); REPORT=Path(sys.argv[3])
TYPES={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def load(path):
    raw=path.read_bytes(); size,tag=struct.unpack_from('<II',raw,12)
    assert tag==0x4e4f534a
    g=json.loads(raw[20:20+size]); n,tag=struct.unpack_from('<II',raw,20+size)
    assert tag==0x004e4942
    return g,bytearray(raw[28+size:28+size+n])
def read(g,buf,i):
    a=g['accessors'][i];dt=np.dtype(TYPES[a['componentType']]);w=WIDTH[a['type']]
    result=np.zeros((a['count'],w),dtype=dt)
    if 'bufferView' in a:
        v=g['bufferViews'][a['bufferView']];result=np.ndarray(result.shape,dtype=dt,buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',w*dt.itemsize),dt.itemsize)).copy()
    if 'sparse' in a:
        s=a['sparse'];ii=s['indices'];vv=s['values']; iv=g['bufferViews'][ii['bufferView']];bv=g['bufferViews'][vv['bufferView']]
        ix=np.frombuffer(buf,dtype=TYPES[ii['componentType']],count=s['count'],offset=iv.get('byteOffset',0)+ii.get('byteOffset',0))
        result[ix]=np.frombuffer(buf,dtype=dt,count=s['count']*w,offset=bv.get('byteOffset',0)+vv.get('byteOffset',0)).reshape(-1,w)
    return result

def normalize(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def write(path,g,buf):
    buf.extend(b'\0'*((-len(buf))%4));g['buffers'][0]['byteLength']=len(buf)
    js=json.dumps(g,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
    tmp=path.with_suffix('.tmp');tmp.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf);tmp.replace(path)

orig,ob=load(SOURCE)
on={n['name']:n for n in orig['nodes']};op=orig['meshes'][on['GEO-rain-body']['mesh']]['primitives']

def process(actor):
    path=ROOT/(actor+'.glb');g,buf=load(path);nodes={n['name']:n for n in g['nodes']};body=g['meshes'][nodes['GEO-rain-body']['mesh']]
    def get(i):return read(g,buf,i)
    def view(raw,target=None):
        buf.extend(b'\0'*((-len(buf))%4));v={'buffer':0,'byteOffset':len(buf),'byteLength':len(raw)};buf.extend(raw)
        if target:v['target']=target
        g['bufferViews'].append(v);return len(g['bufferViews'])-1
    def acc(a,template=None,ct=5126,typ='VEC3',target=34962,bounds=False):
        if template is not None:
            t=g['accessors'][template];ct=t['componentType'];typ=t['type']
        a=np.asarray(a);dt=np.dtype(TYPES[ct]);a=np.asarray(np.clip(np.rint(a),np.iinfo(dt).min,np.iinfo(dt).max) if dt.kind in 'iu' else a,dtype=dt).reshape(-1,WIDTH[typ]);assert np.isfinite(a).all()
        q={'bufferView':view(a.tobytes(),target),'componentType':ct,'count':len(a),'type':typ}
        if template is not None and t.get('normalized'):q['normalized']=True
        if bounds:q.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        g['accessors'].append(q);return len(g['accessors'])-1
    def hide(n):
        for k in ('mesh','skin','weights'):n.pop(k,None)
    def idx(f):return acc(np.asarray(f).reshape(-1,1),ct=5125,typ='SCALAR',target=34963)
    # A neutral micro-weave is real texture data, not a high-amplitude normal map.
    yy,xx=np.mgrid[0:256,0:256];v=np.clip(241+3*np.sin(xx*math.tau/8)*np.sin(yy*math.tau/8)+2*np.cos(xx*math.tau/4),0,255).astype('uint8')
    stream=io.BytesIO();Image.fromarray(np.repeat(v[:,:,None],3,2),'RGB').save(stream,format='PNG');image=len(g['images']);g['images'].append({'bufferView':view(stream.getvalue()),'mimeType':'image/png','name':'Atelier fine weave'})
    tex=len(g['textures']);g['textures'].append({'source':image})
    def mat(name,c,rough=.78):
        g['materials'].append({'name':name,'doubleSided':True,'alphaMode':'OPAQUE','pbrMetallicRoughness':{'baseColorFactor':[*c,1],'baseColorTexture':{'index':tex},'metallicFactor':0,'roughnessFactor':rough}});return len(g['materials'])-1
    colors={'rain_trial':((.67,.21,.35),(.095,.17,.32),(.91,.66,.42)), 'cartoon_bianca':((.035,.39,.32),(.035,.39,.32),(.60,.39,.11)), 'cartoon_helena':((.19,.075,.30),(.075,.075,.12),(.36,.16,.46))}
    top,pants,trim=colors[actor];topm=mat('MAT-rain.top Tailored',top);pantm=mat('Atelier trousers lining',pants);trimm=mat('Atelier lapel',trim)
    for name,n in nodes.items():
        if name in ('GEO-rain-top','GEO-rain-jeans') or name.startswith(('Helena tailored sleeves','Helena lapel','Helena gold button')):hide(n)
    # Same vertices and weights on skin/fabric boundaries. No duplicate surface.
    # Face partition is based on the bind-pose field, then stays fixed during animation.
    def top_field(p):
        x,y,z=p.T;x=np.abs(x)
        sleeve={'rain_trial':.235,'cartoon_bianca':.155,'cartoon_helena':.385}[actor]
        collar=1.224+.084*smooth((x-.025)/.069)+.030*smooth((.055-z)/.08)
        return np.maximum.reduce([.885-y,y-collar,x-sleeve])
    def lower_field(p):
        y=p[:,1];return np.maximum(y-.942,(.45 if actor=='cartoon_bianca' else .107)-y)
    def trim_field(p):
        x,y,z=p.T;return np.maximum.reduce([abs(abs(x)-(.019+.28*(y-1.045)))-.016,1.045-y,y-1.257,.045-z])
    report=[]
    def bake(pr,faces,groups,fields,refine=False):
        at=pr['attributes'];p=get(at['POSITION']).astype(float);n=get(at['NORMAL']).astype(float);old=len(p)
        # One midpoint per edge, shared by every face/material. Interpolate every
        # original attribute including all normalized COLOR channels and morphs.
        edge_cache={};pairs=[];ts=[];pos=list(p)
        def add(a,b,t):
            if t<1e-7:return a
            if t>1-1e-7:return b
            if a>b:a,b,t=b,a,1-t
            key=(a,b,round(float(t),9));k=edge_cache.get(key)
            if k is not None:return k
            k=len(pos);edge_cache[key]=k;pairs.append((a,b));ts.append(t);pos.append(pos[a]*(1-t)+pos[b]*t);return k
        def subdiv(f):
            a,b,c=map(int,f);u=add(a,b,.5);v=add(b,c,.5);w=add(c,a,.5)
            return [(a,u,w),(u,b,v),(w,v,c),(u,v,w)]
        def clip(poly,fn):
            if not poly:return [],[]
            values=fn(np.asarray([pos[k] for k in poly]));ins=[];outs=[]
            for i,a in enumerate(poly):
                b=poly[(i+1)%len(poly)];x=float(values[i]);y=float(values[(i+1)%len(poly)])
                (ins if x<=0 else outs).append(a)
                if (x<=0)!=(y<=0):
                    v=add(a,b,x/(x-y));ins.append(v);outs.append(v)
            return ins,outs
        def triangulate(poly,slot):
            for i in range(1,len(poly)-1):
                f=(poly[0],poly[i],poly[i+1]);
                if len(set(f))==3:slot.append(f)
        for f in faces:
            batch=subdiv(f) if refine else [tuple(map(int,f))]
            for face in batch:
                todo=[face]
                for k,fn in enumerate(fields):
                    next_todo=[]
                    for poly in todo:
                        a,b=clip(poly,fn);triangulate(a,groups[k]);
                        if len(b)>=3:next_todo.append(b)
                    todo=next_todo
                for poly in todo:triangulate(poly,groups[-1])
        a=np.asarray(pairs,dtype=int).reshape(-1,2);t=np.asarray(ts)[:,None]
        def extend(values,unit=False):
            # New vertices may reference previously clipped vertices; process in order.
            values=np.asarray(values,dtype=float);out=np.empty((len(pos),values.shape[1]));out[:old]=values
            for i,(x,y) in enumerate(a):out[old+i]=out[x]*(1-t[i])+out[y]*t[i]
            if unit:out=normalize(out)
            return out
        j=get(at['JOINTS_0']).astype(int);w=get(at['WEIGHTS_0']).astype(float);js=np.zeros((len(pos),4),int);ws=np.zeros((len(pos),4));js[:old]=j;ws[:old]=w
        for i,(x,y) in enumerate(a):
            q={};k=old+i
            for row,fac in ((x,1-t[i,0]),(y,t[i,0])):
                for bone,weight in zip(js[row],ws[row]):q[int(bone)]=q.get(int(bone),0)+float(weight)*fac
            q=sorted(q.items(),key=lambda x:-x[1])[:4];total=sum(v for _,v in q)
            for z,(bone,weight) in enumerate(q):js[k,z]=bone;ws[k,z]=weight/max(total,1e-12)
        assert np.allclose(ws.sum(1),1,atol=.003)
        newat={}
        for key,i in at.items():
            if key=='TANGENT':continue
            val=js if key=='JOINTS_0' else ws if key=='WEIGHTS_0' else extend(get(i),key=='NORMAL')
            if key=='POSITION' and refine:
                # Small tangent-plane projection rounds the silhouette while leaving old points intact.
                nn=extend(n,True)
                for k,(x,y) in enumerate(a):
                    if x>=old or y>=old:continue
                    d=p[y]-p[x];c=(nn[y]*np.dot(d,nn[y])-nn[x]*np.dot(d,nn[x]))*.125
                    val[old+k]+=c*min(1,.00065/max(np.linalg.norm(c),1e-12))
            newat[key]=acc(val,i,bounds=key=='POSITION')
        targets=[]
        for tar in pr.get('targets',[]):targets.append({k:acc(extend(get(i)),i) for k,i in tar.items() if k!='TANGENT'})
        out=[]
        for slot in groups:
            if not slot:out.append(None);continue
            x=copy.deepcopy(pr);x['attributes']=newat;x['indices']=idx(slot)
            if targets:x['targets']=targets
            out.append(x)
        # Audit: all generated faces belong to exactly one material; no duplicate skin face.
        seen=set()
        for slot in groups:
            for f in slot:
                key=tuple(sorted(f));assert key not in seen;seen.add(key)
        return out,old,len(pos),len(seen)
    # Restore full source body topology before partitioning (3.8 removed shoulder faces).
    new=[]
    for k,pr in enumerate(body['primitives']):
        faces=read(orig,ob,op[k]['indices']).reshape(-1,3);assert get(pr['attributes']['POSITION']).shape[0]==orig['accessors'][op[k]['attributes']['POSITION']]['count']
        fields=[top_field,lower_field];groups=[[],[],[]];mats=[topm,pantm,pr['material']]
        if actor=='cartoon_helena':fields.insert(0,trim_field);groups.insert(0,[]);mats.insert(0,trimm)
        # Body uses original geometry with exact partition cuts at neckline, cuffs and hem.
        out,old,nv,nf=bake(pr,faces,groups,fields)
        for x,m in zip(out,mats):
            if x:x['material']=m;new.append(x)
        report.append({'mesh':'body/'+str(k),'vertices_before':old,'vertices_after':nv,'triangles':nf,'material_faces':[len(a) for a in groups]})
    body['primitives']=new
    # Smooth head and original hair cap while preserving normalized color attributes.
    for label in ('GEO-rain-head','GEO-rain-hair_main','GEO-rain-hair_ponytail','GEO-rain-hair_strand'):
        node=nodes[label]
        if 'mesh' not in node:continue
        m=g['meshes'][node['mesh']]
        for k,pr in enumerate(m['primitives']):
            f=get(pr['indices']).reshape(-1,3);groups=[[]];out,old,nv,nf=bake(pr,f,groups,[],True);m['primitives'][k]=out[0];report.append({'mesh':label,'vertices_before':old,'vertices_after':nv,'triangles':nf})
    # Restore both of Lia's eyebrows; original GLB only exports one side.
    if actor=='rain_trial':
        node=nodes['GEO-rain-eyebrows'];m=g['meshes'][node['mesh']];pr=m['primitives'][0];at=pr['attributes'];p=get(at['POSITION']);f=get(pr['indices']).reshape(-1,3)
        if p[:,0].min()>0:
            mapping={i:next((j for j,q in enumerate(g['skins'][0]['joints']) if g['nodes'][q]['name']==(g['nodes'][q0]['name'][:-2]+('.R' if g['nodes'][q0]['name'].endswith('.L') else '.L') if g['nodes'][q0]['name'].endswith(('.L','.R')) else g['nodes'][q0]['name'])),i) for i,q0 in enumerate(g['skins'][0]['joints'])}
            for key,i in list(at.items()):
                a=get(i);b=a.copy()
                if key in ('POSITION','NORMAL','TANGENT'):b[:,0]*=-1
                if key=='JOINTS_0':b=np.vectorize(mapping.get)(b)
                at[key]=acc(np.concatenate([a,b]),i,bounds=key=='POSITION')
            pr['indices']=idx(np.concatenate([f,f[:,::-1]+len(p)]))
    assert len(g['skins'][0]['joints'])==392 and len(g['animations'][0]['channels'])==91
    for m in g['materials']:
        if m.get('name','').startswith('MAT-rain.body.'):
            m.pop('extensions',None);m['pbrMetallicRoughness']['roughnessFactor']=.72
    write(path,g,buf);return {'actor':actor,'mesh_report':report,'bytes':path.stat().st_size,'skin_joints':392,'animation_channels':91}

records=[process(actor) for actor in ('rain_trial','cartoon_bianca','cartoon_helena')]
REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(records,indent=2))
print('STARLIGHT_GARMENT_REPAIR_PASS',json.dumps(records),flush=True)
