extends Node3D
# Original, stylized 3D fashion mannequin and modular dressing room.
# Rigid articulated parts, procedural fabric surface; no third-party models.
var index=0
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
    add_child(n)
    n.position=p
    n.look_at(Vector3(0,1.2,0))

func _ready():
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("#b8a2ba")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("#fff3ec")
    env.ambient_light_energy=0.48
    var sky=Sky.new()
    var pano=PanoramaSkyMaterial.new()
    pano.panorama=load("res://art/studio_env.jpg")
    sky.sky_material=pano
    env.sky=sky
    var world=WorldEnvironment.new()
    world.environment=env
    add_child(world)
    camera=Camera3D.new()
    camera.position=Vector3(0,1.58,5.35)
    camera.fov=37
    add_child(camera)
    camera.look_at(Vector3(0,1.40,0))
    camera.current=true
    light(Vector3(-3,5,4),"#fff1df",1.05,true)
    light(Vector3(4,4,-3),"#ffd4b8",0.65,false)
    light(Vector3(2,2,4),"#e4e6ff",0.30,false)
    build_room()
    build_avatar()
    avatar.scale=Vector3.ONE*0.94
    var t=avatar.create_tween()
    t.tween_property(avatar,"scale",Vector3.ONE,0.48).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)

func build_room():
    var cream=material("#f3e5d9",0.0,0.86)
    var pale=material("#e5d7e6",0.0,0.78)
    var trim=material("#c9a06a",0.55,0.32)
    var lilac=material("#8c749f",0.0,0.69)
    var wood=material("#ad795c",0.03,0.66)
    var deep=material("#67495f",0.03,0.72)
    var marble=material("#e3d8cc",0.03,0.45)
    marble.albedo_texture=load("res://art/marble.png")
    box(self,Vector3(0,-0.08,0),Vector3(8,0.12,8),wood)
    for x in range(14):
        var board=material("#cba085" if x%3==0 else ("#b88e75" if x%3==1 else "#d2ad94"),0.02,0.70)
        box(self,Vector3(-3.58+x*0.55,-0.012,0),Vector3(0.53,0.025,7),board)
    box(self,Vector3(0,1.65,-2.04),Vector3(8,3.3,0.19),cream)
    box(self,Vector3(0,0.10,-1.90),Vector3(8,0.20,0.12),pale)
    box(self,Vector3(0,3.14,-1.90),Vector3(8,0.14,0.12),trim)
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
    var bulb=material("#fff4de",0.0,.4)
    bulb.emission_enabled=true
    bulb.emission=Color("#fff1cf")
    bulb.emission_energy_multiplier=.35
    for j in range(12):
        var a=TAU*j/12.0
        oval(self,Vector3(2.0+cos(a)*.46,2.03+sin(a)*.60,-1.46),Vector3.ONE*.075,bulb)
    cylinder(self,Vector3(1.72,1.31,-.91),.10,.12,.16,deep)
    cylinder(self,Vector3(2.14,1.35,-1.1),.08,.09,.23,trim)
    var rug=material("#cb99ad" if room_level==0 else "#a9bbb5",0.0,.86)
    var r=cylinder(self,Vector3(0,.025,.03),1.32,1.32,.045,rug)
    r.scale.z=.80
    var r2=torus(self,Vector3(0,.05,.03),1.20,.017,trim)
    r2.scale.z=.80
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

func dress_mesh(parent: Node3D,top: float,bottom: float,waist: float,hem: float,folds: int,m: Material):
    var st=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var segments=64
    var rows=18
    for j in range(rows):
        for i in range(segments):
            var corners=[Vector2(i,j),Vector2(i+1,j),Vector2(i,j+1),Vector2(i+1,j),Vector2(i+1,j+1),Vector2(i,j+1)]
            for c in corners:
                var t=c.y/rows
                var a=c.x/segments*TAU
                var radius=lerpf(waist,hem,pow(t,1.3))
                var wave=cos(a*folds+t*1.5)*(.014+.055*t*t)
                var y=lerpf(top,bottom,t)+sin(a*folds)*.025*t*t
                st.set_uv(Vector2(c.x/segments,t))
                st.add_vertex(Vector3(cos(a)*(radius+wave),y,sin(a)*(radius+wave)*.70))
    st.generate_normals()
    return mesh(parent,st.commit(),Vector3.ZERO,m)

