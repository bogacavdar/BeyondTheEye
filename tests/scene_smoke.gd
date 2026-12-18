extends Node

func _ready() -> void:
    _run.call_deferred()

func _run() -> void:
    var args := OS.get_cmdline_user_args()
    if args.is_empty():
        push_error("Sahne yolu eksik.")
        get_tree().quit(1)
        return
    var tree := get_tree()
    tree.current_scene = null
    var result := tree.change_scene_to_file(args[0])
    if result != OK:
        push_error("Sahne açılamadı: " + args[0])
        tree.quit(1)
        return
    await tree.scene_changed
    for i in 60:
        await tree.process_frame
    if is_instance_valid(tree.current_scene):
        tree.current_scene.queue_free()
    await tree.process_frame
    await tree.process_frame
    for kind in ["AudioStreamPlayer", "AudioStreamPlayer2D", "AudioStreamPlayer3D"]:
        for player in tree.root.find_children("*", kind, true, false):
            player.stop()
    await tree.create_timer(0.5).timeout
    print("SMOKE OK ", args[0])
    tree.quit()
