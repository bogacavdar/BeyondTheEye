extends RefCounted
## arena_cancer.gd (Adım 15 grup 3): AY KIYISI, yeni arena. Eski hali room_base.gd _arena_cancer (GameData.legacy_arena).
## Kamera bulgusu: gök görünmez, derinlik aşağı doğru. Arena, gece denizine uzanan kayalık bir kıyı burnu.
## Zemin: ıslak koyu bazalt ve sıcak kum; iç 5,8 m sade kum, dışta bazalt adaları, gelgit gölcükleri, köpüklü kıyı çizgisi.
## Simge: kıyıyı saran dev hilal deniz kabuğu (sarmal uçlu, büyüme bantlı), inciler, iki yanda kıskaç kayaları.
## Orta plan: denize inen kayalık şev ve su altı kayaları. Uzak plan: aşağıda ay ışığının yansıdığı lacivert deniz.
## Renk: gümüş, lacivert, sıcak kum (Balık'ın turkuaz-mercan-sedefinden ayrı).

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [1.0, 1.06, Color(0.02, 0.03, 0.1), 0.4]


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.04, 0.06, 0.13)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.64, 0.78)
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.15
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.16, 0.2, 0.34)
	env.fog_light_energy = 1.0
	env.fog_density = 0.005
	env.fog_height = -4.0
	env.fog_height_density = 0.04
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var moon := DirectionalLight3D.new()
	moon.light_color = Color(0.82, 0.88, 1.0)
	moon.light_energy = 1.05
	moon.shadow_enabled = not GameData.is_web()
	moon.rotation_degrees = Vector3(-50, 135, 0)
	room.add_child(moon)
	var warm := DirectionalLight3D.new()
	warm.light_color = Color(1.0, 0.78, 0.55)
	warm.light_energy = 0.25
	warm.shadow_enabled = false
	warm.rotation_degrees = Vector3(-35, -45, 0)
	room.add_child(warm)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.45, 0.52, 0.7)
		env.volumetric_fog_density = 0.007