func build_avatar():
    var skin=material("#b77d61",0.0,.70)
    var cheek=material("#c17c70",0.0,.7)
    var hair=material("#392632",0.02,.60)
    var hair_hi=material("#684333",.02,.62)
    var white=material("#fff2e7",0.0,.55)
    var iris=material("#614735",.03,.38)
    var pupil=material("#261e27",0.0,.45)
    var lips=material("#963e51",0.05,.46)
    var gold=material("#dcb16f",.65,.29)
    var colors=["#ca719b","#3b8b82","#a52f54"]
    var silk=material(colors[index],.10,.43)
    silk.cull_mode=BaseMaterial3D.CULL_DISABLED
    var hem_color=material("#e6b674" if index!=1 else "#b0d1c1",.30,.37)
    avatar=Node3D.new()
    add_child(avatar)
    torso=Node3D.new()
    avatar.add_child(torso)
    # Slim fashion mannequin, tailored bodice, layered fabric skirt, articulated arms.
    for side in [-1.0,1.0]:
        var x=side*.14
        limb(avatar,Vector3(x,.29,0),Vector3(x,.81,0),.082,skin)
        limb(avatar,Vector3(x,.81,0),Vector3(x,1.27,0),.11,skin)
        oval(avatar,Vector3(x,.17,.075),Vector3(.20,.20,.37),silk)
        cylinder(avatar,Vector3(x,.10,-.06),.032,.047,.16,gold)
    oval(torso,Vector3(0,1.51,0),Vector3(.49,.68,.33),silk)
    oval(torso,Vector3(0,1.83,0),Vector3(.60,.36,.36),skin)
    oval(torso,Vector3(0,1.72,.025),Vector3(.56,.40,.40),silk)
    cylinder(torso,Vector3(0,1.99,0),.095,.115,.23,skin)
    skirt=Node3D.new()
    torso.add_child(skirt)
    var bottom=.20 if index!=1 else .62
    var hem=.67 if index==0 else (.51 if index==1 else .76)
    dress_mesh(skirt,1.53,bottom,.235,hem,12 if index==2 else 9,silk)
    for j in range(14):
        var a=TAU*j/14.0
        oval(skirt,Vector3(cos(a)*.25,1.52,sin(a)*.175),Vector3.ONE*.036,gold)
        if index==2:
            oval(skirt,Vector3(cos(a)*.47,.65,sin(a)*.34),Vector3.ONE*.032,hem_color)
    for side in [-1.0,1.0]:
        var arm=Node3D.new()
        torso.add_child(arm)
        arm.position=Vector3(side*.27,1.85,0)
        limb(arm,Vector3.ZERO,Vector3(side*.13,-.32,.01),.075,skin)
        limb(arm,Vector3(side*.13,-.32,.01),Vector3(side*.10,-.59,.14),.052,skin)
        oval(arm,Vector3(side*.10,-.63,.15),Vector3(.12,.19,.09),skin)
        torus(arm,Vector3(side*.10,-.57,.14),.063,.012,gold)
        if side<0:left_arm=arm
        else:right_arm=arm
    head=Node3D.new()
    torso.add_child(head)
    head.position=Vector3(0,2.21,.01)
    oval(head,Vector3(0,.055,-.045),Vector3(.50,.65,.47),hair)
    oval(head,Vector3(0,.015,.02),Vector3(.39,.49,.40),skin)
    oval(head,Vector3(0,-.13,.045),Vector3(.31,.25,.32),skin)
    for side in [-1.0,1.0]:
        oval(head,Vector3(side*.192,-.012,.015),Vector3(.075,.12,.086),skin)
        oval(head,Vector3(side*.205,-.08,.035),Vector3.ONE*.045,gold)
        var eye=Node3D.new()
        head.add_child(eye)
        eye.position=Vector3(side*.082,.045,.194)
        oval(eye,Vector3.ZERO,Vector3(.103,.061,.039),white)
        oval(eye,Vector3(0,0,.019),Vector3(.049,.053,.021),iris)
        oval(eye,Vector3(0,0,.030),Vector3(.026,.035,.012),pupil)
        oval(eye,Vector3(-.010,.013,.036),Vector3.ONE*.013,white)
        eyes.append(eye)
        var brow=oval(head,Vector3(side*.087,.106,.195),Vector3(.112,.024,.022),hair)
        brow.rotation.z=side*-.14
        oval(head,Vector3(side*.112,-.05,.177),Vector3(.084,.043,.026),cheek)
        for j in range(5):
            var lock=oval(head,Vector3(side*(.18+float(j%2)*.025),.08-float(j)*.073,-.018),Vector3(.13,.24,.18),hair_hi if j%3==0 else hair)
            lock.rotation.z=side*-.12
    oval(head,Vector3(0,-.028,.211),Vector3(.065,.101,.074),skin)
    oval(head,Vector3(0,-.102,.189),Vector3(.099,.039,.025),lips)
    oval(head,Vector3(-.080,.185,.132),Vector3(.29,.18,.18),hair)
    var bang=oval(head,Vector3(.079,.185,.119),Vector3(.23,.20,.19),hair_hi)
    bang.rotation.z=.47
    oval(head,Vector3(0,.18,-.15),Vector3(.35,.27,.28),hair)
    torus(torso,Vector3(0,1.965,0),.115,.012,gold)
    oval(torso,Vector3(0,1.92,.125),Vector3(.043,.065,.022),gold)

func spin(delta: float):
    target_yaw=clampf(target_yaw+delta,-.85,.85)

func _process(delta: float):
    elapsed+=delta
    if not is_instance_valid(avatar):return
    if auto_spin:target_yaw=.18*sin(elapsed*.36)
    yaw=lerpf(yaw,target_yaw,minf(1.0,delta*5))
    avatar.rotation.y=yaw
    torso.rotation.z=.017*sin(elapsed*1.5)
    torso.position.y=.006*sin(elapsed*2.0)
    left_arm.rotation.z=.09+.06*sin(elapsed*1.25)
    right_arm.rotation.z=-.09-.045*sin(elapsed*1.25+.8)
    head.rotation.y=.10*sin(elapsed*.9)
    head.rotation.z=.024*sin(elapsed*1.1)
    skirt.rotation.y=.018*sin(elapsed*1.8)
    var blink=fposmod(elapsed,4.5)
    var eye_scale=1.0-.92*maxf(0.0,1.0-absf(blink-4.2)/.10)
    for eye in eyes:eye.scale.y=eye_scale
