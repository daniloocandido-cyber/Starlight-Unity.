"""Starlight 3.16: make the Hunyuan3D cast models mobile-ready inside Blender.
blender -b --python-exit-code 1 --python tools/optimize_cast.py -- SRC.glb DST.glb TARGET_TRIS
Decimates (keeps UVs and textures), limits textures to 2048 px, exports GLB with JPEG images."""
import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, target = argv[0], argv[1], int(argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
ratio = min(1.0, target / max(1, tris))
print("SOURCE_TRIS", tris, "RATIO", round(ratio, 4), flush=True)
for o in meshes:
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    if ratio < 1.0:
        m = o.modifiers.new("Decimate", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.ratio = ratio
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=m.name)
    for p in o.data.polygons:
        p.use_smooth = True
for img in bpy.data.images:
    w, h = img.size
    limit = 2048
    if max(w, h) > limit:
        img.scale(limit, limit)
        print("TEXTURE", img.name, (w, h), "->", tuple(img.size), flush=True)
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            # Stylised characters read best fully dielectric; keep the roughness map.
            if not n.inputs["Metallic"].is_linked:
                n.inputs["Metallic"].default_value = 0.0
after = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_image_format="JPEG",
                          export_image_quality=90, export_apply=True)
print("STARLIGHT_CAST_OPTIMIZED", os.path.basename(dst), after, os.path.getsize(dst), flush=True)
