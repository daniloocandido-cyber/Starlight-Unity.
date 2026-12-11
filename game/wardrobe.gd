extends Node3D
# Official stylized cartoon cast, skinned and animated.
var index=0
var actor="rain_trial"
var imported_meshes=[]
var idle_playing=false
var idle_track_count=0
var rig_bones=0
var room_level=0
var auto_spin=true
var yaw=0.0
var target_yaw=0.0
var elapsed=0.0
var avatar: Node3D
var torso: Node3D
var left_arm: Node3D
var right_arm: Node3D
var eyes=[]
var skirt: Node3D
var head: Node3D
var camera: Camera3D
# 3.19: one persistent stage. Models are cached, the camera glides between framings,
# Lia alternates two natural idles and plays gestures; her top is recoloured per outfit.
static var MODEL_CACHE={}
const LIA_SHADER=preload("res://lia.gdshader")
const OUTFIT_TOPS=[Color("#f06a92"),Color("#1f9e7a"),Color("#b3123d")]
const GESTURES=["wave","pose","twirl","look","cheer","hair","clap"]
# 3.29: on the home screen she stands still; only the head and face move.
const CALM_GESTURES=["nails","glance"]
# 3.36: in the story the speaker keeps moving while you read.
const CHAT_GESTURES=["pose","hair","look","clap","glance"]
# Whether each actor's skeleton was seen moving on this device (shown in the diagnostics panel).
static var RIG_STATUS={}
const LOOPS=["idle","idle2","calm"]
var static_model: Node3D
var anim_player: AnimationPlayer
var showcase=false
var base_idle="idle"
var base_since=0.0
var next_gesture_at=0.0
var last_gesture=""
var sway=0.16
var room_root: Node3D
var lia_materials=[]
# 3.30: moving eyes. The irises follow where the head turns (a little further, as eyes lead), make small
# saccades, look at the hand when she checks her nails, and the upper lids follow a downward look.
static var EYE_TEX: Texture2D = null
var lia_skel: Skeleton3D = null
var head_bone=-1
var chest_bone=-1
var gaze=Vector2.ZERO
var gaze_jitter=Vector2.ZERO
var next_saccade=0.0
var gaze_override=null
var blink_value=0.0
var outfit_tween: Tween
var cam_pos=Vector3(0,1.49,5.45)
var cam_look=Vector3(0,1.31,0)
var cam_fov=33.0
var cam_target_pos=Vector3(0,1.49,5.45)
var cam_target_look=Vector3(0,1.31,0)
var cam_target_fov=33.0
var blink_t=-1.0
var next_blink=1.5
# 3.32: runway set for the Desfile (contest); the dressing room hides while it shows.
var stage_env: Environment
var show_root: Node3D
var show_mode=false
var flash_light: OmniLight3D
var show_spots=[]
var chatty=false
var rig_check_at=-1.0
var manual_anim=false

func material(c: String,metal=0.0,rough=0.6) -> StandardMaterial3D:
    var m=StandardMaterial3D.new()
    m.albedo_color=Color(c)
    m.metallic=metal
    m.roughness=rough
    return m

func mesh(parent: Node3D,geo: Mesh,p: Vector3,m: Material) -> MeshInstance3D:
    var n=MeshInstance3D.new()
    n.mesh=geo
    n.material_override=m
    parent.add_child(n)
    n.position=p
    return n

func box(parent: Node3D,p: Vector3,s: Vector3,m: Material) -> MeshInstance3D:
    var b=BoxMesh.new()
    b.size=s
    return mesh(parent,b,p,m)

func oval(parent: Node3D,p: Vector3,s: Vector3,m: Material) -> MeshInstance3D:
    var g=SphereMesh.new()
    g.radius=0.5
    g.height=1.0
    g.radial_segments=24
    g.rings=12
    var n=mesh(parent,g,p,m)
    n.scale=s
    return n

func cylinder(parent: Node3D,p: Vector3,r0: float,r1: float,h: float,m: Material) -> MeshInstance3D:
    var g=CylinderMesh.new()
    g.top_radius=r0
    g.bottom_radius=r1
    g.height=h
    g.radial_segments=40
    return mesh(parent,g,p,m)

func torus(parent: Node3D,p: Vector3,r: float,t: float,m: Material,vertical=false) -> MeshInstance3D:
    var g=TorusMesh.new()
    g.inner_radius=r-t
    g.outer_radius=r+t
    g.rings=48
    g.ring_segments=12
    var n=mesh(parent,g,p,m)
    if vertical:n.rotation_degrees.x=90
    return n

