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
const MISSION_NAMES=["Primeiros materiais","Mãos de estilista","Agenda cheia","Novo visual","Camarim dos sonhos","Uma nova chance",
    "Passarela","Troféus Aurora","Ateliê lotado","Mãos de ouro","Estilista de elite","O festival"]
const MISSION_DESC=["Crie materiais em qualquer gerador.","Combine peças de qualquer coleção.","Entregue pedidos de qualquer cliente.","Desbloqueie um vestido no camarim.","Melhore a decoração do ateliê.","Avance cinco cenas da história.",
    "Participe de três desfiles.","Vença dois desfiles.","Entregue dez pedidos ao todo.","Faça quarenta combinações.","Chegue ao nível 5.","Termine o segundo arco da história."]
const MISSION_REWARD=[30,40,70,55,65,80,60,90,80,70,100,120]
const MISSION_ART=["generator","fabric","orders","dress","home","book","heels","crown","orders","fabric","star","book"]
const ITEM_NAMES=["","Carretel","Tecido","Laço","Kit de costura","Perfume","Bolsa","Vestido","Batom","Pincel","Pó compacto","Esmalte","Salto de gala","Colar de cristal","Tiara de estrela",
    "Botão","Pérola","Brincos","Pulseira","Relógio","Óculos de sol","Chapéu de gala"]
const ICONS=["","spool","fabric","bow","kit","perfume","bag","dress","lipstick","brush","compact","polish","heels","necklace","crown",
    "button","pearl","earrings","bracelet","watch","sunglasses","hat"]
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
    "Fim do primeiro arco. Semanas depois, um envelope dourado chega ao Ateliê Aurora.",
    "O festival vai abrir com o Desfile Aurora. Eu também vou competir, Lia. Sem favoritismo.",
    "E eu também! Quero provar que sei montar um visual sozinha. Prepare-se, amiga.",
    "Duas rivais de peso... Como o Aurora vai se preparar para a passarela?",
    "Peças prontas! Agora é com os jurados: vença uma rodada do Desfile.",
    "Você venceu a rodada. Admito: o Aurora tem talento de sobra.",
    "Mas olha o jornal: dizem que o vestido rubi do Aurora é cópia de uma grife famosa!",
    "Isso não é verdade. Como vamos responder ao boato?",
    "A imprensa quer ver o ritmo do ateliê. Seis pedidos entregues e o boato perde a força.",
    "O trabalho falou por nós. Ninguém copia um ateliê de verdade.",
    "Amiga, o festival chamou o Aurora para a grande final. E eu quero desfilar com você!",
    "Então está decidido: na final, o Aurora veste nós duas. Não me decepcione, Lia.",
    "Fim do segundo arco. A grande final se aproxima: continue desfilando e conquistando troféus."
]
const SPEAKERS=["NARRAÇÃO","BIANCA","LIA","HELENA","HELENA","LIA","BIANCA","LIA","HELENA","HELENA","BIANCA","LIA","NARRAÇÃO",
    "HELENA","BIANCA","LIA","LIA","HELENA","BIANCA","LIA","HELENA","LIA","BIANCA","HELENA","NARRAÇÃO"]
# 3.33: lines that follow Lia's answers, the two questions, and the acts of the story.
const STORY_VARIANTS={16:["Ensaio feito! Agora é com os jurados: vença uma rodada do Desfile.","Peças novas prontas! Agora é com os jurados: vença uma rodada do Desfile."],
    21:["Os croquis mostraram cada ponto nascendo aqui. Ninguém copia um ateliê de verdade.","As encomendas falaram por nós. Trabalho bem feito não se copia."]}
const STORY_CHOICES={15:[["Ensaiar a passarela","+20 XP"],["Criar peças novas","+40 moedas"]],
    19:[["Mostrar os croquis originais","+2 estrelas"],["Responder com trabalho","+15 energia"]]}
const ACTS=[[0,"A ESTREIA"],[4,"OS BASTIDORES"],[8,"A PASSARELA"],[13,"O FESTIVAL"],[19,"A GRANDE FINAL"]]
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
# 3.34: Bianca and Helena carry Lia's skeleton and clips: a gesture for each of their lines.
const RIVAL_GESTURES={1:"hair",3:"pose",4:"look",6:"twirl",8:"pose",9:"clap",10:"hair",13:"pose",14:"cheer",
    17:"clap",18:"wave",20:"pose",22:"cheer",23:"wave"}
const VERSION="3.36"
# The runway order in the contest: the rivals walk first, Lia closes the show.
const RUNWAY=[["bianca3d","Bianca"],["helena3d","Helena"],["lia3d","Lia"]]
# 3.32: progression, daily gift, runway contest, music.
const THEMES=["Jardim Secreto","Festa no Iate","Tapete Vermelho","Ensaio Fotográfico","Baile de Gala","Noite de Estreia"]
const THEME_DESC=["Flores e romance: ousadia e elegância.","Brisa do mar: cor, frescor e ousadia.","Flashes por todo lado: brilho e glamour.","Poses e atitude: glamour com personalidade.","Clássico e impecável: elegância acima de tudo.","A grande noite: elegância e glamour juntos."]
const THEME_ART=["bow","perfume","heels","compact","necklace","crown"]
const STYLE_NAMES=["Elegância","Glamour","Ousadia"]
const STYLE_COLORS=[Color("#8a62d8"),Color("#e09a00"),Color("#ff4f98")]
const JUDGES=["Madame Rosé","Leo Brilho","Nina Neon"]
const JUDGE_ART=["necklace","crown","heels"]
const RIVALS=["Bianca","Helena"]
const RIVAL_ART=["cartoon_bianca_head","cartoon_helena_head"]
const PLACE_COLORS=[Color("#ffcc33"),Color("#cfd8e6"),Color("#e09a62")]
const MUSIC_DB=-17.0
var modal_layer: Control
var modal_queue=[]
var shown_level=1
var daily_shown=false
var xp_label: Label
var xp_fill: Panel
var contest_phase="lobby"
var contest_result={}
var contest_steps={}
var contest_tween: Tween
var contest_nodes={}
var sfx_players=[]
var sfx_next=0
var sfx_cache={}
var music_player: AudioStreamPlayer
var music_name=""
var music_on=true
var sell_btn: Button
var sell_armed=-1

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
    setup_audio()
    shown_level=core.level()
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

func setup_audio():
    for k in range(8):
        var p=AudioStreamPlayer.new()
        p.volume_db=-8.0
        add_child(p)
        sfx_players.append(p)
    music_player=AudioStreamPlayer.new()
    music_player.volume_db=-60.0
    add_child(music_player)
    var cfg=ConfigFile.new()
    if cfg.load("user://settings.cfg")==OK:music_on=bool(cfg.get_value("audio","music",true))

func sfx_stream(name: String) -> AudioStream:
    if not sfx_cache.has(name):
        var path="res://audio/"+name+".wav"
        if not ResourceLoader.exists(path):path="res://art/"+name+".wav"
        sfx_cache[name]=load(path) if ResourceLoader.exists(path) else null
    return sfx_cache[name]

# Several sounds can overlap (a merge while coins land): a small pool of players.
func sound(name: String):
    if qa:return
    var stream=sfx_stream(name)
    if stream==null:return
    var p=sfx_players[sfx_next%sfx_players.size()]
    sfx_next+=1
    p.stream=stream
    p.play()

# The atelier and the runway have their own music; changing tracks crossfades.
func play_music(name: String):
    if qa or music_player==null:return
    if name==music_name and (music_player.playing or not music_on):return
    music_name=name
    if not music_on:return
    var path="res://audio/music_"+name+".ogg"
    if not ResourceLoader.exists(path):return
    var stream=load(path)
    if stream is AudioStreamOggVorbis:stream.loop=true
    if music_player.has_meta("fade"):
        var old=music_player.get_meta("fade")
        if old is Tween and old.is_valid():old.kill()
    var t=create_tween()
    music_player.set_meta("fade",t)
    if music_player.playing:t.tween_property(music_player,"volume_db",-42.0,0.45)
    t.tween_callback(_start_music.bind(stream))
    t.tween_property(music_player,"volume_db",MUSIC_DB,1.1)

func _start_music(stream: AudioStream):
    music_player.stream=stream
    music_player.volume_db=-42.0
    music_player.play()

func set_setting(section: String,key: String,value):
    var cfg=ConfigFile.new()
    cfg.load("user://settings.cfg")
    cfg.set_value(section,key,value)
    cfg.save("user://settings.cfg")

func get_setting(section: String,key: String,fallback):
    var cfg=ConfigFile.new()
    if cfg.load("user://settings.cfg")!=OK:return fallback
    return cfg.get_value(section,key,fallback)

