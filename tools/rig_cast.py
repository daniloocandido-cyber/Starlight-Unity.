"""Starlight 3.17: automatic humanoid rig + animations for the Hunyuan3D cast (runs in Blender).
blender -b --python-exit-code 1 --python tools/rig_cast.py -- SRC.glb DST.glb NAME
Adds a 17-bone skeleton fitted to the A-pose mesh, distance-based skin weights,
and three clips: idle (relaxed arms + breathing), wave, cheer. Renders QA stills."""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import rig_landmarks as RL

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, name = argv[0], argv[1], argv[2]
QA = "/tmp/starlight-renders"
os.makedirs(QA, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in scene.objects if o.type == "MESH"]
for o in scene.objects:
    o.select_set(False)
for o in meshes:
    o.select_set(True)
    if o.parent:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = obj.data
nv = len(me.vertices)
V = np.empty(nv * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
# feet on the floor
V[:, 2] -= V[:, 2].min()
me.vertices.foreach_set("co", V.ravel()); me.update()

# --- per-vertex texture colour (for telling long hair apart from sleeves)
colors = None
try:
    mat = obj.material_slots[0].material
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    link = bsdf.inputs["Base Color"].links[0]
    img = link.from_node.image
    w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    vuv = np.zeros((nv, 2), np.float32); vuv[li] = uv
    colors = px[np.clip((vuv[:, 1] % 1 * (h - 1)).astype(int), 0, h - 1), np.clip((vuv[:, 0] % 1 * (w - 1)).astype(int), 0, w - 1), :3]
except Exception as e:
    print("colour sampling skipped:", e, flush=True)

L = RL.find(V)
hair = RL.hair_mask(V, L, colors) if colors is not None else None
print("RIG_LANDMARKS", name, {k: (round(float(v), 3) if np.isscalar(v) else [round(float(c), 3) for c in v]) for k, v in L.items()}, flush=True)
print("HAIR_BELOW_CHIN", 0 if hair is None else int(hair.sum()), flush=True)

# --- armature
arm_data = bpy.data.armatures.new(name + "_rig")
arm = bpy.data.objects.new(name + "_rig", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
for o in scene.objects:
    o.select_set(False)
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for bname, hk, tk, parent in RL.BONES:
    b = arm_data.edit_bones.new(bname)
    b.head = Vector(L[hk]); b.tail = Vector(L[tk])
    if (b.tail - b.head).length < 1e-4:
        b.tail = b.head + Vector((0, 0, 0.02))
    if parent:
        b.parent = arm_data.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")

# --- weights
names, idx, top = RL.weights(V, L, hair)
for bname in names:
    obj.vertex_groups.new(name=bname)
q = np.round(top * 64) / 64
for bi, bname in enumerate(names):
    vg = obj.vertex_groups[bname]
    for k in range(4):
        sel = idx[:, k] == bi
        if not sel.any():
            continue
        ws = q[sel, k]
        verts = np.nonzero(sel)[0]
        for wv in np.unique(ws):
            if wv <= 0:
                continue
            vg.add(verts[ws == wv].tolist(), float(wv), "ADD")
obj.parent = arm
mod = obj.modifiers.new("Armature", "ARMATURE"); mod.object = arm

# --- animation helpers
def qworld(pb, axis, deg):
    B = pb.bone.matrix_local.to_3x3()
    R = Matrix.Rotation(math.radians(deg), 3, axis)
    return (B.inverted() @ R @ B).to_quaternion()

def apply_pose(pose, lift=0.0):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    for bname, rots in pose.items():
        pb = arm.pose.bones[bname]
        qq = pb.rotation_quaternion.copy()
        for axis, deg in rots:
            qq = qworld(pb, axis, deg) @ qq
        pb.rotation_quaternion = qq
    if lift:
        hips = arm.pose.bones["hips"]
        hips.location = hips.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, lift))

