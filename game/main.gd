extends Control
const Showroom=preload("res://showroom.gd")
const INK=Color("#392332")
const WINE=Color("#773454")
const CREAM=Color("#fff7eb")
const GOLD=Color("#edc682")
const ITEM_NAMES=["","Carretel","Tecido","Laço","Kit de costura","Perfume","Bolsa","Vestido"]
const ICONS=["","spool","fabric","bow","kit","perfume","bag","dress"]
const LOOK_NAMES=["Perfume Aurora","Anel de cristal","Bolsa Rubi"]
const LOOK_ART=["perfume","ring","bag"]
const DIALOGUE=[
    "A luz da manhã entra pelo ateliê. Lia recebe um convite que pode mudar sua carreira.",
    "Bianca: Preciso de um figurino inesquecível. Minha estreia é amanhã.",
    "Lia: Vamos criar algo que seja só seu. Cada detalhe contará uma história.",
    "Helena: A primeira coleção começa agora. Prepare os materiais e conquiste a confiança de Bianca.",
    "O Ateliê Aurora está ganhando vida. Entregue pedidos para abrir novas oportunidades."
]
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

func _ready():
    qa="--qa-smoke" in OS.get_cmdline_user_args() or "--qa-capture" in OS.get_cmdline_user_args()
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
    if qa:call_deferred("run_qa")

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
    var bg=Color("#e7bb74") if primary else Color("#41263e")
    var edge=Color("#f7dbac") if primary else Color("#93687e")
    b.add_theme_stylebox_override("normal",button_surface(bg,edge,true))
    b.add_theme_stylebox_override("hover",button_surface(bg.lightened(0.09),edge.lightened(0.1),true))
    b.add_theme_stylebox_override("pressed",button_surface(bg.darkened(0.12),edge,false))
    b.set_meta("primary",primary)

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
    var t=b.create_tween()
    b.set_meta("press_tween",t)
    t.tween_property(b,"scale",Vector2.ONE*(0.94 if pressed else 1.0),0.08 if pressed else 0.23).set_trans(Tween.TRANS_QUAD if pressed else Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func button(parent: Node,r: Rect2,txt: String,icon: String,act: Callable,primary=false,compact=false) -> Button:
    var b=Button.new()
    b.focus_mode=Control.FOCUS_NONE
    var fg=INK if primary else CREAM
    skin_button(b,primary)
    place(b,parent,r)
    b.pivot_offset=r.size/2
    # Soft inset sheen and a fine highlight, beneath the icon and text.
    panel(b,Rect2(12,5,r.size.x-24,2),Color(1,1,1,0.13),Color.TRANSPARENT,1)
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
    b.button_down.connect(func():press_animation(b,true))
    b.button_up.connect(func():press_animation(b,false))
    return b

func sound(name: String):
    if qa:return
    audio.stream=load("res://art/"+name+".wav")
    audio.play()

func navigate(dest: String):
    if page==dest:return
    page=dest
    chosen=-1
    source_cell=-1
    dragging=false
    turning=false
    sound("tap")
    draw_page(true)

func draw_page(animated: bool):
    if is_instance_valid(scene):
        canvas.remove_child(scene)
        scene.queue_free()
    scene=Control.new()
    scene.size=Vector2(720,h)
    scene.mouse_filter=Control.MOUSE_FILTER_IGNORE
    canvas.add_child(scene)
    metrics=[]
    cell_nodes=[]
    cell_icons=[]
    cell_levels=[]
    ambient_nodes=[]
    drag_icon=null
    toast_layer=null
    showroom=null
    hero_layer=null
    idle_generator=null
    idle_sparkle=null
    drag_target=-1
    match page:
        "home":home()
        "merge":merge_page()
        "looks":looks()
        "story":story_page()
    header()
    navigation()
    if animated:
        scene.modulate.a=0
        scene.position.y=10
        var t=scene.create_tween().set_parallel(true)
        t.tween_property(scene,"modulate:a",1.0,0.22)
        t.tween_property(scene,"position:y",0.0,0.26).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)

