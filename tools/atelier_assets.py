"""Blender build-time conversion of licensed meshes and icon rendering.
Run inside Blender (background). Mobile receives GLBs and PNGs, not Blender."""
import bpy,math,numpy as np
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path.cwd()
SOURCE=Path("/tmp/starlight-source")
ART=ROOT/"game/art"
CHAR=ART/"characters"
CHAR.mkdir(parents=True,exist_ok=True)
RAW=Path("/tmp/starlight-renders")
RAW.mkdir(exist_ok=True)

def load_model(name,height=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE/(name+".glb")))
    objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    if not objects:raise RuntimeError("No imported mesh: "+name)
    # Apply world transforms without changing the imported UVs and PBR materials.
    matrices={o.name:o.matrix_world.copy() for o in objects}
    for o in objects:
        o.data=o.data.copy()
        o.parent=None
        o.data.transform(matrices[o.name])
        o.matrix_world=Matrix.Identity(4)
    verts=[v.co.copy() for o in objects for v in o.data.vertices]
    lo=Vector(tuple(min(v[i] for v in verts) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in verts) for i in range(3)))
    size=hi-lo
    scale=(height/size.z) if height else 1.82/max(size)
    center=Vector(((lo.x+hi.x)*.5,(lo.y+hi.y)*.5,lo.z))
    for o in objects:
        for v in o.data.vertices:v.co=(v.co-center)*scale
        o.data.update()
        # Smooth imported triangle surfaces, retaining the normal-map detail.
        for p in o.data.polygons:p.use_smooth=True
    return objects,size*scale

def base_texture_images(objects):
    seen=set()
    for o in objects:
        for mat in o.data.materials:
            if not mat or not mat.use_nodes:continue
            for n in mat.node_tree.nodes:
                if n.type=="TEX_IMAGE" and n.image and n.image.colorspace_settings.name in ("sRGB","sRGB (Display)"):
                    if n.image.name not in seen:
                        seen.add(n.image.name)
                        yield n.image

def recolor(objects,color,mode="red"):
    # Select only the saturated red material. Preserve the face, hair, highlights
    # and neutral areas; soft chroma mask avoids hard texture boundaries.
    for im in base_texture_images(objects):
        if not im.has_data:continue
        a=np.empty(len(im.pixels),dtype=np.float32);im.pixels.foreach_get(a)
        a=a.reshape(-1,4)
        r,g,b=a[:,0].copy(),a[:,1].copy(),a[:,2].copy()
        mx=np.maximum(np.maximum(r,g),b);mn=np.minimum(np.minimum(r,g),b)
        sat=(mx-mn)/np.maximum(mx,1e-5)
        if mode=="red":
            mask=np.clip((r-np.maximum(g,b))/.14,0,1)*np.clip((sat-.48)/.23,0,1)*np.clip((.20-np.abs(g-b))/.12,0,1)
            if float(np.mean(mask>.4))<.005:
                mask=np.clip((r-np.maximum(g,b))/.16,0,1)*np.clip((sat-.55)/.22,0,1)
        elif mode=="black":
            mask=np.clip((.27-mx)/.17,0,1)*np.clip((.28-sat)/.22,0,1)
        else:raise ValueError(mode)
        target=np.array(color,dtype=np.float32)[None,:]
        lum=(.2126*r+.7152*g+.0722*b)[:,None]
        shade=np.clip(.40+lum*1.5,.25,1.45)
        new=np.clip(target*shade,0,1)
        a[:,:3]=a[:,:3]*(1-mask[:,None])+new*mask[:,None]
        im.pixels.foreach_set(a.reshape(-1));im.update()
        # Save modified pixels so the glTF exporter embeds the edited texture.
        p=RAW/(im.name.replace("/","_")+"_edited.png")
        im.filepath_raw=str(p);im.file_format="PNG";im.save();im.pack()
        print("Recolored",im.name,"coverage",float(np.mean(mask>.4)),flush=True)

def animate_shapes(objects,height,cloth):
    for o in objects:
        o.shape_key_add(name="Basis")
        breath=o.shape_key_add(name="Breathing")
        sway=o.shape_key_add(name="WeightShift")
        skirt=o.shape_key_add(name="FabricMotion")
        for i,v in enumerate(o.data.vertices):
            x,y,z=v.co
            t=z/height
            chest=math.exp(-((t-.73)/.12)**2)
            breath.data[i].co=Vector((x*(1+.027*chest),y*(1+.045*chest),z+.008*height*chest))
            # Smoothly moving upper torso and head; feet stay planted.
            w=max(0,min(1,(t-.37)/.50))
            sway.data[i].co=Vector((x+.028*height*w,y+.007*height*w,z))
            hem=max(0,min(1,(.62-t)/.50)) if cloth else 0
            skirt.data[i].co=Vector((x+.018*height*hem*math.sin(8*y+4*t),y+.008*height*hem*math.cos(7*x),z))
        for key in (breath,sway,skirt):
            key.slider_min=-1.0;key.slider_max=1.0;key.value=0.0