def key(frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("location", frame=frame)

H = L["H"]
aL, aR = L["arm_angle_L"], L["arm_angle_R"]
relax = 13.0

def arms(l_from_vertical, r_from_vertical, l_fore=8.0, r_fore=8.0, fwd=0.0):
    """Arm angles measured from hanging straight down; +Y rotation lowers the left arm."""
    return {
        "upper_arm.L": [("Y", aL - l_from_vertical), ("X", -fwd)],
        "upper_arm.R": [("Y", -(aR - r_from_vertical)), ("X", -fwd)],
        "forearm.L": [("X", -l_fore)],
        "forearm.R": [("X", -r_fore)],
    }

def idle_pose(t):
    p = arms(relax + 1.5 * math.sin(t), relax + 1.5 * math.sin(t + 0.6))
    p["chest"] = [("X", 1.2 * math.sin(t))]
    p["neck"] = [("X", 0.8 * math.sin(t + 1.0))]
    p["head"] = [("Z", 4.0 * math.sin(t * 0.5)), ("X", 1.0 * math.sin(t))]
    p["hips"] = [("Y", 1.0 * math.sin(t * 0.5))]
    return p

ANIMS = {}
ANIMS["idle"] = [(f, idle_pose(f / 96 * 2 * math.pi), 0.0) for f in (0, 24, 48, 72, 96)]

def wave_pose(osc):
    p = idle_pose(0)
    # character's right hand (x < 0): +Y raises it outwards
    p["upper_arm.R"] = [("Y", 118 - aR), ("X", -18)]
    p["forearm.R"] = [("Y", 28 + osc), ("X", -10)]
    p["hand.R"] = [("Y", osc * 0.6)]
    p["head"] = [("Z", -6), ("X", -2)]
    p["chest"] = [("Y", 2)]
    return p

ANIMS["wave"] = [(0, idle_pose(0), 0.0), (14, wave_pose(0), 0.0), (22, wave_pose(18), 0.0), (30, wave_pose(-18), 0.0),
                 (38, wave_pose(18), 0.0), (46, wave_pose(-18), 0.0), (54, wave_pose(0), 0.0), (70, idle_pose(0), 0.0)]

def cheer_pose(up):
    p = idle_pose(0)
    p["upper_arm.L"] = [("Y", aL - 128 * up)]
    p["upper_arm.R"] = [("Y", -(aR - 128 * up))]
    p["forearm.L"] = [("Y", -20 * up)]
    p["forearm.R"] = [("Y", 20 * up)]
    p["chest"] = [("X", -4 * up)]
    p["head"] = [("X", -6 * up)]
    return p

ANIMS["cheer"] = [(0, idle_pose(0), 0.0), (8, cheer_pose(0.6), 0.0), (14, cheer_pose(1.0), 0.05 * H),
                  (20, cheer_pose(1.0), 0.0), (28, cheer_pose(0.9), 0.02 * H), (40, idle_pose(0), 0.0)]

arm.animation_data_create()
actions = {}
for aname, keys in ANIMS.items():
    act = bpy.data.actions.new(aname)
    act.use_fake_user = True
    arm.animation_data.action = act
    for f, pose, lift in keys:
        apply_pose(pose, lift)
        key(f + 1)
    actions[aname] = act
    arm.animation_data.action = None

# --- QA stills (Cycles, quick)
def qa_render(tag):
    scene.render.filepath = os.path.join(QA, "rig_" + name + "_" + tag + ".png")
    bpy.ops.render.render(write_still=True)

scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.resolution_x = 360; scene.render.resolution_y = 540
scene.render.film_transparent = False
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.68, 0.78, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), 0, math.radians(-30)); scene.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.lens = 50
cam.location = (0, -3.6 * H, 0.55 * H)
cam.rotation_euler = (math.radians(90), 0, 0)
for tag, aname, frame in (("rest", None, 1), ("idle", "idle", 1), ("wave", "wave", 31), ("cheer", "cheer", 15)):
    arm.animation_data.action = actions[aname] if aname else None
    scene.frame_set(frame)
    if aname is None:
        apply_pose({})
    qa_render(tag)
arm.animation_data.action = None
apply_pose({})

# --- each clip as its own NLA track, exported as separate glTF animations
for aname, act in actions.items():
    tr = arm.animation_data.nla_tracks.new(); tr.name = aname
    tr.strips.new(aname, 1, act)
for o in scene.objects:
    o.select_set(o in (arm, obj))
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="JPEG",
                          export_image_quality=90, export_apply=False, export_skins=True,
                          export_animations=True, export_animation_mode="NLA_TRACKS")
print("STARLIGHT_RIG_PASS", name, os.path.getsize(dst), "bones", len(arm_data.bones), "clips", list(actions), flush=True)