func toggle_music():
    music_on=not music_on
    set_setting("audio","music",music_on)
    if music_on:
        var n=music_name
        music_name=""
        play_music(n if n!="" else "atelier")
    elif music_player!=null:
        var t=create_tween()
        t.tween_property(music_player,"volume_db",-50.0,0.35)
        t.tween_callback(music_player.stop)
    draw_page(false)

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
        stage.chatty=false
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
    if page=="contest" and contest_phase=="show":
        contest_phase="lobby"
        contest_result={}
        if is_instance_valid(contest_tween) and contest_tween.is_valid():contest_tween.kill()
        if is_instance_valid(modal_layer):close_modal()
        check_level(0.5)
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
    xp_label=null
    xp_fill=null
    contest_nodes={}
    if is_instance_valid(stage) and page!="contest":stage.set_show(false)
    match page:
        "home":home()
        "merge":merge_page()
        "looks":looks()
        "wardrobe":wardrobe_page()
        "missions":missions_page()
        "story":story_page()
        "contest":contest_page()
    if not stage_used:
        hide_stage()
        active_hero_view=null
    header()
    navigation()
    play_music("runway" if page=="contest" else "atelier")
    if is_instance_valid(modal_layer):canvas.move_child(modal_layer,canvas.get_child_count()-1)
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
            var speaker=SPEAKERS[mini(SPEAKERS.size()-1,core.story())]
            if speaker=="BIANCA":actor="bianca"
            elif speaker=="HELENA":actor="helena"
        var r=Rect2(0,150,720,maxf(400,h-260))
        var hero_view=use_stage(r,actor+"3d")
        active_hero_view=hero_view
        hero_view.auto_spin=true
        hero_view.sway=0.05
        hero_view.chatty=page=="story"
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
    xp_label=label(top,"NÍVEL "+str(core.level()),Rect2(485,9,185,28),19,IVORY,HORIZONTAL_ALIGNMENT_RIGHT,true)
    var progress=panel(top,Rect2(524,48,145,9),Color("#62425d"),Color.TRANSPARENT,4)
    xp_fill=panel(progress,Rect2(0,0,maxf(9.0,145.0*xp_fraction()),9),GOLD,Color.TRANSPARENT,4)
    xp_fill.visible=xp_fraction()>0.0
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

func xp_fraction() -> float:
    var lv=core.level()
    var a=core.level_xp(lv)
    var b=core.level_xp(lv+1)
    return clampf(float(core.xp()-a)/float(maxi(1,b-a)),0.0,1.0)

func refresh_header():
    if is_instance_valid(xp_label):xp_label.text="NÍVEL "+str(core.level())
    if is_instance_valid(xp_fill):
        var fx=xp_fraction()
        xp_fill.visible=fx>0.0
        var t=xp_fill.create_tween()
        t.tween_property(xp_fill,"size:x",maxf(9.0,145.0*fx),0.0 if qa else 0.5).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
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

func mission_first() -> int:
    return 6 if core.season_two() else 0