func limb(parent: Node3D,a: Vector3,b: Vector3,r: float,m: Material):
    var n=cylinder(parent,(a+b)*0.5,r*0.78,r,a.distance_to(b),m)
    n.quaternion=Quaternion(Vector3.UP,(b-a).normalized())
    oval(parent,a,Vector3.ONE*r*2.0,m)
    oval(parent,b,Vector3.ONE*r*1.56,m)

func light(p: Vector3,c: String,energy: float,shadows: bool):
    var n=DirectionalLight3D.new()
    n.light_color=Color(c)
    n.light_energy=energy
    n.shadow_enabled=shadows
    if shadows:
        n.directional_shadow_max_distance=9.0
        n.shadow_bias=0.045
        n.shadow_normal_bias=0.6
    add_child(n)
    n.position=p
    n.look_at(Vector3(0,1.2,0))

func _ready():
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("#423047")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("#fff3ec")
    env.ambient_light_energy=0.67
    var sky=Sky.new()
    var pano=PanoramaSkyMaterial.new()
    pano.panorama=load("res://art/studio_env.jpg")
    sky.sky_material=pano
    env.sky=sky
    # 3.10: Mobile renderer look - filmic tonemapping, soft glow and studio reflections.
    env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
    env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    env.tonemap_exposure=1.12
    env.tonemap_white=6.0
    env.glow_enabled=true
    env.glow_intensity=0.45
    env.glow_strength=0.9
    env.glow_bloom=0.04
    env.glow_hdr_threshold=1.1
    env.adjustment_enabled=true
    env.adjustment_saturation=1.08
    env.adjustment_contrast=1.04
    var world=WorldEnvironment.new()
    world.environment=env
    stage_env=env
    add_child(world)
    camera=Camera3D.new()
    camera.position=cam_pos
    camera.fov=cam_fov
    add_child(camera)
    camera.look_at(cam_look)
    camera.current=true
    # Warm key and cool fill define the face and clothing; rim separates hair.
    # Only the key casts shadows to constrain the Android rendering cost.
    light(Vector3(-3,5,4),"#fff0db",0.54,true)
    light(Vector3(4,4,-3),"#ffd2ac",0.48,false)
    light(Vector3(2,2,4),"#e8eeff",0.46,false)
    if actor=="rain_trial" or actor.begins_with("cartoon_"):
        light(Vector3(-2,2,3),"#fff5f0",0.12,false)
    build_room()
    build_avatar()
    entrance()

func entrance():
    if not is_instance_valid(avatar):return
    avatar.scale=Vector3.ONE*0.94
    var t=avatar.create_tween()
    t.tween_property(avatar,"scale",Vector3.ONE,0.48).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)

