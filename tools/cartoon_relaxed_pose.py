"""Fix the T pose of the already validated Rain mobile sample, retaining its bind skeleton.
The exported film rig has separate root-level upper arm, forearm, and hand
branches, so the arm pose must transform all detached branches, not just
rotate the upper arm. Add actual GLTF translation/rotation tracks to idle_face.
The non-exported Blender cornea shader was an opaque white overlay in Godot;
remove those optional overlay meshes and retain textured eye geometry.
"""
import json, math, struct, sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:3])
raw=src.read_bytes()
assert struct.unpack_from("<4sII",raw)==(b"glTF",2,len(raw))
n,t=struct.unpack_from("<II",raw,12)
assert t==0x4e4f534a
g=json.loads(raw[20:20+n])
bn,bt=struct.unpack_from("<II",raw,20+n)
assert bt==0x004e4942 and len(g["buffers"])==1
buf=bytearray(raw[28+n:28+n+bn])
nodes=g["nodes"]
by_name={node.get("name"):i for i,node in enumerate(nodes)}
rig=nodes[by_name["RIG-rain"]]
assert all(k not in rig for k in ("matrix","rotation","scale","translation")), "Unexpected rig root transform"
anim=next(a for a in g["animations"] if a["name"]=="idle_face")
used={(c["target"]["node"],c["target"]["path"]) for c in anim["channels"]}
def acc(values,typ,count,bounds=None):
    while len(buf)%4:buf.append(0)
    data=struct.pack("<"+"f"*len(values),*values)
    off=len(buf);buf.extend(data)
    vi=len(g["bufferViews"]);g["bufferViews"].append({"buffer":0,"byteOffset":off,"byteLength":len(data)})
    a={"bufferView":vi,"componentType":5126,"count":count,"type":typ}
    if bounds:a.update(min=[bounds[0]],max=[bounds[1]])
    ai=len(g["accessors"]);g["accessors"].append(a);return ai
times=[0.,1.,2.,3.,4.]
ti=acc(times,"SCALAR",len(times),(0,4))
def qmul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    q=[w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z]
    m=math.sqrt(sum(v*v for v in q));return [v/m for v in q]
def add_track(i,path,vals,typ):
    assert (i,path) not in used
    used.add((i,path));ai=acc(vals,typ,len(times));si=len(anim["samplers"])
    anim["samplers"].append({"input":ti,"output":ai,"interpolation":"LINEAR"})
    anim["channels"].append({"sampler":si,"target":{"node":i,"path":path}})
report={}
for side,sign in [("L",-1),("R",1)]:
    anchor=nodes[by_name["DEF-Upperarm1."+side]]["translation"]
    main_names=["DEF-Upperarm1.","DEF-Forearm1.","DEF-Hand.","IK-Arm_Stretch.","CTR-COR-Thumb_2."]
    correctives=["DEF-COR-Upperarm_Bot.","DEF-COR-Upperarm_Top.","DEF-COR-Upperarm_Front."]
    hand_track=[]
    for name in main_names+correctives:
        i=by_name[name+side]
        assert i in rig["children"]
        node=nodes[i]
        p=node["translation"]
        rot=node.get("rotation",[0,0,0,1])
        translations=[];quats=[]
        # 68 degree drop from rest gives a relaxed, not fully vertical arm.
        # Shoulder correctives use a smaller change to avoid collapsing the seam.
        weight=.50 if name in correctives else 1.
        for drop in (68.,69.,68.,67.,68.):
            a=math.radians(sign*drop*weight);c,s=math.cos(a),math.sin(a)
            dx,dy,dz=[p[j]-anchor[j] for j in range(3)]
            posed=[anchor[0]+c*dx-s*dy,anchor[1]+s*dx+c*dy,anchor[2]+dz]
            translations.extend(posed)
            quats.extend(qmul((0,0,math.sin(a*.5),math.cos(a*.5)),rot))
            if name=="DEF-Hand.":hand_track.append(posed)
        add_track(i,"translation",translations,"VEC3")
        add_track(i,"rotation",quats,"VEC4")
    assert hand_track[0][1]<anchor[1]-.30, "Hand must be below shoulder"
    report[side]={"shoulder":anchor,"hand_first":hand_track[0],"hand_drop":round(anchor[1]-hand_track[0][1],3)}
# Keep eye nodes and indices, omit unsupported opaque overlays.
removed=[]
for name in ("GEO-rain-eye_cornea","GEO-rain-eye_dots"):
    node=nodes[by_name[name]]
    assert "mesh" in node
    node.pop("mesh");node.pop("skin",None);node.pop("weights",None)
    removed.append(name)
assert "mesh" in nodes[by_name["GEO-rain-eyes"]]
# Simple fashion palette only; no claim of a newly authored garment.
for material in g["materials"]:
    name=material.get("name","")
    pbr=material.setdefault("pbrMetallicRoughness",{})
    if name=="MAT-rain.top":
        pbr["baseColorFactor"]=[.83,.30,.46,1.]
        pbr["roughnessFactor"]=.76
    if name=="MAT-rain.scarf":
        pbr["baseColorFactor"]=[.79,.49,.39,1.]
        pbr["metallicFactor"]=0.05
    if name=="MAT-rain.jeans":
        pbr["baseColorFactor"]=[.69,.56,.82,1.]
    if name in ("MAT-rain.eyebrows","MAT-rain.eyelashes"):
        pbr["baseColorFactor"]=[.07,.036,.024,1.]
while len(buf)%4:buf.append(0)
g["buffers"][0]["byteLength"]=len(buf)
js=json.dumps(g,separators=(",",":"),ensure_ascii=True).encode()
js+=b" "*((-len(js))%4)
with dst.open("wb") as f:
    f.write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(buf)));f.write(struct.pack("<II",len(js),0x4e4f534a));f.write(js);f.write(struct.pack("<II",len(buf),0x004e4942));f.write(buf)
print("CARTOON_RELAXED_POSE_PASS",json.dumps({"arm_positions":report,"removed_overlay_meshes":removed,"bones":len(g["skins"][0]["joints"]),"clip":anim["name"],"tracks":len(anim["channels"]),"bytes":dst.stat().st_size,"visual_review_pending":True}),flush=True)