## Kıyı burnu: kısa kayalık şev, sonra denize dalan yamaç
static func _h(a: float, r: float) -> float:
	var n := sin(a * 6.0 + 1.7) * 0.35 + sin(a * 15.0) * 0.15
	if r < 12.0:
		return 0.03 + n * 0.02
	var t := r - 12.0
	return -t * 0.55 - t * t * 0.06 + n * clampf(t * 0.25, 0.0, 1.0) + absf(sin(a * 9.0 + r * 0.4)) * clampf(t * 0.12, 0.0, 0.9)


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 1500 + int(room.room_i) * 37
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("cn_floor2", "res://shaders/arena/cn_floor2.gdshader", {}))
	room._floor_glyph("♋", Color(0.8, 0.88, 1.0, 0.7))
	var shore := K.shader_mat("cn_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.14, 0.15, 0.19), "flat_b": Color(0.2, 0.21, 0.25), "slope_c": Color(0.08, 0.09, 0.12),
		"speck_c": Color(0.6, 0.55, 0.45), "scale": 0.25, "slope_k": 0.9, "rough": 0.4, "speck": 0.2})
	var inner := func(a: float) -> float: return 11.1 + 0.3 * sin(a * 6.0 + 1.7) + 0.15 * sin(a * 21.0)
	var shade := func(_a: float, r: float) -> float: return clampf(0.62 + (r - 10.9) * 0.4, 0.62, 1.0)
	K.add(room, K.ring([0.0, 11.8, 12.0, 12.8, 14.0, 15.5, 17.5, 21.0, 28.0], _h, 120, inner, shade), Transform3D(), shore)
	# uzak plan: lacivert gece denizi + ay yansıması (arka yönde uzun parlak şerit)
	var sea := K.shader_mat("cn_sea", "res://shaders/arena/liquid.gdshader", {
		"deep": Color(0.02, 0.04, 0.1), "glow_c": Color(0.55, 0.65, 0.9), "glow_k": 0.35, "scale": 0.06, "speed": 0.025, "foam": 0.5})
	var sp := PlaneMesh.new()
	sp.size = Vector2(220, 220)
	sp.subdivide_width = 8
	sp.subdivide_depth = 8
	K.add(room, sp, Transform3D(Basis(), Vector3(0, -2.2, 0)), sea, false)
	var glint := K.shader_mat("cn_glint", "res://shaders/arena/pool.gdshader", {"col": Color(0.85, 0.9, 1.0), "energy": 0.55})
	var q := QuadMesh.new()
	q.orientation = PlaneMesh.FACE_Y
	q.size = Vector2(1, 1)
	var bdir := K.BACK
	var gb := Basis(Vector3.UP, atan2(-bdir.x, -bdir.z)).scaled(Vector3(7.0, 1.0, 46.0))
	var gi := K.add(room, q, Transform3D(gb, bdir * 40.0 + Vector3(0, -2.15, 0)), glint, false)
	gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# simge yapı: hilal deniz kabuğu, inciler, kıskaç kayaları
	var yaw: float = [0.0, -0.28, 0.28, 0.0][v]
	var shell := K.shader_mat("cn_shell", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.72, 0.74, 0.8), "dark_c": Color(0.36, 0.4, 0.5), "top_c": Color(0.88, 0.9, 0.95), "top_k": 0.4, "scale": 0.9, "rough": 0.3})
	var band := K.shader_mat("cn_band", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.85, 0.68, 0.5), "dark_c": Color(0.55, 0.4, 0.3), "top_c": Color(0.92, 0.8, 0.65), "top_k": 0.4, "scale": 0.9, "rough": 0.35})
	var basalt := K.shader_mat("cn_basalt", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.3, 0.32, 0.38), "dark_c": Color(0.12, 0.13, 0.16), "top_c": Color(0.55, 0.58, 0.66), "top_k": 0.35, "scale": 0.6, "rough": 0.3})
	K.ring_landmark(room, "res://assets/models3d/arena/cancer_shell.glb", yaw, 1.04 if boss else 1.0,
		{"Shell": shell, "Accent": band, "Stone": basalt, "Glow": K.glow("cn_pearl", Color(0.92, 0.95, 1.0), 2.4)})
	# kenar: ıslak bazalt kayalar, kamera tarafında alçak
	var xe := []
	for i in 24:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 24.0
		var d2 := Vector3(cos(a), 0, sin(a))
		var near := d2.dot(K.BACK) < -0.25
		var sc := (rng.randf_range(0.3, 0.45) if near else rng.randf_range(0.45, 0.9)) * K.clear_k(room, a)
		var r := rng.randf_range(11.9, 12.8)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.3, sc * 0.6, sc)), d2 * r + Vector3(0, _h(a, r) - 0.2, 0)))
	K.multi(room, K.rock_mesh(83, 0.6), xe, basalt)
	# orta plan: şevde ve suda kayalar (çeşide göre sık/seyrek), kum adacıkları
	var xs := []
	for i in [10, 16, 7, 18][v]:
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.8, 1.8)
		var r := rng.randf_range(13.5, 24.0)
		var sc := rng.randf_range(0.7, 1.8)
		xs.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.2, sc * 0.7, sc)), Vector3(cos(a) * r, maxf(_h(a, r), -2.6) - 0.2, sin(a) * r)))
	K.multi(room, K.rock_mesh(89, 0.7), xs, basalt, false)
	# kıyıya vurmuş inciler ve kabuklar (ışıklı küçük taneler) + gümüş ışık havuzları
	var xp := []
	for i in [6, 4, 9, 12][v]:
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.6, 1.6)
		var r := rng.randf_range(11.3, 12.4)
		xp.append(Transform3D(Basis().scaled(Vector3.ONE * rng.randf_range(2.0, 3.5)), Vector3(cos(a) * r, _h(a, r) + 0.08, sin(a) * r)))
	K.multi(room, K.grain_mesh(0.06), xp, K.glow("cn_pearl2", Color(0.92, 0.95, 1.0), 2.0), false)
	for th: float in [-0.9, 0.0, 0.9]:
		var a := atan2(K.BACK.z, K.BACK.x) + th + yaw
		K.light_pool(room, Vector3(cos(a), 0, sin(a)) * 10.4, Color(0.7, 0.8, 1.0), 3.2, 0.16, false)
	if boss:
		var xb := []
		for sgn: float in [-1.0, 1.0]:
			var a := atan2(K.BACK.z, K.BACK.x) + sgn * 0.6
			var p := Vector3(cos(a), 0, sin(a)) * 12.5
			p.y = _h(a, 12.5) - 0.2
			xb.append(Transform3D(Basis().scaled(Vector3(0.7, 3.0, 0.7)), p))
		K.multi(room, preload("res://scripts/arena/arena_capricorn.gd")._shard_mesh(), xb, K.glow("cn_pillar", Color(0.75, 0.85, 1.0), 2.0))
	room._wind()
