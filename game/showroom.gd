extends Node3D
# Mesh-based showroom with real PBR materials, shadows, a turntable and studio lights.
var item_root: Node3D
var index=0
var yaw=0.0
var auto_spin=true
var entrance: Tween
var time_elapsed=0.0

func _ready():
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("#392638")
    var studio_sky=Sky.new()
    var panorama=PanoramaSkyMaterial.new()
    panorama.panorama=load("res://art/studio_env.jpg")
    studio_sky.sky_material=panorama
    env.sky=studio_sky
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("#f0dbe0")
    env.ambient_light_energy=0.40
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
    var camera=Camera3D.new()
    camera.position=Vector3(0,1.92,4.85)
    camera.fov=34
    add_child(camera)
    camera.look_at(Vector3(0,0.83,0))
    camera.current=true
    light(Vector3(-3,5,4),Color("#fff0d5"),0.92,true)
    light(Vector3(4,3,-3),Color("#ffd3b2"),0.74,false)
    light(Vector3(2,3,5),Color("#e0e8ff"),0.28,false)
    var floor_mesh=PlaneMesh.new()
    floor_mesh.size=Vector2(24,24)
    var floor_mat=mat(Color("#ac9b99"),0.10,0.53)
    floor_mat.albedo_texture=load("res://art/marble.png")
    floor_mat.uv1_scale=Vector3(7,7,1)
    mesh_at(self,floor_mesh,Vector3(0,-0.025,0),floor_mat)
    var brass=mat(Color("#d7ab68"),0.78,0.22)
    var velvet=mat(Color("#2d1c31"),0.05,0.82)
    var inset=mat(Color("#473047"),0.08,0.70)
    # Architectural studio wall and metal inlays behind the turntable.
    box(self,Vector3(0,2.0,-2.45),Vector3(9.0,4.0,0.18),velvet)
    for x in [-2.55,0.0,2.55]:
        box(self,Vector3(x,1.78,-2.31),Vector3(2.32,3.05,0.12),inset)
        for side in [-1.0,1.0]:
            box(self,Vector3(x+side*1.10,1.78,-2.23),Vector3(0.035,3.05,0.035),brass)
        box(self,Vector3(x,3.28,-2.23),Vector3(2.24,0.035,0.035),brass)
        for j in range(9):
            var rib_x=x-0.98+float(j)*0.245
            var rib=box(self,Vector3(rib_x,1.78,-2.20),Vector3(0.065,2.96,0.08),velvet)
            rib.rotation_degrees.y=12
    for side in [-1.0,1.0]:
        var column_x=side*1.65
        cylinder(self,Vector3(column_x,1.44,-1.35),0.12,0.16,2.88,velvet)
        cylinder(self,Vector3(column_x,0.11,-1.35),0.24,0.24,0.22,brass)
        cylinder(self,Vector3(column_x,2.81,-1.35),0.20,0.20,0.13,brass)
    cylinder(self,Vector3(0,0.09,0),1.20,1.20,0.18,mat(Color("#833b58"),0.12,0.31))
    cylinder(self,Vector3(0,0.045,0),1.22,1.22,0.022,brass)
    cylinder(self,Vector3(0,0.196,0),1.20,1.20,0.035,mat(Color("#e4bc70"),0.72,0.19))
    var stone=mat(Color("#ece1d2"),0.08,0.39)
    stone.albedo_texture=load("res://art/marble.png")
    cylinder(self,Vector3(0,0.24,0),1.13,1.13,0.07,stone)
    for j in range(48):
        var a=TAU*j/48.0
        var n=box(self,Vector3(cos(a)*1.205,0.12,sin(a)*1.205),Vector3(0.028,0.105,0.028),brass)
        n.rotation.y=-a
    item_root=Node3D.new()
    add_child(item_root)
    item_root.position.y=0.28
    yaw=0.33
    set_item(index)

func mat(c: Color,metal: float,rough: float) -> StandardMaterial3D:
    var m=StandardMaterial3D.new()
    m.albedo_color=c
    m.metallic=metal
    m.roughness=rough
    return m

