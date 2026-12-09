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
# 3.12: painted Meshy cast (static sculpt, procedural idle)
const CAST_SHADER=preload("res://cast.gdshader")
const OUTFIT_TOPS=[Color("#f06a92"),Color("#1f9e7a"),Color("#b3123d")]
var static_model: Node3D
var anim_player: AnimationPlayer
var showcase=false
var showcase_step=0
var idle_since=0.0
const SHOWCASE=["wave","twirl","cheer","clap"]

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
    add_child(world)
    camera=Camera3D.new()
    camera.position=Vector3(0,1.49,5.45)
    camera.fov=33
    add_child(camera)
    camera.look_at(Vector3(0,1.31,0))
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
    avatar.scale=Vector3.ONE*0.94
    var t=avatar.create_tween()
    t.tween_property(avatar,"scale",Vector3.ONE,0.48).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)

func build_room():
    var cream=material("#755267",0.0,0.83)
    var pale=material("#b395aa",0.0,0.68)
    var trim=material("#d0a465",0.52,0.32)
    var lilac=material("#513657",0.0,0.74)
    var wood=material("#875a4b",0.03,0.62)
    var deep=material("#4c2b4c",0.03,0.72)
    var marble=material("#e3d8cc",0.03,0.45)
    marble.albedo_texture=load("res://art/marble.png")
    box(self,Vector3(0,-0.08,0),Vector3(8,0.12,8),wood)
    for x in range(14):
        var board=material("#cba085" if x%3==0 else ("#b88e75" if x%3==1 else "#d2ad94"),0.02,0.70)
        box(self,Vector3(-3.58+x*0.55,-0.012,0),Vector3(0.53,0.025,7),board)
    box(self,Vector3(0,1.65,-2.04),Vector3(8,3.3,0.19),cream)
    box(self,Vector3(0,0.10,-1.90),Vector3(8,0.20,0.12),pale)
    box(self,Vector3(0,3.14,-1.90),Vector3(8,0.14,0.12),trim)
    var wall_inset=material("#62435c",0.0,0.78)
    for x in [-2.0,2.0]:
        box(self,Vector3(x,1.64,-1.89),Vector3(1.12,2.15,0.08),wall_inset)
        box(self,Vector3(x,2.70,-1.82),Vector3(1.12,0.025,0.05),trim)
        box(self,Vector3(x,0.58,-1.82),Vector3(1.12,0.025,0.05),trim)
    # Central arched fitting alcove with a decorative inset, not a simulated mirror.
    box(self,Vector3(0,1.16,-1.87),Vector3(1.66,2.30,0.13),trim)
    oval(self,Vector3(0,2.22,-1.86),Vector3(1.66,1.66,0.16),trim)
    box(self,Vector3(0,1.15,-1.75),Vector3(1.51,2.18,0.09),lilac)
    oval(self,Vector3(0,2.18,-1.74),Vector3(1.51,1.51,0.10),lilac)
    for x in [-2.62,-1.29,1.29,2.62]:
        box(self,Vector3(x,1.61,-1.88),Vector3(0.035,2.9,0.04),trim)
    for x in [-1.98,1.98]:
        box(self,Vector3(x,2.75,-1.88),Vector3(1.14,0.04,0.04),trim)
        box(self,Vector3(x,0.54,-1.88),Vector3(1.14,0.04,0.04),trim)
    # Clothing rack, hanging garments and a low storage chest.
    for x in [-2.5,-1.20]:
        cylinder(self,Vector3(x,1.08,-1.25),0.035,0.05,2.16,trim)
        cylinder(self,Vector3(x,.08,-1.25),0.11,0.11,.10,trim)
    limb(self,Vector3(-2.5,2.13,-1.25),Vector3(-1.20,2.13,-1.25),0.035,trim)
    var cloth_colors=["#c477a0","#589b9b","#e6bb88","#746695"]
    for j in range(4):
        var x=-2.35+j*.30
        var m=material(cloth_colors[j],0.06,0.58)
        torus(self,Vector3(x,2.10,-1.25),.069,.013,trim,true)
        box(self,Vector3(x,1.78,-1.25),Vector3(.24,.47,.37),m)
        var g=cylinder(self,Vector3(x,1.28,-1.25),.11,.20,.63,m)
        g.scale.z=.68
    # Vanity and practical lights.
    box(self,Vector3(2.0,.72,-1.12),Vector3(1.35,.86,.69),pale)
    box(self,Vector3(2.0,1.20,-1.12),Vector3(1.49,.12,.82),marble)
    for j in range(3):
        box(self,Vector3(2.0,.46+j*.27,-.76),Vector3(1.18,.21,.05),cream)
        box(self,Vector3(2.0,.46+j*.27,-.72),Vector3(.31,.035,.04),trim)
    oval(self,Vector3(2.0,2.03,-1.60),Vector3(.97,1.27,.13),trim)
    oval(self,Vector3(2.0,2.03,-1.51),Vector3(.84,1.13,.08),material("#c8c5d8",.32,.2))
    var bulb=material("#d9c6a4",0.0,.4)
    bulb.emission_enabled=true
    bulb.emission=Color("#fff1cf")
    bulb.emission_energy_multiplier=.15
    for j in range(12):
        var a=TAU*j/12.0
        oval(self,Vector3(2.0+cos(a)*.46,2.03+sin(a)*.60,-1.46),Vector3.ONE*.075,bulb)
    cylinder(self,Vector3(1.72,1.31,-.91),.10,.12,.16,deep)
    cylinder(self,Vector3(2.14,1.35,-1.1),.08,.09,.23,trim)
    var rug=material("#ab527e" if room_level==0 else "#508c86",0.0,.86)
    var r=cylinder(self,Vector3(0,.025,.03),1.32,1.32,.045,rug)
    r.scale.z=.80
    var r2=torus(self,Vector3(0,.05,.03),1.20,.017,trim)
    r2.scale.z=.80
    var inner_ring=torus(self,Vector3(0,.052,.03),1.12,.008,trim)
    inner_ring.scale.z=.80
    if room_level>=1:
        var velvet=material("#8da9a4",0.0,.76)
        oval(self,Vector3(-1.90,.39,.24),Vector3(1.05,.43,.76),velvet)
        oval(self,Vector3(-2.05,.73,-.02),Vector3(.87,.55,.25),velvet)
        for x in [-2.27,-1.58]:cylinder(self,Vector3(x,.12,.23),.045,.05,.24,trim)
        oval(self,Vector3(-1.87,.62,.26),Vector3(.34,.35,.17),cream)
    if room_level>=2:
        var leaves=material("#487d66",0.0,.82)
        cylinder(self,Vector3(1.65,.23,.20),.24,.18,.45,marble)
        for j in range(9):
            var a=TAU*j/9.0
            var tip=Vector3(1.65+cos(a)*.34,.98+float(j%3)*.17,.20+sin(a)*.34)
            limb(self,Vector3(1.65,.43,.20),tip,.014,leaves)
            var leaf=oval(self,tip,Vector3(.28,.48,.10),leaves)
            leaf.rotation.z=cos(a)*.7
        cylinder(self,Vector3(-.83,2.86,-1.1),.16,.24,.22,trim)
        oval(self,Vector3(-.83,2.70,-1.1),Vector3(.29,.20,.29),bulb)