def export_character(name,source,color=None,cloth=False):
    objects,size=load_model(source,2.55)
    if color is not None:recolor(objects,color)
    animate_shapes(objects,2.55,cloth)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    out=CHAR/(name+".glb")
    bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",use_selection=True,export_morph=True,export_animations=False)
    if not out.exists():raise RuntimeError("Missing character export "+name)
    # Preview cards and headshots use the actual in-game character meshes.
    render_image(name+"_outfit",objects,size,character=True)
    if name in ("lia_0","bianca","helena"):
        render_image(name+"_head",objects,size,headshot=True)
    print("Adapted model:",name,out.stat().st_size,flush=True)

def aim(obj,p):
    obj.rotation_euler=(Vector(p)-obj.location).to_track_quat("-Z","Y").to_euler()

def render_image(name,objects,size,character=False,headshot=False):
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    # Ubuntu Blender 4.0.2 was built without OpenImageDenoiser.
    # More adaptive samples compensate for disabling the unsupported denoiser.
    scene.cycles.device="CPU"
    # 3.11: official Blender build includes OpenImageDenoise; more samples, larger frame.
    scene.cycles.samples=160
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.02
    scene.cycles.adaptive_min_samples=16
    scene.cycles.use_denoising=True
    try:scene.cycles.denoiser="OPENIMAGEDENOISE"
    except Exception:pass
    scene.render.resolution_x=512
    scene.render.resolution_y=512
    scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.world=bpy.data.worlds.new("Atelier studio")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get("Background").inputs[0].default_value=(.65,.67,.74,1)
    scene.world.node_tree.nodes.get("Background").inputs[1].default_value=.45
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.1
    scene.view_settings.gamma=1
    def area(n,p,energy,sz,c):
        data=bpy.data.lights.new(n,type="AREA");data.energy=energy;data.shape="DISK";data.size=sz;data.color=c
        o=bpy.data.objects.new(n,data);scene.collection.objects.link(o);o.location=p;aim(o,(0,0,size.z*.52));return o
    area("Key",(-3,-4,5),410,4,(1,.89,.80))
    area("Fill",(3,-2,3.2),240,3.3,(.83,.91,1))
    area("Rim",(1.5,3.5,4),500,2.7,(1,.86,.76))
    area("Soft top",(-.4,.2,5.2),180,3.5,(1,.96,.91))
    cam_data=bpy.data.cameras.new("Product camera");cam=bpy.data.objects.new("Product camera",cam_data);scene.collection.objects.link(cam)
    cam_data.type="ORTHO";scene.camera=cam
    if headshot:
        target=(0,0,2.25);cam.location=(.24,-6,2.55);cam_data.ortho_scale=.86
    elif character:
        target=(0,0,size.z*.5);cam.location=(.45,-6,size.z*.57);cam_data.ortho_scale=2.85
    else:
        target=(0,0,size.z*.5)
        cam.location=(2.7,-5.5,3.4)
        if name=="necklace":cam.location=(1.3,-3.4,5.5)
        cam_data.ortho_scale=2.50
    aim(cam,target)
    scene.render.filepath=str(RAW/(name+".png"))
    bpy.ops.render.render(write_still=True)
    rendered=RAW/(name+".png")
    if not rendered.is_file() or rendered.stat().st_size<1024:
        raise RuntimeError("Missing or incomplete render: "+name)
    print("Rendered:",name,rendered.stat().st_size,flush=True)

def preview_rigged(name):
    # Preserve the original weighted mesh, armature, clips and materials.
    # Normalize only this Blender preview, never rewrite the runtime GLB.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(CHAR/(name+".glb")))
    objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
    if not objects or not rigs:raise RuntimeError("Rigged mesh missing: "+name)
    for rig in rigs:
        ad=rig.animation_data
        if ad:
            idle=next((a for a in bpy.data.actions if "idle" in a.name.lower()),None)
            if idle:
                for track in ad.nla_tracks:track.mute=True
                ad.action=idle
    bpy.context.scene.frame_set(12)
    bpy.context.view_layer.update()
    # Use the evaluated mesh bounds, including the idle pose.
    depsgraph=bpy.context.evaluated_depsgraph_get()
    pts=[o.evaluated_get(depsgraph).matrix_world@Vector(v) for o in objects for v in o.evaluated_get(depsgraph).bound_box]
    lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
    size=hi-lo
    if size.z<0.5:raise RuntimeError("Invalid humanoid bounds "+name)
    scale=2.55/size.z
    root=bpy.data.objects.new("Preview normalization",None)
    bpy.context.scene.collection.objects.link(root)
    for o in list(bpy.context.scene.objects):
        if o!=root and o.parent is None:
            world=o.matrix_world.copy()
            o.parent=root
            o.matrix_world=world
    root.scale=(scale,scale,scale)
    root.location=-Vector(((lo.x+hi.x)*.5,(lo.y+hi.y)*.5,lo.z))*scale
    bpy.context.view_layer.update()
    render_image(name+"_outfit",objects,size*scale,character=True)
    if name in ("lia_0","bianca","helena"):render_image(name+"_head",objects,size*scale,headshot=True)
    print("RIGGED_PREVIEW",name,flush=True)

for name in ("perfume","bag","bow","dress","heels","necklace","crown","generator"):
    objects,size=load_model(name)
    if name=="bag":recolor(objects,(.30,.055,.11),"black")
    if name=="bow":recolor(objects,(.67,.15,.39))
    render_image(name,objects,size)
print("STARLIGHT_EXTERNAL_ART_PASS",flush=True)