func background(hero=false):
    panel(scene,Rect2(0,0,720,h),Color("#251827"),Color.TRANSPARENT,0)
    if hero:
        # Reserve the header area. The portrait is no longer hidden behind the HUD.
        var frame=Control.new()
        frame.clip_contents=true
        frame.mouse_filter=Control.MOUSE_FILTER_IGNORE
        place(frame,scene,Rect2(0,150,720,maxf(400,h-260)))
        hero_layer=pic(frame,"hero_feature.jpg",Rect2(0,0,720,frame.size.y),true)
        hero_layer.pivot_offset=Vector2(360,frame.size.y*0.16)
        fade(scene,Rect2(0,150,720,65),Color(0.15,0.09,0.16,0.50),Color(0.15,0.09,0.16,0))
        fade(scene,Rect2(0,h-440,720,330),Color(0.15,0.09,0.16,0),Color(0.15,0.09,0.16,0.99))
    else:
        pic(scene,"backdrop",Rect2(0,0,720,h),true).modulate=Color("#a18c9a")
        fade(scene,Rect2(0,0,720,h),Color(0.15,0.09,0.16,0.86),Color(0.15,0.09,0.16,0.98))

func header():
    var top=panel(scene,Rect2(14,12,692,138),Color("#32182d"),Color("#d1a96b"),24,true)
    panel(top,Rect2(7,6,678,124),Color.TRANSPARENT,Color("#75485e"),19)
    panel(top,Rect2(13,8,80,80),GOLD,Color("#ffebbc"),40,true)
    pic(top,"hero_head",Rect2(17,12,72,72))
    var brand=label(top,"STARLIGHT",Rect2(106,3,386,44),37,GOLD,HORIZONTAL_ALIGNMENT_LEFT)
    brand.add_theme_font_override("font",editorial)
    label(top,"A T E L I Ê   A U R O R A",Rect2(108,46,382,26),16,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
    var level=1+floori(core.deliveries()/3.0)
    label(top,"NÍVEL "+str(level),Rect2(505,9,165,28),19,CREAM,HORIZONTAL_ALIGNMENT_RIGHT,true)
    var progress=panel(top,Rect2(524,48,145,9),Color("#62354c"),Color.TRANSPARENT,4)
    var filled=145.0*float(core.deliveries()%3)/3.0
    if filled>0:panel(progress,Rect2(0,0,filled,9),GOLD,Color.TRANSPARENT,4)
    var values=[core.energy(),core.coins(),core.stars()]
    var names=["energy","coin","star"]
    for i in range(3):
        var m=panel(top,Rect2(12+i*224,92,218,36),Color("#502a43"),Color("#a47772"),18)
        panel(m,Rect2(5,3,208,14),Color(1,1,1,0.05),Color.TRANSPARENT,7)
        pic(m,names[i],Rect2(4,-8,51,51))
        var number=label(m,str(values[i]),Rect2(57,0,149,36),24,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true)
        number.pivot_offset=number.size/2
        metrics.append(number)

func refresh_header():
    if metrics.size()!=3:return
    var values=[core.energy(),core.coins(),core.stars()]
    for i in range(3):
        var n=metrics[i]
        if n.text==str(values[i]):continue
        n.text=str(values[i])
        n.scale=Vector2.ONE*1.17
        var t=n.create_tween()
        t.tween_property(n,"scale",Vector2.ONE,0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func navigation():
    var y=h-109
    var dock=panel(scene,Rect2(10,y,700,100),Color("#241a2a"),Color("#8d6b79"),25,true)
    panel(dock,Rect2(8,5,684,89),Color.TRANSPARENT,Color("#70435b"),19)
    var tabs=["home","merge","looks","story"]
    var arts=["home","orders","dress","book"]
    var labels=["Início","Merge","Moda","História"]
    for i in range(4):
        var dest=tabs[i]
        button(dock,Rect2(7+i*173,7,166,86),labels[i],arts[i],func():navigate(dest),page==dest,true)

func home():
    background(true)
    var tag=panel(scene,Rect2(22,174,240,54),Color(0.15,0.05,0.12,0.91),GOLD,18,true)
    pic(tag,"star",Rect2(9,6,42,42))
    label(tag,"COLEÇÃO 01",Rect2(52,0,180,54),21,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    for i in range(9):
        var p=pic(scene,"glow",Rect2(45+((i*151)%620),240+((i*173)%int(maxf(220,h-660))),16+i%3*7,16+i%3*7))
        p.modulate.a=0.35
        ambient_nodes.append(p)
    panel(scene,Rect2(30,h-357,70,3),GOLD,Color.TRANSPARENT,1)
    var title=label(scene,"Lia Moraes",Rect2(28,h-346,660,68),50,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
    title.add_theme_font_override("font",editorial)
    title.add_theme_color_override("font_shadow_color",Color("#321427"))
    title.add_theme_constant_override("shadow_offset_y",3)
    label(scene,"A primeira coleção começa aqui.",Rect2(30,h-281,660,35),22,GOLD)
    var order=panel(scene,Rect2(20,h-237,680,115),Color("#fff2de"),Color("#e7be7c"),22,true)
    panel(order,Rect2(7,6,666,103),Color.TRANSPARENT,Color("#e9cfae"),17)
    pic(order,"client_head",Rect2(12,9,96,96))
    label(order,"PRÓXIMO PEDIDO",Rect2(117,8,340,30),16,WINE,HORIZONTAL_ALIGNMENT_LEFT,true)
    label(order,ITEM_NAMES[core.goal()],Rect2(117,35,315,40),27,INK,HORIZONTAL_ALIGNMENT_LEFT,true)
    pic(order,"coin",Rect2(120,75,32,32))
    label(order,"+"+str(core.reward()),Rect2(156,75,160,32),22,INK)
    button(order,Rect2(464,16,201,84),"JOGAR","orders",func():navigate("merge"),true)

func merge_page():
    background()
    var client=panel(scene,Rect2(18,165,684,140),CREAM,GOLD,22,true)
    pic(client,"client_head",Rect2(12,14,112,112))
    label(client,"BIANCA • PEDIDO "+str(core.deliveries()+1),Rect2(136,9,430,29),18,WINE,HORIZONTAL_ALIGNMENT_LEFT,true)
    order_label=label(client,ITEM_NAMES[core.goal()],Rect2(136,40,302,45),28,INK,HORIZONTAL_ALIGNMENT_LEFT,true)
    pic(client,"coin",Rect2(136,89,32,32))
    label(client,"+"+str(core.reward())+" moedas   +2 estrelas",Rect2(174,87,310,34),19,INK)
    pic(client,ICONS[core.goal()],Rect2(395,29,81,81))
    deliver_btn=button(client,Rect2(490,34,180,70),"Entregar","",deliver,core.can_deliver())
    var gap=5.0
    var cw=(664.0-6*gap)/7
    var ch=minf(cw,maxf(46.0,(h-585.0-7*gap)/8.0))
    var board_y=322.0
    var bh=8*ch+7*gap
    panel(scene,Rect2(17,board_y-8,686,bh+16),Color("#573349"),Color("#d4a56c"),21,true)
    for i in range(56):
        var r=Rect2(28+(i%7)*(cw+gap),board_y+floori(i/7.0)*(ch+gap),cw,ch)
        var tile=panel(scene,r,CREAM,Color("#d9bba6"),11)
        tile.pivot_offset=r.size/2
        cell_nodes.append(tile)
        var icon=pic(tile,"spool",Rect2(1,0,cw-2,ch-2))
        icon.pivot_offset=icon.size/2
        cell_icons.append(icon)
        var badge=panel(tile,Rect2(cw-26,ch-25,24,23),Color("#57364c"),Color("#e4bf8a"),10)
        cell_levels.append(label(badge,"",Rect2(0,0,24,23),14,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true))
    var info_y=board_y+bh+15
    var info_h=maxf(34,minf(65,h-203-info_y))
    var info=panel(scene,Rect2(20,info_y,680,info_h),Color("#f8e6d6"),GOLD,14)
    item_hint=label(info,"Combine dois itens iguais.",Rect2(12,0,656,info_h),20,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    if h-190-info_y-info_h>125:
        var note=panel(scene,Rect2(20,info_y+info_h+10,680,94),Color(0.26,0.10,0.20,0.86),GOLD,15)
        pic(note,"star",Rect2(10,13,65,65))
        label(note,"PROGRESSO DA COLEÇÃO",Rect2(88,6,560,36),19,GOLD,HORIZONTAL_ALIGNMENT_LEFT,true)
        label(note,str(core.deliveries())+" pedidos concluídos · Combine perto das caixas",Rect2(88,44,578,39),18,CREAM)
    button(scene,Rect2(20,h-190,680,66),"Criar material · 1 energia","spool",generate,true)
    update_board()

func update_board():
    if page!="merge" or cell_nodes.size()!=56:return
    var a=core.cells()
    for i in range(56):
        var v=a[i]
        var tile=cell_nodes[i]
        var matching=chosen>=0 and chosen!=i and v>0 and v==a[chosen] and v<7
        var highlighted=chosen==i or drag_target==i
        var bg=Color("#ffedbe") if highlighted else (Color("#b3a196") if v==-1 else (Color("#d1c2c2") if v==0 else (Color("#fff0d2") if matching else CREAM)))
        var edge=Color("#d8a54e") if highlighted or matching else (Color("#967b71") if v==-1 else Color("#c4a9a1"))
        var s=style(bg,edge,11)
        s.border_width_bottom=4 if v!=0 else 2
        if highlighted or matching:
            s.set_border_width_all(3)
            s.shadow_size=5
            s.shadow_color=Color(0.95,0.71,0.30,0.62)
        tile.add_theme_stylebox_override("panel",s)
        cell_icons[i].visible=v!=0 and not (dragging and i==source_cell)
        if v!=0:
            cell_icons[i].texture=tex("locked" if v==-1 else ("generator" if v==-2 else ICONS[v]))
        cell_levels[i].text=str(v) if v>0 else ""
        cell_levels[i].get_parent().visible=v>0
        if v==-2:idle_generator=cell_icons[i]
    item_hint.text=ITEM_NAMES[a[chosen]]+" • nível "+str(a[chosen]) if chosen>=0 and a[chosen]>0 else "Arraste duas peças iguais para combinar."
    if is_instance_valid(deliver_btn) and deliver_btn.get_meta("primary",false)!=core.can_deliver():
        skin_button(deliver_btn,core.can_deliver())
        for child in deliver_btn.get_children():
            if child is Label:child.add_theme_color_override("font_color",INK if core.can_deliver() else CREAM)
    refresh_header()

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

func generate():
    var i=core.generate(now())
    if i<0:
        toast("Energia insuficiente." if i==-1 else "Tabuleiro cheio.")
        return
    chosen=i
    persist()
    update_board()
    sound("tap")
    bump(i)

func deliver():
    var amount=core.reward()
    if core.deliver():
        persist()
        chosen=-1
        draw_page(false)
        sound("reward")
        reward_burst(amount)
    else:toast("Crie o item solicitado por Bianca.")

func move_item(a: int,b: int) -> bool:
    var result=core.move_cell(a,b)
    if result!=0:
        chosen=b
        persist()
        update_board()
        if result==2:
            sound("merge")
            bump(b)
            merge_caption(b)
        return true
    return false

func tap_cell(i: int):
    if i<0:return
    var a=core.cells()
    if a[i]==-2:generate()
    elif a[i]==-1:toast("Combine ao lado para desbloquear.")
    elif i==chosen:
        chosen=-1
        update_board()
    elif chosen>=0 and move_item(chosen,i):pass
    else:
        chosen=i if a[i]>0 else -1
        update_board()

func looks():
    background()
    var collection_title=label(scene,"Coleção Aurora",Rect2(24,163,672,45),37,GOLD,HORIZONTAL_ALIGNMENT_CENTER)
    collection_title.add_theme_font_override("font",editorial)
    label(scene,"Acessórios de luxo • visualização 3D",Rect2(24,207,672,35),20,CREAM,HORIZONTAL_ALIGNMENT_CENTER)
    var view_h=minf(625,maxf(280,h-620))
    showroom_rect=Rect2(24,254,672,view_h)
    panel(scene,Rect2(16,246,688,view_h+16),GOLD,Color("#fbe5b3"),20,true)
    var sc=SubViewportContainer.new()
    sc.stretch=true
    sc.mouse_filter=Control.MOUSE_FILTER_IGNORE
    place(sc,scene,showroom_rect)
    var vp=SubViewport.new()
    vp.size=Vector2i(672,int(view_h))
    vp.own_world_3d=true
    vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    vp.msaa_3d=Viewport.MSAA_2X
    sc.add_child(vp)
    showroom=Showroom.new()
    showroom.index=core.look()
    vp.add_child(showroom)
    var y=showroom_rect.end.y+17
    label(scene,LOOK_NAMES[core.look()],Rect2(20,y,680,42),29,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true)
    label(scene,"Deslize para girar",Rect2(20,y+43,680,28),17,GOLD,HORIZONTAL_ALIGNMENT_CENTER)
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

func story_page():
    background(true)
    var heading=panel(scene,Rect2(21,171,678,62),Color(0.26,0.10,0.20,0.91),GOLD,17,true)
    label(heading,"CAPÍTULO 01 • A ESTREIA",Rect2(5,0,668,62),25,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    if core.story()==1:
        pic(scene,"client_portrait.jpg",Rect2(120,238,480,h-650),true)
    elif core.story()==3:
        pic(scene,"helena_portrait.jpg",Rect2(120,238,480,h-650),true)
    var p=panel(scene,Rect2(19,h-421,682,293),CREAM,GOLD,23,true)
    var who="BIANCA" if core.story()==1 else ("HELENA" if core.story()==3 else "ATELIÊ AURORA")
    label(p,who,Rect2(22,13,638,38),21,WINE,HORIZONTAL_ALIGNMENT_LEFT,true)
    var text=label(p,DIALOGUE[mini(4,core.story())],Rect2(22,56,638,137),25,INK)
    text.clip_text=false
    text.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    button(p,Rect2(20,207,642,68),"Ir aos pedidos" if core.story()>=4 else "Continuar","book",advance_story,true)

func advance_story():
    core.advance_story()
    persist()
    sound("tap")
    if core.story()>=5:navigate("merge")
    else:draw_page(false)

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
            if page=="merge":
                source_cell=cell_at(p)
                dragging=false
            if page=="looks" and showroom_rect.has_point(p):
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
                    if is_instance_valid(drag_icon):drag_icon.queue_free()
                    drag_icon=null
                    if not move_item(source,dest):update_board()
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
                var lift=drag_icon.create_tween()
                lift.tween_property(drag_icon,"scale",Vector2.ONE,0.20).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
            if dragging and is_instance_valid(drag_icon):
                drag_icon.position=p-Vector2(62,62)
                var hovered=cell_at(p)
                if hovered!=drag_target:
                    drag_target=hovered
                    update_board()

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
    var capture="--qa-capture" in OS.get_cmdline_user_args()
    for p in ["home","merge","looks","story"]:
        page=p
        draw_page(false)
        await get_tree().process_frame
        await get_tree().process_frame
        if capture:
            await get_tree().create_timer(0.42).timeout
            await RenderingServer.frame_post_draw
            var image=get_viewport().get_texture().get_image()
            assert(image.save_png("user://"+p+".png")==OK)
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
    print("STARLIGHT_QA_PASS: native core, four scenes and merge animation")
    get_tree().quit(0)
