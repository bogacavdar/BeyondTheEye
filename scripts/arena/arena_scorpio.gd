extends RefCounted
## arena_scorpio.gd (Adım 15 grup 2): ZEHİR DERİNLİKLERİ, yeni arena. Eski hali room_base.gd _arena_scorpio (GameData.legacy_arena).
## Kamera bulgusu: gök/ufuk görünmez, derinlik aşağı doğru. Arena bir mağara sütununun tepesindeki çatlak obsidyen düzlük.
## Kenar: arenayı saran kıvrık dev kristal akrep kuyruğu (simge, arena merkezli, alçak), yontuk obsidyen kayalar, dikitler,
## kristal kümeleri, kenardan vuran mor ışık havuzları. Orta plan: aşağı basamaklanan kaya sekileri ve dikitler.
## Uzak plan: mağara tabanında içten parlayan zehir gölleri (sisle ayrık). Ekran siyah kalmasın diye sis ve ortam ışığı
## mor-gri, göllerin yeşili aşağıda kalır; zemin yeşilsiz, böylece Akrep boss'u ve yeşil zehir gölcüğü zeminden ayrılır.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const FOE_RIM := [Color(0.62, 1.0, 0.78), 1.1]   # ortak ince düşman kenar ışığı; burada soluk nane-yeşili: koyu boss mor zeminden ayrılsın
const GRADE := [1.04, 1.07, Color(0.06, 0.02, 0.1), 0.42]


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.06, 0.04, 0.1)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.56, 0.52, 0.64)
	env.ambient_light_energy = 0.95
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.15
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.26, 0.2, 0.36)
	env.fog_light_energy = 1.0
	env.fog_density = 0.006
	env.fog_height = -6.0
	env.fog_height_density = 0.03
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	# tavandaki yarıktan inen soğuk ışık + kenardan mor dolgu
	var shaft := DirectionalLight3D.new()
	shaft.light_color = Color(0.78, 0.78, 1.0)
	shaft.light_energy = 1.05
	shaft.shadow_enabled = not GameData.is_web()
	shaft.rotation_degrees = Vector3(-62, 130, 0)
	room.add_child(shaft)
	var rim := DirectionalLight3D.new()
	rim.light_color = Color(0.7, 0.42, 1.0)
	rim.light_energy = 0.45
	rim.shadow_enabled = false
	rim.rotation_degrees = Vector3(-20, -45, 0)   # arka kenardan kameraya doğru: kenar ışığı
	room.add_child(rim)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.5, 0.4, 0.62)
		env.volumetric_fog_density = 0.008


## Kenar: kırık obsidyen dudak, sonra aşağı basamaklanan seki ve dik inişler
static func _h(a: float, r: float) -> float:
	var n := sin(a * 7.0 + 0.4) * 0.4 + sin(a * 17.0 + 2.0) * 0.2
	if r < 12.2:
		return 0.04 + n * 0.05
	var y := -(r - 12.2) * 0.9
	for st in [[15.0, 2.2], [20.0, 2.6], [26.0, 3.0]]:
		y -= smoothstep(float(st[0]), float(st[0]) + 1.2, r) * float(st[1])
	return y + n * clampf((r - 12.2) * 0.15, 0.0, 1.5) - absf(sin(a * 5.0 + r * 0.2)) * clampf((r - 14.0) * 0.2, 0.0, 2.0)


