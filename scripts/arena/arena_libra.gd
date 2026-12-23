extends RefCounted
## arena_libra.gd (Adım 15 grup 3): ŞAFAK TERAZİSİ, yeni arena. Eski hali room_base.gd _arena_libra (GameData.legacy_arena).
## Kamera bulgusu: gök görünmez, derinlik aşağı doğru. Arena, pembe şafak bulutlarının üstünde basamaklı bir tapınak terası.
## Zemin: iri, düşük kontrastlı damarlı mermer; altın kakma DENGE ÇİZGİSİ arenayı sol/sağ ikiye böler (Terazi'nin yarı
## arena saldırısının ipucu). Simge: iki yanda zincirli dev altın kefe, arkada onları bağlayan alçak kavisli kol ve
## mermer dayanak; arka yarıda mermer korkuluk. Orta plan: aşağı inen tapınak basamakları, mangallar, sütunlar.
## Uzak plan: aşağıda pembe-lavanta şafak bulutları (sisle ayrık).

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [1.02, 1.05, Color(0.08, 0.04, 0.08), 0.36]


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.5, 0.42, 0.5)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.62, 0.68)
	env.ambient_light_energy = 0.85
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.45
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.3
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.82, 0.62, 0.7)
	env.fog_light_energy = 1.0
	env.fog_density = 0.004
	env.fog_height = -5.0
	env.fog_height_density = 0.035
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.92, 0.88)
	sun.light_energy = 1.1
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-42, 150, 0)
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.65, 0.75, 1.0)
	fill.light_energy = 0.3
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-30, -40, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.85, 0.7, 0.78)
		env.volumetric_fog_density = 0.006