func build_room():
    room_root=Node3D.new()
    add_child(room_root)
    var cream=material("#755267",0.0,0.83)
    var pale=material("#b395aa",0.0,0.68)
    var trim=material("#d0a465",0.52,0.32)
    var lilac=material("#513657",0.0,0.74)
    var wood=material("#875a4b",0.03,0.62)
    var deep=material("#4c2b4c",0.03,0.72)
    var marble=material("#e3d8cc",0.03,0.45)
    marble.albedo_texture=load("res://art/marble.png")
    box(room_root,Vector3(0,-0.08,0),Vector3(8,0.12,8),wood)
    for x in range(14):
        var board=material("#cba085" if x%3==0 else ("#b88e75" if x%3==1 else "#d2ad94"),0.02,0.70)
        box(room_root,Vector3(-3.58+x*0.55,-0.012,0),Vector3(0.53,0.025,7),board)
    box(room_root,Vector3(0,1.65,-2.04),Vector3(8,3.3,0.19),cream)
    box(room_root,Vector3(0,0.10,-1.90),Vector3(8,0.20,0.12),pale)
    box(room_root,Vector3(0,3.14,-1.90),Vector3(8,0.14,0.12),trim)
    var wall_inset=material("#62435c",0.0,0.78)
    for x in [-2.0,2.0]:
        box(room_root,Vector3(x,1.64,-1.89),Vector3(1.12,2.15,0.08),wall_inset)
        box(room_root,Vector3(x,2.70,-1.82),Vector3(1.12,0.025,0.05),trim)
        box(room_root,Vector3(x,0.58,-1.82),Vector3(1.12,0.025,0.05),trim)
    # Central arched fitting alcove with a decorative inset, not a simulated mirror.
    box(room_root,Vector3(0,1.16,-1.87),Vector3(1.66,2.30,0.13),trim)
    oval(room_root,Vector3(0,2.22,-1.86),Vector3(1.66,1.66,0.16),trim)
    box(room_root,Vector3(0,1.15,-1.75),Vector3(1.51,2.18,0.09),lilac)
    oval(room_root,Vector3(0,2.18,-1.74),Vector3(1.51,1.51,0.10),lilac)
    for x in [-2.62,-1.29,1.29,2.62]:
        box(room_root,Vector3(x,1.61,-1.88),Vector3(0.035,2.9,0.04),trim)
    for x in [-1.98,1.98]:
        box(room_root,Vector3(x,2.75,-1.88),Vector3(1.14,0.04,0.04),trim)
        box(room_root,Vector3(x,0.54,-1.88),Vector3(1.14,0.04,0.04),trim)
    # Clothing rack, hanging garments and a low storage chest.
    for x in [-2.5,-1.20]:
        cylinder(room_root,Vector3(x,1.08,-1.25),0.035,0.05,2.16,trim)
        cylinder(room_root,Vector3(x,.08,-1.25),0.11,0.11,.10,trim)
    limb(room_root,Vector3(-2.5,2.13,-1.25),Vector3(-1.20,2.13,-1.25),0.035,trim)
    var cloth_colors=["#c477a0","#589b9b","#e6bb88","#746695"]
    for j in range(4):
        var x=-2.35+j*.30
        var m=material(cloth_colors[j],0.06,0.58)
        torus(room_root,Vector3(x,2.10,-1.25),.069,.013,trim,true)
        box(room_root,Vector3(x,1.78,-1.25),Vector3(.24,.47,.37),m)
        var g=cylinder(room_root,Vector3(x,1.28,-1.25),.11,.20,.63,m)
        g.scale.z=.68
    # Vanity and practical lights.
    box(room_root,Vector3(2.0,.72,-1.12),Vector3(1.35,.86,.69),pale)
    box(room_root,Vector3(2.0,1.20,-1.12),Vector3(1.49,.12,.82),marble)
    for j in range(3):
        box(room_root,Vector3(2.0,.46+j*.27,-.76),Vector3(1.18,.21,.05),cream)
        box(room_root,Vector3(2.0,.46+j*.27,-.72),Vector3(.31,.035,.04),trim)
    oval(room_root,Vector3(2.0,2.03,-1.60),Vector3(.97,1.27,.13),trim)
    oval(room_root,Vector3(2.0,2.03,-1.51),Vector3(.84,1.13,.08),material("#c8c5d8",.32,.2))
    var bulb=material("#d9c6a4",0.0,.4)
    bulb.emission_enabled=true
    bulb.emission=Color("#fff1cf")
    bulb.emission_energy_multiplier=.15
    for j in range(12):
        var a=TAU*j/12.0
        oval(room_root,Vector3(2.0+cos(a)*.46,2.03+sin(a)*.60,-1.46),Vector3.ONE*.075,bulb)
    cylinder(room_root,Vector3(1.72,1.31,-.91),.10,.12,.16,deep)
    cylinder(room_root,Vector3(2.14,1.35,-1.1),.08,.09,.23,trim)
    var rug=material("#ab527e" if room_level==0 else "#508c86",0.0,.86)
    var r=cylinder(room_root,Vector3(0,.025,.03),1.32,1.32,.045,rug)
    r.scale.z=.80
    var r2=torus(room_root,Vector3(0,.05,.03),1.20,.017,trim)
    r2.scale.z=.80
    var inner_ring=torus(room_root,Vector3(0,.052,.03),1.12,.008,trim)
    inner_ring.scale.z=.80
    if room_level>=1:
        var velvet=material("#8da9a4",0.0,.76)
        oval(room_root,Vector3(-1.90,.39,.24),Vector3(1.05,.43,.76),velvet)
        oval(room_root,Vector3(-2.05,.73,-.02),Vector3(.87,.55,.25),velvet)
        for x in [-2.27,-1.58]:cylinder(room_root,Vector3(x,.12,.23),.045,.05,.24,trim)
        oval(room_root,Vector3(-1.87,.62,.26),Vector3(.34,.35,.17),cream)
    if room_level>=2:
        var leaves=material("#487d66",0.0,.82)
        cylinder(room_root,Vector3(1.65,.23,.20),.24,.18,.45,marble)
        for j in range(9):
            var a=TAU*j/9.0
            var tip=Vector3(1.65+cos(a)*.34,.98+float(j%3)*.17,.20+sin(a)*.34)
            limb(room_root,Vector3(1.65,.43,.20),tip,.014,leaves)
            var leaf=oval(room_root,tip,Vector3(.28,.48,.10),leaves)
            leaf.rotation.z=cos(a)*.7
        cylinder(room_root,Vector3(-.83,2.86,-1.1),.16,.24,.22,trim)
        oval(room_root,Vector3(-.83,2.70,-1.1),Vector3(.29,.20,.29),bulb)

