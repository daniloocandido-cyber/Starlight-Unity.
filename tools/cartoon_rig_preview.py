"""Evaluate an already-licensed Blender cartoon rig. Do not integrate into the APK."""
import bpy, sys, json, math, struct, traceback
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
report={"source":"Rain Rig (CC) Blender Foundation | studio.blender.org",
        "license":"CC-BY-4.0","blender":bpy.app.version_string,
        "production_ready":False,"notes":["Original cartoon rig. No embedded scripts executed.","No new clothes or gameplay animation yet."]}
def save():
    (out/"inspection.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
if not rigs:raise RuntimeError("No rig in source file")
rig=max(rigs,key=lambda o:len(o.data.bones))
shapes={b.custom_shape.name for o in rigs for b in o.pose.bones if b.custom_shape}
def belongs(o):
    if any(m.type=="ARMATURE" and m.object==rig for m in o.modifiers):return True
    p=o.parent
    while p:
        if p==rig:return True
        p=p.parent
    return False
meshes=[o for o in scene.objects if o.type=="MESH" and not o.hide_render and o.name not in shapes and belongs(o)]
if not meshes:raise RuntimeError("No character render meshes identified")
report["rig"]={"name":rig.name,"bones":len(rig.data.bones),"deform_bones":sum(b.use_deform for b in rig.data.bones)}
report["meshes"]=[{"name":o.name,"vertices":len(o.data.vertices),"shape_keys":len(o.data.shape_keys.key_blocks)-1 if o.data.shape_keys else 0,"materials":[m.name for m in o.data.materials if m],"armature_modifier":any(m.type=="ARMATURE" for m in o.modifiers)} for o in meshes]
save()
# Keep exactly the character meshes and dependencies visible to the renderer.
# Exclude unrelated set geometry, reference cameras and rig-control meshes.
for o in scene.objects:
    if o.type in {"MESH","CURVE","SURFACE","FONT","META","VOLUME"} and o not in meshes:
        o.hide_render=True
    if o.type=="LIGHT":o.hide_render=True
for o in meshes:o.hide_render=False
scene.frame_set(scene.frame_start)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
pts=[]
for o in meshes:
    eo=o.evaluated_get(dg)
    pts.extend(eo.matrix_world@Vector(v) for v in eo.bound_box)
lo=Vector([min(p[i] for p in pts) for i in range(3)])
hi=Vector([max(p[i] for p in pts) for i in range(3)])
size=hi-lo;center=(lo+hi)/2;h=size.z
if not math.isfinite(h) or h<.05:raise RuntimeError("Invalid character height")
report["bounds"]={"min":list(lo),"max":list(hi)}
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=48
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.035
# The official Blender build has OIDN; use CPU denoising for clean actual previews.
scene.cycles.use_denoising=True
scene.render.film_transparent=False
scene.world=bpy.data.worlds.new("Starlight neutral preview")
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value=(.30,.25,.34,1)
bg.inputs[1].default_value=.55
def aim(o,target):
    o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler()
def light(name,rel,energy,color):
    d=bpy.data.lights.new(name,"AREA");d.energy=energy*h*h;d.shape="DISK";d.size=1.5*h;d.color=color
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o)
    o.location=center+Vector(rel)*h;aim(o,center)
light("Preview key",(-1.5,-2,1.7),95,(1,.90,.82))
light("Preview fill",(1.5,-1,.6),48,(.84,.92,1))
light("Preview rim",(1,1.5,1.8),120,(1,.83,.70))
light("Back fill",(-1,1.8,.5),40,(.9,.85,1))
cam_data=bpy.data.cameras.new("Preview camera")
cam=bpy.data.objects.new("Preview camera",cam_data);scene.collection.objects.link(cam)
scene.camera=cam;cam_data.type="ORTHO"
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
scene.render.resolution_percentage=100
def render(name,target,direction,ortho,w,hpx):
    cam.location=target+Vector(direction)*h*4
    aim(cam,target);cam_data.ortho_scale=ortho*h
    scene.render.resolution_x=w;scene.render.resolution_y=hpx
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
    assert (out/(name+".png")).stat().st_size>1024
