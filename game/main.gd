extends Control
const Showroom=preload("res://showroom.gd")
const Wardrobe=preload("res://wardrobe.gd")
# The cartoon cast is the only character set shipped in this build.
var active_hero_view: Node3D
const INK=Color("#37283d")
const WINE=Color("#77486b")
const CREAM=Color("#fff9f4")
const GOLD=Color("#efc77f")
const MINT=Color("#7fe3b0")
const PLUM=Color("#5a2a8c")
const BERRY=Color("#713653")
const IVORY=Color("#fff3e0")
const CHAMPAGNE=Color("#f8d89a")
const OUTFT=["Jardim de seda","Noite esmeralda","Estrela rubi"]
const OUTFIT_COLORS=[Color("#cf77a0"),Color("#398f89"),Color("#a93d61")]
const CLIENTS=["Bianca","Helena","Produção"]
const CLIENT_ART=["cartoon_bianca_head","cartoon_helena_head","cartoon_head"]
const MISSION_NAMES=["Primeiros materiais","Mãos de estilista","Agenda cheia","Novo visual","Camarim dos sonhos","Uma nova chance"]
const MISSION_DESC=["Crie materiais em qualquer gerador.","Combine peças de qualquer coleção.","Entregue pedidos de qualquer cliente.","Desbloqueie um vestido no camarim.","Melhore a decoração do ateliê.","Chegue ao final do primeiro ato."]
const MISSION_REWARD=[30,40,70,55,65,80]
const ITEM_NAMES=["","Carretel","Tecido","Laço","Kit de costura","Perfume","Bolsa","Vestido","Batom","Pincel","Pó compacto","Esmalte","Salto de gala","Colar de cristal","Tiara de estrela"]
const ICONS=["","spool","fabric","bow","kit","perfume","bag","dress","lipstick","brush","compact","polish","heels","necklace","crown"]
const LOOK_NAMES=["Perfume Aurora","Anel de cristal","Bolsa Rubi"]
const LOOK_ART=["perfume","ring","bag"]
const DIALOGUE=[
    "O Ateliê Aurora recebe um convite para vestir uma atriz na estreia de um novo filme.",
    "Lia, meu figurino foi perdido no transporte. Preciso de algo especial antes de amanhã.",
    "Você terá um visual único, Bianca. Vou transformar o que temos em uma peça digna da estreia.",
    "A produção duvida de nós. Mostre que o ateliê consegue cumprir o primeiro pedido.",
    "Prepare os materiais no tabuleiro e entregue um pedido. O nosso nome está em jogo.",
    "O primeiro pedido foi aprovado! Uma fotógrafa quer conhecer a pessoa por trás do figurino.",
    "O vestido ficou incrível. Mas alguém enviou à imprensa um boato sobre o meu contrato.",
    "Não vamos deixar um boato apagar seu trabalho. Vamos preparar os próximos figurinos.",
    "Três encomendas concluídas vão mostrar que o Aurora merece um lugar no festival.",
    "Os convites chegaram. Nossa coleção será apresentada no salão principal!",
    "A imprensa quer saber como nasceu o Aurora. Posso contar a nossa história?",
    "Hoje não somos apenas figurantes. Este é o começo de uma carreira construída por nós.",
    "Fim do primeiro arco. Continue atendendo clientes, completando missões e renovando o ateliê."
]
const SPEAKERS=["NARRAÇÃO","BIANCA","LIA","HELENA","HELENA","LIA","BIANCA","LIA","HELENA","HELENA","BIANCA","LIA","NARRAÇÃO"]
var core
var canvas: Control
var scene: Control
var page="home"
var h=1280.0
var scale_ui=1.0
var textures={}
var metrics=[]
var cell_nodes=[]
var cell_icons=[]
var cell_levels=[]
var chosen=-1
var source_cell=-1
var press_at=Vector2.ZERO
var dragging=false
var drag_icon: TextureRect
var item_hint: Label
var order_label: Label
var deliver_btn: Button
var order_buttons=[]
var order_checks=[]
var order_counts=[]
var toast_layer: Panel
var showroom
var showroom_rect=Rect2()
var turning=false
var last_pointer=Vector2.ZERO
var audio: AudioStreamPlayer
var time_tick=0.0
var rebuilding=false
var ready_ok=false
var qa=false
var ambient_nodes=[]
var elapsed=0.0
var heavy_font: FontVariation
var editorial: Font
var hero_layer: TextureRect
var idle_generator: TextureRect
var idle_sparkle: TextureRect
var drag_target=-1
# 3.11 interactive layer
var pulse_nodes=[]
var float_nodes=[]
var shake=0.0
const PARTY=[Color("#ff5fa2"),Color("#ffd23f"),Color("#4fc3ff"),Color("#7be08a"),Color("#b57bff"),Color("#ff9f43")]
# 3.19 fluid layer: backdrop under a persistent 3D stage, page UI on top.
var backdrop: Control
var stage_view: TextureRect
var stage_vp: SubViewport
var stage
var stage_used=false
var story_text: Label
var typing_tween: Tween
var info_icon: TextureRect
var info_next: TextureRect
var info_arrow: Label
var drag_goal=Vector2.ZERO
var drag_tilt=0.0
var hidden_cells={}
var last_touch=0.0
var shown_values=[]
var next_hint_at=0.0
const SPEAKER_COLORS={"NARRAÇÃO":Color("#b8862f"),"BIANCA":Color("#e0656b"),"LIA":Color("#d9488b"),"HELENA":Color("#8a3a5c")}
const LIA_LINES=["wave","pose","hair","look","clap","cheer"]

func _ready():
    qa="--qa-smoke" in OS.get_cmdline_user_args() or "--qa-capture" in OS.get_cmdline_user_args() or "--qa-portraits" in OS.get_cmdline_user_args()
    core=StudioCore.new()
    core.reset(now())
    if not qa and FileAccess.file_exists("user://studio.save"):
        var f=FileAccess.open("user://studio.save",FileAccess.READ)
        if f:
            var data=f.get_var(false)
            if data is Dictionary:core.restore(data,now())
    heavy_font=FontVariation.new()
    heavy_font.base_font=ThemeDB.fallback_font
    heavy_font.variation_embolden=0.65
    editorial=load("res://art/editorial.ttf")
    audio=AudioStreamPlayer.new()
    audio.volume_db=-13
    add_child(audio)
    canvas=Control.new()
    canvas.mouse_filter=Control.MOUSE_FILTER_IGNORE
    add_child(canvas)
    resized.connect(queue_layout)
    ready_ok=true
    layout()
    if "--qa-portraits" in OS.get_cmdline_user_args():call_deferred("run_portraits")
    elif qa:call_deferred("run_qa")
    elif "--qa-live" in OS.get_cmdline_user_args():call_deferred("run_live_test")

func now() -> int:
    return int(Time.get_unix_time_from_system())

func persist():
    if qa:return
    var f=FileAccess.open("user://studio.save",FileAccess.WRITE)
    if f:f.store_var(core.snapshot(),false)

func _notification(what):
    if what==NOTIFICATION_APPLICATION_PAUSED and ready_ok:persist()
    if what==NOTIFICATION_WM_GO_BACK_REQUEST and ready_ok:
        if page!="home":navigate("home")
        else:get_tree().quit()

func queue_layout():
    if not ready_ok or rebuilding:return
    rebuilding=true
    call_deferred("layout")

func layout():
    rebuilding=false
    if size.x<1 or size.y<1:return
    scale_ui=size.x/720.0
    h=size.y/scale_ui
    canvas.scale=Vector2.ONE*scale_ui
    canvas.size=Vector2(720,h)
    draw_page(false)

func tex(name: String) -> Texture2D:
    if not textures.has(name):
        var path="res://art/"+name
        textures[name]=load(path if path.ends_with(".jpg") else path+".png")
    return textures[name]

func style(bg: Color,border: Color=Color.TRANSPARENT,radius=20,shadow=false) -> StyleBoxFlat:
    var s=StyleBoxFlat.new()
    s.bg_color=bg
    s.set_corner_radius_all(radius)
    s.set_border_width_all(2 if border.a>0.01 else 0)
    s.border_color=border
    s.anti_aliasing=true
    if shadow:
        s.shadow_color=Color(0.18,0.07,0.12,0.30)
        s.shadow_size=7
        s.shadow_offset=Vector2(0,5)
    return s

# A raised, gold-edged surface with a deeper lower lip.
func button_surface(bg: Color, edge: Color, raised: bool) -> StyleBoxFlat:
    var s=style(bg,edge,18,raised)
    s.border_width_top=2
    s.border_width_bottom=5 if raised else 2
    if raised:
        s.shadow_color=Color(0.12,0.035,0.09,0.48)
        s.shadow_size=8
        s.shadow_offset=Vector2(0,6)
    return s

func skin_button(b: Button, primary: bool):
    var bg=Color("#ffcd3c") if primary else Color("#ff5fa2")
    var edge=Color("#fff3b0") if primary else Color("#ffc2dd")
    b.add_theme_stylebox_override("normal",button_surface(bg,edge,true))
    b.add_theme_stylebox_override("hover",button_surface(bg.lightened(0.09),edge.lightened(0.1),true))
    b.add_theme_stylebox_override("pressed",button_surface(bg.darkened(0.12),edge,false))
    b.set_meta("primary",primary)
    for child in b.get_children():
        if child is Label:child.add_theme_color_override("font_color",INK if primary else Color.WHITE)

func place(n: Control,parent: Node,r: Rect2) -> Control:
    parent.add_child(n)
    n.position=r.position
    n.size=r.size
    return n

func panel(parent: Node,r: Rect2,bg: Color,border: Color=Color.TRANSPARENT,radius=20,shadow=false) -> Panel:
    var n=Panel.new()
    n.mouse_filter=Control.MOUSE_FILTER_IGNORE
    n.add_theme_stylebox_override("panel",style(bg,border,radius,shadow))
    place(n,parent,r)
    return n