func light(p: Vector3,c: Color,energy: float,shadows: bool):
    var l=DirectionalLight3D.new()
    l.light_color=c
    l.light_energy=energy
    l.shadow_enabled=shadows
    add_child(l)
    l.position=p
    l.look_at(Vector3(0,0.6,0))

func mesh_at(parent: Node3D,m: Mesh,p: Vector3,material: Material) -> MeshInstance3D:
    var n=MeshInstance3D.new()
    n.mesh=m
    n.material_override=material
    parent.add_child(n)
    n.position=p
    return n

func cylinder(parent: Node3D,p: Vector3,rt: float,rb: float,h: float,m: Material) -> MeshInstance3D:
    var c=CylinderMesh.new()
    c.top_radius=rt
    c.bottom_radius=rb
    c.height=h
    c.radial_segments=64
    return mesh_at(parent,c,p,m)

func box(parent: Node3D,p: Vector3,s: Vector3,m: Material) -> MeshInstance3D:
    var b=BoxMesh.new()
    b.size=s
    return mesh_at(parent,b,p,m)

func oval(parent: Node3D,p: Vector3,s: Vector3,m: Material,faceted=false) -> MeshInstance3D:
    var b=SphereMesh.new()
    b.radius=0.5
    b.height=1.0
    b.radial_segments=8 if faceted else 48
    b.rings=5 if faceted else 24
    var n=mesh_at(parent,b,p,m)
    n.scale=s
    return n

func ring(parent: Node3D,p: Vector3,r: float,t: float,m: Material) -> MeshInstance3D:
    var mesh=TorusMesh.new()
    mesh.inner_radius=r-t
    mesh.outer_radius=r+t
    mesh.rings=64
    mesh.ring_segments=24
    var n=mesh_at(parent,mesh,p,m)
    n.rotation_degrees.x=90
    return n

func rounded_body(parent: Node3D,p: Vector3,s: Vector3,power: float,m: Material):
    # Superellipsoid geometry, not a flat card or raymarch image.
    var st=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var nu=64
    var nv=32
    for iy in range(nv):
        for ix in range(nu):
            var corners=[Vector2(ix,iy),Vector2(ix+1,iy),Vector2(ix,iy+1),
                         Vector2(ix+1,iy),Vector2(ix+1,iy+1),Vector2(ix,iy+1)]
            for c in corners:
                var a=c.x/nu*TAU
                var b=-PI/2.0+c.y/nv*PI
                var cb=cos(b)
                var x=sign(cos(a))*pow(abs(cos(a)),power)*pow(abs(cb),power)
                var z=sign(sin(a))*pow(abs(sin(a)),power)*pow(abs(cb),power)
                var y=sign(sin(b))*pow(abs(sin(b)),power)
                st.set_uv(Vector2(c.x/nu,c.y/nv))
                st.add_vertex(Vector3(x*s.x/2,y*s.y/2,z*s.z/2))
    st.generate_normals()
    return mesh_at(parent,st.commit(),p,m)