# Blender human assets usually face -Y; render both directions to avoid hiding a mismatch.
render("front",center,(.10,-1,.03),1.18,512,768)
render("reverse",center,(.10,1,.03),1.18,512,768)
head=Vector((center.x,center.y,lo.z+.88*h))
render("face",head,(.10,-1,.015),.37,512,512)
report["renders"]=["front.png","reverse.png","face.png"];save()
# The first export is a technical probe, not an assertion that the film rig,
# complex UDIM skin materials or corrective drivers work in the mobile engine.
try:
    # Source was saved in pose mode; select_all cannot run in that context.
    # Use the actual window/view layer and explicit data API selections.
    window=bpy.context.window
    if window is not None:
        window.scene=scene
    layer=scene.view_layers[0] if window is None else window.view_layer
    if rig.name not in layer.objects:
        raise RuntimeError("Rig is excluded from active view layer")
    rig.hide_viewport=False
    rig.hide_set(False,view_layer=layer)
    rig.select_set(True,view_layer=layer)
    layer.objects.active=rig
    with bpy.context.temp_override(scene=scene,view_layer=layer,active_object=rig,object=rig,selected_objects=[rig],selected_editable_objects=[rig]):
        if rig.mode!="OBJECT":
            if not bpy.ops.object.mode_set.poll():raise RuntimeError("Cannot exit saved rig mode: "+rig.mode)
            bpy.ops.object.mode_set(mode="OBJECT")
    for o in layer.objects:
        o.select_set(False,view_layer=layer)
    selected=[]
    for o in meshes+[rig]:
        if o.name not in layer.objects:raise RuntimeError("Mesh is excluded: "+o.name)
        o.hide_viewport=False
        o.hide_set(False,view_layer=layer)
        o.select_set(True,view_layer=layer)
        selected.append(o)
    layer.objects.active=rig
    layer.update()
    p=out/"Rain-evaluation.glb"
    options=dict(filepath=str(p),export_format="GLB",use_selection=True,
                 export_animations=False,export_skins=True,export_morph=True,
                 export_morph_normal=False,export_def_bones=True,
                 export_influence_nb=4,export_all_influences=False,
                 export_apply=False,export_yup=True,export_jpeg_quality=85,
                 export_copyright="Rain Rig (CC) Blender Foundation | studio.blender.org; CC-BY-4.0")
    with bpy.context.temp_override(scene=scene,view_layer=layer,active_object=rig,object=rig,selected_objects=selected,selected_editable_objects=selected):
        bpy.ops.export_scene.gltf(**options)
    raw=p.read_bytes()
    magic,version,length=struct.unpack_from("<4sII",raw)
    n,typ=struct.unpack_from("<II",raw,12)
    assert magic==b"glTF" and version==2 and length==len(raw) and typ==0x4e4f534a
    g=json.loads(raw[20:20+n])
    joints=max((len(s.get("joints",[])) for s in g.get("skins",[])),default=0)
    weighted=sum("JOINTS_0" in q.get("attributes",{}) and "WEIGHTS_0" in q.get("attributes",{}) for m in g.get("meshes",[]) for q in m.get("primitives",[]))
    tri=sum(g["accessors"][q["indices"]]["count"]//3 if "indices" in q else g["accessors"][q["attributes"]["POSITION"]]["count"]//3 for m in g.get("meshes",[]) for q in m.get("primitives",[]) if q.get("mode",4)==4)
    report["export"]={"bytes":len(raw),"joints":joints,"weighted_primitives":weighted,"triangles":tri,"images":len(g.get("images",[])),"animations":len(g.get("animations",[])),"valid_weighted_glb":joints>0 and weighted>0,"within_trial_budget":len(raw)<30*1024*1024 and tri<130000}
    if not report["export"]["valid_weighted_glb"]:
        report["notes"].append("Export did not preserve a usable weighted skeleton.")
except Exception as e:
    report["export"]={"error":str(e)}
    traceback.print_exc()
save()
if not report.get("export",{}).get("valid_weighted_glb",False):
    raise RuntimeError("Export did not produce a valid weighted GLB; see inspection.json")
print("CARTOON_WEIGHTED_EXPORT_PASS",flush=True)