func build_avatar():
    avatar=Node3D.new()
    add_child(avatar)
    var model_name=actor
    assert(model_name in ["rain_trial","cartoon_bianca","cartoon_helena","lia3d","bianca3d","helena3d"])
    if not MODEL_CACHE.has(model_name):
        var path="res://art/characters/"+model_name+".glb"
        var ls=ResourceLoader.load_threaded_get_status(path)
        if ls==ResourceLoader.THREAD_LOAD_IN_PROGRESS or ls==ResourceLoader.THREAD_LOAD_LOADED:
            MODEL_CACHE[model_name]=ResourceLoader.load_threaded_get(path)
        else:MODEL_CACHE[model_name]=load(path)
    var asset=MODEL_CACHE[model_name] as PackedScene
    assert(asset!=null,"Imported fashion character missing: "+model_name)
    if asset==null:return
    var model=asset.instantiate() as Node3D
    avatar.add_child(model)
    imported_meshes=[]
    find_meshes(model)
    if model_name.ends_with("3d"):
        for mi in imported_meshes:mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON
    lia_materials=[]
    if model_name=="lia3d":
        for mi in imported_meshes:
            var src=mi.get_active_material(0)
            if src is StandardMaterial3D and src.albedo_texture!=null:
                var sm=ShaderMaterial.new()
                sm.shader=LIA_SHADER
                sm.set_shader_parameter("albedo_tex",src.albedo_texture)
                if src.normal_enabled and src.normal_texture!=null:
                    sm.set_shader_parameter("normal_tex",src.normal_texture)
                    sm.set_shader_parameter("use_normal",true)
                var et=lia_eye_texture()
                if et!=null:
                    sm.set_shader_parameter("eye_tex",et)
                    sm.set_shader_parameter("eye_layer",1.0)
                mi.material_override=sm
                lia_materials.append(sm)
        set_outfit(index,false)
    elif model_name=="bianca3d" or model_name=="helena3d":
        # 3.36: Bianca and Helena are drawn exactly like Lia (same shader, both faces, no eyes or tint),
        # so the three take the same path on every phone.
        for mi in imported_meshes:
            var src=mi.get_active_material(0)
            if src is StandardMaterial3D and src.albedo_texture!=null:
                var sm=ShaderMaterial.new()
                sm.shader=LIA_SHADER
                sm.set_shader_parameter("albedo_tex",src.albedo_texture)
                sm.set_shader_parameter("eye_layer",0.0)
                sm.set_shader_parameter("top_mix",0.0)
                sm.set_shader_parameter("lid_color",Color("#f1c7ad") if model_name=="bianca3d" else Color("#8b5a43"))
                mi.material_override=sm
    if actor=="rain_trial" or actor.begins_with("cartoon_"):
        for mi in imported_meshes:
            var part=String(mi.name).to_lower()
            if part.contains("eye_cornea") or part.contains("eye_dots"):
                mi.visible=false
    # Outfit palette is local to this instance; preserve shared texture maps and rig.
    if actor=="rain_trial":
        for mi in imported_meshes:
            for surface in range(mi.mesh.get_surface_count()):
                var original=mi.mesh.surface_get_material(surface)
                if original is StandardMaterial3D:
                    var key=String(original.resource_name).to_lower()
                    if key.contains("rain.top") or String(mi.name).to_lower().contains("rain-top"):
                        var chosen=original.duplicate() as StandardMaterial3D
                        chosen.albedo_color=[Color("#dd789b"),Color("#389982"),Color("#b3466c")][clampi(index,0,2)]
                        chosen.roughness=0.82
                        mi.set_surface_override_material(surface,chosen)
                    elif key.contains("rain.scarf") or String(mi.name).to_lower().contains("rain-scarf"):
                        var chosen=original.duplicate() as StandardMaterial3D
                        chosen.albedo_color=[Color("#ead4ac"),Color("#d9ceac"),Color("#e6b7cb")][clampi(index,0,2)]
                        mi.set_surface_override_material(surface,chosen)
    assert(not imported_meshes.is_empty(),"Imported model has no mesh")
    # Fit the imported human to the existing room without modifying its skeleton.
    var bounds=AABB()
    var first=true
    for mi in imported_meshes:
        var local_transform=model.global_transform.affine_inverse()*mi.global_transform
        var box_bounds=local_transform*mi.get_aabb()
        if first:
            bounds=box_bounds
            first=false
        else:bounds=bounds.merge(box_bounds)
    assert(bounds.size.y>0.5,"Invalid character bounds")
    if bounds.size.y>0.5:
        var factor=2.55/bounds.size.y
        var center=bounds.get_center()
        model.scale=Vector3.ONE*factor
        model.position=Vector3(-center.x,-bounds.position.y,-center.z)*factor
    if model_name.ends_with("3d"):
        # 3.18: Lia carries the Miora skeleton and her clips; since 3.34 Bianca and Helena carry them too.
        for node in model.find_children("*","AnimationPlayer",true,false):
            var ap=node as AnimationPlayer
            if ap.has_animation("idle"):
                anim_player=ap
                for loop_name in LOOPS:
                    if ap.has_animation(loop_name):ap.get_animation(loop_name).loop_mode=Animation.LOOP_LINEAR
                ap.animation_finished.connect(_on_clip_finished)
                base_idle="idle"
                ap.play(base_idle)
                base_since=elapsed
                next_gesture_at=elapsed+randf_range(2.0,3.2)
                for sk in model.find_children("*","Skeleton3D",true,false):
                    rig_bones=maxi(rig_bones,sk.get_bone_count())
                    if sk.find_bone("Head")>=0:
                        lia_skel=sk; head_bone=sk.find_bone("Head"); chest_bone=sk.find_bone("Spine02")
                idle_track_count=ap.get_animation("idle").get_track_count()
                idle_playing=true
                manual_anim=false
                rig_check_at=elapsed+1.2
                return
        static_model=model
        idle_playing=true
        return
    for node in model.find_children("*","Skeleton3D",true,false):
        rig_bones=maxi(rig_bones,node.get_bone_count())
    for node in model.find_children("*","AnimationPlayer",true,false):
        for clip in node.get_animation_list():
            if String(clip).to_lower().contains("idle"):
                var anim=node.get_animation(clip)
                idle_track_count=anim.get_track_count()
                anim.loop_mode=Animation.LOOP_LINEAR
                node.play(clip)
                idle_playing=true
                break
        if idle_playing:break
    assert(rig_bones>=40 and idle_playing,"Missing animated skeleton: "+model_name)