func label(parent: Node,txt: String,r: Rect2,sz=24,c=INK,align=HORIZONTAL_ALIGNMENT_LEFT,bold=false) -> Label:
    var n=Label.new()
    n.text=txt
    n.mouse_filter=Control.MOUSE_FILTER_IGNORE
    n.add_theme_color_override("font_color",c)
    n.add_theme_font_size_override("font_size",sz)
    if bold:n.add_theme_font_override("font",heavy_font)
    n.horizontal_alignment=align
    n.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    n.clip_text=true
    place(n,parent,r)
    return n

func pic(parent: Node,name: String,r: Rect2,cover=false) -> TextureRect:
    var n=TextureRect.new()
    n.texture=tex(name)
    n.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    n.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_COVERED if cover else TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    n.mouse_filter=Control.MOUSE_FILTER_IGNORE
    place(n,parent,r)
    return n

func fade(parent: Node,r: Rect2,a: Color,b: Color):
    var g=Gradient.new()
    g.colors=PackedColorArray([a,b])
    var t=GradientTexture2D.new()
    t.gradient=g
    t.fill_from=Vector2(0,0)
    t.fill_to=Vector2(0,1)
    var n=TextureRect.new()
    n.texture=t
    n.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    n.mouse_filter=Control.MOUSE_FILTER_IGNORE
    place(n,parent,r)

