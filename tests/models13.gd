extends Node3D
const Model = preload("res://scripts/zodiac_mantle.gd")
const Foe = preload("res://scripts/enemy.gd")
func _ready():
	var gd=load("res://scripts/game_data.gd")
	gd.go_load()
	gd.start_run()
	var cam=Camera3D.new()
	add_child(cam)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=19.2
	cam.position=Vector3(0,9,-24)
	cam.look_at(Vector3.ZERO)
	var env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("20253b")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_energy=.42
	cam.environment=env
	var sun=DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees=Vector3(-45,155,0)
	sun.light_energy=.85
	var count=0
	for zone in Model.FIT:
		for kind in Model.ROLES:
			var foe=Foe.new()
			foe.kind=kind
			foe.zone=zone
			var stand=Node3D.new()
			add_child(stand)
			stand.add_child(foe)
			stand.scale=Vector3.ONE*(.65 if kind=="brute" else 1.0)
			foe.set_physics_process(false)
			foe.set_process(false)
			if zone=="aries" and kind=="shade":
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR")
				assert(foe.vis.find_child("Torso",true,false)!=null)
			else:
				var item=foe.vis.get_node("ZodiacMantle")
				assert(item.mesh.get_surface_count()==1 and item.mesh.get_aabb().size.is_finite())
				assert(item.mesh==Model._meshes[zone+"/"+kind])
			foe.hp_bar.hide()
			foe.body_root.rotation.y=.49
			stand.position=Vector3((3.5-count%8)*3.59,6.32-int(count/8.0)*3.02,0)
			count+=1
	assert(count==48)
	for i in 60:await get_tree().process_frame
	print("MODELS OK ",count)
	if DisplayServer.get_name()!="headless":
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("res://.godot/verification/models13.png")
	get_tree().quit()