# 3.36: a second after an actor appears, her upper arm must have left the rest pose (the arms-out
# pose of the model). If the player did not move the skeleton, it is driven by hand from then on.
func check_rig():
    if lia_skel==null or anim_player==null:return
    var b=lia_skel.find_bone("L_Upperarm")
    if b<0:return
    var pose=lia_skel.get_bone_pose_rotation(b)
    var rest=lia_skel.get_bone_rest(b).basis.get_rotation_quaternion()
    var moved=pose.angle_to(rest)>deg_to_rad(6.0)
    if moved:
        RIG_STATUS[actor]="ok" if not manual_anim else "ok (manual)"
        return
    if manual_anim:
        RIG_STATUS[actor]="parada"
        return
    RIG_STATUS[actor]="reiniciada"
    anim_player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    manual_anim=true
    anim_player.play(base_idle)
    anim_player.advance(0.0)
    rig_check_at=elapsed+1.2

func play_action(clip: String, blend=0.35) -> bool:
    if anim_player==null or not anim_player.has_animation(clip):return false
    anim_player.play(clip,blend)
    last_gesture=clip
    return true

# A different reaction on every tap.
func react() -> String:
    if anim_player==null:return ""
    var options=[]
    for g in (CALM_GESTURES if showcase else GESTURES):
        if g!=last_gesture and anim_player.has_animation(g):options.append(g)
    if options.is_empty():return ""
    var g=options[randi()%options.size()]
    play_action(g,0.25)
    return g