func set_item(value: int):
    index=clampi(value,0,2)
    if not is_instance_valid(item_root):return
    for n in item_root.get_children():
        item_root.remove_child(n)
        n.queue_free()
    var gold=mat(Color("#dcb46a"),0.8,0.20)
    var rose=mat(Color("#ab3d69"),0.45,0.18)
    var cream=mat(Color("#f7e5cc"),0.1,0.52)
    if index==0:
        rounded_body(item_root,Vector3(0,0.56,0),Vector3(1.05,1.10,0.64),0.42,rose)
        rounded_body(item_root,Vector3(0,0.11,0),Vector3(1.02,0.19,0.62),0.48,mat(Color("#c27f91"),0.26,0.22))
        for side in [-1.0,1.0]:
            for j in range(4):
                box(item_root,Vector3(side*(0.34+0.041*j),0.59,0.32-0.018*j),Vector3(0.018,0.74-0.09*j,0.015),gold)
        cylinder(item_root,Vector3(0,1.13,0),0.18,0.19,0.20,gold)
        cylinder(item_root,Vector3(0,1.37,0),0.25,0.25,0.29,gold)
        for j in range(13):
            var a=TAU*j/13.0
            cylinder(item_root,Vector3(cos(a)*0.248,1.37,sin(a)*0.248),0.018,0.018,0.25,cream)
        box(item_root,Vector3(0,0.59,0.319),Vector3(0.66,0.36,0.012),gold)
        box(item_root,Vector3(0,0.59,0.33),Vector3(0.60,0.30,0.012),cream)
        var title=Label3D.new()
        title.text="AURORA"
        title.font_size=50
        title.pixel_size=0.0015
        title.modulate=Color("#73334b")
        title.outline_size=0
        title.position=Vector3(0,0.61,0.343)
        item_root.add_child(title)
        for j in range(5):
            oval(item_root,Vector3(-0.2+j*0.1,0.49,0.345),Vector3(0.036,0.036,0.025),gold)
    elif index==1:
        ring(item_root,Vector3(0,0.64,0),0.56,0.078,gold)
        cylinder(item_root,Vector3(0,1.22,0),0.20,0.25,0.14,gold)
        var gem=mat(Color("#97d9e9"),0.42,0.08)
        var g=oval(item_root,Vector3(0,1.43,0),Vector3(0.62,0.44,0.60),gem,true)
        g.rotation_degrees.y=22.5
        for j in range(6):
            var a=TAU*j/6.0
            var prong=cylinder(item_root,Vector3(cos(a)*0.23,1.36,sin(a)*0.23),0.032,0.044,0.26,gold)
            prong.rotation_degrees.z=-cos(a)*13
        for j in range(-3,4):
            var a=PI/2.0+j*0.16
            oval(item_root,Vector3(cos(a)*0.56,0.64+sin(a)*0.56,0.07),Vector3(0.105,0.105,0.12),gem,true)
    else:
        var leather=mat(Color("#842a47"),0.05,0.46)
        var trim=mat(Color("#bd5771"),0.12,0.35)
        rounded_body(item_root,Vector3(0,0.48,0),Vector3(1.46,0.92,0.62),0.37,leather)
        rounded_body(item_root,Vector3(0,0.77,0.25),Vector3(1.43,0.38,0.20),0.42,trim)
        var handle=ring(item_root,Vector3(0,1.02,0),0.37,0.045,gold)
        handle.scale=Vector3(1.22,1.0,0.9)
        box(item_root,Vector3(0,0.55,0.37),Vector3(0.22,0.17,0.055),gold)
        box(item_root,Vector3(0,0.55,0.404),Vector3(0.09,0.066,0.015),trim)
        for j in range(-5,6):
            oval(item_root,Vector3(j*0.11,0.19,0.28),Vector3(0.035,0.035,0.026),gold)
        for x in [-0.48,0.48]:
            oval(item_root,Vector3(x,0.95,0),Vector3(0.13,0.10,0.12),gold)
        # Fine sewn seams and metal feet break up the simple silhouette.
        for j in range(12):
            var x=-0.59+j*0.107
            box(item_root,Vector3(x,0.24,0.315),Vector3(0.05,0.016,0.015),cream)
        for x in [-0.48,0.48]:
            for z in [-0.20,0.20]:
                cylinder(item_root,Vector3(x,0.01,z),0.065,0.075,0.07,gold)
    if entrance and entrance.is_valid():entrance.kill()
    item_root.scale=Vector3.ONE*0.83
    item_root.position.y=0.22
    entrance=item_root.create_tween().set_parallel(true)
    entrance.tween_property(item_root,"scale",Vector3.ONE,0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
    entrance.tween_property(item_root,"position:y",0.28,0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)

func spin(delta: float):
    yaw+=delta

func _process(delta: float):
    time_elapsed+=delta
    if auto_spin:yaw+=delta*0.23
    if is_instance_valid(item_root):item_root.rotation.y=yaw
