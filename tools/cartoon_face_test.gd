extends SceneTree
func _initialize():
    call_deferred("run_probe")

func abort(msg: String):
    push_error(msg)
    quit(1)

func run_probe():
    await process_frame
    var args=OS.get_cmdline_user_args()
    if args.size()!=2:
        abort("Expected GLB and report paths")
        return
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    if doc.append_from_file(args[0],state)!=OK:
        abort("GLTF parse failed")
        return
    var model=doc.generate_scene(state)
    if model==null:
        abort("Missing model scene")
        return
    root.add_child(model)
    var sk: Skeleton3D=null
    var head=-1
    for s in model.find_children("*","Skeleton3D",true,false):
        for i in range(s.get_bone_count()):
            if String(s.get_bone_name(i)).replace("-","").replace("_","").to_lower()=="defhead":
                sk=s
                head=i
                break
    var face: MeshInstance3D=null
    var blink=-1
    for m in model.find_children("*","MeshInstance3D",true,false):
        if not (m.mesh is ArrayMesh):continue
        for i in range(m.mesh.get_blend_shape_count()):
            var name=String(m.mesh.get_blend_shape_name(i)).to_lower()
            if name.contains("eyelidsclose"):
                face=m
                blink=i
                break
        if face!=null:break
    var player: AnimationPlayer=null
    var clip: StringName=&""
    for a in model.find_children("*","AnimationPlayer",true,false):
        for c in a.get_animation_list():
            if String(c).to_lower().contains("idle_face"):
                player=a
                clip=c
                break
    if sk==null or face==null or player==null:
        abort("Missing head, facial morph or imported animation")
        return
    player.play(clip)
    player.seek(0.0,true)
    player.advance(0.0)
    var first=sk.get_bone_pose_rotation(head)
    var open_value=face.get_blend_shape_value(blink)
    player.seek(1.45,true)
    player.advance(0.0)
    var moved=sk.get_bone_pose_rotation(head)
    var close_value=face.get_blend_shape_value(blink)
    var delta=first.angle_to(moved)
    var report={"bones":sk.get_bone_count(),"clip":String(clip),"seconds":player.get_animation(clip).length,"tracks":player.get_animation(clip).get_track_count(),"head_rotation_delta_rad":delta,"blink_start":open_value,"blink_at_1_45s":close_value,"passes_animation":delta>0.005 and close_value-open_value>0.3,"production_ready":false}
    var f=FileAccess.open(args[1],FileAccess.WRITE)
    if f==null:
        abort("Cannot write result")
        return
    f.store_string(JSON.stringify(report,"\t"))
    f.close()
    if not report.passes_animation:
        abort("Animation did not change head and facial morph: "+JSON.stringify(report))
        return
    print("CARTOON_FACE_ANIMATION_PASS ",JSON.stringify(report))
    model.queue_free()
    await process_frame
    quit(0)
