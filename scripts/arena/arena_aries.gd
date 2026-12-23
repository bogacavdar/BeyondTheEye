extends RefCounted
## arena_aries.gd (arena grup 4): KOÇ, yeni arena. Eski hali room_base.gd _environment/_arena (GameData.legacy_arena).
## Bulgu: karanlık kırmızılar mimariyi ve düşmanları yutuyordu. Zemin artık soğuk koyu gri bazalt; lav yalnız kenarda,
## çatlaklarda ve aşağıdaki nehirlerde. Simge: kenarı saran iki dev sarmal koç boynuzu ve oyulmuş bazalt koç başı.
## Kenar/orta plan: kat kat bazalt kayalar, kırık altıgen bazalt sütunlar, demir mangallar. Uzak plan: aşağıda parlayan
## lav nehirleri. Isı (heat: boss 1,35, dinlenme 0,55, dövüş 1,0) çatlak ışığını, korları ve mangal ateşini ölçekler.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [0.96, 1.08, Color(0.05, 0.04, 0.06), 0.42]
const FOE_RIM := [Color(0.78, 0.86, 1.0), 0.9]   # soğuk ince kenar ışığı: sıcak, koyu gövdeler koyu bazalttan ayrılsın


static func _heat(room) -> float:
	return 1.35 if room.is_boss else (0.55 if room.is_rest else 1.0)


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.03, 0.025, 0.04)
	env.fog_sky_affect = 0.0
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.5, 0.53, 0.62)   # soğuk ortam ışığı: sıcak düşmanlar soğuk bazalttan ayrılsın
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.2
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.3, 0.14, 0.08)
	env.fog_light_energy = 1.0
	env.fog_density = 0.004
	env.fog_height = -4.0
	env.fog_height_density = 0.05
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(0.92, 0.9, 0.95)
	sun.light_energy = 0.95
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-52, 150, 0)
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(1.0, 0.45, 0.2)   # aşağıdan lav yansıması
	fill.light_energy = 0.3
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(25, -40, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.6, 0.35, 0.25)
		env.volumetric_fog_density = 0.006


