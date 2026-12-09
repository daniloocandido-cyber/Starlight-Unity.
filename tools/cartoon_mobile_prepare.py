"""Prepare a mobile-size, animated technical test of the licensed Rain GLB.
This is NOT a final Lia character: original geometry, clothing and attribution retained."""
import io,json,math,struct,sys,zipfile
from pathlib import Path
from PIL import Image
src,dst=map(Path,sys.argv[1:3])
raw=src.read_bytes()
assert struct.unpack_from("<4sII",raw)==(b"glTF",2,len(raw))
n,t=struct.unpack_from("<II",raw,12)
assert t==0x4e4f534a
g=json.loads(raw[20:20+n])
bn,bt=struct.unpack_from("<II",raw,20+n)
assert bt==0x004e4942 and len(g["buffers"])==1
old=memoryview(raw)[28+n:28+n+bn]
images={x["bufferView"]:x for x in g.get("images",[])}
assert all("bufferView" in x for x in g["images"])
new=bytearray()
def append_bytes(blob):
    while len(new)%4:new.append(0)
    offset=len(new);new.extend(blob)
    return offset,len(blob)
texture_report=[]
for i,v in enumerate(g["bufferViews"]):
    assert v.get("buffer",0)==0
    o=v.get("byteOffset",0); data=old[o:o+v["byteLength"]]
    if i in images:
        entry=images[i]
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            before=im.size
            if im.mode not in ("RGB","RGBA","L","LA"):
                im=im.convert("RGBA" if "transparency" in im.info else "RGB")
            im.thumbnail((1024,1024),Image.Resampling.LANCZOS)
            b=io.BytesIO();im.save(b,format="PNG",compress_level=6)
            data=b.getvalue()
            texture_report.append({"name":entry.get("name"),"before":list(before),"after":list(im.size),"bytes":len(data)})
        entry["mimeType"]="image/png"
    v["byteOffset"],v["byteLength"]=append_bytes(data)
def floats(values,typ,count,limits=None):
    off,size=append_bytes(struct.pack("<"+"f"*len(values),*values))
    vi=len(g["bufferViews"])
    g["bufferViews"].append({"buffer":0,"byteOffset":off,"byteLength":size})
    a={"bufferView":vi,"componentType":5126,"count":count,"type":typ}
    if limits:a.update(min=[limits[0]],max=[limits[1]])
    ai=len(g["accessors"]);g["accessors"].append(a);return ai
def qmul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    q=(w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z)
    mag=math.sqrt(sum(v*v for v in q));return [v/mag for v in q]
nodes=g["nodes"]
heads=[i for i,node in enumerate(nodes) if node.get("name")=="DEF-Head"]
assert len(heads)==1
head=heads[0];rest=nodes[head].get("rotation",[0,0,0,1])
mesh_nodes=[(i,g["meshes"][node["mesh"]]) for i,node in enumerate(nodes) if "mesh" in node and "EyelidsClose.L" in g["meshes"][node["mesh"]].get("extras",{}).get("targetNames",[])]
assert len(mesh_nodes)==1
face,mesh=mesh_nodes[0];names=mesh["extras"]["targetNames"]
idx={name:names.index(name) for name in ["Smile.L","Smile.R","EyelidsClose.L","EyelidsClose.R"]}
times=[0.,.7,1.35,1.45,1.56,2.2,3.0,3.6,4.]
turns=[0,2,2,2,2,-2,-2,-1,0]
smiles=[0,.12,.17,.17,.17,.12,.08,.03,0]
blinks=[0,0,0,.95,0,0,0,0,0]
qs=[];ws=[]
base=list(nodes[face].get("weights",mesh.get("weights",[0.]*len(names))))
assert len(base)==len(names)
for a,s,b in zip(turns,smiles,blinks):
    rad=math.radians(a)/2;qs.extend(qmul(rest,(0,math.sin(rad),0,math.cos(rad))))
    weights=base.copy()
    for name,v in [("Smile.L",s),("Smile.R",s),("EyelidsClose.L",b),("EyelidsClose.R",b)]:weights[idx[name]]=max(weights[idx[name]],v)
    ws.extend(weights)
ti=floats(times,"SCALAR",len(times),(0,4))
qi=floats(qs,"VEC4",len(times))
wi=floats(ws,"SCALAR",len(ws))
g.setdefault("animations",[]).append({"name":"idle_face","samplers":[{"input":ti,"output":qi,"interpolation":"LINEAR"},{"input":ti,"output":wi,"interpolation":"LINEAR"}],"channels":[{"sampler":0,"target":{"node":head,"path":"rotation"}},{"sampler":1,"target":{"node":face,"path":"weights"}}]})
while len(new)%4:new.append(0)
g["buffers"][0]["byteLength"]=len(new)
js=json.dumps(g,separators=(",",":"),ensure_ascii=True).encode()
js+=b" "*((-len(js))%4)
dst.parent.mkdir(parents=True,exist_ok=True)
with dst.open("wb") as f:
    f.write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(new)));f.write(struct.pack("<II",len(js),0x4e4f534a));f.write(js);f.write(struct.pack("<II",len(new),0x004e4942));f.write(new)
report={"source":"Rain Rig (CC) Blender Foundation | studio.blender.org","license":"CC-BY-4.0","original_bytes":len(raw),"mobile_probe_bytes":dst.stat().st_size,"reduction_percent":round(100*(1-dst.stat().st_size/len(raw)),1),"texture_limit":1024,"textures":texture_report,"joints":max(len(s["joints"]) for s in g["skins"]),"animation":"idle_face","duration_seconds":4,"tracks":["head rotation","facial blend weights"],"production_ready":False,"notes":"Test facial idle only, not full-body animation or Android benchmark. Source clothing unchanged."}
(dst.parent/"mobile-preparation.json").write_text(json.dumps(report,indent=2))
assert report["mobile_probe_bytes"]<report["original_bytes"] and report["joints"]==392
print("CARTOON_MOBILE_PREP_PASS",json.dumps({k:v for k,v in report.items() if k!="textures"}),flush=True)
