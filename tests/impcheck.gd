extends Node3D
const Foe=preload("res://scripts/enemy.gd")
func _ready():
	var gd=load("res://scripts/game_data.gd")
	gd.go_load()
	gd.start_run()
	var cam=Camera3D.new()
	add_child(cam)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=3.42
	var env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("101321")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("d7e1ff")
	env.ambient_light_energy=.67
	env.tonemap_mode=Environment.TONE_MAPPER_ACES
	cam.environment=env
	for i in 2:
		var sun=DirectionalLight3D.new()
		add_child(sun)
		sun.rotation_degrees=Vector3(-44,145 if i==0 else -40,0)
		sun.light_color=Color("ffe2cb" if i==0 else "aabaff")
		sun.light_energy=1.5 if i==0 else 2.2
		sun.shadow_enabled=i==0
	var actors=[]
	for i in 2:
		var e=Foe.new()
		e.zone="aries"
		e.kind="shade"
		e.legacy_imp=i==0
		add_child(e)
		if i==1:
			assert(e._obsidian != null)
			for key in ["rock","polish","magma"]:
				assert(e._obsidian.get_shader_parameter(key) is Texture2D)
		e.set_physics_process(false)
		e.set_process(false)
		e.position.x=1.38-i*2.76
		e.hp_bar.hide()
		actors.append(e)
		var base=MeshInstance3D.new()
		base.mesh=CylinderMesh.new()
		base.mesh.top_radius=1.18
		base.mesh.bottom_radius=1.22
		base.mesh.height=.08
		base.position.y=-.044
		base.material_override=StandardMaterial3D.new()
		base.material_override.albedo_color=Color("252942")
		e.add_child(base)
		var label=Label.new()
		label.text="01    /    MEVCUT" if i==0 else "02    /    KOR CİNİ"
		label.position=Vector2(410+870*i,960)
		label.add_theme_font_size_override("font_size",32)
		label.add_theme_color_override("font_color",Color("ffcb88"))
		add_child(label)
	await get_tree().create_timer(.9).timeout
	for shot in ["front","angle","attack","back"]:
		var focus=Vector3(0,1.0,0)
		cam.position=focus+Vector3(0,1.65 if shot=="front" else 8.75,-8)
		cam.look_at(focus)
		for e in actors:
			e.hp_bar.hide()
			e._t=0
			e.state="windup" if shot=="attack" else "idle"
			e.atk={"name":"claw","parry":true,"windup":1.0}
			e._st=.85
			e._animate(.1)
			e.hp_bar.hide()
			if not e.legacy_imp:
				assert(e._obsidian.get_shader_parameter("warning")==float(shot=="attack"))
			e.body_root.rotation.y={"front":.13,"angle":.785,"attack":.785,"back":3.4}[shot]
			assert(e.arm_r.is_inside_tree() and e.arm_l.is_inside_tree())
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("res://../work/imp_"+shot+".png")
	print("PILOT OK")
	get_tree().quit()
