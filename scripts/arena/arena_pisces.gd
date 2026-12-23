extends RefCounted
## arena_pisces.gd (Adım 15 grup 2): RÜYA DENİZİ, yeni arena. Eski hali room_base.gd _arena_pisces (GameData.legacy_arena).
## Kamera bulgusu: gök görünmez, derinlik aşağı doğru. Arena sığ denizden yükselen sedefli koyu taş bir ada.
## Simge: adayı saran, birbirini çevreleyen iki dev balık heykeli (arena merkezli, alçak; sırt ve kuyruk yüzgeçleri,
## parlayan gözler). Kenar: yosunlu kayalar, mercan öbekleri, kırık sütun harabeleri. Orta plan: sığ su, su altı
## taşları ve mercanlar. Uzak plan: aşağıda içten ışıyan derin su (sisle ayrık), yukarı süzülen ışık kabarcıkları.
## Renk: turkuaz, mercan, sedef (Kova'nın pirinç-gri-elektrik mavisinden ilk bakışta ayrılsın).

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const FOE_RIM := [Color(0.78, 0.86, 1.0), 0.9]   # ortak ince düşman kenar ışığı (renk, güç)
const GRADE := [1.05, 1.06, Color(0.02, 0.08, 0.1), 0.4]


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.03, 0.1, 0.12)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.5, 0.66, 0.7)
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.15
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.14, 0.32, 0.36)
	env.fog_light_energy = 1.0
	env.fog_density = 0.006
	env.fog_height = -4.0
	env.fog_height_density = 0.04
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(0.95, 0.9, 0.85)
	sun.light_energy = 1.0
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-50, 140, 0)
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.4, 0.85, 0.85)
	fill.light_energy = 0.35
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-25, -40, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.4, 0.62, 0.65)
		env.volumetric_fog_density = 0.008