func build_avatar():
    avatar=Node3D.new()
    add_child(avatar)
    var model_name=actor
    assert(model_name in ["rain_trial","cartoon_bianca","cartoon_helena","lia3d","bianca3d","helena3d"])
    var asset=load("res://art/characters/"+model_name+".glb") as PackedScene
    assert(asset!=null,"Imported fashion character missing: "+model_name)
    if asset==null:return
    var model=asset.instantiate() as Node3D
    avatar.add_child(model)
    imported_meshes=[]
    find_meshes(model)
    if model_name.ends_with("3d"):
        for mi in imported_meshes:mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON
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
        # 3.18: Lia carries the Miora skeleton and her clips; Bianca and Helena stay static.
        for node in model.find_children("*","AnimationPlayer",true,false):
            var ap=node as AnimationPlayer
            if ap.has_animation("idle"):
                anim_player=ap
                ap.get_animation("idle").loop_mode=Animation.LOOP_LINEAR
                ap.animation_finished.connect(_on_clip_finished)
                ap.play("idle")
                for sk in model.find_children("*","Skeleton3D",true,false):rig_bones=maxi(rig_bones,sk.get_bone_count())
                idle_track_count=ap.get_animation("idle").get_track_count()
                idle_playing=true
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

func play_action(clip: String):
    if anim_player==null or not anim_player.has_animation(clip):return
    anim_player.play(clip,0.3)

func _on_clip_finished(_clip):
    if anim_player==null:return
    # Back to the natural mocap idle (weight shift, breathing, head) between gestures.
    anim_player.play("idle",0.4)
    idle_since=elapsed

func find_meshes(n: Node):
    if n is MeshInstance3D:
        imported_meshes.append(n)
    for child in n.get_children():find_meshes(child)

func spin(delta: float):
    target_yaw=clampf(target_yaw+delta,-1.1,1.1)

func _process(delta: float):
    elapsed+=delta
    if not is_instance_valid(avatar):return
    if auto_spin:target_yaw=.13+.16*sin(elapsed*.46)
    yaw=lerpf(yaw,target_yaw,minf(1.0,delta*5))
    avatar.rotation.y=yaw
    if showcase and anim_player!=null and anim_player.current_animation=="idle" and elapsed-idle_since>4.5:
        # Home screen: natural idle, then a gesture every few seconds so she never looks frozen.
        anim_player.play(SHOWCASE[showcase_step%SHOWCASE.size()],0.4)
        showcase_step+=1
        idle_since=elapsed
    if is_instance_valid(static_model):
        # Procedural idle for the sculpted cast: breathing and a gentle weight shift.
        var base=static_model.get_meta("base_scale",static_model.scale)
        if not static_model.has_meta("base_scale"):static_model.set_meta("base_scale",base)
        static_model.scale=Vector3(base.x*(1.0-0.004*sin(elapsed*1.7)),base.y*(1.0+0.007*sin(elapsed*1.7)),base.z)
        static_model.rotation.z=0.014*sin(elapsed*0.8)
    # Imported AnimationPlayer drives the weighted human; no vertex-warp fake breathing.