func _on_clip_finished(clip):
    if anim_player==null or clip in LOOPS:return
    # Back to the natural mocap idle (weight shift, breathing, head) between gestures.
    anim_player.play(base_idle,0.45)
    base_since=elapsed
    next_gesture_at=elapsed+(randf_range(6.0,10.0) if showcase else randf_range(3.6,6.4))

# Natural blinking: quick close, short hold, slower open; every 2-5 s, sometimes twice.
func update_blink(delta: float):
    if blink_t<0.0:
        if elapsed<next_blink:return
        blink_t=0.0
    blink_t+=delta
    var v=0.0
    if blink_t<0.07:v=blink_t/0.07
    elif blink_t<0.11:v=1.0
    elif blink_t<0.24:v=1.0-(blink_t-0.11)/0.13
    else:
        blink_t=-1.0
        next_blink=elapsed+(0.16 if randf()<0.18 else randf_range(2.2,5.0))
    set_blink(v)

func set_blink(v: float):
    blink_value=v

# The eye panels need mipmaps (the eyes are small on screen); the imported PNG has none.
func lia_eye_texture() -> Texture2D:
    if EYE_TEX!=null:return EYE_TEX
    var path="res://art/characters/lia3d_eyes.png"
    if not ResourceLoader.exists(path):return null
    var t=load(path) as Texture2D
    if t==null:return null
    var img=t.get_image()
    if img==null:return t
    if img.is_compressed():img.decompress()
    img.generate_mipmaps()
    EYE_TEX=ImageTexture.create_from_image(img)
    return EYE_TEX

# Head turn relative to the chest: x = yaw toward her left (radians), y = pitch up.
func head_turn() -> Vector2:
    if lia_skel==null or head_bone<0 or chest_bone<0:return Vector2.ZERO
    var dh=lia_skel.get_bone_global_pose(head_bone).basis*lia_skel.get_bone_global_rest(head_bone).basis.inverse()
    var dc=lia_skel.get_bone_global_pose(chest_bone).basis*lia_skel.get_bone_global_rest(chest_bone).basis.inverse()
    var f=(dc.inverse()*dh)*Vector3(0,0,1)
    return Vector2(atan2(f.x,f.z),asin(clampf(f.y,-1.0,1.0)))

func update_gaze(delta: float):
    var target=Vector2.ZERO
    if lia_skel!=null and head_bone>=0 and chest_bone>=0:
        var ht=head_turn()
        target=Vector2(clampf(ht.x/deg_to_rad(26.0),-1.0,1.0)*0.2,clampf(ht.y/deg_to_rad(20.0),-1.0,1.0)*0.16)
    var clip=anim_player.current_animation if anim_player!=null else ""
    var hold=0.0
    if clip=="nails":
        var t=anim_player.current_animation_position
        hold=smoothstep(0.55,0.95,t)*(1.0-smoothstep(2.85,3.3,t))
        target+=Vector2(0.0,-0.12)*hold
    if elapsed>=next_saccade:
        next_saccade=elapsed+randf_range(0.7,2.6)
        gaze_jitter=Vector2.ZERO if randf()<0.4 else Vector2(randf_range(-0.07,0.07),randf_range(-0.035,0.03))
    target+=gaze_jitter*(1.0-hold*0.7)
    target=Vector2(clampf(target.x,-0.24,0.24),clampf(target.y,-0.24-0.04*hold,0.14))
    if gaze_override!=null:target=gaze_override
    gaze=gaze.lerp(target,1.0-exp(-delta*20.0))
    # the upper lid follows a downward look (below 0.4 the lid is still above the opening)
    var down=clampf(-gaze.y/0.2,0.0,1.0)
    var lid=0.0 if down<0.05 else 0.38+0.08*down
    for sm in lia_materials:
        sm.set_shader_parameter("gaze",gaze)
        sm.set_shader_parameter("blink",maxf(blink_value,lid))

func set_actor(name: String):
    if name==actor:return
    actor=name
    anim_player=null
    static_model=null
    lia_skel=null
    head_bone=-1
    chest_bone=-1
    rig_check_at=-1.0
    manual_anim=false
    rig_bones=0
    idle_playing=false
    if is_instance_valid(avatar):
        remove_child(avatar)
        avatar.queue_free()
    build_avatar()
    avatar.rotation.y=yaw
    entrance()