static func _hv(a: float, r: float) -> float:
	return -16.5 + absf(sin(a * 6.0 + r * 0.1)) * 3.2 + sin(a * 2.0 - r * 0.05) * 1.6


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 3600 + int(room.room_i) * 23
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("sc_floor2", "res://shaders/arena/sc_floor2.gdshader", {}))
	room._floor_glyph("♏", Color(0.75, 0.55, 1.0, 0.75))
	var ledge := K.shader_mat("sc_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.2, 0.17, 0.24), "flat_b": Color(0.27, 0.23, 0.31), "slope_c": Color(0.12, 0.1, 0.15),
		"speck_c": Color(0.42, 0.3, 0.55), "scale": 0.22, "slope_k": 1.0, "rough": 0.6, "speck": 0.25})
	var inner := func(a: float) -> float: return 11.1 + 0.3 * sin(a * 7.0 + 0.4) + 0.18 * sin(a * 23.0)
	var shade := func(_a: float, r: float) -> float: return clampf(0.6 + (r - 10.9) * 0.4, 0.6, 1.0)
	K.add(room, K.ring([0.0, 11.9, 12.2, 13.0, 14.6, 15.0, 16.4, 19.8, 21.2, 25.8, 27.2, 32.0, 40.0], _h, 120, inner, shade), Transform3D(), ledge)
	var cave := K.shader_mat("sc_far", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.16, 0.13, 0.2), "flat_b": Color(0.22, 0.18, 0.27), "slope_c": Color(0.1, 0.08, 0.13),
		"speck_c": Color(0.35, 0.25, 0.45), "scale": 0.06, "slope_k": 0.9, "speck": 0.2})
	K.add(room, K.ring([36.0, 46.0, 60.0, 80.0, 110.0, 160.0], _hv, 72, func(_a: float) -> float: return 36.0), Transform3D(), cave, false)
	# uzak plan: mağara tabanında içten parlayan zehir gölleri
	var lake := K.shader_mat("sc_lake", "res://shaders/arena/liquid.gdshader", {
		"deep": Color(0.02, 0.05, 0.03), "glow_c": Color(0.4, 0.95, 0.3), "glow_k": 0.3, "scale": 0.05, "speed": 0.03, "foam": 0.6})
	var lp := PlaneMesh.new()
	lp.size = Vector2(160, 160)
	lp.subdivide_width = 8
	lp.subdivide_depth = 8
	K.add(room, lp, Transform3D(Basis(), Vector3(0, -15.2, 0)), lake, false)   # mağara tabanının çukurlarında göl adacıkları
	# simge yapı: arenayı saran kristal akrep kuyruğu
	var yaw: float = [0.0, -0.3, 0.3, 0.0][v]
	var shell := K.shader_mat("sc_shell", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.3, 0.26, 0.36), "dark_c": Color(0.1, 0.08, 0.13), "top_c": Color(0.56, 0.46, 0.7), "top_k": 0.55, "scale": 0.8, "rough": 0.3})
	var cry := K.std("sc_crystal", Color(0.55, 0.32, 0.95), 0.15)
	cry.emission_enabled = true
	cry.emission = Color(0.55, 0.3, 1.0)
	cry.emission_energy_multiplier = 1.1
	cry.metallic = 0.2
	K.ring_landmark(room, "res://assets/models3d/arena/scorpio_tail.glb", yaw, 1.05 if boss else 1.0,
		{"Stone": shell, "Crystal": cry, "Glow": K.glow("sc_venom", Color(0.8, 0.5, 1.0), 3.0)}, 0.45)
	var rockm := K.shader_mat("sc_rock", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.2, 0.17, 0.24), "dark_c": Color(0.07, 0.06, 0.09), "top_c": Color(0.34, 0.3, 0.4), "top_k": 0.3, "scale": 0.6, "rough": 0.4})
	# kenar: yontuk obsidyen kayalar, kamera tarafında alçak
	var xe := []
	for i in 26:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 26.0
		var d2 := Vector3(cos(a), 0, sin(a))
		var near := d2.dot(K.BACK) < -0.25
		var sc := (rng.randf_range(0.3, 0.5) if near else rng.randf_range(0.5, 1.0)) * K.clear_k(room, a)
		var r := rng.randf_range(11.8, 12.6)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.2, sc * (0.5 if near else 0.8), sc)), d2 * r + Vector3(0, _h(a, r) - 0.2, 0)))
	K.multi(room, K.rock_mesh(37, 0.6), xe, rockm)
	# dikitler: kenarda seyrek, aşağı sekilerde sık (orta plan)
	var spk := K.prop_mesh("res://assets/models3d/arena/sc_spike.glb")
	var xs := []
	var nsp: int = [18, 30, 14, 34][v]
	for i in nsp:
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.9, 1.9)
		var r := rng.randf_range(13.5, 30.0) if i > 3 else rng.randf_range(12.3, 13.0)
		var sc := rng.randf_range(0.8, 1.6) * (0.6 if r < 13.1 else 1.0 + (r - 13.0) * 0.08)
		xs.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * sc), Vector3(cos(a) * r, _h(a, r) - 0.2, sin(a) * r)))
	K.multi(room, spk, xs, rockm)
	# kristal kümeleri (mor), çeşide göre; kenardan mor ışık havuzları
	var xc := []
	var nclus: int = [3, 2, 5, 6][v]
	for c in nclus:
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.3, 1.3)
		var base := Vector3(cos(a), 0, sin(a)) * rng.randf_range(12.1, 12.8)
		base.y = _h(a, base.length()) - 0.1
		for k in 5:
			var tilt := Vector3(rng.randf_range(-0.5, 0.5), 1, rng.randf_range(-0.5, 0.5)).normalized()
			xc.append(Transform3D(Basis(Quaternion(Vector3.UP, tilt)).scaled(Vector3(0.25, rng.randf_range(0.8, 2.0), 0.25)), base + Vector3(rng.randf_range(-0.5, 0.5), 0, rng.randf_range(-0.5, 0.5))))
		K.light_pool(room, Vector3(cos(a), 0, sin(a)) * 10.3, Color(0.62, 0.35, 1.0), 3.6, 0.3, c < 3)
	K.multi(room, preload("res://scripts/arena/arena_capricorn.gd")._shard_mesh(), xc, cry)
	# çeşit 1: kenara düşmüş dev kabuk plakaları; boss: kuyruğun iki yanında ışıklı kristal sütunlar
	if v == 1 or boss:
		var xp := []
		for i in 4:
			var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.0, 1.0)
			var r := rng.randf_range(13.2, 15.0)
			xp.append(Transform3D(Basis(Vector3(rng.randf_range(-0.4, 0.4), 1, rng.randf_range(-0.4, 0.4)).normalized(), rng.randf() * TAU).scaled(Vector3(1.6, 0.45, 1.1)), Vector3(cos(a) * r, _h(a, r) + 0.1, sin(a) * r)))
		K.multi(room, K.rock_mesh(43, 0.4), xp, shell)
	if boss:
		var xb := []
		for sgn: float in [-1.0, 1.0]:
			var a := atan2(K.BACK.z, K.BACK.x) + sgn * 0.95
			var p := Vector3(cos(a), 0, sin(a)) * 12.4
			p.y = _h(a, 12.4) - 0.2
			xb.append(Transform3D(Basis().scaled(Vector3(0.75, 3.4, 0.75)), p))
		K.multi(room, preload("res://scripts/arena/arena_capricorn.gd")._shard_mesh(), xb, K.glow("sc_pillar", Color(0.7, 0.45, 1.0), 2.2))
	# havada süzülen mor spor taneleri (yeşil değil: zehirle karışmasın)
	room._fireflies(Color(0.75, 0.55, 1.0))
	var ff = room.get_child(room.get_child_count() - 1)
	if ff is CPUParticles3D:
		ff.mesh = K.grain_mesh(0.04)
		ff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