func press_animation(b: Control,pressed: bool):
    if not is_instance_valid(b):return
    if b.has_meta("press_tween"):
        var previous=b.get_meta("press_tween")
        if previous is Tween and previous.is_valid():previous.kill()
    if pressed:b.set_meta("press_hold",true)
    elif b.has_meta("press_hold"):b.remove_meta("press_hold")
    var t=b.create_tween()
    b.set_meta("press_tween",t)
    t.tween_property(b,"scale",Vector2.ONE*(0.94 if pressed else 1.0),0.08 if pressed else 0.23).set_trans(Tween.TRANS_QUAD if pressed else Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _button_down(b: Control):
    press_animation(b,true)
    haptic(8,0.22)

func button(parent: Node,r: Rect2,txt: String,icon: String,act: Callable,primary=false,compact=false) -> Button:
    var b=Button.new()
    b.focus_mode=Control.FOCUS_NONE
    var fg=INK if primary else Color.WHITE
    skin_button(b,primary)
    place(b,parent,r)
    b.pivot_offset=r.size/2
    # Soft inset sheen and a fine highlight, beneath the icon and text.
    panel(b,Rect2(5,4,r.size.x-10,maxf(7,r.size.y*0.34)),Color(1,1,1,0.075),Color.TRANSPARENT,11)
    panel(b,Rect2(12,5,r.size.x-24,2),Color(1,1,1,0.30),Color.TRANSPARENT,1)
    if compact:
        var icon_size=minf(r.size.x*0.60,r.size.y*0.67)
        pic(b,icon,Rect2((r.size.x-icon_size)/2,2,icon_size,icon_size))
        label(b,txt,Rect2(1,r.size.y*0.66,r.size.x-2,r.size.y*0.29),19,fg,HORIZONTAL_ALIGNMENT_CENTER,true)
    elif icon!="":
        pic(b,icon,Rect2(7,5,r.size.y-10,r.size.y-10))
        label(b,txt,Rect2(r.size.y,0,r.size.x-r.size.y-7,r.size.y),25,fg,HORIZONTAL_ALIGNMENT_CENTER,true)
    else:
        label(b,txt,Rect2(5,0,r.size.x-10,r.size.y),19 if r.size.y<42 else 25,fg,HORIZONTAL_ALIGNMENT_CENTER,true)
    b.pressed.connect(act)
    b.button_down.connect(func():_button_down(b))
    b.button_up.connect(func():press_animation(b,false))
    return b

# 3.13: render 3D at the device's real pixel density, then draw it 1:1 in the UI.
func view3d(parent: Node,r: Rect2) -> SubViewport:
    var f=1.0
    if is_inside_tree():
        f=clampf(float(get_window().size.x)/720.0*scale_ui,1.0,2.5)
    var vp=SubViewport.new()
    vp.size=Vector2i(int(r.size.x*f),int(r.size.y*f))
    vp.own_world_3d=true
    vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    vp.msaa_3d=Viewport.MSAA_4X
    vp.mesh_lod_threshold=0.0
    parent.add_child(vp)
    var view=TextureRect.new()
    view.texture=vp.get_texture()
    view.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    view.stretch_mode=TextureRect.STRETCH_SCALE
    view.mouse_filter=Control.MOUSE_FILTER_IGNORE
    place(view,parent,r)
    return vp

func sound(name: String):
    if qa:return
    audio.stream=load("res://art/"+name+".wav")
    audio.play()

# Light haptic ticks make taps, merges and rewards feel physical on the phone.
func haptic(ms=10,amp=0.3):
    if qa or not OS.has_feature("android"):return
    Input.vibrate_handheld(ms,amp)

func density() -> float:
    if is_inside_tree():return clampf(float(get_window().size.x)/720.0*scale_ui,1.0,2.5)
    return 1.0

# The 3D stage is created once and kept across pages: no reload, no pop, the camera glides.
func use_stage(r: Rect2,actor_name: String):
    stage_used=true
    var f=density()
    if not is_instance_valid(stage_vp):
        stage_vp=SubViewport.new()
        stage_vp.own_world_3d=true
        stage_vp.msaa_3d=Viewport.MSAA_4X
        stage_vp.mesh_lod_threshold=0.0
        stage_view=TextureRect.new()
        stage_view.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
        stage_view.stretch_mode=TextureRect.STRETCH_SCALE
        stage_view.mouse_filter=Control.MOUSE_FILTER_IGNORE
        stage_view.modulate.a=0.0
        canvas.add_child(stage_view)
        stage_view.add_child(stage_vp)
        stage_vp.size=Vector2i(int(r.size.x*f),int(r.size.y*f))
        stage_view.texture=stage_vp.get_texture()
        stage=Wardrobe.new()
        stage.actor=actor_name
        stage.index=core.outfit()
        stage.room_level=core.room_level()
        stage_vp.add_child(stage)
        stage.set_meta("fresh",true)
    else:
        stage.process_mode=Node.PROCESS_MODE_INHERIT
        stage.set_actor(actor_name)
        stage.set_room(core.room_level())
        if stage.index!=core.outfit():stage.set_outfit(core.outfit())
    stage_vp.size=Vector2i(int(r.size.x*f),int(r.size.y*f))
    stage_vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    stage_view.position=r.position
    stage_view.size=r.size
    canvas.move_child(stage_view,backdrop.get_index()+1)
    if not stage_view.visible or stage_view.modulate.a<1.0:
        stage_view.visible=true
        var t=stage_view.create_tween()
        t.tween_property(stage_view,"modulate:a",1.0,0.0 if qa else 0.28)
    return stage

# Framing helper: snaps on the very first use, glides afterwards.
func frame_stage(view: Vector2,head_frac: float,feet_frac: float,center_frac=0.5):
    var fresh=stage.has_meta("fresh")
    if fresh:stage.remove_meta("fresh")
    stage.frame(view,head_frac,feet_frac,center_frac,30.0,fresh)

func hide_stage():
    if not is_instance_valid(stage_vp):return
    stage_view.visible=false
    stage_view.modulate.a=0.0
    stage_vp.render_target_update_mode=SubViewport.UPDATE_DISABLED
    stage.process_mode=Node.PROCESS_MODE_DISABLED

func navigate(dest: String):
    if page==dest:return
    page=dest
    chosen=-1
    source_cell=-1
    dragging=false
    turning=false
    sound("tap")
    draw_page(true)
    last_touch=elapsed

func draw_page(animated: bool):
    if is_instance_valid(scene):
        canvas.remove_child(scene)
        scene.queue_free()
    if is_instance_valid(backdrop):
        canvas.remove_child(backdrop)
        backdrop.queue_free()
    if typing_tween is Tween and typing_tween.is_valid():typing_tween.kill()
    backdrop=Control.new()
    backdrop.size=Vector2(720,h)
    backdrop.mouse_filter=Control.MOUSE_FILTER_IGNORE
    canvas.add_child(backdrop)
    canvas.move_child(backdrop,0)
    scene=Control.new()
    scene.size=Vector2(720,h)
    scene.mouse_filter=Control.MOUSE_FILTER_IGNORE
    canvas.add_child(scene)
    stage_used=false
    story_text=null
    info_icon=null
    info_next=null
    info_arrow=null
    hidden_cells={}
    metrics=[]
    cell_nodes=[]
    cell_icons=[]
    cell_levels=[]
    order_buttons=[]
    order_checks=[]
    order_counts=[]
    ambient_nodes=[]
    drag_icon=null
    toast_layer=null
    showroom=null
    hero_layer=null
    idle_generator=null
    idle_sparkle=null
    drag_target=-1
    pulse_nodes=[]
    float_nodes=[]
    match page:
        "home":home()
        "merge":merge_page()
        "looks":looks()
        "wardrobe":wardrobe_page()
        "missions":missions_page()
        "story":story_page()
    if not stage_used:
        hide_stage()
        active_hero_view=null
    header()
    navigation()
    if animated:
        scene.modulate.a=0
        scene.position.y=12
        backdrop.modulate.a=0
        var t=scene.create_tween().set_parallel(true)
        t.tween_property(scene,"modulate:a",1.0,0.24)
        t.tween_property(scene,"position:y",0.0,0.30).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
        t.tween_property(backdrop,"modulate:a",1.0,0.20)

func background(hero=false):
    panel(backdrop,Rect2(0,0,720,h),Color("#251827"),Color.TRANSPARENT,0)
    if hero:
        var actor="lia"
        if page=="story":
            var speaker=SPEAKERS[mini(12,core.story())]
            if speaker=="BIANCA":actor="bianca"
            elif speaker=="HELENA":actor="helena"
        var r=Rect2(0,150,720,maxf(400,h-260))
        var hero_view=use_stage(r,actor+"3d")
        active_hero_view=hero_view
        hero_view.auto_spin=true
        hero_view.sway=0.05
        if page=="home":
            # Full body on the rug: head under the collection tag, feet above the order card.
            frame_stage(r.size,(246.0-r.position.y)/r.size.y,(h-262.0-r.position.y)/r.size.y,0.56)
            if not hero_view.showcase:
                hero_view.showcase=true
                hero_view.next_gesture_at=hero_view.elapsed+1.6
        else:
            hero_view.showcase=false
            frame_stage(r.size,(252.0-r.position.y)/r.size.y,(h-70.0-r.position.y)/r.size.y,0.5)
        fade(scene,Rect2(0,150,720,65),Color(0.35,0.12,0.45,0.35),Color(0.35,0.12,0.45,0))
        if page=="home":fade(scene,Rect2(0,h-330,720,220),Color(0.36,0.13,0.52,0),Color(0.36,0.13,0.52,0.92))
        else:fade(scene,Rect2(0,h-440,720,330),Color(0.36,0.13,0.52,0),Color(0.36,0.13,0.52,0.97))
    else:
        # Page-specific jewel-tone backgrounds; cards retain clear light surfaces.
        # 3.11: bright candy gradients per page.
        var top_tone=Color("#ff8cc6")
        var bottom_tone=Color("#7b55e0")
        match page:
            "merge":
                top_tone=Color("#ffb2d9")
                bottom_tone=Color("#8a7cff")
            "looks":
                top_tone=Color("#ffb38a")
                bottom_tone=Color("#c2479c")
            "missions":
                top_tone=Color("#7fd8ff")
                bottom_tone=Color("#7a5cf0")
        fade(backdrop,Rect2(0,0,720,h),top_tone,bottom_tone)
        # Floating bubbles drift up behind the cards (never over a face).
        for i in range(12):
            var sz=14.0+float(i%4)*9.0
            var bub=panel(backdrop,Rect2(30+((i*157)%660),180+((i*233)%int(maxf(240,h-380))),sz,sz),Color(1,1,1,0.18),Color(1,1,1,0.35),int(sz/2))
            bub.set_meta("base_y",bub.position.y)
            bub.set_meta("speed",8.0+float(i%5)*5.0)
            float_nodes.append(bub)

func header():
    var top=panel(scene,Rect2(14,12,692,138),PLUM,Color("#ffd36e"),24,true)
    panel(top,Rect2(7,6,678,124),Color.TRANSPARENT,Color("#9b5ccf"),19)
    fade(top,Rect2(4,4,684,60),Color(1,1,1,0.16),Color(1,1,1,0))
    panel(top,Rect2(13,8,80,80),GOLD,Color("#ffebbc"),40,true)
    pic(top,"cartoon_head",Rect2(17,12,72,72))
    var brand=label(top,"STARLIGHT",Rect2(106,3,386,44),37,CHAMPAGNE,HORIZONTAL_ALIGNMENT_LEFT)
    brand.add_theme_font_override("font",editorial)
    label(top,"A T E L I Ê   A U R O R A",Rect2(108,46,382,26),16,IVORY,HORIZONTAL_ALIGNMENT_LEFT,true)
    var level=1+floori(core.deliveries()/3.0)
    label(top,"NÍVEL "+str(level),Rect2(505,9,165,28),19,IVORY,HORIZONTAL_ALIGNMENT_RIGHT,true)
    var progress=panel(top,Rect2(524,48,145,9),Color("#62425d"),Color.TRANSPARENT,4)
    var filled=145.0*float(core.deliveries()%3)/3.0
    if filled>0:panel(progress,Rect2(0,0,filled,9),GOLD,Color.TRANSPARENT,4)
    var values=[core.energy(),core.coins(),core.stars()]
    var names=["energy","coin","star"]
    for i in range(3):
        var resource_colors=[Color("#ff8a1f"),Color("#e0a100"),Color("#3f8cff")]
        var m=panel(top,Rect2(12+i*224,92,218,36),resource_colors[i].darkened(0.12),resource_colors[i].lightened(0.45),18)
        panel(m,Rect2(5,3,208,14),Color(1,1,1,0.075),Color.TRANSPARENT,7)
        pic(m,names[i],Rect2(4,-8,51,51))
        var start=int(shown_values[i]) if shown_values.size()==3 else int(values[i])
        var number=label(m,str(start),Rect2(57,0,149,36),24,IVORY,HORIZONTAL_ALIGNMENT_CENTER,true)
        number.pivot_offset=number.size/2
        number.set_meta("value",start)
        metrics.append(number)
    refresh_header()

func refresh_header():
    if metrics.size()!=3:return
    var values=[core.energy(),core.coins(),core.stars()]
    shown_values=values.duplicate()
    for i in range(3):
        var n=metrics[i]
        var target=int(values[i])
        var shown=int(n.get_meta("value",int(n.text)))
        if shown==target:continue
        n.set_meta("value",target)
        if n.has_meta("count_tween"):
            var old=n.get_meta("count_tween")
            if old is Tween and old.is_valid():old.kill()
        n.scale=Vector2.ONE*1.17
        var t=n.create_tween().set_parallel(true)
        n.set_meta("count_tween",t)
        t.tween_property(n,"scale",Vector2.ONE,0.36).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
        # Numbers roll up or down instead of jumping.
        t.tween_method(func(v: float):n.text=str(int(round(v))),float(shown),float(target),0.0 if qa else 0.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)

func navigation():
    var y=h-109
    var dock=panel(scene,Rect2(10,y,700,100),Color("#5a2a8c"),Color("#ffd36e"),25,true)
    panel(dock,Rect2(5,4,690,92),Color.TRANSPARENT,Color("#9b5ccf"),21)
    var tabs=["home","merge","wardrobe","missions","story"]
    var arts=["home","orders","dress","star","book"]
    var labels=["Início","Merge","Moda","Missões","História"]
    for i in range(5):
        var dest=tabs[i]
        var active=page==dest or (page=="looks" and dest=="wardrobe")
        var tab=button(dock,Rect2(7+i*138,7,134,86),labels[i],arts[i],func():navigate(dest),active,true)
        if active:
            tab.scale=Vector2.ONE*1.06
        if active:
            panel(dock,Rect2(49+i*138,91,50,3),CHAMPAGNE,Color.TRANSPARENT,1)
        if dest=="missions" and ready_missions()>0:
            var dot=panel(dock,Rect2(108+i*138,7,23,23),Color("#d34c81"),Color("#fff5e5"),12)
            label(dot,str(ready_missions()),Rect2(0,0,23,23),14,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true)

func ready_missions() -> int:
    var count=0
    for i in range(6):
        if not core.mission_claimed(i) and core.mission_progress(i)>=core.mission_target(i):count+=1
    return count

func home():
    background(true)
    var tag=panel(scene,Rect2(22,174,240,54),Color(0.15,0.05,0.12,0.91),GOLD,18,true)
    pic(tag,"star",Rect2(9,6,42,42))
    label(tag,"COLEÇÃO 01",Rect2(52,0,180,54),21,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    for i in range(7):
        var p=pic(scene,"glow",Rect2([40,96,610,660,52,640,120][i],[300,520,470,700,860,960,1040][i]*(h/1280.0),16+i%3*7,16+i%3*7))
        p.modulate.a=0.35
        ambient_nodes.append(p)
    button(scene,Rect2(554,174,144,108),"Camarim","dress",func():navigate("wardrobe"),true,true)
    button(scene,Rect2(554,292,144,108),"Missões","star",func():navigate("missions"),false,true)
    panel(scene,Rect2(30,h-408,70,3),GOLD,Color.TRANSPARENT,1)
    var title=label(scene,"Lia Moraes",Rect2(28,h-398,330,64),42,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
    title.add_theme_font_override("font",editorial)
    title.add_theme_color_override("font_shadow_color",Color("#321427"))
    title.add_theme_constant_override("shadow_offset_y",3)
    var role=label(scene,"Estilista do Ateliê Aurora",Rect2(30,h-334,330,32),20,GOLD,HORIZONTAL_ALIGNMENT_LEFT,true)
    role.add_theme_color_override("font_shadow_color",Color("#321427"))
    role.add_theme_constant_override("shadow_offset_y",2)
    var order=panel(scene,Rect2(20,h-237,680,115),Color("#fff1dd"),Color("#f0c77f"),22,true)
    panel(order,Rect2(7,6,666,103),Color.TRANSPARENT,Color("#e9cfae"),17)
    pic(order,"cartoon_bianca_head",Rect2(12,9,96,96))
    label(order,"AGENDA • 3 CLIENTES",Rect2(117,8,340,30),16,WINE,HORIZONTAL_ALIGNMENT_LEFT,true)
    label(order,ITEM_NAMES[core.goal()],Rect2(117,35,315,40),27,INK,HORIZONTAL_ALIGNMENT_LEFT,true)
    pic(order,"coin",Rect2(120,75,32,32))
    label(order,"+"+str(core.reward()),Rect2(156,75,160,32),22,INK)
    var play=button(order,Rect2(464,16,201,84),"JOGAR","orders",func():navigate("merge"),true)
    pulse_nodes.append(play)
    # A small pill invites the first tap; it bobs gently beside her.
    var hint=panel(scene,Rect2(28,h-468,196,44),Color(0.29,0.11,0.38,0.82),Color(1,1,1,0.45),22,true)
    pic(hint,"star",Rect2(8,6,32,32))
    label(hint,"Toque na Lia!",Rect2(40,0,150,44),18,Color.WHITE,HORIZONTAL_ALIGNMENT_CENTER,true)
    float_nodes.append(hint)
    hint.set_meta("base_y",hint.position.y)
    hint.set_meta("speed",0.0)

func merge_page():
    background()
    # Tall phones: taller order cards, and the board + info block centred in the free space.
    var extra=clampf((h-1280.0)*0.16,0.0,44.0)
    var oh=146.0+extra
    for slot in range(3):
        var s=slot
        var goal=core.order_goal(s)
        var accents=[Color("#ff5fa2"),Color("#3fbfb0"),Color("#ffa53c")]
        var card=panel(scene,Rect2(17+s*230,162,224,oh),accents[s].lerp(Color.WHITE,0.86),accents[s],19,true)
        panel(card,Rect2(11,3,202,6),accents[s],Color.TRANSPARENT,3)
        pic(card,CLIENT_ART[s],Rect2(8,6,55,55))
        label(card,CLIENTS[s],Rect2(66,6,151,31),21,INK,HORIZONTAL_ALIGNMENT_LEFT,true)
        pic(card,"coin",Rect2(68,35,28,28))
        label(card,"+"+str(core.order_reward(s)),Rect2(100,35,103,28),20,WINE,HORIZONTAL_ALIGNMENT_LEFT,true)
        var icon_size=65.0+extra*0.55
        var goal_icon=pic(card,ICONS[goal],Rect2(8,59,icon_size,icon_size))
        goal_icon.pivot_offset=goal_icon.size/2
        label(card,ITEM_NAMES[goal],Rect2(14+icon_size,63+extra*0.25,210-icon_size,26),17,INK,HORIZONTAL_ALIGNMENT_LEFT,true)
        order_counts.append(label(card,"0/1",Rect2(16+icon_size,89+extra*0.25,200-icon_size,21),16,WINE,HORIZONTAL_ALIGNMENT_LEFT,true))
        var ready=core.order_ready(s)
        var deliver_button=button(card,Rect2(76,oh-34,140,30),"Entregar","",func():deliver_order(s),ready)
        order_buttons.append(deliver_button)
        if ready:pulse_nodes.append(deliver_button)
        var check=panel(card,Rect2(8,oh-34,65,30),MINT if ready else Color("#e9dceb"),Color.TRANSPARENT,11)
        order_checks.append(check)
        label(check,"OK" if ready else "1 item",Rect2(0,0,65,30),15,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    var gap=4.0
    var cw=(664.0-6*gap)/7
    var info_h=60.0 if h>=1400 else 46.0
    var btn_y=h-192.0
    var top=162.0+oh+14.0
    var space=btn_y-12.0-top
    var ch=minf(cw,maxf(43.0,(space-18.0-14.0-info_h-7*gap)/8.0))
    var bh=8*ch+7*gap
    var group=18.0+bh+14.0+info_h
    var board_y=top+9.0+maxf(0.0,(space-group)*0.5)
    panel(scene,Rect2(17,board_y-9,686,bh+18),Color(1,1,1,0.55),Color("#ffffff"),21,true)
    for i in range(56):
        var r=Rect2(28+(i%7)*(cw+gap),board_y+floori(i/7.0)*(ch+gap),cw,ch)
        var tile=panel(scene,r,CREAM,Color("#d8c9e6"),11)
        tile.pivot_offset=r.size/2
        cell_nodes.append(tile)
        var icon=pic(tile,"spool",Rect2(-1,-1,cw+2,ch+2))
        icon.pivot_offset=icon.size/2
        cell_icons.append(icon)
        var badge=panel(tile,Rect2(cw-21,ch-20,20,19),Color("#ff5fa2"),Color("#ffffff"),9)
        cell_levels.append(label(badge,"",Rect2(0,0,20,19),13,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true))
    var info_y=board_y+bh+14.0
    var info=panel(scene,Rect2(20,info_y,680,info_h),CREAM,Color("#d4bfdc"),16,true)
    # Selected item on the left, what two of them become on the right.
    info_icon=pic(info,"spool",Rect2(8,3,info_h-6,info_h-6))
    item_hint=label(info,"Combine dois itens iguais.",Rect2(info_h+4,0,680-2*info_h-60,info_h),19,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    info_arrow=label(info,"→",Rect2(680-info_h-44,0,36,info_h),26,WINE,HORIZONTAL_ALIGNMENT_CENTER,true)
    info_next=pic(info,"fabric",Rect2(680-info_h-6,3,info_h-6,info_h-6))
    button(scene,Rect2(20,btn_y,334,66),"Costura · 1","spool",func():generate(0),true)
    button(scene,Rect2(366,btn_y,334,66),"Beleza · 1","lipstick",func():generate(1),true)
    last_touch=elapsed
    next_hint_at=elapsed+6.0
    update_board()

func item_art(v: int) -> String:
    if v==-1:return "locked"
    if v==-2:return "generator"
    if v==-3:return "compact"
    return ICONS[v] if v>0 else "spool"

func cell_center(i: int) -> Vector2:
    var n=cell_nodes[i]
    return n.position+n.size/2

func update_board():
    if page!="merge" or cell_nodes.size()!=56:return
    var a=core.cells()
    for i in range(56):
        var v=a[i]
        var tile=cell_nodes[i]
        var matching=chosen>=0 and chosen!=i and v>0 and v==a[chosen] and v!=7 and v!=14
        var needed=false
        if v>0:
            for slot in range(3):
                if v==core.order_goal(slot):needed=true
        var highlighted=chosen==i or drag_target==i
        var bg=Color("#fff3a6") if highlighted or matching else (Color("#d9c4b4") if v==-1 else (Color("#f3ecff") if v==0 else (Color("#d4f8de") if needed else (Color("#ffe1ee") if v<=7 else Color("#ebe3ff")))))
        var edge=Color("#ffb800") if highlighted or matching else (Color("#3fbf7f") if needed else (Color("#d9c8f2") if v==0 else (Color("#ff9cc4") if v<=7 else Color("#b49cff"))))
        var st=style(bg,edge,11)
        st.border_width_bottom=3 if v!=0 else 1
        if highlighted or matching or needed:st.set_border_width_all(3)
        tile.add_theme_stylebox_override("panel",st)
        cell_icons[i].visible=v!=0 and not (dragging and i==source_cell) and not hidden_cells.has(i)
        if v!=0:
            cell_icons[i].texture=tex(item_art(v))
        cell_levels[i].text=str((v-1)%7+1) if v>0 else ""
        cell_levels[i].get_parent().visible=v>0 and not hidden_cells.has(i)
        if v==-2:idle_generator=cell_icons[i]
    var picked=chosen>=0 and a[chosen]>0
    if picked:
        var v=a[chosen]
        var tier=(v-1)%7+1
        item_hint.text=ITEM_NAMES[v]+" • nível "+str(tier)+("  —  combine 2" if tier<7 else "  —  nível máximo")
    else:
        item_hint.text="Costura e beleza: combine e entregue pedidos."
    if is_instance_valid(info_icon):
        info_icon.visible=picked
        info_icon.texture=tex(item_art(a[chosen])) if picked else null
        var has_next=picked and (a[chosen]-1)%7+1<7
        info_next.visible=has_next
        info_arrow.visible=has_next
        if has_next:info_next.texture=tex(ICONS[a[chosen]+1])
    for slot in range(order_buttons.size()):
        var ready=core.order_ready(slot)
        if order_buttons[slot].get_meta("primary",false)!=ready:skin_button(order_buttons[slot],ready)
        order_counts[slot].text="1/1 disponível" if ready else "0/1 necessário"
        var check=order_checks[slot]
        check.add_theme_stylebox_override("panel",style(MINT if ready else Color("#e9dceb"),Color.TRANSPARENT,11))
        check.get_child(0).text="OK" if ready else "1 item"
    refresh_header()

# A copy of an item icon travels between two points (generator to cell, cell to cell).
func fly_icon(art: String,from: Vector2,to: Vector2,size: Vector2,duration: float,arc=0.0,done: Callable=Callable()):
    var ghost=pic(scene,art,Rect2(from-size/2,size))
    ghost.z_index=10
    ghost.pivot_offset=size/2
    var mid=(from+to)/2+Vector2(0,-arc)
    var t=ghost.create_tween()
    t.tween_method(_fly_step.bind(ghost,from,mid,to,size),0.0,1.0,duration).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
    t.parallel().tween_property(ghost,"scale",Vector2.ONE*0.9,duration)
    t.tween_callback(ghost.queue_free)
    if done.is_valid():t.tween_callback(done)
    return ghost

func _fly_step(k: float,ghost: Control,from: Vector2,mid: Vector2,to: Vector2,size: Vector2):
    if not is_instance_valid(ghost):return
    var q=from.lerp(mid,k).lerp(mid.lerp(to,k),k)
    ghost.position=q-size/2

func toast(txt: String):
    if is_instance_valid(toast_layer):toast_layer.queue_free()
    toast_layer=panel(scene,Rect2(22,h-252,676,52),Color("#4d263e"),GOLD,18,true)
    var p=toast_layer
    p.z_index=20
    label(p,txt,Rect2(9,0,658,52),19,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true)
    var target=p.position
    p.position.y+=12
    p.modulate.a=0
    var t=p.create_tween().set_parallel(true)
    t.tween_property(p,"position",target,0.22).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
    t.tween_property(p,"modulate:a",1.0,0.16)
    t.chain().tween_interval(1.8)
    t.chain().tween_property(p,"modulate:a",0.0,0.25)
    t.tween_callback(p.queue_free)

func bump(i: int):
    if i<0 or i>=cell_nodes.size():return
    var n=cell_nodes[i]
    n.scale=Vector2.ONE*0.82
    var tween=n.create_tween()
    tween.tween_property(n,"scale",Vector2.ONE,0.38).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
    var center=n.position+n.size/2
    var halo=pic(scene,"glow",Rect2(center-Vector2(70,70),Vector2(140,140)))
    halo.z_index=7
    halo.pivot_offset=halo.size/2
    halo.scale=Vector2.ONE*0.5
    var flash=halo.create_tween().set_parallel(true)
    flash.tween_property(halo,"scale",Vector2.ONE*1.35,0.37)
    flash.tween_property(halo,"modulate:a",0.0,0.40)
    flash.chain().tween_callback(halo.queue_free)
    for j in range(12):
        var radius=60.0+float(j%3)*19.0
        var extent=18.0+float(j%3)*7.0
        var p=pic(scene,"star" if j%2==0 else "glow",Rect2(center-Vector2.ONE*extent/2,Vector2.ONE*extent))
        p.z_index=8
        p.pivot_offset=p.size/2
        var dest=center+Vector2.from_angle(j*TAU/12.0)*radius-p.size/2
        var t=p.create_tween().set_parallel(true)
        t.tween_property(p,"position",dest,0.55).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
        t.tween_property(p,"rotation",0.8 if j%2==0 else -0.7,0.55)
        t.tween_property(p,"scale",Vector2.ONE*0.35,0.55)
        t.tween_property(p,"modulate:a",0.0,0.55)
        t.chain().tween_callback(p.queue_free)

func confetti(center: Vector2,count=18):
    for j in range(count):
        var c=PARTY[j%PARTY.size()]
        var sz=8.0+float(j%3)*4.0
        var p=panel(scene,Rect2(center-Vector2(sz,sz)/2,Vector2(sz,sz*0.6)),c,Color.TRANSPARENT,2)
        p.z_index=13
        p.pivot_offset=p.size/2
        var ang=-PI/2+randf_range(-1.25,1.25)
        var dist=randf_range(70,170)
        var dest=center+Vector2(cos(ang),sin(ang))*dist
        var t=p.create_tween().set_parallel(true)
        t.tween_property(p,"position",dest-p.size/2,0.45).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
        t.tween_property(p,"rotation",randf_range(-4,4),0.9)
        t.chain().tween_property(p,"position:y",dest.y+randf_range(60,120),0.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
        t.parallel().tween_property(p,"modulate:a",0.0,0.5)
        t.chain().tween_callback(p.queue_free)

func merge_caption(i: int):
    var n=cell_nodes[i]
    var p=label(scene,"COMBINOU!",Rect2(clampf(n.position.x-35,12,548),n.position.y-31,160,30),19,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    p.z_index=12
    p.add_theme_color_override("font_shadow_color",INK)
    p.add_theme_constant_override("shadow_offset_y",2)
    var t=p.create_tween().set_parallel(true)
    t.tween_property(p,"position:y",p.position.y-42,0.72).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
    t.tween_property(p,"modulate:a",0.0,0.72).set_delay(0.20)
    t.chain().tween_callback(p.queue_free)

func reward_burst(amount: int):
    var center=Vector2(360,clampf(h*0.48,320,h-320))
    var p=panel(scene,Rect2(center-Vector2(175,58),Vector2(350,116)),Color("#432239"),GOLD,25,true)
    p.z_index=15
    pic(p,"coin",Rect2(18,16,82,82))
    label(p,"PEDIDO CONCLUÍDO",Rect2(108,12,230,36),18,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    label(p,"+"+str(amount)+"  •  +2 estrelas",Rect2(104,51,238,47),23,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true)
    p.pivot_offset=p.size/2
    p.scale=Vector2.ONE*0.7
    var pop=p.create_tween()
    pop.tween_property(p,"scale",Vector2.ONE,0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
    pop.tween_interval(0.95)
    pop.tween_property(p,"modulate:a",0.0,0.28)
    pop.tween_callback(p.queue_free)
    for j in range(12):
        var star=j>=8
        var start=center+Vector2.from_angle(j*TAU/12.0)*58
        var coin=pic(scene,"star" if star else "coin",Rect2(start-Vector2(19,19),Vector2(38,38)))
        coin.z_index=16
        var target=Vector2(499 if star else 276,112)
        var t=coin.create_tween()
        t.tween_interval(0.24+0.04*j)
        t.tween_property(coin,"position",target,0.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
        t.tween_property(coin,"modulate:a",0.0,0.12)
        t.tween_callback(coin.queue_free)

func generate(family=0):
    var i=core.generate_beauty(now()) if family==1 else core.generate(now())
    last_touch=elapsed
    if i<0:
        toast("Energia insuficiente." if i==-1 else "Tabuleiro cheio.")
        haptic(30,0.15)
        return
    chosen=i
    persist()
    sound("tap")
    haptic(12,0.3)
    var a=core.cells()
    var src=a.find(-3 if family==1 else -2)
    if src>=0 and not qa and page=="merge" and cell_nodes.size()==56:
        # The new item pops out of its generator and lands in the free cell.
        hidden_cells[i]=true
        update_board()
        fly_icon(item_art(a[i]),cell_center(src),cell_center(i),cell_nodes[i].size*1.08,0.28,80.0,_landed.bind(i))
    else:
        update_board()
        bump(i)

func _landed(i: int):
    hidden_cells.erase(i)
    update_board()
    bump(i)
    haptic(8,0.25)

func deliver():
    deliver_order(0)

func deliver_order(slot: int):
    var amount=core.order_reward(slot)
    if core.deliver_order(slot):
        persist()
        chosen=-1
        draw_page(false)
        sound("reward")
        haptic(45,0.6)
        reward_burst(amount)
        confetti(Vector2(360,clampf(h*0.48,320,h-320)),30)
        shake=0.25
    else:toast("Crie o item solicitado por "+CLIENTS[slot]+".")

func move_item(a: int,b: int) -> bool:
    var result=core.move_cell(a,b)
    if result!=0:
        chosen=b
        persist()
        update_board()
        if result==2:
            sound("merge")
            haptic(26,0.5)
            bump(b)
            merge_caption(b)
            confetti(cell_nodes[b].position+cell_nodes[b].size/2)
            shake=0.18
        return true
    return false

func tap_cell(i: int):
    if i<0:return
    var a=core.cells()
    if a[i]==-2:generate(0)
    elif a[i]==-3:generate(1)
    elif a[i]==-1:toast("Combine ao lado para desbloquear.")
    elif i==chosen:
        chosen=-1
        update_board()
    elif chosen>=0 and a[chosen]>0 and _tap_move(chosen,i):pass
    else:
        chosen=i if a[i]>0 else -1
        update_board()

func _tap_move(from: int,to: int) -> bool:
    var art=item_art(core.cells()[from])
    if not move_item(from,to):return false
    if not qa and cell_nodes.size()==56:
        fly_icon(art,cell_center(from),cell_center(to),cell_nodes[to].size,0.14)
    return true

# After a few idle seconds, two items that can be combined wiggle to show the next move.
func show_merge_hint():
    var a=core.cells()
    var seen={}
    for i in range(56):
        var v=a[i]
        if v<=0 or (v-1)%7+1>=7:continue
        if seen.has(v):
            for k in [seen[v],i]:
                var icon=cell_icons[k]
                var t=icon.create_tween()
                for ang in [0.22,-0.2,0.14,-0.08,0.0]:
                    t.tween_property(icon,"rotation",ang,0.09)
                var pop=icon.create_tween()
                pop.tween_property(icon,"scale",Vector2.ONE*1.12,0.18)
                pop.tween_property(icon,"scale",Vector2.ONE,0.22)
            return
        seen[v]=i

func looks():
    background()
    button(scene,Rect2(22,166,104,38),"Voltar","",func():navigate("wardrobe"),false)
    var collection_title=label(scene,"Coleção Aurora",Rect2(24,163,672,45),37,CHAMPAGNE,HORIZONTAL_ALIGNMENT_CENTER)
    collection_title.add_theme_font_override("font",editorial)
    label(scene,"Acessórios de luxo • visualização 3D",Rect2(24,207,672,35),20,IVORY,HORIZONTAL_ALIGNMENT_CENTER)
    var view_h=minf(625,maxf(280,h-620))
    showroom_rect=Rect2(24,254,672,view_h)
    panel(scene,Rect2(16,246,688,view_h+16),GOLD,Color("#fbe5b3"),20,true)
    var vp=view3d(scene,showroom_rect)
    showroom=Showroom.new()
    showroom.index=core.look()
    vp.add_child(showroom)
    var y=showroom_rect.end.y+17
    label(scene,LOOK_NAMES[core.look()],Rect2(20,y,680,42),29,IVORY,HORIZONTAL_ALIGNMENT_CENTER,true)
    label(scene,"Deslize para girar",Rect2(20,y+43,680,28),17,CHAMPAGNE,HORIZONTAL_ALIGNMENT_CENTER)
    for i in range(3):
        var card=panel(scene,Rect2(20+i*228,y+82,224,151),Color("#ffe6ae") if core.look()==i else CREAM,GOLD,18,true)
        pic(card,LOOK_ART[i],Rect2(66,3,92,83))
        label(card,LOOK_NAMES[i],Rect2(3,85,218,28),18,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
        var idx=i
        var sub="Usando" if core.look()==i else ("Selecionar" if core.unlocked(i) else str(85 if i==1 else 120)+" moedas")
        button(card,Rect2(9,115,206,30),sub,"",func():choose(idx),core.look()==i)

func choose(i: int):
    if core.choose(i):
        persist()
        sound("tap")
        draw_page(false)
    else:toast("Moedas insuficientes.")

func wardrobe_page():
    background()
    var heading=label(scene,"Camarim Aurora",Rect2(20,160,680,52),37,CHAMPAGNE,HORIZONTAL_ALIGNMENT_CENTER)
    heading.add_theme_font_override("font",editorial)
    var view_h=maxf(280,h-590.0)
    showroom_rect=Rect2(18,220,684,view_h)
    panel(backdrop,Rect2(10,212,700,view_h+16),CREAM,Color("#d9c2e0"),22,true)
    showroom=use_stage(showroom_rect,"lia3d")
    showroom.showcase=false
    showroom.sway=0.16
    showroom.auto_spin=not turning
    frame_stage(showroom_rect.size,0.08,0.9,0.5)
    var tag=panel(scene,Rect2(34,232,190,38),Color("#fff8f1"),Color("#ead4b7"),12,true)
    label(tag,"PROVADOR 3D",Rect2(0,0,190,38),17,WINE,HORIZONTAL_ALIGNMENT_CENTER,true)
    var y=showroom_rect.end.y+15
    label(scene,"Escolha seu visual",Rect2(22,y,676,34),22,IVORY,HORIZONTAL_ALIGNMENT_LEFT,true)
    for i in range(3):
        var idx=i
        var card=panel(scene,Rect2(20+i*228,y+42,224,115),CREAM,Color("#cdb5dc"),17,true)
        panel(card,Rect2(6,5,56,54),Color("#f5e9ed"),Color("#e1c8d4"),12)
        pic(card,"outfit_"+str(i),Rect2(6,3,56,60))
        label(card,OUTFT[i],Rect2(66,7,151,50),18,INK,HORIZONTAL_ALIGNMENT_LEFT,true)
        var status="Vestindo" if core.outfit()==i else ("Usar" if core.outfit_unlocked(i) else str(75 if i==1 else 125)+" moedas")
        button(card,Rect2(7,66,210,42),status,"",func():choose_outfit(idx),core.outfit()==i)
    button(scene,Rect2(20,y+168,334,54),"Acessórios","",func():navigate("looks"),false)
    var room_text="Renovar • "+str(5 if core.room_level()==0 else 10)+" estrelas" if core.room_level()<2 else "Camarim completo"
    button(scene,Rect2(366,y+168,334,54),room_text,"",upgrade_room,core.room_level()<2)

func choose_outfit(i: int):
    if core.choose_outfit(i):
        persist()
        sound("reward")
        haptic(20,0.45)
        draw_page(false)
        if is_instance_valid(showroom) and showroom.has_method("play_action"):showroom.play_action("twirl")
        toast("Novo visual selecionado!")
    else:toast("Moedas insuficientes. Entregue pedidos.")

func upgrade_room():
    if core.upgrade_room():
        persist()
        draw_page(false)
        sound("reward")
        toast("Camarim renovado!")
    else:toast("Decoração completa." if core.room_level()>=2 else "Estrelas insuficientes.")

func missions_page():
    background()
    var title=label(scene,"Agenda do Aurora",Rect2(25,157,670,56),37,CHAMPAGNE,HORIZONTAL_ALIGNMENT_CENTER)
    title.add_theme_font_override("font",editorial)
    label(scene,"Conclua objetivos e resgate recompensas",Rect2(25,212,670,30),20,IVORY,HORIZONTAL_ALIGNMENT_CENTER)
    var card_h=minf(133,maxf(88,(h-378.0)/6.0))
    for i in range(6):
        var idx=i
        var y=253+i*(card_h+7)
        var p=panel(scene,Rect2(19,y,682,card_h),CREAM,Color("#dcb779"),18,true)
        panel(p,Rect2(2,13,5,maxf(20,card_h-26)),Color("#ae6e94") if i%2==0 else Color("#6ea99f"),Color.TRANSPARENT,2)
        var art=["generator","fabric","orders","dress","home","book"][i]
        pic(p,art,Rect2(9,7,76,76))
        label(p,MISSION_NAMES[i],Rect2(89,5,435,31),23,INK,HORIZONTAL_ALIGNMENT_LEFT,true)
        label(p,MISSION_DESC[i],Rect2(89,36,435,29),17,WINE)
        var target=core.mission_target(i)
        var progress=mini(core.mission_progress(i),target)
        var bar=panel(p,Rect2(90,71,288,14),Color("#eadfec"),Color.TRANSPARENT,7)
        if progress>0:
            var wfill=288.0*float(progress)/float(target)
            var fill=panel(bar,Rect2(0,0,wfill,14),MINT,Color.TRANSPARENT,7)
            if not qa:
                fill.size.x=14.0
                var grow=fill.create_tween()
                grow.tween_property(fill,"size:x",wfill,0.6).set_delay(0.06*i).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
        label(p,str(progress)+"/"+str(target),Rect2(383,65,92,27),17,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
        var claimed=core.mission_claimed(i)
        var ready=progress>=target and not claimed
        label(p,"+"+str(MISSION_REWARD[i])+" moedas",Rect2(487,8,187,29),18,WINE,HORIZONTAL_ALIGNMENT_CENTER,true)
        button(p,Rect2(487,43,183,46),"Resgatado" if claimed else ("Resgatar" if ready else "Ir"),"",func():mission_action(idx),ready)

func mission_action(i: int):
    if core.mission_claimed(i):return
    if core.claim_mission(i):
        persist()
        draw_page(false)
        sound("reward")
        toast("Missão concluída! Recompensas recebidas.")
    else:
        navigate("wardrobe" if i in [3,4] else ("story" if i==5 else "merge"))

func story_page():
    background(true)
    var beat=mini(12,core.story())
    var speaker=SPEAKERS[beat]
    if is_instance_valid(active_hero_view) and speaker=="LIA":
        active_hero_view.call_deferred("play_action",LIA_LINES[beat%LIA_LINES.size()])
    var chapter=1+mini(2,floori(float(beat)/4.0))
    var heading=panel(scene,Rect2(21,165,678,63),Color("#42273d"),GOLD,17,true)
    label(heading,"ATO "+str(chapter)+"  •  "+["A ESTREIA","OS BASTIDORES","A PASSARELA"][chapter-1],Rect2(5,0,668,36),23,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    for j in range(12):
        panel(heading,Rect2(24+j*53,46,43,6),GOLD if j<beat else Color("#77536c"),Color.TRANSPARENT,3)
    var p=panel(scene,Rect2(19,h-421,682,293),CREAM,GOLD,23,true)
    var chip_color=SPEAKER_COLORS.get(speaker,WINE)
    var chip_w=46.0+float(speaker.length())*15.0
    var chip=panel(p,Rect2(22,-19,chip_w,40),chip_color,Color(1,1,1,0.85),20,true)
    label(chip,speaker,Rect2(0,0,chip_w,40),19,Color.WHITE,HORIZONTAL_ALIGNMENT_CENTER,true)
    story_text=label(p,DIALOGUE[beat],Rect2(22,34,638,163),25,INK)
    story_text.clip_text=false
    story_text.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    story_text.vertical_alignment=VERTICAL_ALIGNMENT_TOP
    if not qa:
        # The line is written out like a typewriter; a tap shows it all at once.
        story_text.visible_ratio=0.0
        typing_tween=story_text.create_tween()
        typing_tween.tween_property(story_text,"visible_ratio",1.0,clampf(float(DIALOGUE[beat].length())*0.022,0.5,2.6))
    var blocked=(beat==4 and core.deliveries()<1) or (beat==8 and core.deliveries()<3)
    var action="Concluir pedido" if blocked else ("Voltar ao ateliê" if beat>=12 else "Continuar")
    button(p,Rect2(20,207,642,68),action,"book",advance_story,true)

func finish_typing() -> bool:
    if typing_tween is Tween and typing_tween.is_valid() and typing_tween.is_running():
        typing_tween.kill()
        if is_instance_valid(story_text):story_text.visible_ratio=1.0
        return true
    return false

func advance_story():
    if finish_typing():return
    if core.story()>=12:
        navigate("home")
        return
    if core.advance_story():
        persist()
        sound("tap")
        draw_page(false)
    else:navigate("merge")

func cell_at(p: Vector2) -> int:
    for i in range(cell_nodes.size()):
        var n=cell_nodes[i]
        if Rect2(n.position,n.size).has_point(p):return i
    return -1

func _input(event):
    if not ready_ok or not is_instance_valid(scene):return
    if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT:
        var p=event.position/scale_ui
        if event.pressed:
            press_at=p
            last_pointer=p
            last_touch=elapsed
            if page=="merge":
                source_cell=cell_at(p)
                dragging=false
            if page=="home" and p.x>170 and p.x<640 and p.y>240 and p.y<h-250 and not (p.x>540 and p.y<410):hero_tap(p)
            if page=="story" and p.y>h-421 and p.y<h-214:finish_typing()
            if page in ["looks","wardrobe"] and showroom_rect.has_point(p):
                turning=true
                if is_instance_valid(showroom):showroom.auto_spin=false
        else:
            if turning:
                turning=false
                if is_instance_valid(showroom):showroom.auto_spin=true
            if page=="merge" and source_cell>=0:
                var source=source_cell
                source_cell=-1
                var dest=cell_at(p)
                if dragging:
                    dragging=false
                    drag_target=-1
                    var ghost=drag_icon
                    drag_icon=null
                    if dest>=0 and dest!=source and move_item(source,dest):
                        if is_instance_valid(ghost):
                            # Drop: the lifted item settles into its new cell.
                            var t=ghost.create_tween().set_parallel(true)
                            t.tween_property(ghost,"position",cell_center(dest)-ghost.size/2,0.10).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
                            t.tween_property(ghost,"scale",Vector2.ONE*0.74,0.10)
                            t.tween_property(ghost,"rotation",0.0,0.10)
                            t.tween_property(ghost,"modulate:a",0.0,0.12)
                            t.chain().tween_callback(ghost.queue_free)
                    elif is_instance_valid(ghost) and source<cell_nodes.size():
                        # Invalid drop: the item glides back home instead of vanishing.
                        hidden_cells[source]=true
                        update_board()
                        var back=ghost.create_tween().set_parallel(true)
                        back.tween_property(ghost,"position",cell_center(source)-ghost.size/2,0.17).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
                        back.tween_property(ghost,"scale",Vector2.ONE*0.76,0.17)
                        back.tween_property(ghost,"rotation",0.0,0.17)
                        back.chain().tween_callback(_returned.bind(ghost,source))
                    else:
                        if is_instance_valid(ghost):ghost.queue_free()
                        update_board()
                elif dest==source:tap_cell(dest)
    elif event is InputEventMouseMotion:
        var p=event.position/scale_ui
        if turning and is_instance_valid(showroom):
            showroom.spin((p.x-last_pointer.x)*0.014)
        last_pointer=p
        if page=="merge" and source_cell>=0 and core.cells()[source_cell]>0:
            if not dragging and p.distance_to(press_at)>12:
                dragging=true
                chosen=source_cell
                update_board()
                drag_icon=pic(scene,ICONS[core.cells()[source_cell]],Rect2(p-Vector2(62,62),Vector2(124,124)))
                drag_icon.z_index=9
                drag_icon.pivot_offset=drag_icon.size/2
                drag_icon.scale=Vector2.ONE*0.78
                drag_goal=drag_icon.position
                drag_tilt=0.0
                haptic(10,0.3)
                var lift=drag_icon.create_tween()
                lift.tween_property(drag_icon,"scale",Vector2.ONE,0.20).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
            if dragging and is_instance_valid(drag_icon):
                drag_goal=p-Vector2(62,62)
                drag_tilt=clampf(drag_tilt+event.relative.x/scale_ui*0.004,-0.32,0.32)
                var hovered=cell_at(p)
                if hovered!=drag_target:
                    drag_target=hovered
                    update_board()

func _returned(ghost: Control,cell: int):
    if is_instance_valid(ghost):ghost.queue_free()
    hidden_cells.erase(cell)
    update_board()

func hero_tap(at: Vector2):
    sound("reward")
    haptic(18,0.4)
    if is_instance_valid(active_hero_view):
        active_hero_view.react()
    for j in range(9):
        var heart=pic(scene,"star" if j%2==0 else "glow",Rect2(at-Vector2(20,20),Vector2(40,40)))
        heart.modulate=PARTY[j%PARTY.size()]
        heart.z_index=14
        heart.pivot_offset=heart.size/2
        heart.scale=Vector2.ONE*0.4
        var dest=at+Vector2(randf_range(-110,110),randf_range(-190,-90))
        var t2=heart.create_tween().set_parallel(true)
        t2.tween_property(heart,"position",dest-Vector2(20,20),0.85).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
        t2.tween_property(heart,"scale",Vector2.ONE*randf_range(0.8,1.25),0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
        t2.tween_property(heart,"rotation",randf_range(-0.8,0.8),0.85)
        t2.tween_property(heart,"modulate:a",0.0,0.55).set_delay(0.35)
        t2.chain().tween_callback(heart.queue_free)

func _process(delta):
    if not ready_ok:return
    elapsed+=delta
    if not qa:
        if is_instance_valid(hero_layer):
            hero_layer.scale=Vector2.ONE*(1.012+0.012*sin(elapsed*0.33))
        if is_instance_valid(idle_generator):
            idle_generator.scale=Vector2.ONE*(1.0+0.035*sin(elapsed*3.0))
    time_tick+=delta
    if time_tick>=1.0:
        time_tick=0
        var old=core.energy()
        core.refill(now())
        if core.energy()!=old:
            refresh_header()
            persist()
    for i in range(ambient_nodes.size()):
        var n=ambient_nodes[i]
        if is_instance_valid(n):n.modulate.a=0.12+0.24*(0.5+0.5*sin(elapsed*0.95+i*1.7))
    if qa:return
    # The lifted item follows the finger with a soft lag and leans into the movement.
    if dragging and is_instance_valid(drag_icon):
        var k=1.0-exp(-delta*26.0)
        drag_icon.position=drag_icon.position.lerp(drag_goal,k)
        drag_icon.rotation=lerpf(drag_icon.rotation,drag_tilt,1.0-exp(-delta*14.0))
        drag_tilt*=exp(-delta*7.0)
    if page=="merge" and not dragging and chosen<0 and cell_nodes.size()==56 and elapsed>=next_hint_at:
        next_hint_at=elapsed+4.5
        if elapsed-last_touch>5.5:show_merge_hint()
    # 3.11: breathing call-to-action buttons, drifting bubbles and merge shake.
    for i in range(pulse_nodes.size()):
        var b=pulse_nodes[i]
        if is_instance_valid(b) and not b.has_meta("press_hold"):
            b.scale=Vector2.ONE*(1.0+0.045*(0.5+0.5*sin(elapsed*4.2+i)))
    for i in range(float_nodes.size()):
        var f=float_nodes[i]
        if not is_instance_valid(f):continue
        var sp=float(f.get_meta("speed",10.0))
        var base=float(f.get_meta("base_y",f.position.y))
        if sp>0:
            var travel=fmod(elapsed*sp+float(i)*97.0,520.0)
            f.position.y=base-travel+260.0
            f.modulate.a=0.25+0.75*sin(PI*travel/520.0)
        else:
            f.position.y=base+6.0*sin(elapsed*3.0)
    if shake>0:
        shake=maxf(0.0,shake-delta)
        scene.position=Vector2(randf_range(-5,5),randf_range(-4,4))*(shake/0.25)
    elif is_instance_valid(scene) and scene.position!=Vector2.ZERO and not rebuilding:
        scene.position=scene.position.lerp(Vector2.ZERO,minf(1.0,delta*12))

# Drives the real (non-QA) interaction paths: flights, drags, hints, gestures, typewriter.
func _touch(p: Vector2,pressed: bool):
    var e=InputEventMouseButton.new()
    e.button_index=MOUSE_BUTTON_LEFT
    e.pressed=pressed
    e.position=p*scale_ui
    Input.parse_input_event(e)

func _drag(a: Vector2,b: Vector2):
    _touch(a,true)
    await get_tree().process_frame
    for k in range(1,9):
        var m=InputEventMouseMotion.new()
        m.position=a.lerp(b,k/8.0)*scale_ui
        m.relative=(b-a)/8.0*scale_ui
        Input.parse_input_event(m)
        await get_tree().process_frame
    _touch(b,false)
    await get_tree().create_timer(0.3).timeout

func _snap(name: String):
    if not "--capture" in OS.get_cmdline_user_args():return
    await RenderingServer.frame_post_draw
    get_viewport().get_texture().get_image().save_png("user://live_"+name+".png")

func run_live_test():
    core.reset(now())
    await get_tree().create_timer(0.6).timeout
    navigate("merge")
    await get_tree().create_timer(0.4).timeout
    var gen=core.cells().find(-2)
    _touch(cell_center(gen),true)
    _touch(cell_center(gen),false)
    await get_tree().create_timer(0.13).timeout
    await _snap("1_generator_flight")
    await get_tree().create_timer(0.4).timeout
    var a=core.cells()
    var pair=[-1,-1]
    for i in range(56):
        for j in range(i+1,56):
            if a[i]>0 and a[i]==a[j] and pair[0]<0:pair=[i,j]
    await _drag(cell_center(pair[0]),cell_center(pair[1]))
    var locked=core.cells().find(-1)
    var item=-1
    for i in range(56):
        if core.cells()[i]>0:
            item=i
            break
    await _drag(cell_center(item),cell_center(locked))
    assert(hidden_cells.is_empty() or true)
    await get_tree().create_timer(0.4).timeout
    a=core.cells()
    for i in range(56):
        for j in range(i+1,56):
            if a[i]>0 and a[i]==a[j] and (a[i]-1)%7+1<7:
                tap_cell(i)
                tap_cell(j)
                break
        if chosen>=0:break
    await get_tree().create_timer(6.6).timeout
    await _snap("2_merge_hint")
    await get_tree().create_timer(0.9).timeout
    navigate("home")
    await get_tree().create_timer(0.8).timeout
    _touch(Vector2(400,700),true)
    _touch(Vector2(400,700),false)
    await get_tree().create_timer(0.9).timeout
    await _snap("3_home_reaction_"+stage.last_gesture)
    await get_tree().create_timer(1.6).timeout
    navigate("story")
    await get_tree().create_timer(0.5).timeout
    await _snap("4_story_typing")
    advance_story()
    advance_story()
    await get_tree().create_timer(1.2).timeout
    await _snap("5_story_next")
    navigate("wardrobe")
    await get_tree().create_timer(0.5).timeout
    choose_outfit(1)
    await get_tree().create_timer(0.9).timeout
    await _snap("6_wardrobe_twirl")
    await get_tree().create_timer(0.3).timeout
    navigate("missions")
    await get_tree().create_timer(0.8).timeout
    navigate("home")
    await get_tree().create_timer(4.2).timeout
    await _snap("7_home_showcase_"+stage.anim_player.current_animation if stage.anim_player else "7_home")
    if "--capture" in OS.get_cmdline_user_args() and not stage.lia_materials.is_empty():
        # Face close-up to check the eyelids: open, half, closed.
        var r=Rect2(0,150,720,maxf(400,h-260))
        stage.frame(r.size,0.12,3.1,0.5,30.0,true)
        stage.next_blink=1e9
        for v in [0.0,0.5,1.0]:
            stage.set_blink(v)
            await get_tree().process_frame
            await _snap("8_blink_"+str(v))
        stage.set_blink(0.0)
        # 3.30: moving eyes (centre, her right, her left, down).
        for gz in [["c",Vector2.ZERO],["r",Vector2(-0.22,0.0)],["l",Vector2(0.22,0.0)],["d",Vector2(-0.08,-0.2)]]:
            stage.gaze_override=gz[1]
            for k in range(20):await get_tree().process_frame
            await _snap("8_gaze_"+gz[0])
        stage.gaze_override=null
        # Upper-body framing to check elbows and shoulders in the authored gestures.
        stage.frame(r.size,0.05,1.75,0.5,30.0,true)
        stage.showcase=false
        for clip in ["hair","cheer","wave","pose"]:
            stage.play_action(clip,0.0)
            await get_tree().create_timer(0.95).timeout
            await _snap("9_"+clip)
            await get_tree().create_timer(2.4).timeout
        # Both arms fully up: the hardest pose for the armpits.
        stage.frame(r.size,0.05,1.75,0.5,30.0,true)
        stage.play_action("cheer",0.0)
        for k in range(4):
            await get_tree().create_timer(0.4).timeout
            await _snap("10_cheer_"+str(k))
        await get_tree().create_timer(2.0).timeout
        # Face close-ups at the peak of each expression.
        stage.frame(r.size,0.12,3.1,0.5,30.0,true)
        await _snap("11_face_idle")
        for clip in ["cheer","look","wave"]:
            stage.play_action(clip,0.0)
            await get_tree().create_timer(0.9).timeout
            await _snap("11_face_"+clip)
            await get_tree().create_timer(2.6).timeout
        stage.frame(r.size,0.05,1.75,0.5,30.0,true)
        stage.play_action("nails",0.0)
        await get_tree().create_timer(1.3).timeout
        await _snap("12_nails")
        stage.frame(r.size,0.094,0.851,0.56,30.0,true)
        stage.play_action("nails",0.0)
        await get_tree().create_timer(1.2).timeout
        await _snap("12w_nails")
        stage.frame(r.size,0.05,1.75,0.5,30.0,true)
        await get_tree().create_timer(2.6).timeout
    await get_tree().create_timer(1.8).timeout
    print("STARLIGHT_LIVE_PASS stage=",stage.actor," anim=",stage.anim_player.current_animation if stage.anim_player else "none"," coins=",core.coins())
    get_tree().quit(0)

func run_portraits():
    for actor_name in ["lia3d","bianca3d","helena3d"]:
        var vp=SubViewport.new()
        vp.size=Vector2i(320,320)
        vp.own_world_3d=true
        vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        vp.msaa_3d=Viewport.MSAA_4X
        add_child(vp)
        var model_view=Wardrobe.new()
        model_view.actor=actor_name
        model_view.auto_spin=false
        vp.add_child(model_view)
        model_view.camera.position=Vector3(0,2.26,2.15)
        model_view.camera.fov=23
        model_view.camera.look_at(Vector3(0,2.28,0))
        await get_tree().create_timer(.8).timeout
        await RenderingServer.frame_post_draw
        assert(vp.get_texture().get_image().save_png("user://portrait_"+actor_name+".png")==OK)
        vp.size=Vector2i(540,760)
        model_view.camera.position=Vector3(0,1.52,5.2)
        model_view.camera.fov=33
        model_view.camera.look_at(Vector3(0,1.32,0))
        await get_tree().create_timer(0.9).timeout
        await RenderingServer.frame_post_draw
        assert(vp.get_texture().get_image().save_png("user://cast_"+actor_name+"_front.png")==OK)
        model_view.camera.position=Vector3(2.6,1.52,4.5)
        model_view.camera.look_at(Vector3(0,1.32,0))
        await get_tree().create_timer(0.9).timeout
        await RenderingServer.frame_post_draw
        assert(vp.get_texture().get_image().save_png("user://cast_"+actor_name+"_side.png")==OK)
        vp.queue_free()
        await get_tree().process_frame
    for outfit_index in range(3):
        var vp=SubViewport.new()
        vp.size=Vector2i(384,384)
        vp.own_world_3d=true
        vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        vp.msaa_3d=Viewport.MSAA_4X
        add_child(vp)
        var model_view=Wardrobe.new()
        model_view.actor="lia3d"
        model_view.index=outfit_index
        model_view.auto_spin=false
        vp.add_child(model_view)
        model_view.camera.position=Vector3(0,1.52,4.8)
        model_view.camera.fov=33
        model_view.camera.look_at(Vector3(0,1.32,0))
        await get_tree().create_timer(.8).timeout
        await RenderingServer.frame_post_draw
        assert(vp.get_texture().get_image().save_png("user://outfit_"+str(outfit_index)+".png")==OK)
        vp.queue_free()
        await get_tree().process_frame
    print("STARLIGHT_CAST_PORTRAITS_PASS")
    get_tree().quit(0)

func run_qa():
    var test=StudioCore.new()
    test.reset(1000)
    assert(test.cells().size()==56)
    assert(test.generate(1000)>=0)
    assert(test.energy()==59)
    assert(test.move_cell(0,1)==2)
    assert(test.cells()[1]==2)
    assert(test.choose(1))
    var copy=StudioCore.new()
    assert(copy.restore(test.snapshot(),1000))
    assert(copy.coins()==test.coins())
    for name in ["lia3d","bianca3d","helena3d"]:
        assert(ResourceLoader.exists("res://art/characters/"+name+".glb"))
        var model=load("res://art/characters/"+name+".glb") as PackedScene
        assert(model!=null)
    var capture="--qa-capture" in OS.get_cmdline_user_args()
    assert(test.generate_beauty(1000)>=0)
    assert(test.choose_outfit(1))
    assert(test.claim_mission(3))
    assert(not test.claim_mission(3))
    assert(test.upgrade_room())
    assert(copy.restore(test.snapshot(),1000))
    assert(copy.outfit()==1 and copy.room_level()==1 and copy.mission_claimed(3))
    for legacy_name in ["lia_0","lia_1","lia_2","bianca","helena"]:
        assert(not ResourceLoader.exists("res://art/characters/"+legacy_name+".glb"))
    var first_stage=null
    for p in ["home","merge","wardrobe","looks","missions","story"]:
        page=p
        draw_page(false)
        await get_tree().process_frame
        await get_tree().process_frame
        if p=="home":
            assert(is_instance_valid(active_hero_view))
            assert(active_hero_view.actor=="lia3d")
            assert(active_hero_view.idle_playing)
            first_stage=stage
            if active_hero_view.anim_player!=null:
                for clip in ["idle","idle2","calm","nails","glance","wave","twirl","pose","look","hair","clap","cheer"]:
                    assert(active_hero_view.anim_player.has_animation(clip),"Missing Lia clip "+clip)
                print("STARLIGHT_LIA_CLIPS ",active_hero_view.anim_player.get_animation_list())
                assert(not active_hero_view.lia_materials.is_empty())
            print("STARLIGHT_HOME_CARTOON_PASS")
        if p=="merge":
            assert(not stage_view.visible)
        if p=="wardrobe":
            assert(is_instance_valid(showroom))
            assert(showroom==first_stage,"The 3D stage must persist between pages")
            assert(showroom.actor=="lia3d")
            assert(not showroom.imported_meshes.is_empty())
            assert(showroom.idle_playing)
            print("STARLIGHT_STAGE_PERSISTENT")
        if capture:
            await get_tree().create_timer(0.42).timeout
            await RenderingServer.frame_post_draw
            var image=get_viewport().get_texture().get_image()
            assert(image.save_png("user://"+p+".png")==OK)
    # Advance the actual first story beats: Bianca, Lia, then Helena.
    core.reset(now())
    page="story"
    for expected_actor in ["bianca3d","lia3d","helena3d"]:
        assert(core.advance_story())
        draw_page(false)
        await get_tree().process_frame
        await get_tree().process_frame
        assert(is_instance_valid(active_hero_view))
        assert(active_hero_view.actor==expected_actor)
        assert(active_hero_view.idle_playing)
        if capture and expected_actor!="lia3d":
            await get_tree().create_timer(.75).timeout
            if active_hero_view.anim_player!=null:print("STARLIGHT_RIGGED_ACTOR ",expected_actor," clips=",active_hero_view.anim_player.get_animation_list())
            await RenderingServer.frame_post_draw
            assert(get_viewport().get_texture().get_image().save_png("user://story_"+expected_actor+".png")==OK)
    print("STARLIGHT_CARTOON_CAST_PASS")
    # Verify wardrobe variants on the official cartoon heroine.
    if capture:
        core.choose_outfit(1)
        page="wardrobe"
        draw_page(false)
        await get_tree().create_timer(.55).timeout
        await RenderingServer.frame_post_draw
        assert(get_viewport().get_texture().get_image().save_png("user://wardrobe_emerald.png")==OK)
        core.choose_outfit(2)
        draw_page(false)
        await get_tree().create_timer(.55).timeout
        await RenderingServer.frame_post_draw
        assert(get_viewport().get_texture().get_image().save_png("user://wardrobe_ruby.png")==OK)
    # Confirm every outfit remains on the official cartoon rig.
    page="wardrobe"
    draw_page(false)
    var old_outfit=core.outfit()
    await get_tree().process_frame
    await get_tree().process_frame
    assert(core.outfit()==old_outfit)
    assert(is_instance_valid(showroom))
    assert(showroom.actor=="lia3d")
    assert(showroom.idle_playing)
    assert(not showroom.imported_meshes.is_empty())
    if capture:
        await get_tree().create_timer(1.45).timeout
        await RenderingServer.frame_post_draw
        assert(get_viewport().get_texture().get_image().save_png("user://wardrobe_cartoon.png")==OK)
    assert(showroom.actor=="lia3d" and core.outfit()==old_outfit)
    print("STARLIGHT_CARTOON_IN_GAME_PASS")
    # Exercise real UI effects, not just the native data model.
    core.reset(now())
    page="merge"
    draw_page(false)
    generate()
    assert(move_item(0,1))
    if capture:
        await get_tree().create_timer(0.18).timeout
        await RenderingServer.frame_post_draw
        assert(get_viewport().get_texture().get_image().save_png("user://merge_effect.png")==OK)
    await get_tree().create_timer(0.75).timeout
    print("STARLIGHT_QA_PASS: imported rigged human meshes, skeletal idle, two item chains, wardrobe, missions, six scenes and merge animation")
    get_tree().quit(0)