## Ada kıyısı: kısa kayalık şev, sonra suyun altına dalan dik yamaç
static func _h(a: float, r: float) -> float:
	var n := sin(a * 5.0 + 2.1) * 0.35 + sin(a * 14.0) * 0.15
	if r < 12.0:
		return 0.03 + n * 0.03
	var t := r - 12.0
	return -t * 0.7 - t * t * 0.05 + n * clampf(t * 0.2, 0.0, 1.0) + absf(sin(a * 8.0 + r * 0.3)) * clampf(t * 0.1, 0.0, 0.8)


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 5600 + int(room.room_i) * 31
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("pi_floor2", "res://shaders/arena/pi_floor2.gdshader", {}))
	room._floor_glyph("♓", Color(0.85, 0.7, 1.0, 0.75))
	var shore := K.shader_mat("pi_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.2, 0.26, 0.28), "flat_b": Color(0.26, 0.33, 0.33), "slope_c": Color(0.12, 0.16, 0.18),
		"speck_c": Color(0.75, 0.5, 0.45), "scale": 0.25, "slope_k": 0.9, "rough": 0.55, "speck": 0.2})
	var inner := func(a: float) -> float: return 11.1 + 0.3 * sin(a * 5.0 + 2.1) + 0.15 * sin(a * 17.0)
	var shade := func(_a: float, r: float) -> float: return clampf(0.62 + (r - 10.9) * 0.4, 0.62, 1.0)
	K.add(room, K.ring([0.0, 11.8, 12.0, 12.8, 14.0, 16.0, 19.0, 23.0, 30.0], _h, 120, inner, shade), Transform3D(), shore)
	# su: sığ yüzey (yarı saydam değil, koyu ve parlak) + aşağıda içten ışıyan derin katman
	var sea := K.shader_mat("pi_sea", "res://shaders/arena/liquid.gdshader", {
		"deep": Color(0.03, 0.12, 0.15), "glow_c": Color(0.25, 0.85, 0.85), "glow_k": 0.45, "scale": 0.07, "speed": 0.03, "foam": 0.35})
	var sp := PlaneMesh.new()
	sp.size = Vector2(200, 200)
	sp.subdivide_width = 8
	sp.subdivide_depth = 8
	K.add(room, sp, Transform3D(Basis(), Vector3(0, -1.1, 0)), sea, false)
	var abyss := K.shader_mat("pi_abyss", "res://shaders/arena/liquid.gdshader", {
		"deep": Color(0.02, 0.18, 0.2), "glow_c": Color(0.3, 1.0, 0.9), "glow_k": 1.3, "scale": 0.03, "speed": 0.02, "foam": 0.8})
	var ap := PlaneMesh.new()
	ap.size = Vector2(260, 260)
	K.add(room, ap, Transform3D(Basis(), Vector3(0, -9.0, 0)), abyss, false)
	# simge yapı: birbirini çevreleyen iki dev balık
	var yaw: float = [0.0, -0.3, 0.3, 0.0][v]
	var pearl := K.shader_mat("pi_pearl", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.74, 0.78, 0.8), "dark_c": Color(0.4, 0.48, 0.52), "top_c": Color(0.9, 0.86, 0.92), "top_k": 0.5, "scale": 0.8, "rough": 0.3})
	var fin := K.std("pi_fin", Color(0.18, 0.72, 0.72), 0.35)
	fin.emission_enabled = true
	fin.emission = Color(0.1, 0.5, 0.5)
	fin.emission_energy_multiplier = 0.4
	var coral := K.std("pi_coralm", Color(0.95, 0.46, 0.4), 0.7)
	K.ring_landmark(room, "res://assets/models3d/arena/pi_fish.glb", yaw, 1.04 if boss else 1.0,
		{"Stone": pearl, "Fin": fin, "Coral": coral, "Glow": K.glow("pi_eye", Color(0.6, 1.0, 0.95), 3.0)})
	# kenar: yosunlu kayalar
	var rockm := K.shader_mat("pi_rock", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.24, 0.3, 0.33), "dark_c": Color(0.1, 0.13, 0.15), "top_c": Color(0.2, 0.42, 0.36), "top_k": 0.7, "scale": 0.5, "rough": 0.5})
	var xe := []
	for i in 24:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 24.0
		var d2 := Vector3(cos(a), 0, sin(a))
		var near := d2.dot(K.BACK) < -0.25
		var sc := (rng.randf_range(0.3, 0.45) if near else rng.randf_range(0.45, 0.85)) * K.clear_k(room, a)
		var r := rng.randf_range(11.9, 12.8)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.3, sc * 0.6, sc)), d2 * r + Vector3(0, _h(a, r) - 0.2, 0)))
	K.multi(room, K.rock_mesh(59, 0.6), xe, rockm)
	# mercan öbekleri: kenarda ve sığ suda (orta plan)
	var cm := K.prop_mesh("res://assets/models3d/arena/pi_coral.glb")
	var xc := []
	for i in [10, 7, 14, 16][v]:
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.8, 1.8)
		var r := rng.randf_range(12.2, 13.0) if i < 4 else rng.randf_range(13.5, 22.0)
		var sc := rng.randf_range(0.45, 0.8) if r < 13.1 else rng.randf_range(0.8, 1.5)
		xc.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * sc), Vector3(cos(a) * r, maxf(_h(a, r), -1.6) - 0.1, sin(a) * r)))
	K.multi(room, cm, xc, coral)
	# kırık sütun harabeleri: çeşide göre sayı ve yer; boss'ta kemer gibi sıralı
	var colm := K.prop_mesh("res://assets/models3d/arena/pi_column.glb")
	var xs := []
	var cols: Array = [[-0.9, 1.1], [-0.4, 0.5, 1.4], [-1.3, -0.8, 0.9], [-1.25, -0.75, 0.75, 1.25]][v]
	for ca in cols:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(ca)
		var r := rng.randf_range(12.3, 12.9)
		var sc := rng.randf_range(0.7, 0.95)
		xs.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * sc), Vector3(cos(a) * r, _h(a, r) - 0.1, sin(a) * r)))
	K.multi(room, colm, xs, pearl)
	# kenar turkuaz ışık havuzları (sudan yansıyan)
	for th: float in [-1.0, -0.2, 0.6, 1.3]:
		var a := atan2(K.BACK.z, K.BACK.x) + th
		K.light_pool(room, Vector3(cos(a), 0, sin(a)) * 10.5, Color(0.35, 0.9, 0.85), 3.2, 0.18, false)
	if boss:
		var xb := []
		for sgn: float in [-1.0, 1.0]:
			var a := atan2(K.BACK.z, K.BACK.x) + sgn * 1.0
			var p := Vector3(cos(a), 0, sin(a)) * 12.5
			p.y = _h(a, 12.5) - 0.2
			xb.append(Transform3D(Basis().scaled(Vector3(0.7, 3.0, 0.7)), p))
		K.multi(room, preload("res://scripts/arena/arena_capricorn.gd")._shard_mesh(), xb, K.glow("pi_pillar", Color(0.9, 0.7, 1.0), 2.0))
	_bubbles(room)


## Yukarı süzülen ışık kabarcıkları (eskiden küre ağı; artık alçak çokyüzlü tane)
static func _bubbles(room) -> void:
	var em := CPUParticles3D.new()
	em.amount = 80 if not GameData.is_web() else 40
	em.lifetime = 8.0
	em.preprocess = 8.0
	em.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	em.emission_box_extents = Vector3(K.ARENA_R + 8.0, 0.5, K.ARENA_R + 8.0)
	em.position = Vector3(0, -1.2, 0)
	em.direction = Vector3.UP
	em.spread = 15.0
	em.gravity = Vector3(0, 0.2, 0)
	em.initial_velocity_min = 0.3
	em.initial_velocity_max = 0.7
	em.mesh = K.grain_mesh(0.06)
	em.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	em.material_override = K.glow("pi_bubble", Color(0.7, 1.0, 0.95), 2.5)
	room.add_child(em)