func set_outfit(i: int, animated=true):
    index=clampi(i,0,2)
    if lia_materials.is_empty():return
    var target_color=OUTFIT_TOPS[index]
    var target_mix=0.0 if index==0 else 1.0
    if outfit_tween is Tween and outfit_tween.is_valid():outfit_tween.kill()
    if not animated:
        for sm in lia_materials:
            sm.set_shader_parameter("top_color",target_color)
            sm.set_shader_parameter("top_mix",target_mix)
        return
    var from_color=lia_materials[0].get_shader_parameter("top_color")
    var from_mix=float(lia_materials[0].get_shader_parameter("top_mix"))
    if target_mix>0.0 and from_mix<0.5:from_color=target_color
    outfit_tween=create_tween()
    outfit_tween.tween_method(_outfit_step.bind(from_color,target_color,from_mix,target_mix),0.0,1.0,0.55).set_trans(Tween.TRANS_SINE)

func _outfit_step(v: float, from_color: Color, target_color: Color, from_mix: float, target_mix: float):
    for sm in lia_materials:
        sm.set_shader_parameter("top_color",from_color.lerp(target_color,v))
        sm.set_shader_parameter("top_mix",lerpf(from_mix,target_mix,v))

func set_room(level: int):
    if level==room_level and is_instance_valid(room_root):return
    room_level=level
    if is_instance_valid(room_root):
        remove_child(room_root)
        room_root.queue_free()
    build_room()
    room_root.visible=not show_mode

func glow_material(c: String,energy: float) -> StandardMaterial3D:
    var m=material(c,0.0,0.4)
    m.emission_enabled=true
    m.emission=Color(c)
    m.emission_energy_multiplier=energy
    return m

func build_show():
    show_root=Node3D.new()
    add_child(show_root)
    box(show_root,Vector3(0,-0.08,0),Vector3(14,0.12,14),material("#1b0d22",0.2,0.3))
    # Glossy runway toward the audience, edged with pink light.
    box(show_root,Vector3(0,-0.005,2.2),Vector3(1.8,0.05,8.0),material("#3b1d46",0.45,0.14))
    var neon=glow_material("#ff5fa2",2.4)
    for x in [-0.92,0.92]:box(show_root,Vector3(x,0.03,2.2),Vector3(0.04,0.03,8.0),neon)
    box(show_root,Vector3(0,2.4,-2.2),Vector3(14,5.0,0.2),material("#25102c",0.0,0.82))
    # An arch of bulbs frames her; violet light columns line the back wall.
    var bulb=glow_material("#ffd9a0",2.6)
    var gold=material("#d0a465",0.55,0.3)
    for j in range(19):
        var a=PI*j/18.0
        oval(show_root,Vector3(cos(a)*1.35,1.9+sin(a)*1.35,-2.05),Vector3.ONE*0.1,bulb)
    for k in range(7):
        for x in [-1.35,1.35]:oval(show_root,Vector3(x,0.22+k*0.27,-2.05),Vector3.ONE*0.1,bulb)
    torus(show_root,Vector3(0,1.9,-2.09),1.35,0.035,gold,true)
    var strip=glow_material("#a77bff",1.7)
    for x in [-4.2,-3.3,-2.4,2.4,3.3,4.2]:box(show_root,Vector3(x,2.3,-2.07),Vector3(0.07,4.2,0.05),strip)
    # Two follow spots from the gallery; a white flash light for the photographers.
    for sx in [-2.8,2.8]:
        var spot=SpotLight3D.new()
        spot.light_color=Color("#ffe8cf") if sx<0 else Color("#ffc6e8")
        spot.light_energy=5.5
        spot.spot_range=14.0
        spot.spot_angle=17.0
        show_root.add_child(spot)
        spot.position=Vector3(sx,5.2,3.4)
        spot.look_at(Vector3(0,1.25,0))
        show_spots.append(spot)
    flash_light=OmniLight3D.new()
    flash_light.light_color=Color("#f3f6ff")
    flash_light.light_energy=0.0
    flash_light.omni_range=10.0
    show_root.add_child(flash_light)
    flash_light.position=Vector3(0,1.6,3.4)

func set_show(on: bool):
    if on==show_mode:return
    show_mode=on
    if on and not is_instance_valid(show_root):build_show()
    if is_instance_valid(show_root):show_root.visible=on
    if is_instance_valid(room_root):room_root.visible=not on
    if stage_env:
        stage_env.background_color=Color("#150a1a") if on else Color("#423047")
        stage_env.ambient_light_energy=0.52 if on else 0.67

