extends SceneTree
# Separate technical probe: no production scenes or save data are changed.
func _initialize():
    call_deferred("inspect")

func fail(message: String):
    push_error(message)
    quit(1)

func inspect():
    await process_frame
    var args=OS.get_cmdline_user_args()
    if args.size()!=2:
        fail("Expected input GLB and JSON output paths")
        return
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    var err=doc.append_from_file(args[0],state)
    if err!=OK:
        fail("GLB import failed: "+str(err))
        return
    var model=doc.generate_scene(state)
    if model==null:
        fail("No generated scene")
        return
    root.add_child(model)
    var skeletons=model.find_children("*","Skeleton3D",true,false)
    var meshes=model.find_children("*","MeshInstance3D",true,false)
    var joints=0
    var weighted=0
    var blend_shapes=0
    var render_surfaces=0
    var vertices=0
    for s in skeletons:
        joints=maxi(joints,s.get_bone_count())
    for mi in meshes:
        if mi.mesh==null:continue
        blend_shapes+=mi.mesh.get_blend_shape_count() if mi.mesh is ArrayMesh else 0
        for i in range(mi.mesh.get_surface_count()):
            var arrays=mi.mesh.surface_get_arrays(i)
            if arrays.is_empty():continue
            render_surfaces+=1
            if arrays[Mesh.ARRAY_VERTEX]!=null:vertices+=arrays[Mesh.ARRAY_VERTEX].size()
            if arrays[Mesh.ARRAY_BONES]!=null and arrays[Mesh.ARRAY_WEIGHTS]!=null and not arrays[Mesh.ARRAY_BONES].is_empty() and not arrays[Mesh.ARRAY_WEIGHTS].is_empty():
                weighted+=1
    var players=model.find_children("*","AnimationPlayer",true,false)
    var clips=[]
    for ap in players:
        for clip in ap.get_animation_list():clips.append(String(clip))
    var report={"skeleton_count":skeletons.size(),"max_bones":joints,"mesh_count":meshes.size(),"weighted_surfaces":weighted,"render_surfaces":render_surfaces,"vertices":vertices,"blend_shapes":blend_shapes,"animation_clips":clips,"passes_import":joints>=40 and weighted>0 and render_surfaces>0,"production_ready":false,"notes":"This probe validates import only; no Android performance or animation claims."}
    var file=FileAccess.open(args[1],FileAccess.WRITE)
    if file==null:
        fail("Cannot write report")
        return
    file.store_string(JSON.stringify(report,"\t"))
    file.close()
    if not report.passes_import:
        fail("Skeleton or weighted mesh missing")
        return
    print("CARTOON_GODOT_IMPORT_PASS ",JSON.stringify(report))
    model.queue_free()
    await process_frame
    quit(0)