## Tapınak terası: kenardan sonra 1,2 m'lik basamaklar, sonra bulutlara inen dik yamaç
static func _h(a: float, r: float) -> float:
	var n := sin(a * 5.0 + 0.3) * 0.2 + sin(a * 13.0) * 0.08
	if r < 12.3:
		return 0.03
	var y := 0.0
	for i in 6:
		var e := 12.4 + float(i) * 1.2
		y -= smoothstep(e, e + 0.12, r) * 0.45
	y -= maxf(0.0, r - 19.8) * 1.1
	return y + n * clampf((r - 19.8) * 0.2, 0.0, 1.5)


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 3300 + int(room.room_i) * 19
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("li_floor2", "res://shaders/arena/li_floor2.gdshader", {}))
	room._floor_glyph("♎", Color(0.95, 0.85, 0.7, 0.75))
	var marble := K.shader_mat("li_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.64, 0.61, 0.58), "flat_b": Color(0.72, 0.69, 0.66), "slope_c": Color(0.5, 0.45, 0.48),
		"speck_c": Color(0.55, 0.5, 0.55), "scale": 0.3, "slope_k": 0.6, "rough": 0.45, "speck": 0.15})
	var inner := func(_a: float) -> float: return 11.5
	var shade := func(_a: float, r: float) -> float: return clampf(0.7 + (r - 11.4) * 0.35, 0.7, 1.0)
	var rs := [0.0, 12.3]
	for i in 6:
		var e := 12.4 + float(i) * 1.2
		rs.append(e - 0.02)
		rs.append(e + 0.14)
	rs.append_array([19.8, 21.0, 24.0, 30.0])
	K.add(room, K.ring(rs, _h, 120, inner, shade), Transform3D(), marble)
	# uzak plan: pembe şafak bulutları, iki kat
	var cl1 := K.shader_mat("li_cloud1", "res://shaders/arena/clouds.gdshader", {"top_c": Color(0.94, 0.76, 0.8), "low_c": Color(0.45, 0.4, 0.58), "scale": 0.03})
	var cl2 := K.shader_mat("li_cloud2", "res://shaders/arena/clouds.gdshader", {"top_c": Color(0.8, 0.62, 0.78), "low_c": Color(0.35, 0.3, 0.5), "scale": 0.018, "speed": 0.005})
	for it in [[cl1, -13.0, 220.0], [cl2, -26.0, 320.0]]:
		var pm := PlaneMesh.new()
		pm.size = Vector2(float(it[2]), float(it[2]))
		pm.subdivide_width = 24
		pm.subdivide_depth = 24
		K.add(room, pm, Transform3D(Basis(), Vector3(0, float(it[1]), 0)), it[0], false)
	# simge yapı: zincirli iki altın kefe, alçak kol, dayanak, mermer korkuluk
	var yaw: float = [0.0, -0.22, 0.22, 0.0][v]
	var gold := K.std("li_gold", Color(0.95, 0.76, 0.4), 0.35)
	gold.metallic = 0.55
	gold.emission_enabled = true
	gold.emission = Color(0.35, 0.24, 0.08)
	gold.emission_energy_multiplier = 0.5
	var stone := K.shader_mat("li_marble", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.86, 0.82, 0.8), "dark_c": Color(0.6, 0.55, 0.58), "top_c": Color(0.95, 0.92, 0.9), "top_k": 0.3, "scale": 0.7, "rough": 0.4})
	K.ring_landmark(room, "res://assets/models3d/arena/libra_scales.glb", yaw, 1.04 if boss else 1.0,
		{"Accent": gold, "Stone": stone, "Glow": K.glow("li_glow", Color(1.0, 0.85, 0.62), 2.6)})
	# kenar: kırık mermer bloklar (alçak, gömülü), kamera tarafı daha alçak
	var xe := []
	for i in 18:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 18.0
		var d2 := Vector3(cos(a), 0, sin(a))
		if d2.dot(K.BACK) > 0.1:
			continue   # arka yarıda korkuluk var
		var sc := rng.randf_range(0.3, 0.5) * K.clear_k(room, a)
		var r := rng.randf_range(12.0, 12.7)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.4, sc * 0.5, sc)), d2 * r + Vector3(0, _h(a, r) - 0.18, 0)))
	K.multi(room, K.rock_mesh(71, 0.35), xe, stone)
	# çeşide göre: mangallar (sıcak ışık havuzu), sütunlar, devrik sütun parçaları
	var bra: Array = [[-0.45, 0.45], [], [-1.35, 0.0, 1.35], [-0.5, 0.5, -1.4, 1.4]][v]
	var cols: Array = [[], [-1.6, -1.25, 1.25, 1.6], [-1.55, 1.55], [-1.6, -1.25, 1.25, 1.6]][v]
	var bowl := CylinderMesh.new()
	bowl.top_radius = 0.42
	bowl.bottom_radius = 0.18
	bowl.height = 0.35
	var xs := []
	var xf := []
	for b in bra:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(b) + yaw
		var p := Vector3(cos(a), 0, sin(a)) * 11.6
		xs.append(Transform3D(Basis(), p + Vector3(0, 0.75, 0)))
		xf.append(Transform3D(Basis().scaled(Vector3(0.3, 0.35, 0.3)), p + Vector3(0, 1.0, 0)))
		K.light_pool(room, p * 0.93, Color(1.0, 0.7, 0.5), 3.0, 0.22, bra.size() <= 2)
	if not xs.is_empty():
		var pc := CylinderMesh.new()
		pc.top_radius = 0.08
		pc.bottom_radius = 0.14
		pc.height = 1.4
		var xpost := []
		for t in xs:
			xpost.append(Transform3D(Basis(), t.origin - Vector3(0, 0.75, 0) + Vector3(0, 0.0, 0)))
		K.multi(room, pc, xpost, gold)
		K.multi(room, bowl, xs, gold)
		K.multi(room, K.grain_mesh(1.0), xf, K.glow("li_flame", Color(1.0, 0.62, 0.35), 3.0), false)
	if not cols.is_empty():
		var xc := []
		for c in cols:
			var a: float = atan2(K.BACK.z, K.BACK.x) + float(c)
			var r := 12.6
			var sc := rng.randf_range(0.75, 0.9) * (1.1 if boss else 1.0)
			xc.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * sc), Vector3(cos(a) * r, _h(a, r) - 0.15, sin(a) * r)))
		K.multi(room, K.prop_mesh("res://assets/models3d/arena/leo_column.glb"), xc, stone)
	if v == 2:
		var xd := []
		for i in 3:
			var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.3, 1.3)
			var r := rng.randf_range(13.4, 16.5)
			xd.append(Transform3D(Basis(Vector3(0, 0, 1), PI * 0.5).rotated(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * 0.8), Vector3(cos(a) * r, _h(a, r) + 0.3, sin(a) * r)))
		K.multi(room, K.prop_mesh("res://assets/models3d/arena/leo_column.glb"), xd, stone)
	# süzülen gül yaprağı tanecikleri
	room._fireflies(Color(1.0, 0.75, 0.85))
	var ff = room.get_child(room.get_child_count() - 1)
	if ff is CPUParticles3D:
		ff.mesh = K.grain_mesh(0.04)
		ff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
