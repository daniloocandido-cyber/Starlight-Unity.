"""Starlight 3.11 - realistic merge icons built as real Blender meshes.

Replaces the flat SDF raymarch icons with modelled props (bevels, subdivision,
PBR materials, glass, metal, fabric sheen) rendered in Cycles with denoising.
Run: blender -b --python-exit-code 1 --python tools/blender_icons.py
Writes /tmp/starlight-renders/<name>.png, picked up by tools/finish_icons.py.
"""
import bpy, math, random
from pathlib import Path
from mathutils import Vector

RAW = Path("/tmp/starlight-renders")
RAW.mkdir(exist_ok=True)
random.seed(7)


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 160
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    try:
        s.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    s.cycles.max_bounces = 8
    s.cycles.transmission_bounces = 8
    s.render.resolution_x = 512
    s.render.resolution_y = 512
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    s.view_settings.exposure = 0.25
    w = bpy.data.worlds.new("Studio")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    # Soft vertical gradient world gives glossy objects a studio reflection.
    tex = nt.nodes.new("ShaderNodeTexGradient")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeMapping")
    sep.inputs["Rotation"].default_value = (0, math.radians(90), 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (1.0, 0.86, 0.92, 1)
    ramp.color_ramp.elements[1].color = (0.55, 0.62, 0.9, 1)
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.55
    return s


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def lights(target_z):
    s = bpy.context.scene
    def area(name, loc, energy, size, color):
        d = bpy.data.lights.new(name, "AREA")
        d.energy = energy; d.size = size; d.color = color; d.shape = "DISK"
        o = bpy.data.objects.new(name, d); s.collection.objects.link(o)
        o.location = loc; aim(o, (0, 0, target_z))
    area("Key", (-3.2, -3.8, 4.6), 520, 3.2, (1.0, 0.92, 0.84))
    area("Fill", (3.6, -2.4, 2.4), 230, 3.6, (0.82, 0.9, 1.0))
    area("Rim", (1.8, 3.6, 3.8), 650, 2.2, (1.0, 0.85, 0.92))
    area("Top", (0, 0.4, 5.5), 160, 4.0, (1, 1, 1))


def camera(target, dist=6.0, height=3.2, lens=55, side=1.9):
    s = bpy.context.scene
    d = bpy.data.cameras.new("Cam"); d.lens = lens
    o = bpy.data.objects.new("Cam", d); s.collection.objects.link(o)
    o.location = (side, -dist, height); aim(o, target); s.camera = o
    return o


def frame_and_render(name, objs):
    """Fit the camera so the prop fills the frame, then render."""
    s = bpy.context.scene
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (lo + hi) / 2
    radius = (hi - lo).length / 2
    lights(center.z)
    cam = camera(center)
    # Distance so the bounding sphere fits the 55 mm field of view with a small margin.
    fov = 2 * math.atan(36 / (2 * cam.data.lens))
    dist = radius / math.sin(fov / 2) * 1.02
    direction = (Vector((1.9, -6.0, 3.2)) - Vector((0, 0, 0))).normalized()
    cam.location = center + direction * dist
    aim(cam, center)
    s.render.filepath = str(RAW / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    p = RAW / (name + ".png")
    if not p.is_file() or p.stat().st_size < 2048:
        raise RuntimeError("Missing render " + name)
    print("ICON_RENDERED", name, p.stat().st_size, flush=True)


# ------------------------------------------------------------------ materials
def mat(name, color, rough=0.45, metal=0.0, coat=0.0, sheen=0.0, trans=0.0, ior=1.45,
        bump=0.0, bump_scale=40.0, wave=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.05
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Sheen Roughness"].default_value = 0.4
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
        b.inputs["IOR"].default_value = ior
    if bump:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        if wave:
            tex = nt.nodes.new("ShaderNodeTexWave")
            tex.inputs["Scale"].default_value = bump_scale
            tex.inputs["Distortion"].default_value = 1.5
            tex.bands_direction = "Z"
        else:
            tex = nt.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = bump_scale
            tex.inputs["Detail"].default_value = 8
        bn = nt.nodes.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = bump
        nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Fac"], bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


def C(h):
    h = h.lstrip("#")
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


GOLD = lambda: mat("gold", C("e0b25c"), rough=0.22, metal=1.0)
SILVER = lambda: mat("silver", C("d9dde6"), rough=0.12, metal=1.0)


# ------------------------------------------------------------------ geometry helpers
def finish(o, m, bevel=0.0, subdiv=0, smooth=True):
    o.data.materials.append(m)
    if bevel:
        bm = o.modifiers.new("Bevel", "BEVEL"); bm.width = bevel; bm.segments = 4
        bm.limit_method = "ANGLE"
    if subdiv:
        sm = o.modifiers.new("Sub", "SUBSURF"); sm.levels = subdiv; sm.render_levels = subdiv
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def cyl(r, depth, loc, m, verts=64, bevel=0.02, r2=None, rot=(0, 0, 0)):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    return finish(o, m, bevel=bevel)


def box(size, loc, m, bevel=0.04, rot=(0, 0, 0), subdiv=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, m, bevel=bevel, subdiv=subdiv)


def sphere(r, loc, m, scale=(1, 1, 1), seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, m)


def torus(R, r, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=72, minor_segments=24,
                                     location=loc, rotation=rot)
    return finish(bpy.context.object, m)


# ------------------------------------------------------------------ props
def spool():
    wood = mat("wood", C("c08a55"), rough=0.5, bump=0.25, bump_scale=6, wave=True)
    thread = mat("thread", C("d4447f"), rough=0.55, sheen=0.6, bump=0.6, bump_scale=160, wave=True)
    o = [cyl(0.62, 0.18, (0, 0, 0.09), wood), cyl(0.62, 0.18, (0, 0, 1.31), wood),
         cyl(0.47, 1.06, (0, 0, 0.7), thread), cyl(0.15, 0.03, (0, 0, 1.41), mat("hole", C("3a2418"), 0.8))]
    # Loose thread end draping over the front.
    bpy.ops.curve.primitive_bezier_curve_add(location=(0, 0, 0))
    cu = bpy.context.object
    cu.data.bevel_depth = 0.018
    pts = cu.data.splines[0].bezier_points
    pts[0].co = (0.3, -0.38, 0.95); pts[0].handle_left = (0.2, -0.4, 1.0); pts[0].handle_right = (0.45, -0.45, 0.8)
    pts[1].co = (0.72, -0.55, 0.08); pts[1].handle_left = (0.65, -0.6, 0.4); pts[1].handle_right = (0.8, -0.5, -0.1)
    cu.data.materials.append(thread)
    o.append(cu)
    return o


def fabric():
    cols = [("3fa7a0", 0.0), ("f2a7c3", 0.32), ("f6e2c4", 0.64)]
    objs = []
    for i, (c, z) in enumerate(cols):
        m = mat("cloth" + str(i), C(c), rough=0.75, sheen=1.0, bump=0.35, bump_scale=220)
        b = box((1.7, 1.15, 0.28), (0.04 * i, 0, 0.16 + z), m, bevel=0.11, rot=(0, 0, math.radians(-6 + 7 * i)), subdiv=2)
        objs.append(b)
    ribbon = mat("ribbon", C("e0b25c"), rough=0.3, metal=0.6)
    objs.append(box((0.18, 1.22, 1.02), (0.25, 0, 0.5), ribbon, bevel=0.03))
    return objs


def kit():
    shell = mat("kitbox", C("8e5bb5"), rough=0.35, coat=0.6)
    lining = mat("lining", C("f6d5e2"), rough=0.8, sheen=1.0)
    objs = [box((1.9, 1.25, 0.7), (0, 0, 0.35), shell, bevel=0.12, subdiv=1),
            box((1.72, 1.07, 0.1), (0, 0, 0.68), lining, bevel=0.04)]
    lid = box((1.9, 0.16, 1.1), (0, 0.68, 1.2), shell, bevel=0.07, rot=(math.radians(-14), 0, 0), subdiv=1)
    objs.append(lid)
    objs.append(box((0.32, 0.08, 0.2), (0, -0.64, 0.56), GOLD(), bevel=0.03))
    cushion = sphere(0.33, (-0.45, -0.05, 0.86), mat("cushion", C("d63a5b"), rough=0.7, sheen=0.8), scale=(1, 1, 0.62))
    objs.append(cushion)
    pin = SILVER()
    heads = [C("ffd23f"), C("3fb1ff"), C("ffffff"), C("7bdc6a")]
    for i, a in enumerate([0.3, 1.5, 2.8, 4.2]):
        x = -0.45 + 0.16 * math.cos(a); y = -0.05 + 0.16 * math.sin(a)
        objs.append(cyl(0.012, 0.36, (x, y, 1.05), pin, verts=12, bevel=0))
        objs.append(sphere(0.05, (x, y, 1.23), mat("pinhead" + str(i), heads[i], rough=0.15, coat=1.0), seg=24))
    objs.append(torus(0.26, 0.07, (0.42, -0.05, 0.82), mat("tape", C("ffe08a"), rough=0.5)))
    objs.append(cyl(0.3, 0.06, (0.42, -0.05, 0.8), mat("tapeinner", C("ffefc2"), rough=0.6)))
    return objs


def ring():
    g = GOLD()
    gem = mat("gem", C("b8f4ff"), rough=0.0, trans=0.85, ior=1.9)
    objs = [torus(0.62, 0.085, (0, 0, 0.7), g, rot=(math.radians(90), 0, 0))]
    objs.append(cyl(0.2, 0.12, (0, 0, 1.36), g, verts=32))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.33, location=(0, 0, 1.62))
    o = bpy.context.object; o.scale = (1, 1, 0.8); bpy.ops.object.transform_apply(scale=True)
    finish(o, gem, smooth=False)
    objs.append(o)
    for i in range(6):
        a = i * math.tau / 6
        objs.append(cyl(0.03, 0.3, (0.24 * math.cos(a), 0.24 * math.sin(a), 1.5), g, verts=12, bevel=0))
    return objs


def locked():
    card = mat("card", C("c79a63"), rough=0.85, bump=0.15, bump_scale=60)
    tape = mat("tape2", C("e8c587"), rough=0.4)
    objs = [box((1.6, 1.4, 1.25), (0, 0, 0.625), card, bevel=0.05),
            box((0.36, 1.42, 1.27), (0, 0, 0.625), tape, bevel=0.02)]
    body = box((0.5, 0.16, 0.42), (0, -0.82, 0.62), GOLD(), bevel=0.06, subdiv=1)
    objs.append(body)
    objs.append(torus(0.17, 0.045, (0, -0.82, 0.86), SILVER(), rot=(math.radians(90), 0, 0)))
    objs.append(cyl(0.05, 0.06, (0, -0.91, 0.6), mat("keyhole", C("3b2a1a"), 0.6), verts=16, rot=(math.radians(90), 0, 0)))
    return objs


def lipstick():
    g = GOLD()
    red = mat("lip", C("c8143c"), rough=0.18, coat=0.8)
    objs = [cyl(0.36, 0.95, (0, 0, 0.475), mat("case", C("2b1b2a"), rough=0.2, coat=1.0)),
            cyl(0.37, 0.12, (0, 0, 0.98), g), cyl(0.3, 0.45, (0, 0, 1.25), g)]
    bullet = cyl(0.24, 0.62, (0, 0, 1.73), red, bevel=0.06)
    # Classic slanted tip: cut the top with a boolean against a rotated cube.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2.25), rotation=(math.radians(35), 0, 0))
    cutter = bpy.context.object; cutter.scale = (1, 1, 0.6)
    mod = bullet.modifiers.new("cut", "BOOLEAN"); mod.object = cutter; mod.operation = "DIFFERENCE"
    cutter.hide_render = True
    objs.append(bullet)
    cap = cyl(0.37, 0.9, (0.85, 0.2, 0.45), mat("cap", C("2b1b2a"), rough=0.2, coat=1.0))
    objs.append(cap)
    objs.append(cyl(0.38, 0.1, (0.85, 0.2, 0.85), g))
    return objs


def brush():
    handle = mat("handle", C("f08ab2"), rough=0.2, coat=1.0)
    ferrule = mat("ferrule", C("e7c7a6"), rough=0.15, metal=1.0)
    bristle = mat("bristle", C("f3c9b4"), rough=0.7, sheen=1.0, bump=0.4, bump_scale=300)
    tip = mat("brushtip", C("b9736a"), rough=0.7, sheen=1.0)
    # Build the brush upright, then tilt the whole assembly through one parent.
    parts = [cyl(0.11, 1.4, (0, 0, 0.7), handle, r2=0.16, bevel=0.03),
             cyl(0.17, 0.42, (0, 0, 1.6), ferrule, r2=0.2, bevel=0.02),
             sphere(0.3, (0, 0, 2.05), bristle, scale=(1, 1, 1.45)),
             sphere(0.17, (0, 0, 2.4), tip, scale=(1, 1, 1.2))]
    pivot = bpy.data.objects.new("BrushPivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    for o in parts:
        o.parent = pivot
    pivot.rotation_euler = (0, math.radians(35), 0)
    pivot.location = (-0.7, 0, 0.35)
    puff = sphere(0.42, (0.85, -0.25, 0.12), mat("powder", C("f2b5a0"), rough=0.9), scale=(1, 1, 0.25))
    return parts + [puff]


def compact():
    shell = mat("compactshell", C("f3a6c2"), rough=0.25, metal=0.3, coat=1.0)
    g = GOLD()
    objs = [cyl(0.85, 0.24, (0, 0, 0.12), shell), torus(0.85, 0.035, (0, 0, 0.24), g),
            cyl(0.7, 0.05, (0, 0, 0.25), mat("powder2", C("f1c3a3"), rough=0.95, bump=0.2, bump_scale=80))]
    lid = cyl(0.85, 0.12, (0, 0.72, 0.95), shell, rot=(math.radians(-62), 0, 0))
    objs.append(lid)
    mirror = cyl(0.72, 0.02, (0, 0.66, 0.93), mat("mirror", C("ffffff"), rough=0.02, metal=1.0), rot=(math.radians(-62), 0, 0), bevel=0)
    objs.append(mirror)
    objs.append(torus(0.85, 0.03, (0, 0.72, 0.95), g, rot=(math.radians(-62), 0, 0)))
    objs.append(sphere(0.32, (0.25, -0.2, 0.36), mat("puff", C("ffe6ee"), rough=1.0, sheen=1.0), scale=(1, 1, 0.35)))
    return objs


def polish():
    glass = mat("glass", C("ffffff"), rough=0.02, trans=1.0, ior=1.5)
    liquid = mat("liquid", C("e0205f"), rough=0.1, coat=0.6)
    objs = [box((0.95, 0.95, 1.05), (0, 0, 0.525), glass, bevel=0.16, subdiv=1),
            box((0.8, 0.8, 0.82), (0, 0, 0.47), liquid, bevel=0.12, subdiv=1),
            cyl(0.22, 0.12, (0, 0, 1.1), GOLD()),
            cyl(0.2, 0.95, (0, 0, 1.62), mat("polishcap", C("1d1418"), rough=0.15, coat=1.0))]
    return objs


# ------------------------------------------------------------------ 3.35: the accessories collection
def apply_mods(o):
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)


def make_button(r, depth, m, holes=4):
    """A sewing button: dished face, four holes, rounded rim (booleans applied, then bevelled)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=depth, location=(0, 0, 0))
    body = bpy.context.object
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r * 0.76, depth=depth, location=(0, 0, depth * 0.78))
    cutters = [bpy.context.object]
    for i in range(holes):
        a = math.pi / 4 + i * math.tau / holes
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r * 0.1, depth=depth * 3,
                                            location=(r * 0.25 * math.cos(a), r * 0.25 * math.sin(a), 0))
        cutters.append(bpy.context.object)
    for k, c in enumerate(cutters):
        md = body.modifiers.new("cut%d" % k, "BOOLEAN"); md.object = c; md.operation = "DIFFERENCE"
    apply_mods(body)
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)
    return finish(body, m, bevel=depth * 0.16)


def button():
    pink = mat("button", C("f48fb4"), rough=0.2, coat=1.0)
    cream = mat("button2", C("fff1dc"), rough=0.25, coat=1.0)
    a = make_button(0.8, 0.22, pink)
    a.location = (-0.22, 0.12, 0.11)
    b = make_button(0.5, 0.18, cream)
    b.rotation_euler = (math.radians(70), 0, math.radians(-24))
    b.location = (0.7, -0.45, 0.47)
    # A few stitches of thread through the big button's holes.
    thread = mat("btnthread", C("7b3fa0"), rough=0.6, sheen=0.8)
    t1 = box((0.05, 0.42, 0.04), (-0.22, 0.12, 0.2), thread, bevel=0.015, rot=(0, 0, math.radians(45)))
    t2 = box((0.05, 0.42, 0.04), (-0.22, 0.12, 0.2), thread, bevel=0.015, rot=(0, 0, math.radians(-45)))
    return [a, b, t1, t2]


def pearl():
    # A plump velvet pillow with a big lustrous pearl and two small ones.
    velvet = mat("velvet", C("5b3fa8"), rough=0.85, sheen=1.0, bump=0.2, bump_scale=220)
    nacre = mat("nacre", C("f7efe9"), rough=0.12, coat=1.0, sheen=0.35)
    blush = mat("nacre2", C("f6dde3"), rough=0.12, coat=1.0, sheen=0.35)
    objs = [box((1.5, 1.3, 0.5), (0, 0, 0.27), velvet, bevel=0.2, subdiv=3)]
    for x in (-0.72, 0.72):
        for y in (-0.62, 0.62):
            objs.append(sphere(0.07, (x, y, 0.3), GOLD(), seg=16))
    objs.append(sphere(0.56, (0.05, -0.12, 0.98), nacre, seg=64))
    objs.append(sphere(0.3, (-0.6, 0.28, 0.72), blush, seg=48))
    objs.append(sphere(0.24, (0.62, 0.36, 0.68), nacre, seg=48))
    return objs


def earrings():
    g = GOLD()
    gem = mat("rosegem", C("ff6fa8"), rough=0.0, trans=0.85, ior=1.85)
    objs = []
    for (x, y), tilt in (((-0.42, 0.05), 8), ((0.42, 0.32), -10)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.3, location=(x, y, 0.48))
        o = bpy.context.object; o.scale = (1, 0.78, 1.45); bpy.ops.object.transform_apply(scale=True)
        finish(o, gem, smooth=False); objs.append(o)
        objs.append(cyl(0.1, 0.1, (x, y, 0.95), g, verts=32))
        objs.append(sphere(0.07, (x, y, 1.05), g, seg=24))
        objs.append(torus(0.17, 0.028, (x, y, 1.26), g, rot=(math.radians(90), math.radians(tilt), 0)))
        objs.append(sphere(0.09, (x, y - 0.02, 1.43), mat("studpearl", C("f7efe9"), rough=0.14, coat=1.0), seg=24))
    return objs


def bracelet():
    g = GOLD()
    rose = mat("rosegold", C("e9a48a"), rough=0.2, metal=1.0)
    gem = mat("braceletgem", C("ff7ab8"), rough=0.0, trans=0.8, ior=1.9)
    objs = [torus(0.78, 0.13, (0, 0.15, 0.92), g, rot=(math.radians(90), 0, 0))]
    for i in range(16):
        a = i * math.tau / 16
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.085, location=(0.78 * math.cos(a), 0.15 - 0.12, 0.92 + 0.78 * math.sin(a)))
        o = bpy.context.object; finish(o, gem, smooth=False); objs.append(o)
    objs.append(torus(0.72, 0.06, (0.1, -0.2, 0.06), rose))
    return objs


def watch():
    strap = mat("strap", C("8c2b4a"), rough=0.45, coat=0.4, bump=0.15, bump_scale=90)
    g = GOLD()
    dial = mat("dial", C("fff6ea"), rough=0.35)
    glass = mat("watchglass", C("ffffff"), rough=0.0, trans=1.0, ior=1.5)
    ink = mat("hands", C("2a1a24"), rough=0.3, metal=0.4)
    zc = 0.72
    bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.07, major_segments=72, minor_segments=24,
                                     location=(0, 0, zc), rotation=(0, math.radians(90), 0))
    band = bpy.context.object; band.scale = (1, 1, 3.0); bpy.ops.object.transform_apply(scale=True)
    finish(band, strap)
    objs = [band]
    phi = math.radians(38)
    n = Vector((0, -math.sin(phi), math.cos(phi)))
    base = Vector((0, 0, zc)) + n * (0.62 + 0.07)
    pivot = bpy.data.objects.new("WatchFace", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = base; pivot.rotation_euler = (phi, 0, 0)
    parts = [cyl(0.4, 0.17, (0, 0, 0.085), g, verts=96, bevel=0.03), cyl(0.33, 0.02, (0, 0, 0.175), dial, verts=96, bevel=0),
             cyl(0.335, 0.04, (0, 0, 0.2), glass, verts=96, bevel=0.01),
             cyl(0.05, 0.1, (0.43, 0, 0.09), g, verts=24, rot=(0, math.radians(90), 0), bevel=0.01)]
    for i in range(12):
        a = i * math.tau / 12
        parts.append(box((0.022, 0.055 if i % 3 == 0 else 0.03, 0.01), (0.27 * math.cos(a), 0.27 * math.sin(a), 0.19), g,
                         bevel=0, rot=(0, 0, a + math.pi / 2)))
    parts.append(box((0.03, 0.17, 0.012), (0.05, 0.07, 0.195), ink, bevel=0, rot=(0, 0, math.radians(-35))))
    parts.append(box((0.022, 0.24, 0.012), (-0.08, 0.09, 0.2), ink, bevel=0, rot=(0, 0, math.radians(40))))
    parts.append(cyl(0.03, 0.03, (0, 0, 0.205), g, verts=16, bevel=0))
    for o in parts:
        o.parent = pivot
    return objs + parts


def sunglasses():
    frame = mat("acetate", C("f0679b"), rough=0.18, coat=1.0)
    lens = mat("lens", C("3a1c34"), rough=0.04, coat=1.0, metal=0.35)
    g = GOLD()
    objs = []
    pivot = bpy.data.objects.new("GlassesPivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    zc = 0.5
    for sx in (-1, 1):
        objs.append(cyl(0.36, 0.05, (sx * 0.44, 0, zc), lens, verts=64, rot=(math.radians(90), 0, 0), bevel=0.01))
        objs.append(torus(0.37, 0.055, (sx * 0.44, 0, zc), frame, rot=(math.radians(90), 0, 0)))
        objs.append(sphere(0.045, (sx * 0.8, -0.03, zc + 0.16), g, seg=16))
        arm = box((0.06, 1.25, 0.075), (sx * 0.86, 0.62, zc - 0.12), frame, bevel=0.02, rot=(math.radians(-11), 0, math.radians(sx * 6)))
        objs.append(arm)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.035, major_segments=48, minor_segments=16,
                                     location=(0, 0, zc + 0.12), rotation=(math.radians(90), 0, 0))
    bridge = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, zc + 0.02))
    cut = bpy.context.object; cut.scale = (0.5, 0.5, 0.24); cut.hide_render = True
    md = bridge.modifiers.new("half", "BOOLEAN"); md.object = cut; md.operation = "DIFFERENCE"
    apply_mods(bridge); bpy.data.objects.remove(cut, do_unlink=True)
    objs.append(finish(bridge, frame))
    # Turned a little so both arms show, reaching back.
    for o in objs:
        o.parent = pivot
    pivot.rotation_euler = (0, 0, math.radians(-28))
    return objs


def hat():
    straw = mat("straw", C("e7cc94"), rough=0.75, bump=0.45, bump_scale=140, wave=True)
    satin = mat("satin", C("f0679b"), rough=0.3, sheen=0.6, coat=0.3)
    objs = [cyl(1.22, 0.14, (0, 0, 0.07), straw, verts=128, r2=0.62, bevel=0.03),
            cyl(0.5, 0.56, (0, 0, 0.42), straw, verts=96, r2=0.45, bevel=0.04),
            sphere(0.45, (0, 0, 0.7), straw, scale=(1, 1, 0.33), seg=64),
            cyl(0.52, 0.16, (0, 0, 0.24), satin, verts=96, r2=0.5, bevel=0.01)]
    # A bow at the front: two loops tilted apart, a knot and two tails on the brim.
    bow = bpy.data.objects.new("HatBow", None)
    bpy.context.scene.collection.objects.link(bow)
    parts = []
    for sx in (-1, 1):
        lp = sphere(0.17, (sx * 0.2, 0, 0.05), satin, scale=(1.25, 0.42, 0.72))
        lp.rotation_euler = (0, math.radians(sx * -22), 0)
        parts.append(lp)
        tail = box((0.1, 0.04, 0.3), (sx * 0.1, -0.02, -0.15), satin, bevel=0.02, rot=(0, math.radians(sx * 20), 0))
        parts.append(tail)
    parts.append(sphere(0.08, (0, -0.04, 0.04), satin, seg=24))
    for o in parts:
        o.parent = bow
    bow.location = (0.3, -0.45, 0.26)
    bow.rotation_euler = (0, 0, math.radians(35))
    return objs + parts


def jewelbox():
    shell = mat("jewelshell", C("3fa89c"), rough=0.3, coat=0.8)
    velvet = mat("jewelvelvet", C("d6427a"), rough=0.85, sheen=1.0)
    g = GOLD()
    mirror = mat("jewelmirror", C("ffffff"), rough=0.02, metal=1.0)
    nacre = mat("strandpearl", C("f7efe9"), rough=0.14, coat=1.0, sheen=0.3)
    objs = [box((1.8, 1.2, 0.66), (0, 0, 0.47), shell, bevel=0.1, subdiv=1),
            box((1.86, 1.26, 0.06), (0, 0, 0.8), g, bevel=0.02),
            box((1.6, 1.0, 0.08), (0, 0, 0.8), velvet, bevel=0.03)]
    for x in (-0.75, 0.75):
        for y in (-0.48, 0.48):
            objs.append(sphere(0.12, (x, y, 0.1), g, seg=24))
    lid = box((1.8, 0.14, 1.06), (0, 0.66, 1.33), shell, bevel=0.07, rot=(math.radians(-16), 0, 0), subdiv=1)
    objs.append(lid)
    objs.append(box((1.45, 0.02, 0.78), (0, 0.575, 1.35), mirror, bevel=0, rot=(math.radians(-16), 0, 0)))
    objs.append(sphere(0.08, (0, -0.62, 0.5), g, seg=24))
    # A string of pearls spilling over the front edge, and a ring standing in the velvet.
    for i in range(13):
        t = i / 12
        x = -0.55 + 0.75 * t
        y = -0.1 - 0.52 * math.sin(min(1, t * 1.4) * math.pi / 2)
        z = 0.9 - (0.55 * max(0, t - 0.62) / 0.38 if t > 0.62 else 0)
        objs.append(sphere(0.075, (x, y - (0.04 if t > 0.62 else 0), z), nacre, seg=24))
    objs.append(torus(0.18, 0.035, (0.5, 0.1, 1.02), g, rot=(math.radians(90), 0, math.radians(20))))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.09, location=(0.5, 0.1, 1.24))
    o = bpy.context.object; finish(o, mat("boxgem", C("b8f4ff"), rough=0.0, trans=0.85, ior=1.9), smooth=False); objs.append(o)
    return objs


BUILDERS = {"spool": spool, "fabric": fabric, "kit": kit, "ring": ring, "locked": locked,
            "lipstick": lipstick, "brush": brush, "compact": compact, "polish": polish,
            "button": button, "pearl": pearl, "earrings": earrings, "bracelet": bracelet, "watch": watch,
            "sunglasses": sunglasses, "hat": hat, "jewelbox": jewelbox}
import os
if os.environ.get("ICONS"):
    BUILDERS = {k: v for k, v in BUILDERS.items() if k in os.environ["ICONS"].split(",")}

failed = []
for name, build in BUILDERS.items():
    try:
        reset()
        objs = build()
        frame_and_render(name, [o for o in objs if not o.hide_render])
    except Exception as e:  # keep the previous icon if one prop fails
        failed.append(name)
        print("ICON_FAILED", name, type(e).__name__, e, flush=True)
print("STARLIGHT_BLENDER_ICONS_PASS", len(BUILDERS) - len(failed), "rendered; failed:", failed, flush=True)