## Kat kat bazalt: kenardan aşağı inen basamaklı kaya, sonra lav vadisine dik yamaç
static func _h(a: float, r: float) -> float:
	var n := sin(a * 5.0 + 1.1) * 0.25 + sin(a * 13.0) * 0.1
	if r < 12.2:
		return 0.03
	var y := 0.0
	for i in 4:
		var e := 12.3 + float(i) * 1.9 + sin(a * 3.0 + float(i)) * 0.25
		y -= smoothstep(e, e + 0.25, r) * 0.9
	y -= maxf(0.0, r - 20.0) * 1.3
	return y + n * clampf((r - 12.5) * 0.3, 0.0, 1.2)


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var heat := _heat(room)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7 + int(room.room_i) * 31
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	var fm := K.shader_mat("ar_floor2_%.2f" % heat, "res://shaders/arena/ar_floor2.gdshader", {"heat": heat})
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), fm)
	room._floor_glyph("♈", Color(0.7, 0.74, 0.82, 0.55))
	var rock := K.shader_mat("ar_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.16, 0.16, 0.18), "flat_b": Color(0.21, 0.21, 0.23), "slope_c": Color(0.12, 0.11, 0.12),
		"speck_c": Color(0.4, 0.16, 0.08), "scale": 0.3, "slope_k": 0.7, "rough": 0.85, "speck": 0.12 * heat})
	var inner := func(_a: float) -> float: return 11.5
	var shade := func(_a: float, r: float) -> float: return clampf(0.68 + (r - 11.4) * 0.3, 0.68, 1.0)
	var rs := [0.0, 12.2]
	for i in 4:
		var e := 12.3 + float(i) * 1.9
		rs.append(e - 0.05)
		rs.append(e + 0.3)
	rs.append_array([20.0, 22.0, 26.0, 32.0])
	K.add(room, K.ring(rs, _h, 128, inner, shade), Transform3D(), rock)
	# aşağıda lav nehirleri: koyu kabuk arasında akan parlak lav
	var lava := K.shader_mat("ar_lava", "res://shaders/lava.gdshader", {"hot": Color(1.0, 0.36, 0.08), "cool": Color(0.07, 0.055, 0.06)})
	var pm := PlaneMesh.new()
	pm.size = Vector2(240, 240)
	K.add(room, pm, Transform3D(Basis(), Vector3(0, -15.5, 0)), lava, false)
	# simge yapı: dev sarmal boynuzlar + oyulmuş bazalt koç başı
	var yaw: float = [0.0, -0.28, 0.3, 0.0][v]
	var bas := K.shader_mat("ar_basalt", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.2, 0.2, 0.22), "dark_c": Color(0.1, 0.1, 0.11), "top_c": Color(0.28, 0.28, 0.3), "top_k": 0.35, "scale": 0.8, "rough": 0.8})
	var horn := K.shader_mat("ar_horn", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.5, 0.42, 0.33), "dark_c": Color(0.26, 0.2, 0.16), "top_c": Color(0.62, 0.55, 0.45), "top_k": 0.4, "scale": 1.4, "rough": 0.6, "streak": 0.6})
	K.ring_landmark(room, "res://assets/models3d/arena/aries_ram.glb", yaw, 1.06 if boss else 1.0,
		{"Accent": horn, "Stone": bas, "Glow": K.glow("ar_eye_%.2f" % heat, Color(1.0, 0.42, 0.1), 3.0 * heat)})
	# kırık bazalt sütunlar: üç düzen + boss
	var colset: Array = [[-1.55, 1.6, 2.3], [1.35, -1.7, -2.4, 2.0], [-1.45, 1.75, 2.6], [-1.6, -2.2, 1.6, 2.2, 2.8]][v]
	var xc := []
	for c in colset:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(c) + yaw * 0.3
		var r := rng.randf_range(12.4, 13.0)
		xc.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.8, 1.05)), Vector3(cos(a) * r, _h(a, r) - 0.15, sin(a) * r)))
	K.multi(room, K.prop_mesh("res://assets/models3d/arena/aries_column.glb"), xc, bas)
	# demir mangallar (ateş ve titrek ışık)
	var brz: Array = [[-0.95, 0.95], [-1.15, 0.75], [-0.8, 1.1], [-1.05, -0.6, 0.6, 1.05]][v]
	var iron := K.std("ar_iron", Color(0.12, 0.11, 0.11), 0.5)
	iron.metallic = 0.6
	for b in brz:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(b) + yaw
		var p := Vector3(cos(a), 0, sin(a)) * 11.75 + Vector3(0, 0.02, 0)
		K.landmark(room, "res://assets/models3d/arena/aries_brazier.glb", Transform3D(Basis(Vector3.UP, a), p),
			{"Accent": iron, "Glow": K.glow("ar_coal", Color(1.0, 0.45, 0.12), 2.5)})
		_fire(room, p + Vector3(0, 1.35, 0), heat)
	# kenar: alçak bazalt kaya bloklar (kamera tarafında daha alçak), arada ince lav damarlı yarıklar
	var xe := []
	for i in 18:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 18.0
		var d2 := Vector3(cos(a), 0, sin(a))
		var cam_side := clampf(d2.dot(-K.BACK), 0.0, 1.0)
		var sc := rng.randf_range(0.35, 0.6) * K.clear_k(room, a) * (1.0 - 0.45 * cam_side)
		var r := rng.randf_range(12.0, 12.9)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.5, sc * 0.6, sc)), d2 * r + Vector3(0, _h(a, r) - 0.15, 0)))
	K.multi(room, K.rock_mesh(31, 0.4), xe, bas)
	# yamaçta kat kat kaya kütleleri
	var xr := []
	for i in 26:
		var a := rng.randf() * TAU
		var r := rng.randf_range(14.0, 21.0)
		var sc := rng.randf_range(0.8, 1.8)
		xr.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.6, sc * 0.7, sc)), Vector3(cos(a) * r, _h(a, r) - 0.3, sin(a) * r)))
	K.multi(room, K.rock_mesh(57, 0.5), xr, bas)
	# lav ışığı: kenarın altından yükselen sıcak havuzlar
	for th: float in [[-1.3, 1.3], [-0.5, 1.6], [-1.6, 0.6], [-1.6, -0.6, 0.6, 1.6]][v]:
		var a := atan2(K.BACK.z, K.BACK.x) + th
		K.light_pool(room, Vector3(cos(a), 0, sin(a)) * 11.2, Color(1.0, 0.45, 0.18), 2.4, 0.12, false)
	room._embers(heat)


static func _fire(room, p: Vector3, heat: float) -> void:
	var fire := CPUParticles3D.new()
	fire.amount = int(22 * clampf(heat, 0.6, 1.4))
	fire.lifetime = 0.7
	fire.position = p
	fire.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	fire.emission_sphere_radius = 0.3
	fire.direction = Vector3.UP
	fire.spread = 12.0
	fire.gravity = Vector3(0, 2.5, 0)
	fire.initial_velocity_min = 0.6
	fire.initial_velocity_max = 1.3
	fire.scale_amount_min = 0.5
	fire.scale_amount_max = 1.0
	var q := SphereMesh.new()   # yuvarlak alev taneleri (kare dörtgen görünmesin)
	q.radius = 0.13
	q.height = 0.26
	q.radial_segments = 8
	q.rings = 4
	var fmat := K.glow("ar_flame", Color(1.0, 0.5, 0.12), 4.0).duplicate()
	fmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fmat.vertex_color_use_as_albedo = true
	q.material = fmat
	fire.mesh = q
	var grad := Gradient.new()
	grad.set_color(0, Color(1.0, 0.85, 0.4, 1.0))
	grad.set_color(1, Color(0.9, 0.15, 0.02, 0.0))
	fire.color_ramp = grad
	fire.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	room.add_child(fire)
	var GD = load("res://scripts/game_data.gd")
	if int(GD.gfx_quality) >= 1 and not bool(GD.is_web()):
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.55, 0.2)
		l.light_energy = 1.1 * minf(heat, 1.0)
		l.omni_range = 4.5
		l.position = p + Vector3(0, 0.4, 0)
		l.set_meta("flicker", randf() * 10.0)
		room.add_child(l)
		room._flames.append(l)
	else:
		K.light_pool(room, Vector3(p.x, 0, p.z), Color(1.0, 0.55, 0.2), 2.4, 0.25 * heat, false)