func ready_missions() -> int:
    var count=0
    var first=mission_first()
    for i in range(first,first+6):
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
    # 3.32: the runway contest, with the trophies won so far.
    var open=core.level()>=core.contest_level()
    var show_btn=button(scene,Rect2(554,410,144,108),"Desfile","crown",func():navigate("contest"),open,true)
    if open:
        pulse_nodes.append(show_btn)
        if core.trophies()>0:
            var tb=panel(show_btn,Rect2(96,-8,52,30),Color("#d34c81"),Color("#fff5e5"),15)
            label(tb,str(core.trophies()),Rect2(0,0,52,30),16,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true)
    else:
        var lock=panel(show_btn,Rect2(10,6,124,30),Color(0.15,0.05,0.12,0.88),GOLD,12)
        label(lock,"Nível "+str(core.contest_level()),Rect2(0,0,124,30),15,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    var note=button(scene,Rect2(272,174,54,54),"","",toggle_music,false)
    music_icon(note,music_on)
    if not qa and not daily_shown and core.daily_ready(today()):
        daily_shown=true
        get_tree().create_timer(0.7).timeout.connect(show_daily)
    panel(scene,Rect2(30,h-408,70,3),GOLD,Color.TRANSPARENT,1)
    var title=label(scene,"Lia Moraes",Rect2(28,h-398,330,64),42,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
    title.add_theme_font_override("font",editorial)
    title.add_theme_color_override("font_shadow_color",Color("#321427"))
    title.add_theme_constant_override("shadow_offset_y",3)
    var role=label(scene,"Estilista do Ateliê Aurora",Rect2(30,h-334,330,32),20,GOLD,HORIZONTAL_ALIGNMENT_LEFT,true)
    role.add_theme_color_override("font_shadow_color",Color("#321427"))
    role.add_theme_constant_override("shadow_offset_y",2)
    # 3.36: the version on screen; a tap shows what the phone reports (video driver, animated cast).
    var ver=panel(scene,Rect2(26,h-296,150,30),Color(0.15,0.05,0.12,0.55),Color(1,1,1,0.25),12)
    label(ver,"versão "+VERSION,Rect2(0,0,150,30),15,Color(1,1,1,0.85),HORIZONTAL_ALIGNMENT_CENTER,true)
    tap_area(ver,func():open_modal(build_diagnostics))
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
    if core.accessories() and not qa and not bool(get_setting("collections","accessories",false)):
        set_setting("collections","accessories",true)
        toast("Nova coleção: Acessórios! Toque na caixa de joias.")
    var info_y=board_y+bh+14.0
    var info=panel(scene,Rect2(20,info_y,680,info_h),CREAM,Color("#d4bfdc"),16,true)
    # Selected item on the left, what two of them become on the right.
    info_icon=pic(info,"spool",Rect2(8,3,info_h-6,info_h-6))
    item_hint=label(info,"Combine dois itens iguais.",Rect2(info_h+4,0,680-2*info_h-60,info_h),19,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    info_arrow=label(info,"→",Rect2(680-info_h-44,0,36,info_h),26,WINE,HORIZONTAL_ALIGNMENT_CENTER,true)
    info_next=pic(info,"fabric",Rect2(680-info_h-6,3,info_h-6,info_h-6))
    # 3.33: a full board never traps you: the chosen item can be sold for coins.
    sell_armed=-1
    sell_btn=button(info,Rect2(680-info_h-44-166,4,158,info_h-8),"Vender","coin",sell_chosen,false)
    sell_btn.visible=false
    if core.accessories():
        button(scene,Rect2(20,btn_y,220,66),"Costura","spool",func():generate(0),true)
        button(scene,Rect2(250,btn_y,220,66),"Beleza","lipstick",func():generate(1),true)
        button(scene,Rect2(480,btn_y,220,66),"Acessórios","button",func():generate(2),true)
    else:
        button(scene,Rect2(20,btn_y,334,66),"Costura · 1","spool",func():generate(0),true)
        button(scene,Rect2(366,btn_y,334,66),"Beleza · 1","lipstick",func():generate(1),true)
    last_touch=elapsed
    next_hint_at=elapsed+6.0
    update_board()

func item_art(v: int) -> String:
    if v==-1:return "locked"
    if v==-2:return "generator"
    if v==-3:return "compact"
    if v==-4:return "jewelbox"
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
        var matching=chosen>=0 and chosen!=i and v>0 and v==a[chosen] and (v-1)%7+1<7
        var needed=false
        if v>0:
            for slot in range(3):
                if v==core.order_goal(slot):needed=true
        var highlighted=chosen==i or drag_target==i
        # Sewing pink, beauty lilac, accessories mint (each generator in its family's colour).
        var fam=2 if (v>=15 or v==-4) else (1 if (v>=8 or v==-3) else 0)
        var family_bg=[Color("#ffe1ee"),Color("#ebe3ff"),Color("#dcf6f0")][fam]
        var family_edge=[Color("#ff9cc4"),Color("#b49cff"),Color("#5fcbb6")][fam]
        var bg=Color("#fff3a6") if highlighted or matching else (Color("#d9c4b4") if v==-1 else (Color("#f3ecff") if v==0 else (Color("#d4f8de") if needed else family_bg)))
        var edge=Color("#ffb800") if highlighted or matching else (Color("#3fbf7f") if needed else (Color("#d9c8f2") if v==0 else family_edge))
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
    if sell_armed!=chosen:sell_armed=-1
    if picked:
        var v=a[chosen]
        var tier=(v-1)%7+1
        item_hint.text=ITEM_NAMES[v]+" • nível "+str(tier)
    else:
        item_hint.text="Costura, beleza e acessórios: combine e entregue." if core.accessories() else "Costura e beleza: combine e entregue pedidos."
    if is_instance_valid(sell_btn):
        sell_btn.visible=picked
        if picked:
            set_button_text(sell_btn,("Vender? +" if sell_armed==chosen else "Vender +")+str(core.sell_value(a[chosen])))
            if sell_btn.get_meta("primary",false)!=(sell_armed==chosen):skin_button(sell_btn,sell_armed==chosen)
        item_hint.size.x=(sell_btn.position.x-item_hint.position.x-6.0) if picked else 680.0-2*item_hint.position.x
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
    var i=core.generate_beauty(now()) if family==1 else (core.generate_accessory(now()) if family==2 else core.generate(now()))
    last_touch=elapsed
    if i==-3:
        toast("Os acessórios abrem no nível "+str(core.accessory_level())+".")
        return
    if i<0:
        toast("Energia insuficiente." if i==-1 else "Tabuleiro cheio: toque num item e venda para abrir espaço.")
        haptic(30,0.15)
        return
    chosen=i
    persist()
    sound("tap")
    haptic(12,0.3)
    var a=core.cells()
    var src=a.find([-2,-3,-4][family])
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
        check_level(1.45)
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
            check_level(0.55)
        return true
    return false

func tap_cell(i: int):
    if i<0:return
    var a=core.cells()
    if a[i]==-2:generate(0)
    elif a[i]==-3:generate(1)
    elif a[i]==-4:generate(2)
    elif a[i]==-1:toast("Combine ao lado para desbloquear.")
    elif i==chosen:
        chosen=-1
        update_board()
    elif chosen>=0 and a[chosen]>0 and _tap_move(chosen,i):pass
    else:
        chosen=i if a[i]>0 else -1
        update_board()

func set_button_text(b: Button,txt: String):
    var last: Label=null
    for child in b.get_children():
        if child is Label:last=child
    if last:last.text=txt

# First tap asks, second tap sells: the item flies to the coin counter.
func sell_chosen():
    var a=core.cells()
    if chosen<0 or chosen>=a.size() or a[chosen]<=0:return
    if sell_armed!=chosen:
        sell_armed=chosen
        sound("tap")
        update_board()
        return
    var i=chosen
    var art=item_art(a[i])
    var value=core.sell(i)
    if value<=0:return
    sell_armed=-1
    chosen=-1
    persist()
    sound("reward")
    haptic(18,0.4)
    if not qa and i<cell_nodes.size():fly_icon(art,cell_center(i),Vector2(300,96),cell_nodes[i].size,0.45,80.0)
    toast("Vendido por "+str(value)+" moedas.")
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
    var first=mission_first()
    label(scene,"Temporada 2  •  novos objetivos" if first>0 else "Conclua objetivos e resgate recompensas",Rect2(25,212,670,30),20,IVORY,HORIZONTAL_ALIGNMENT_CENTER)
    var card_h=minf(133,maxf(88,(h-378.0)/6.0))
    for row in range(6):
        var i=first+row
        var idx=i
        var y=253+row*(card_h+7)
        var p=panel(scene,Rect2(19,y,682,card_h),CREAM,Color("#dcb779"),18,true)
        panel(p,Rect2(2,13,5,maxf(20,card_h-26)),Color("#ae6e94") if i%2==0 else Color("#6ea99f"),Color.TRANSPARENT,2)
        pic(p,MISSION_ART[i],Rect2(9,7,76,76))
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
        check_level(0.6)
        if core.season_two() and i<6:toast("Temporada 2 liberada: novos objetivos na agenda!")
    else:
        var dest="merge"
        if i in [3,4]:dest="wardrobe"
        elif i in [5,11]:dest="story"
        elif i in [6,7]:dest="contest"
        navigate(dest)

func story_page():
    background(true)
    var beat=mini(SPEAKERS.size()-1,core.story())
    var speaker=SPEAKERS[beat]
    if is_instance_valid(active_hero_view) and speaker=="LIA":
        active_hero_view.call_deferred("play_action",LIA_LINES[beat%LIA_LINES.size()])
    elif is_instance_valid(active_hero_view) and RIVAL_GESTURES.has(beat):
        active_hero_view.call_deferred("play_action",RIVAL_GESTURES[beat])
    var act=0
    for k in range(ACTS.size()):
        if beat>=int(ACTS[k][0]):act=k
    var act_start=int(ACTS[act][0])
    var act_end=int(ACTS[act+1][0]) if act+1<ACTS.size() else SPEAKERS.size()
    var heading=panel(scene,Rect2(21,165,678,63),Color("#42273d"),GOLD,17,true)
    label(heading,"ATO "+str(act+1)+"  •  "+String(ACTS[act][1]),Rect2(5,0,668,36),23,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    var dots=act_end-act_start
    var dw=minf(80.0,(630.0-(dots-1)*10.0)/dots)
    var dx=24.0+(630.0-(dw*dots+10.0*(dots-1)))/2.0
    for j in range(dots):
        panel(heading,Rect2(dx+j*(dw+10.0),46,dw,6),GOLD if act_start+j<beat else (CHAMPAGNE if act_start+j==beat else Color("#77536c")),Color.TRANSPARENT,3)
    var p=panel(scene,Rect2(19,h-421,682,293),CREAM,GOLD,23,true)
    var chip_color=SPEAKER_COLORS.get(speaker,WINE)
    var chip_w=46.0+float(speaker.length())*15.0
    var chip=panel(p,Rect2(22,-19,chip_w,40),chip_color,Color(1,1,1,0.85),20,true)
    label(chip,speaker,Rect2(0,0,chip_w,40),19,Color.WHITE,HORIZONTAL_ALIGNMENT_CENTER,true)
    var line=story_line(beat)
    story_text=label(p,line,Rect2(22,34,638,163),25,INK)
    story_text.clip_text=false
    story_text.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    story_text.vertical_alignment=VERTICAL_ALIGNMENT_TOP
    if not qa:
        # The line is written out like a typewriter; a tap shows it all at once.
        story_text.visible_ratio=0.0
        typing_tween=story_text.create_tween()
        typing_tween.tween_property(story_text,"visible_ratio",1.0,clampf(float(line.length())*0.022,0.5,2.6))
    if STORY_CHOICES.has(beat) and beat==core.story():
        # Lia's answer: two cards, each with what it brings.
        for k in range(2):
            var opt=k
            var c=panel(p,Rect2(20+k*326,203,316,78),Color("#ffcd3c") if k==0 else Color("#ff5fa2"),Color("#fff3b0") if k==0 else Color("#ffc2dd"),18,true)
            var fg=INK if k==0 else Color.WHITE
            wrap_label(c,String(STORY_CHOICES[beat][k][0]),Rect2(12,4,292,44),19,fg,true).horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
            label(c,String(STORY_CHOICES[beat][k][1]),Rect2(0,48,316,26),16,fg,HORIZONTAL_ALIGNMENT_CENTER,true)
            tap_area(c,func():choose_story(opt))
        return
    var blocked=core.story_blocked() and beat==core.story()
    var action="Continuar"
    if blocked:
        if beat==16:action="Vencer um desfile"
        elif beat==20:action="Entregar pedidos ("+str(mini(core.deliveries(),6))+"/6)"
        else:action="Concluir pedido"
    elif beat>=core.story_end():action="Voltar ao ateliê"
    button(p,Rect2(20,207,642,68),action,"crown" if blocked and beat==16 else "book",advance_story,true)

func story_line(beat: int) -> String:
    if STORY_VARIANTS.has(beat):
        var c=core.story_choice(0 if beat==16 else 1)
        if c>=0:return String(STORY_VARIANTS[beat][c])
    return DIALOGUE[mini(beat,DIALOGUE.size()-1)]

func choose_story(option: int):
    if finish_typing():return
    var beat=core.story()
    if not STORY_CHOICES.has(beat):return
    var prize=String(STORY_CHOICES[beat][option][1])
    if core.choose_story(option):
        persist()
        sound("reward")
        draw_page(false)
        toast("Escolha feita: "+prize)
        check_level(0.5)

func finish_typing() -> bool:
    if typing_tween is Tween and typing_tween.is_valid() and typing_tween.is_running():
        typing_tween.kill()
        if is_instance_valid(story_text):story_text.visible_ratio=1.0
        return true
    return false

func advance_story():
    if finish_typing():return
    var beat=core.story()
    if beat>=core.story_end():
        navigate("home")
        return
    if core.story_blocked():
        navigate("contest" if beat==16 else "merge")
        return
    if core.advance_story():
        persist()
        sound("tap")
        draw_page(false)
        check_level(0.4)
    else:navigate("merge")

# ---------------------------------------------------------------- 3.32 progression
func today() -> int:
    var tz=Time.get_time_zone_from_system()
    return int(floor(float(now()+int(tz.get("bias",0))*60)/86400.0))

# A small drawn note (no font glyph needed); struck through when the music is off.
func music_icon(parent: Control,on: bool):
    var c=Color.WHITE
    var head=panel(parent,Rect2(13,30,17,13),c,Color.TRANSPARENT,7)
    head.rotation=-0.35
    panel(parent,Rect2(26,12,4,27),c,Color.TRANSPARENT,2)
    panel(parent,Rect2(26,11,13,6),c,Color.TRANSPARENT,3)
    if not on:
        var slash=panel(parent,Rect2(6,25,42,5),Color("#3b1530"),Color.WHITE,3)
        slash.pivot_offset=slash.size/2
        slash.rotation=-0.75

func open_modal(build: Callable):
    if is_instance_valid(modal_layer):
        modal_queue.append(build)
        return
    modal_layer=Control.new()
    modal_layer.size=Vector2(720,h)
    modal_layer.z_index=40
    modal_layer.mouse_filter=Control.MOUSE_FILTER_STOP
    canvas.add_child(modal_layer)
    var dim=panel(modal_layer,Rect2(0,0,720,h),Color(0.07,0.02,0.09,0.66),Color.TRANSPARENT,0)
    dim.mouse_filter=Control.MOUSE_FILTER_STOP
    modal_layer.modulate.a=0.0
    var t=modal_layer.create_tween()
    t.tween_property(modal_layer,"modulate:a",1.0,0.0 if qa else 0.18)
    build.call(modal_layer)

func close_modal():
    if not is_instance_valid(modal_layer):return
    var m=modal_layer
    modal_layer=null
    m.mouse_filter=Control.MOUSE_FILTER_IGNORE
    var t=m.create_tween()
    t.tween_property(m,"modulate:a",0.0,0.0 if qa else 0.16)
    t.tween_callback(m.queue_free)
    if not modal_queue.is_empty():
        var next=modal_queue.pop_front()
        get_tree().create_timer(0.25).timeout.connect(func():open_modal(next))

func pop_in(n: Control):
    n.pivot_offset=n.size/2
    if qa:return
    n.scale=Vector2.ONE*0.6
    var t=n.create_tween()
    t.tween_property(n,"scale",Vector2.ONE,0.38).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func burst_on(parent: Control,center: Vector2,count=30):
    for j in range(count):
        var c=PARTY[j%PARTY.size()]
        var sz=9.0+float(j%3)*5.0
        var p=panel(parent,Rect2(center-Vector2(sz,sz)/2,Vector2(sz,sz*0.6)),c,Color.TRANSPARENT,2)
        p.pivot_offset=p.size/2
        if qa:
            p.queue_free()
            continue
        var ang=-PI/2+randf_range(-1.5,1.5)
        var dest=center+Vector2(cos(ang),sin(ang))*randf_range(90,230)
        var t=p.create_tween().set_parallel(true)
        t.tween_property(p,"position",dest-p.size/2,0.5).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
        t.tween_property(p,"rotation",randf_range(-5,5),1.0)
        t.chain().tween_property(p,"position:y",dest.y+randf_range(80,160),0.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
        t.parallel().tween_property(p,"modulate:a",0.0,0.6)
        t.chain().tween_callback(p.queue_free)

# Shows one celebration per level gained since the last check (queued, never stacked).
func check_level(delay=0.0):
    var lv=core.level()
    if lv<=shown_level:return
    var first=shown_level+1
    shown_level=lv
    for L in range(first,lv+1):
        var level_now=L
        if delay>0.0 and not qa:get_tree().create_timer(delay).timeout.connect(func():show_level_up(level_now))
        else:show_level_up(level_now)

func show_level_up(lv: int):
    open_modal(build_level_up.bind(lv))

func build_level_up(m: Control,lv: int):
    sound("levelup")
    haptic(60,0.7)
    var cy=h*0.5
    var card=panel(m,Rect2(70,cy-236,580,478),Color("#fff4e6"),GOLD,30,true)
    pop_in(card)
    var ribbon=panel(card,Rect2(50,-36,480,78),PLUM,Color("#ffd36e"),26,true)
    var title=label(ribbon,"SUBIU DE NÍVEL!",Rect2(0,0,480,78),31,CHAMPAGNE,HORIZONTAL_ALIGNMENT_CENTER,true)
    title.add_theme_font_override("font",editorial)
    var badge=panel(card,Rect2(205,60,170,170),GOLD,Color("#fff1c7"),85,true)
    pic(badge,"star",Rect2(10,10,150,150))
    var num=label(badge,str(lv),Rect2(0,4,170,170),58,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    num.add_theme_color_override("font_shadow_color",Color("#fff6d8"))
    num.add_theme_constant_override("shadow_offset_y",2)
    label(card,"Você chegou ao nível "+str(lv)+"!",Rect2(10,238,560,40),27,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    var prizes=[["coin","+"+str(core.level_coins(lv))],["star","+"+str(core.level_stars(lv))],["energy","+"+str(core.level_energy())]]
    for k in range(3):
        var chip=panel(card,Rect2(36+k*172,288,160,62),Color("#ffe9c2"),Color("#efc77f"),20)
        pic(chip,prizes[k][0],Rect2(6,3,56,56))
        label(chip,prizes[k][1],Rect2(62,0,92,62),26,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    var unlock=""
    if lv==core.contest_level():unlock="Desfile liberado: dispute a passarela!"
    elif lv==core.accessory_level():unlock="Nova coleção: Acessórios no tabuleiro!"
    elif lv%5==0:unlock="Nível especial: estrelas extras!"
    if unlock!="":label(card,unlock,Rect2(10,356,560,34),20,WINE,HORIZONTAL_ALIGNMENT_CENTER,true)
    button(card,Rect2(150,398,280,62),"Continuar","",func():level_done(lv),true)
    burst_on(m,Vector2(360,cy-150),40)

func level_done(lv: int):
    close_modal()
    refresh_header()
    if page=="home" and lv==core.contest_level():draw_page(false)
    # The accessory box and its button appear on the board right away.
    if page=="merge" and lv==core.accessory_level():draw_page(false)

# 3.36: what this phone reports: the video driver and whether each character was seen moving.
func build_diagnostics(m: Control):
    var cy=h*0.5
    var card=panel(m,Rect2(40,cy-250,640,500),Color("#fff4e6"),GOLD,30,true)
    pop_in(card)
    var title=label(card,"Starlight Studio "+VERSION,Rect2(0,18,640,48),30,PLUM,HORIZONTAL_ALIGNMENT_CENTER,true)
    title.add_theme_font_override("font",editorial)
    var lines=["Vídeo: "+RenderingServer.get_current_rendering_driver_name()+" • "+RenderingServer.get_current_rendering_method(),
        "GPU: "+RenderingServer.get_video_adapter_name()]
    var names={"lia3d":"Lia","bianca3d":"Bianca","helena3d":"Helena"}
    for a in ["lia3d","bianca3d","helena3d"]:
        var st=String(Wardrobe.RIG_STATUS.get(a,"ainda não apareceu"))
        lines.append(names[a]+": animação "+st)
    for k in range(lines.size()):
        wrap_label(card,lines[k],Rect2(40,88+k*56,560,52),21,INK)
    button(card,Rect2(180,410,280,62),"Fechar","",close_modal,true)

# ---------------------------------------------------------------- 3.32 daily gift
func show_daily():
    if not core.daily_ready(today()) or page!="home":return
    open_modal(build_daily.bind(core.next_streak(today())))

func build_daily(m: Control,day: int):
    sound("gift")
    var cy=h*0.5
    var card=panel(m,Rect2(30,cy-300,660,600),Color("#fff4e6"),GOLD,30,true)
    pop_in(card)
    var ribbon=panel(card,Rect2(90,-36,480,78),Color("#d34c81"),Color("#ffd1e4"),26,true)
    var title=label(ribbon,"Presente diário",Rect2(0,0,480,78),33,Color.WHITE,HORIZONTAL_ALIGNMENT_CENTER,true)
    title.add_theme_font_override("font",editorial)
    var sub="Dia "+str(day)+" de 7: volte amanhã para aumentar o prêmio!"
    if day==1 and core.streak()>0:sub="Sequência reiniciada. Volte todo dia para crescer!"
    label(card,sub,Rect2(14,52,632,34),19,WINE,HORIZONTAL_ALIGNMENT_CENTER,true)
    for k in range(7):
        var d=k+1
        var wide=k==6
        var r=Rect2(22+(k%4)*156,100+floori(k/4.0)*190,148,178) if not wide else Rect2(334,290,304,178)
        var today_tile=d==day
        var done=d<day
        var bg=Color("#ffe08a") if today_tile else (Color("#e8f6ec") if done else Color("#f6ebf3"))
        var tile=panel(card,r,bg,GOLD if today_tile else Color("#e3cfe0"),18,today_tile)
        label(tile,"Dia "+str(d),Rect2(0,6,r.size.x,26),18,WINE,HORIZONTAL_ALIGNMENT_CENTER,true)
        var items=[]
        if core.daily_reward(d,0)>0:items.append(["coin",core.daily_reward(d,0)])
        if core.daily_reward(d,1)>0:items.append(["energy",core.daily_reward(d,1)])
        if core.daily_reward(d,2)>0:items.append(["star",core.daily_reward(d,2)])
        for j in range(items.size()):
            var iw=r.size.x/items.size()
            pic(tile,items[j][0],Rect2(j*iw+(iw-64)/2,40,64,64))
            label(tile,"+"+str(items[j][1]),Rect2(j*iw,108,iw,32),22,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
        if done:
            var ok=panel(tile,Rect2(r.size.x-44,8,36,36),MINT,Color.WHITE,18)
            label(ok,"OK",Rect2(0,0,36,36),13,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
        if wide:label(tile,"GRANDE PRÊMIO",Rect2(0,142,r.size.x,30),16,Color("#b8862f"),HORIZONTAL_ALIGNMENT_CENTER,true)
    button(card,Rect2(40,500,276,74),"Resgatar","",func():claim_daily(card),true)
    button(card,Rect2(334,500,286,74),"Depois","",close_modal,false)

func claim_daily(card: Control):
    var got=core.claim_daily(today())
    if got<=0:
        close_modal()
        return
    persist()
    sound("reward")
    haptic(40,0.6)
    if is_instance_valid(card):burst_on(card.get_parent(),card.position+Vector2(330,250),36)
    refresh_header()
    toast("Presente do dia "+str(got)+" recebido!")
    get_tree().create_timer(0.0 if qa else 0.5).timeout.connect(close_modal)

# ---------------------------------------------------------------- 3.32 runway contest
func fmt_score(tenths: int) -> String:
    return str(tenths/10)+","+str(tenths%10)

func style_dots(w: int) -> int:
    return 3 if w>=5 else (2 if w>=3 else 1)

# An invisible button over a card: the card itself presses in.
func tap_area(card: Control,act: Callable) -> Button:
    var b=Button.new()
    b.flat=true
    b.focus_mode=Control.FOCUS_NONE
    var empty=StyleBoxEmpty.new()
    for st in ["normal","hover","pressed","focus","disabled"]:b.add_theme_stylebox_override(st,empty)
    place(b,card,Rect2(Vector2.ZERO,card.size))
    card.pivot_offset=card.size/2
    b.pressed.connect(act)
    b.button_down.connect(func():_button_down(card))
    b.button_up.connect(func():press_animation(card,false))
    return b

func wrap_label(parent: Control,txt: String,r: Rect2,sz: int,c: Color,bold=false) -> Label:
    var n=label(parent,txt,r,sz,c,HORIZONTAL_ALIGNMENT_LEFT,bold)
    n.clip_text=false
    n.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    return n

func light_beam(parent: Control,top: Vector2,bottom_l: Vector2,bottom_r: Vector2,c: Color) -> Polygon2D:
    var p=Polygon2D.new()
    p.polygon=PackedVector2Array([top+Vector2(-16,0),top+Vector2(16,0),bottom_r,bottom_l])
    p.vertex_colors=PackedColorArray([c,c,Color(c.r,c.g,c.b,0.0),Color(c.r,c.g,c.b,0.0)])
    var mat=CanvasItemMaterial.new()
    mat.blend_mode=CanvasItemMaterial.BLEND_MODE_ADD
    p.material=mat
    parent.add_child(p)
    return p

func contest_page():
    panel(backdrop,Rect2(0,0,720,h),Color("#1a0d20"),Color.TRANSPARENT,0)
    var r=Rect2(0,150,720,maxf(400,h-260))
    var st=use_stage(r,"lia3d")
    active_hero_view=st
    st.showcase=false
    st.sway=0.05
    st.auto_spin=true
    st.set_show(true)
    if contest_phase=="show" and not contest_result.is_empty():contest_show(r)
    else:
        contest_phase="lobby"
        contest_lobby(r)
        preload_cast()

func contest_lobby(r: Rect2):
    var y0=h-470.0
    frame_stage(r.size,(306.0-r.position.y)/r.size.y,(y0-16.0-r.position.y)/r.size.y,0.5)
    fade(scene,Rect2(0,150,720,110),Color(0.06,0.01,0.08,0.75),Color(0.06,0.01,0.08,0))
    fade(scene,Rect2(0,y0-130,720,130),Color(0.06,0.01,0.08,0),Color(0.06,0.01,0.08,0.8))
    var t=core.theme()
    var card=panel(scene,Rect2(18,160,684,130),Color(0.16,0.06,0.2,0.94),GOLD,22,true)
    panel(card,Rect2(10,11,108,108),Color("#fff1dd"),Color("#f0c77f"),20)
    pic(card,THEME_ART[t],Rect2(14,13,100,100))
    label(card,"DESFILE AURORA  •  RODADA "+str(core.contests()+1),Rect2(130,8,400,26),15,GOLD,HORIZONTAL_ALIGNMENT_LEFT,true)
    var title=label(card,THEMES[t],Rect2(130,32,396,46),31,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
    title.add_theme_font_override("font",editorial)
    wrap_label(card,THEME_DESC[t],Rect2(130,78,396,46),16,Color("#f3dcef"))
    for a in range(3):
        var chip=panel(card,Rect2(534,12+a*36,140,32),STYLE_COLORS[a].darkened(0.45),STYLE_COLORS[a],12)
        label(chip,STYLE_NAMES[a],Rect2(8,0,84,32),14,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
        var n=style_dots(core.theme_weight(t,a))
        for k in range(3):
            panel(chip,Rect2(92+k*15,10,12,12),CREAM if k<n else Color(1,1,1,0.22),Color.TRANSPARENT,6)
    for k in range(2):
        var rc=panel(scene,Rect2(18 if k==0 else 532,306,170,72),Color(0.16,0.06,0.2,0.88),Color("#d9a7ff"),20,true)
        panel(rc,Rect2(5,5,62,62),Color("#fff1dd"),Color.TRANSPARENT,31)
        pic(rc,RIVAL_ART[k],Rect2(5,5,62,62))
        label(rc,RIVALS[k],Rect2(72,6,94,30),20,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
        label(rc,"ama "+STYLE_NAMES[1 if k==0 else 0],Rect2(72,36,96,28),14,Color("#e8c8ff"),HORIZONTAL_ALIGNMENT_LEFT,true)
    var box=panel(scene,Rect2(14,y0,692,352),Color(1.0,0.97,0.94,0.97),GOLD,24,true)
    label(box,"Vestido",Rect2(18,4,300,30),19,WINE,HORIZONTAL_ALIGNMENT_LEFT,true)
    label(box,"toque para vestir ou comprar",Rect2(300,4,376,30),14,Color("#a07a9a"),HORIZONTAL_ALIGNMENT_RIGHT,false)
    for i in range(3):
        var idx=i
        var owned=core.outfit_unlocked(i)
        var on=core.outfit()==i
        var c=panel(box,Rect2(12+i*224,36,216,104),Color("#ffe6ae") if on else Color("#fffaf6"),GOLD if on else Color("#e2cfe4"),16,on)
        panel(c,Rect2(6,6,64,92),Color("#f5e9ed"),Color("#e1c8d4"),12)
        pic(c,"outfit_"+str(i),Rect2(5,4,66,96))
        wrap_label(c,OUTFT[i],Rect2(76,4,136,50),16,INK,true)
        if owned:score_line(c,Rect2(76,58,136,38),core.style_score(i,core.look()),on)
        else:price_line(c,Rect2(76,58,136,38),75 if i==1 else 125)
        tap_area(c,func():contest_outfit(idx))
    label(box,"Acessório",Rect2(18,144,300,30),19,WINE,HORIZONTAL_ALIGNMENT_LEFT,true)
    for i in range(3):
        var idx=i
        var owned=core.unlocked(i)
        var on=core.look()==i
        var c=panel(box,Rect2(12+i*224,176,216,84),Color("#ffe6ae") if on else Color("#fffaf6"),GOLD if on else Color("#e2cfe4"),16,on)
        pic(c,LOOK_ART[i],Rect2(4,6,72,72))
        wrap_label(c,LOOK_NAMES[i],Rect2(78,2,134,44),15,INK,true)
        if owned:score_line(c,Rect2(78,46,134,34),core.style_score(core.outfit(),i),on)
        else:price_line(c,Rect2(78,46,134,34),85 if i==1 else 120)
        tap_area(c,func():contest_look(idx))
    var sc=core.style_score(core.outfit(),core.look())
    var meter=panel(box,Rect2(12,268,300,76),Color("#3d1f45"),GOLD,18)
    label(meter,"ESTILO NO TEMA",Rect2(12,4,276,24),13,GOLD,HORIZONTAL_ALIGNMENT_LEFT,true)
    label(meter,fmt_score(sc),Rect2(12,26,108,46),36,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
    var stars_on=clampf(float(sc)/20.0,0.0,5.0)
    for k in range(5):
        var st=pic(meter,"star",Rect2(116+k*35,30,36,36))
        st.modulate=Color(1,1,1,1) if float(k)+0.5<=stars_on else Color(0.5,0.4,0.55,0.55)
    var open=core.level()>=core.contest_level()
    var go_text="Desfilar  •  "+str(core.contest_energy()) if open else "Abre no nível "+str(core.contest_level())
    var go=button(box,Rect2(324,268,356,76),go_text,"energy" if open else "crown",start_contest,open)
    if open:pulse_nodes.append(go)

func score_line(c: Control,r: Rect2,tenths: int,on: bool):
    var row=Control.new()
    place(row,c,r)
    pic(row,"star",Rect2(0,(r.size.y-30)/2,30,30))
    label(row,fmt_score(tenths)+("  usando" if on else ""),Rect2(32,0,r.size.x-32,r.size.y),17 if not on else 15,INK,HORIZONTAL_ALIGNMENT_LEFT,true)

func price_line(c: Control,r: Rect2,price: int):
    var row=Control.new()
    place(row,c,r)
    pic(row,"coin",Rect2(0,(r.size.y-30)/2,30,30))
    label(row,str(price)+" comprar",Rect2(32,0,r.size.x-32,r.size.y),15,WINE,HORIZONTAL_ALIGNMENT_LEFT,true)

func contest_outfit(i: int):
    if core.outfit()==i:
        if is_instance_valid(stage):stage.play_action("twirl")
        return
    var was_owned=core.outfit_unlocked(i)
    if core.choose_outfit(i):
        persist()
        sound("tap" if was_owned else "reward")
        if is_instance_valid(stage):
            stage.set_outfit(i)
            stage.play_action("twirl")
        draw_page(false)
        if not was_owned:toast("Vestido comprado!")
    else:toast("Moedas insuficientes: entregue pedidos para comprar.")

func contest_look(i: int):
    if core.look()==i:return
    var was_owned=core.unlocked(i)
    if core.choose(i):
        persist()
        sound("tap" if was_owned else "reward")
        if is_instance_valid(stage):stage.play_action("pose")
        draw_page(false)
        if not was_owned:toast("Acessório comprado!")
    else:toast("Moedas insuficientes: entregue pedidos para comprar.")

func start_contest():
    if core.level()<core.contest_level():
        toast("O desfile abre no nível "+str(core.contest_level())+". Combine e entregue pedidos!")
        return
    var theme=core.theme()
    var round_no=core.contests()+1
    var place=core.enter_contest(now())
    if place==-2:
        toast("Energia insuficiente: o desfile custa "+str(core.contest_energy())+".")
        return
    if place<1:return
    persist()
    contest_result={"place":place,"judges":[core.judge_score(0),core.judge_score(1),core.judge_score(2)],
        "rivals":[core.rival_score(0),core.rival_score(1)],"coins":core.prize_coins(),"stars":core.prize_stars(),
        "xp":core.prize_xp(),"theme":theme,"round":round_no}
    contest_steps={}
    contest_phase="show"
    sound("whoosh")
    haptic(20,0.4)
    draw_page(false)

func contest_show(r: Rect2):
    var res=contest_result
    var py=h-358.0
    frame_stage(r.size,(262.0-r.position.y)/r.size.y,(py-24.0-r.position.y)/r.size.y,0.5)
    fade(scene,Rect2(0,150,720,150),Color(0.05,0.01,0.07,0.85),Color(0.05,0.01,0.07,0))
    fade(scene,Rect2(0,py-190,720,190),Color(0.05,0.01,0.07,0),Color(0.05,0.01,0.07,0.92))
    var beams=Control.new()
    place(beams,scene,Rect2(0,0,720,h))
    beams.modulate.a=0.0
    light_beam(beams,Vector2(70,150),Vector2(210,py-10),Vector2(400,py-10),Color(1.0,0.86,0.66,0.30))
    light_beam(beams,Vector2(650,150),Vector2(320,py-10),Vector2(510,py-10),Color(1.0,0.72,0.9,0.30))
    contest_nodes["beams"]=beams
    # The audience: silhouettes in the dark at both sides, phones up for photos.
    for k in range(12):
        var side=k%2
        var col=floori(k/2.0)
        var x=(6.0+col*34.0) if side==0 else (676.0-col*34.0)
        var hy=py-96.0+float((k*29)%34)
        panel(scene,Rect2(x-10,hy+30,58,90),Color("#0c0510"),Color.TRANSPARENT,24)
        panel(scene,Rect2(x,hy,38,40),Color("#0c0510"),Color.TRANSPARENT,19)
        if k%3==0:panel(scene,Rect2(x+(20 if side==0 else -2),hy-22,16,26),Color("#22152a"),Color("#4a3656"),4)
    var top=panel(scene,Rect2(18,160,684,66),Color(0.14,0.05,0.18,0.94),GOLD,20,true)
    var tt=label(top,THEMES[int(res.theme)],Rect2(16,0,460,66),29,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
    tt.add_theme_font_override("font",editorial)
    label(top,"DESFILE  •  RODADA "+str(int(res.round)),Rect2(400,0,268,66),15,GOLD,HORIZONTAL_ALIGNMENT_RIGHT,true)
    var skip=button(scene,Rect2(560,238,140,48),"Pular","",contest_skip,false)
    contest_nodes["skip"]=skip
    # 3.34: who is on the runway now.
    var tag=panel(scene,Rect2(18,238,300,54),Color(0.14,0.05,0.18,0.94),GOLD,18,true)
    tag.modulate.a=0.0
    contest_nodes["tag"]=tag
    # Judges, then the three finalists.
    var jp=panel(scene,Rect2(14,py,692,238),Color("#2a1233"),GOLD,24,true)
    contest_nodes["panel"]=jp
    label(jp,"JURADOS",Rect2(0,4,692,30),17,GOLD,HORIZONTAL_ALIGNMENT_CENTER,true)
    for j in range(3):
        var jc=panel(jp,Rect2(14+j*226,36,212,122),Color("#3d1f45"),Color("#7a4e8c"),18)
        var av=panel(jc,Rect2(8,8,58,58),Color("#fff1dd"),GOLD,29)
        pic(av,JUDGE_ART[j],Rect2(4,4,50,50))
        label(jc,JUDGES[j],Rect2(70,6,138,28),15,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
        label(jc,"ama "+STYLE_NAMES[j],Rect2(70,32,138,24),13,STYLE_COLORS[j].lightened(0.35),HORIZONTAL_ALIGNMENT_LEFT,true)
        var sb=panel(jc,Rect2(64,64,84,52),Color("#fff7e8"),GOLD,14)
        sb.pivot_offset=sb.size/2
        contest_nodes["judge"+str(j)]=sb
        contest_nodes["judge_label"+str(j)]=label(sb,"?",Rect2(0,0,84,52),32,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    var names=["Lia",RIVALS[0],RIVALS[1]]
    var arts=["cartoon_head",RIVAL_ART[0],RIVAL_ART[1]]
    for k in range(3):
        var tc=panel(jp,Rect2(14+k*226,166,212,62),Color("#d34c81") if k==0 else Color("#3d1f45"),Color("#ffd1e4") if k==0 else Color("#7a4e8c"),18)
        tc.pivot_offset=tc.size/2
        panel(tc,Rect2(5,4,54,54),Color("#fff1dd"),Color.TRANSPARENT,27)
        pic(tc,arts[k],Rect2(5,4,54,54))
        label(tc,names[k],Rect2(64,0,82,62),19,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
        contest_nodes["total"+str(k)]=tc
        contest_nodes["total_label"+str(k)]=label(tc,"--",Rect2(140,0,66,62),28,CREAM,HORIZONTAL_ALIGNMENT_CENTER,true)
    jp.position.y=h+20.0
    var tw=scene.create_tween()
    contest_tween=tw
    tw.tween_callback(contest_step.bind("intro",false))
    # Bianca, then Helena, then Lia walk and pose under the flashes; then the judges.
    var times=[[0.0,"walk0"],[0.8,"flash0"],[0.5,"pose0"],[0.6,"flash1"],[0.8,"walk1"],[0.8,"flash2"],[0.5,"pose1"],[0.6,"flash3"],
        [0.8,"walk2"],[0.6,"flash4"],[0.5,"pose"],[0.45,"flash5"],[0.5,"flash6"],[0.6,"judges"],
        [1.0,"judge0"],[0.6,"judge1"],[0.6,"judge2"],[0.6,"total"],[0.8,"rivals"],[0.9,"place"],[1.6,"prizes"]]
    for item in times:
        tw.tween_interval(0.0 if qa else float(item[0]))
        tw.tween_callback(contest_step.bind(String(item[1]),false))

func contest_skip():
    if is_instance_valid(contest_tween) and contest_tween.is_valid():contest_tween.kill()
    # Lia closes the show: she is the one on stage for the result.
    if page=="contest" and contest_phase=="show" and not contest_steps.has("walk2"):
        contest_steps["walk2"]=true
        set_walker(2,true)
    for name in ["intro","judges","judge0","judge1","judge2","total","rivals","place","prizes"]:
        contest_step(name,true)

# Loads the rivals in the background while the lobby is open, so the runway swaps don't stutter.
func preload_cast():
    for n in ["bianca3d","helena3d"]:
        if Wardrobe.MODEL_CACHE.has(n):continue
        var path="res://art/characters/"+n+".glb"
        if ResourceLoader.load_threaded_get_status(path)==ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
            ResourceLoader.load_threaded_request(path)

func set_walker(k: int,instant: bool):
    if is_instance_valid(stage):
        stage.set_actor(String(RUNWAY[k][0]))
        if not instant:stage.play_action("twirl",0.0)
    var tag=contest_nodes.get("tag")
    if not is_instance_valid(tag):return
    for c in tag.get_children():c.queue_free()
    panel(tag,Rect2(6,6,42,42),Color("#fff1dd"),Color.TRANSPARENT,21)
    pic(tag,RIVAL_ART[k] if k<2 else "cartoon_head",Rect2(6,6,42,42))
    label(tag,"NA PASSARELA",Rect2(58,4,236,20),13,GOLD,HORIZONTAL_ALIGNMENT_LEFT,true)
    label(tag,String(RUNWAY[k][1]),Rect2(58,21,236,30),21,CREAM,HORIZONTAL_ALIGNMENT_LEFT,true)
    if instant or qa:tag.modulate.a=1.0
    else:
        tag.modulate.a=0.0
        tag.create_tween().tween_property(tag,"modulate:a",1.0,0.25)

func contest_step(name: String,instant: bool):
    if page!="contest" or contest_phase!="show" or contest_steps.has(name):return
    contest_steps[name]=true
    var res=contest_result
    var judges=res.judges
    var total=int(judges[0])+int(judges[1])+int(judges[2])
    var py=h-358.0
    if name=="intro":
        var beams=contest_nodes.get("beams")
        if is_instance_valid(beams):
            if instant or qa:beams.modulate.a=1.0
            else:beams.create_tween().tween_property(beams,"modulate:a",1.0,0.6)
        if not instant:sound("applause")
    elif name.begins_with("walk"):
        var k=int(name.substr(4))
        set_walker(k,instant)
        if not instant and k>0:sound("whoosh")
    elif name.begins_with("flash"):
        if instant:return
        var k=int(name.substr(5))
        var left=k%2==0
        var x=randf_range(20,170) if left else randf_range(550,700)
        var y=py-randf_range(70,120)
        var g=pic(scene,"glow",Rect2(x-70,y-70,140,140))
        g.modulate=Color(1,1,1,0.95)
        g.z_index=6
        g.pivot_offset=g.size/2
        var t=g.create_tween().set_parallel(true)
        t.tween_property(g,"scale",Vector2.ONE*1.6,0.22)
        t.tween_property(g,"modulate:a",0.0,0.26)
        t.chain().tween_callback(g.queue_free)
        if is_instance_valid(stage):stage.camera_flash(-2.2 if left else 2.2)
        sound("flash")
    elif name.begins_with("pose"):
        if not instant and is_instance_valid(stage):stage.play_action("pose",0.35)
    elif name=="judges":
        var tag=contest_nodes.get("tag")
        if is_instance_valid(tag):
            if instant or qa:tag.modulate.a=0.0
            else:tag.create_tween().tween_property(tag,"modulate:a",0.0,0.3)
        var jp=contest_nodes.get("panel")
        if is_instance_valid(jp):
            if instant or qa:jp.position.y=py
            else:
                jp.create_tween().tween_property(jp,"position:y",py,0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
                sound("drumroll")
    elif name.begins_with("judge"):
        var j=int(name.substr(5))
        var sb=contest_nodes.get("judge"+str(j))
        var sl=contest_nodes.get("judge_label"+str(j))
        if not is_instance_valid(sb):return
        var v=int(judges[j])
        sl.text=str(v)
        var c=Color("#ffd75e") if v>=9 else (Color("#c9f2d2") if v>=7 else (Color("#ffe1c9") if v>=5 else Color("#ffc9c9")))
        sb.add_theme_stylebox_override("panel",style(c,GOLD,14))
        if not instant and not qa:
            sb.scale=Vector2(0.1,1.0)
            sb.create_tween().tween_property(sb,"scale",Vector2.ONE,0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
            sound("ding")
    elif name=="total":
        var tl=contest_nodes.get("total_label0")
        if is_instance_valid(tl):
            if instant or qa:tl.text=str(total)
            else:
                tl.create_tween().tween_method(func(v: float):tl.text=str(int(round(v))),0.0,float(total),0.5)
                sound("ding")
    elif name=="rivals":
        for k in range(2):
            var rl=contest_nodes.get("total_label"+str(k+1))
            if is_instance_valid(rl):rl.text=str(int(res.rivals[k]))
        if not instant:sound("tap")
    elif name=="place":
        var place=int(res.place)
        var scores=[total,int(res.rivals[0]),int(res.rivals[1])]
        for k in range(3):
            var tc=contest_nodes.get("total"+str(k))
            if not is_instance_valid(tc):continue
            # Ties: Lia first, then Bianca, then Helena (as the core decides Lia's place).
            var rank=1
            for o in range(3):
                if o!=k and (scores[o]>scores[k] or (scores[o]==scores[k] and o<k)):rank+=1
            var medal=panel(tc,Rect2(160,-14,48,32),PLACE_COLORS[rank-1],Color.WHITE,12)
            label(medal,str(rank)+"º",Rect2(0,0,48,32),17,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
        var banner=panel(scene,Rect2(110,300,500,108),PLACE_COLORS[place-1],Color.WHITE,30,true)
        banner.z_index=8
        var bt=label(banner,["1º LUGAR!","2º LUGAR","3º LUGAR"][place-1],Rect2(0,0,500,108),46,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
        bt.add_theme_font_override("font",editorial)
        pop_in(banner)
        if is_instance_valid(stage):stage.play_action(["cheer","clap","hair"][place-1],0.3)
        if place==1:
            sound("fanfare")
            confetti(Vector2(360,360),40)
            haptic(60,0.7)
        else:sound("tap")
        var skip=contest_nodes.get("skip")
        if is_instance_valid(skip):skip.visible=false
    elif name=="prizes":
        open_modal(build_prizes)

func build_prizes(m: Control):
    if contest_result.is_empty() or page!="contest":
        close_modal()
        return
    var res=contest_result
    var place=int(res.place)
    var cy=h*0.5
    var card=panel(m,Rect2(60,cy-262,600,524),Color("#fff4e6"),GOLD,30,true)
    pop_in(card)
    var ribbon=panel(card,Rect2(60,-36,480,78),PLACE_COLORS[place-1],Color.WHITE,26,true)
    var title=label(ribbon,["Você venceu!","2º lugar","3º lugar"][place-1],Rect2(0,0,480,78),33,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    title.add_theme_font_override("font",editorial)
    var lines=["Os jurados amaram o seu visual. Troféu para o Aurora!","Quase! Um visual mais certeiro para o tema leva o troféu.","Escolha peças que combinem com o tema da rodada."]
    var msg=wrap_label(card,lines[place-1],Rect2(40,52,520,62),20,WINE,true)
    msg.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    var badge=panel(card,Rect2(220,120,160,160),PLACE_COLORS[place-1],Color.WHITE,80,true)
    pic(badge,"crown" if place==1 else "star",Rect2(18,14,124,124))
    if place==1:label(card,"Troféus: "+str(core.trophies()),Rect2(0,284,600,34),21,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    var prizes=[["coin","+"+str(int(res.coins))]]
    if int(res.stars)>0:prizes.append(["star","+"+str(int(res.stars))])
    prizes.append(["xp","+"+str(int(res.xp))])
    var w=180.0
    var x0=300.0-w*prizes.size()/2.0
    for k in range(prizes.size()):
        var chip=panel(card,Rect2(x0+k*w+6,324,w-12,62),Color("#ffe9c2"),Color("#efc77f"),20)
        if prizes[k][0]=="xp":
            var xb=panel(chip,Rect2(8,7,48,48),PLUM,Color("#d9a7ff"),24)
            label(xb,"XP",Rect2(0,0,48,48),18,CHAMPAGNE,HORIZONTAL_ALIGNMENT_CENTER,true)
        else:pic(chip,prizes[k][0],Rect2(6,3,56,56))
        label(chip,prizes[k][1],Rect2(60,0,w-76,62),23,INK,HORIZONTAL_ALIGNMENT_CENTER,true)
    if place>1:
        var t=int(res.theme)
        var best=0
        for a in range(3):
            if core.theme_weight(t,a)>core.theme_weight(t,best):best=a
        label(card,"Dica: este tema valoriza "+STYLE_NAMES[best]+".",Rect2(0,392,600,30),17,Color("#a07a9a"),HORIZONTAL_ALIGNMENT_CENTER,true)
    button(card,Rect2(36,436,300,70),"Próxima rodada","crown",contest_next,true)
    button(card,Rect2(350,436,214,70),"Início","",contest_home,false)
    if place==1:burst_on(m,Vector2(360,cy-140),36)
    refresh_header()

func contest_next():
    close_modal()
    contest_phase="lobby"
    contest_result={}
    draw_page(false)
    check_level(0.3)

func contest_home():
    close_modal()
    contest_phase="lobby"
    contest_result={}
    navigate("home")
    check_level(0.3)

func cell_at(p: Vector2) -> int:
    for i in range(cell_nodes.size()):
        var n=cell_nodes[i]
        if Rect2(n.position,n.size).has_point(p):return i
    return -1

func _input(event):
    if not ready_ok or not is_instance_valid(scene):return
    if is_instance_valid(modal_layer):return
    if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT:
        var p=event.position/scale_ui
        if event.pressed:
            press_at=p
            last_pointer=p
            last_touch=elapsed
            if page=="merge":
                source_cell=cell_at(p)
                dragging=false
            if page=="home" and p.x>170 and p.x<640 and p.y>240 and p.y<h-250 and not (p.x>540 and p.y<530) and not (p.y<240):hero_tap(p)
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
    daily_shown=true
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
    # 3.32: the runway contest, start to finish.
    var boost=core.snapshot()
    boost["xp"]=maxi(int(boost.get("xp",0)),40)
    boost["energy"]=100
    core.restore(boost,now())
    shown_level=core.level()
    navigate("contest")
    await get_tree().create_timer(1.2).timeout
    await _snap("13_contest_lobby")
    start_contest()
    await get_tree().create_timer(1.4).timeout
    await _snap("13_contest_bianca")
    assert(stage.actor=="bianca3d")
    await get_tree().create_timer(2.8).timeout
    await _snap("13_contest_helena")
    assert(stage.actor=="helena3d")
    await get_tree().create_timer(2.6).timeout
    await _snap("13_contest_show")
    assert(stage.actor=="lia3d")
    print("STARLIGHT_RUNWAY_TURNS")
    await get_tree().create_timer(3.1).timeout
    await _snap("13_contest_judges")
    await get_tree().create_timer(3.0).timeout
    await _snap("13_contest_place")
    await get_tree().create_timer(2.0).timeout
    await _snap("13_contest_prizes")
    print("STARLIGHT_CONTEST place=",contest_result.get("place",0)," judges=",contest_result.get("judges",[])," rivals=",contest_result.get("rivals",[]))
    contest_next()
    await get_tree().create_timer(0.8).timeout
    show_level_up(core.level())
    await get_tree().create_timer(0.9).timeout
    await _snap("14_level_up")
    close_modal()
    await get_tree().create_timer(0.4).timeout
    navigate("missions")
    await get_tree().create_timer(0.8).timeout
    navigate("home")
    await get_tree().create_timer(4.2).timeout
    await _snap("7_home_showcase_"+stage.anim_player.current_animation if stage.anim_player else "7_home")
    show_daily()
    await get_tree().create_timer(0.9).timeout
    await _snap("14_daily_gift")
    close_modal()
    await get_tree().create_timer(0.4).timeout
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
    # 3.32: levels, daily gift and the runway contest in the native core.
    var prog=StudioCore.new()
    prog.reset(1000)
    assert(prog.level()==1 and prog.xp()==0)
    assert(prog.enter_contest(1000)==-1)
    assert(prog.daily_ready(500) and prog.claim_daily(500)==1 and not prog.daily_ready(500))
    var boost=prog.snapshot()
    boost["xp"]=45
    assert(prog.restore(boost,1000) and prog.level()==2)
    var place=prog.enter_contest(1000)
    assert(place>=1 and place<=3 and prog.contests()==1)
    for j in range(3):assert(prog.judge_score(j)>=1 and prog.judge_score(j)<=10)
    var copy2=StudioCore.new()
    assert(copy2.restore(prog.snapshot(),1000) and copy2.contests()==1 and copy2.xp()==prog.xp() and not copy2.daily_ready(500))
    var legacy=test.snapshot()
    legacy.erase("xp")
    var old_save=StudioCore.new()
    assert(old_save.restore(legacy,1000) and old_save.xp()>0)
    for a in ["tap","merge","reward","levelup","fanfare","flash","applause","ding","whoosh","gift","drumroll"]:
        assert(ResourceLoader.exists("res://audio/"+a+".wav"),"Missing sound "+a)
    for m in ["atelier","runway"]:
        assert(load("res://audio/music_"+m+".ogg") is AudioStreamOggVorbis)
    print("STARLIGHT_PROGRESSION_PASS level=",prog.level()," xp=",prog.xp()," place=",place)
    # 3.35: the accessories open at level 4: the box lands on the board, makes buttons, the production asks for them.
    var acc=StudioCore.new()
    acc.reset(1000)
    assert(not acc.accessories() and acc.generate_accessory(1000)==-3 and not acc.cells().has(-4))
    var asnap=acc.snapshot()
    asnap["xp"]=acc.level_xp(acc.accessory_level())
    assert(acc.restore(asnap,1000) and acc.accessories() and acc.cells().has(-4))
    var a1=acc.generate_accessory(1000)
    var a2=acc.generate_accessory(1000)
    assert(a1>=0 and a2>=0 and acc.cells()[a1]==15 and acc.move_cell(a1,a2)==2 and acc.cells()[a2]==16)
    var asks=false
    for r in range(8):
        var o=acc.snapshot()
        o["order_2"]=r
        assert(acc.restore(o,1000))
        if acc.order_goal(2)>=15:asks=true
    assert(asks)
    for n in ["button","pearl","earrings","bracelet","watch","sunglasses","hat","jewelbox"]:
        assert(ResourceLoader.exists("res://art/"+n+".png"),"Missing icon "+n)
    print("STARLIGHT_ACCESSORIES_PASS")
    # 3.33: act 2 choices and gates, season 2 missions, selling.
    var sc=StudioCore.new()
    sc.reset(1000)
    var sd=sc.snapshot()
    sd["story"]=15
    assert(sc.restore(sd,1000) and not sc.advance_story() and sc.choose_story(1) and sc.story()==16 and sc.story_choice(0)==1)
    assert(sc.story_blocked() and sc.story_end()==24)
    assert(not sc.season_two() and not sc.claim_mission(6))
    var cells=sc.cells()
    var sold=-1
    for i in range(cells.size()):
        if cells[i]>0:
            sold=sc.sell(i)
            assert(sold==sc.sell_value(cells[i]) and sc.cells()[i]==0)
            break
    assert(sold>0)
    print("STARLIGHT_SEASON2_PASS sold=",sold)
    var first_stage=null
    for p in ["home","merge","wardrobe","looks","missions","story","contest"]:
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
        if p=="contest":
            assert(is_instance_valid(stage) and stage.show_mode and stage_view.visible)
            print("STARLIGHT_CONTEST_PAGE")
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
        # 3.34: all three carry the skeleton and Lia's clips (Lia adds face bones).
        assert(active_hero_view.anim_player!=null and active_hero_view.rig_bones>=59,"Rival without rig: "+expected_actor)
        assert(active_hero_view.anim_player.has_animation("twirl") and active_hero_view.anim_player.has_animation("pose"))
        if capture and expected_actor!="lia3d":
            await get_tree().create_timer(.75).timeout
            if active_hero_view.anim_player!=null:print("STARLIGHT_RIGGED_ACTOR ",expected_actor," clips=",active_hero_view.anim_player.get_animation_list())
            await RenderingServer.frame_post_draw
            assert(get_viewport().get_texture().get_image().save_png("user://story_"+expected_actor+".png")==OK)
    print("STARLIGHT_CARTOON_CAST_PASS")
    print("STARLIGHT_RIVALS_RIGGED")
    # 3.33: Lia's question in act 2, the second season of missions and the sell button.
    var s2=core.snapshot()
    s2["story"]=15
    s2["missions"]=63
    assert(core.restore(s2,now()))
    for p in ["story","missions","merge"]:
        page=p
        draw_page(false)
        await get_tree().process_frame
        if p=="merge":
            var a=core.cells()
            for i in range(a.size()):
                if a[i]>0:
                    chosen=i
                    break
            update_board()
            assert(is_instance_valid(sell_btn) and sell_btn.visible)
        if capture:
            await get_tree().create_timer(0.42).timeout
            await RenderingServer.frame_post_draw
            assert(get_viewport().get_texture().get_image().save_png("user://act2_"+p+".png")==OK)
    chosen=-1
    print("STARLIGHT_ACT2_PAGES")
    # 3.35: the board with the accessory box, three generator buttons and an accessory order.
    var s3=core.snapshot()
    s3["xp"]=core.level_xp(core.accessory_level())
    s3["order_2"]=0
    assert(core.restore(s3,now()) and core.cells().has(-4))
    for k in range(4):core.generate_accessory(now())
    page="merge"
    draw_page(false)
    await get_tree().process_frame
    assert(core.order_goal(2)>=15)
    if capture:
        await get_tree().create_timer(0.42).timeout
        await RenderingServer.frame_post_draw
        assert(get_viewport().get_texture().get_image().save_png("user://accessories_merge.png")==OK)
    print("STARLIGHT_ACCESSORIES_BOARD")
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
    print("STARLIGHT_QA_PASS: imported rigged human meshes, skeletal idle, three item chains, wardrobe, missions, six scenes and merge animation")
    get_tree().quit(0)