# A photographer's flash from the audience lights her for a split second.
func camera_flash(x: float):
    if not show_mode or not is_instance_valid(flash_light):return
    flash_light.position=Vector3(x,1.5,3.6)
    var t=flash_light.create_tween()
    t.tween_property(flash_light,"light_energy",4.0,0.03)
    t.tween_property(flash_light,"light_energy",0.0,0.2)

# Places the character between two rows of the view (fractions from the top), looking level.
func frame(view: Vector2, head_frac: float, feet_frac: float, center_frac=0.5, fov=30.0, snap=false):
    var t=tan(deg_to_rad(fov)*0.5)
    var span=2.62/maxf(0.2,feet_frac-head_frac)
    var d=span/(2.0*t)
    var cy=(feet_frac-0.5)*span
    var aspect=view.x/maxf(1.0,view.y)
    var cx=-(center_frac-0.5)*span*aspect
    cam_target_pos=Vector3(cx,cy,d)
    cam_target_look=Vector3(cx,cy,0)
    cam_target_fov=fov
    if snap:
        cam_pos=cam_target_pos
        cam_look=cam_target_look
        cam_fov=cam_target_fov
        if camera:
            camera.position=cam_pos
            camera.fov=cam_fov
            camera.look_at(cam_look)

func find_meshes(n: Node):
    if n is MeshInstance3D:
        imported_meshes.append(n)
    for child in n.get_children():find_meshes(child)

func spin(delta: float):
    target_yaw=clampf(target_yaw+delta,-1.1,1.1)

func _process(delta: float):
    elapsed+=delta
    if not is_instance_valid(avatar):return
    # 3.26: no idle turning of the whole body: turning the model spun her feet on the floor (sliding).
    if auto_spin:target_yaw=.10
    yaw=lerpf(yaw,target_yaw,minf(1.0,delta*5))
    avatar.rotation.y=yaw
    if camera and (cam_pos.distance_squared_to(cam_target_pos)>1e-7 or absf(cam_fov-cam_target_fov)>0.001):
        var k=1.0-exp(-delta*6.0)
        cam_pos=cam_pos.lerp(cam_target_pos,k)
        cam_look=cam_look.lerp(cam_target_look,k)
        cam_fov=lerpf(cam_fov,cam_target_fov,k)
        camera.position=cam_pos
        camera.fov=cam_fov
        camera.look_at(cam_look)
    if not lia_materials.is_empty():
        update_blink(delta)
        update_gaze(delta)
    if anim_player!=null and anim_player.current_animation==base_idle:
        var want_calm=showcase and anim_player.has_animation("calm")
        if want_calm!=(base_idle=="calm"):
            base_idle="calm" if want_calm else "idle"
            anim_player.play(base_idle,0.8)
            base_since=elapsed
            next_gesture_at=elapsed+randf_range(4.0,6.0)
        elif showcase and elapsed>=next_gesture_at:
            # Home screen: she stands still; now and then she glances away or looks at her nails.
            var options=[]
            for g in CALM_GESTURES:
                if g!=last_gesture and anim_player.has_animation(g):options.append(g)
            if not options.is_empty():play_action(options[randi()%options.size()],0.6)
            next_gesture_at=elapsed+30.0
        elif chatty and not showcase and elapsed>=next_gesture_at:
            var options=[]
            for g in CHAT_GESTURES:
                if g!=last_gesture and anim_player.has_animation(g):options.append(g)
            if not options.is_empty():play_action(options[randi()%options.size()],0.45)
            next_gesture_at=elapsed+randf_range(5.0,7.0)
        elif not showcase and elapsed-base_since>7.5 and anim_player.has_animation("idle2"):
            base_idle="idle2" if base_idle=="idle" else "idle"
            anim_player.play(base_idle,0.9)
            base_since=elapsed
    if anim_player!=null and rig_check_at>0.0 and elapsed>=rig_check_at:
        rig_check_at=-1.0
        check_rig()
    if manual_anim and anim_player!=null:anim_player.advance(delta)
    if is_instance_valid(static_model):
        # Procedural idle for the sculpted cast: breathing and a gentle weight shift.
        var base=static_model.get_meta("base_scale",static_model.scale)
        if not static_model.has_meta("base_scale"):static_model.set_meta("base_scale",base)
        static_model.scale=Vector3(base.x*(1.0-0.004*sin(elapsed*1.7)),base.y*(1.0+0.007*sin(elapsed*1.7)),base.z)
        static_model.rotation.z=0.014*sin(elapsed*0.8)
    # Imported AnimationPlayer drives the weighted human; no vertex-warp fake breathing.
