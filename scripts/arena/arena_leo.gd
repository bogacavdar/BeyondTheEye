extends RefCounted
## arena_leo.gd (Adım 15 grup 3): GÜNEŞ SARAYI, yeni arena. Eski hali room_base.gd _arena_leo (GameData.legacy_arena).
## Kamera bulgusu: gök görünmez, derinlik aşağı doğru. Arena, sarayın güneşli taht terası.
## Zemin: nötr, düşük kontrastlı, eskitilmiş mermer mozaik; güneş ışınları yalnız ince altın kakma.
## Simge: kenarda yatan dev altın aslan heykeli (yüzü arenaya dönük, yelesi kenar boyunca uzanır, ön patileri uzatılmış).
## Kenar/orta plan: aşağı inen saray basamakları, başlıklı sütunlar, mor sancaklar (kırmızı yok: uyarı rengiyle karışmasın),
## kenarda sıcak güneş lekeleri. Uzak plan: aşağıda altın ışıklı pus ve bulut. Kırmızı/altın işaretler zeminden ayrılsın.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [0.94, 1.07, Color(0.06, 0.04, 0.06), 0.4]


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.55, 0.4, 0.25)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.62, 0.66)
	env.ambient_light_energy = 0.72
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.45
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.3
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.7, 0.58, 0.45)
	env.fog_light_energy = 1.0
	env.fog_density = 0.004
	env.fog_height = -5.0
	env.fog_height_density = 0.035
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.9, 0.76)
	sun.light_energy = 1.05
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-50, 155, 0)
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.6, 0.7, 1.0)
	fill.light_energy = 0.25
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-30, -40, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.95, 0.8, 0.6)
		env.volumetric_fog_density = 0.006


## Saray terası: geniş basamaklar, sonra pusa inen yamaç
static func _h(a: float, r: float) -> float:
	var n := sin(a * 4.0 + 0.6) * 0.2 + sin(a * 11.0) * 0.08
	if r < 12.3:
		return 0.03
	var y := 0.0
	for i in 5:
		var e := 12.4 + float(i) * 1.6
		y -= smoothstep(e, e + 0.12, r) * 0.5
	y -= maxf(0.0, r - 19.0) * 1.0
	return y + n * clampf((r - 19.0) * 0.2, 0.0, 1.5)


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 2000 + int(room.room_i) * 41
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("leo_floor2", "res://shaders/arena/leo_floor2.gdshader", {}))
	room._floor_glyph("♌", Color(0.95, 0.9, 0.8, 0.7))
	var marble := K.shader_mat("leo_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.62, 0.57, 0.5), "flat_b": Color(0.7, 0.65, 0.57), "slope_c": Color(0.45, 0.4, 0.34),
		"speck_c": Color(0.55, 0.48, 0.38), "scale": 0.3, "slope_k": 0.6, "rough": 0.5, "speck": 0.15})
	var inner := func(_a: float) -> float: return 11.5
	var shade := func(_a: float, r: float) -> float: return clampf(0.7 + (r - 11.4) * 0.35, 0.7, 1.0)
	var rs := [0.0, 12.3]
	for i in 5:
		var e := 12.4 + float(i) * 1.6
		rs.append(e - 0.02)
		rs.append(e + 0.14)
	rs.append_array([19.0, 20.5, 24.0, 30.0])
	K.add(room, K.ring(rs, _h, 120, inner, shade), Transform3D(), marble)
	# uzak plan: altın pus bulutları
	var cl := K.shader_mat("leo_cloud", "res://shaders/arena/clouds.gdshader", {"top_c": Color(1.0, 0.82, 0.58), "low_c": Color(0.55, 0.38, 0.3), "scale": 0.03})
	var pm := PlaneMesh.new()
	pm.size = Vector2(240, 240)
	pm.subdivide_width = 24
	pm.subdivide_depth = 24
	K.add(room, pm, Transform3D(Basis(), Vector3(0, -14.0, 0)), cl, false)
	# simge yapı: yatan dev altın aslan
	var yaw: float = [0.0, -0.3, 0.35, -0.12][v]
	var gold := K.std("leo_gold", Color(0.88, 0.66, 0.3), 0.3)
	gold.metallic = 0.9
	var mane := K.std("leo_mane", Color(0.72, 0.46, 0.18), 0.4)
	mane.metallic = 0.8
	var stone := K.shader_mat("leo_marble", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.84, 0.78, 0.68), "dark_c": Color(0.58, 0.5, 0.4), "top_c": Color(0.94, 0.9, 0.82), "top_k": 0.3, "scale": 0.7, "rough": 0.45})
	K.ring_landmark(room, "res://assets/models3d/arena/leo_lion.glb", yaw, 1.06 if boss else 1.0,
		{"Accent": gold, "Mane": mane, "Stone": stone, "Glow": K.glow("leo_eye", Color(1.0, 0.8, 0.4), 3.0)})
	# sütunlar ve sancaklar: çeşide göre üç düzen + boss (her iki yanda sütun dizisi)
	var colset: Array = [[-1.45, 1.25, 1.6], [1.0, 1.35, 1.7, -1.55], [-1.6, -1.25, 1.55], [-1.65, -1.35, -1.05, 1.15, 1.45, 1.75]][v]
	var xc := []
	var xp := []
	var xb := []
	for c in colset:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(c) + yaw * 0.3
		var r := 12.7
		var p := Vector3(cos(a) * r, _h(a, r) - 0.1, sin(a) * r)
		xc.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * (0.95 if boss else 0.85)), p))
	var banners: Array = [[-1.1], [0.0], [-0.9, 0.9], [-0.85, 0.85]][v]
	for b in banners:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(b) + yaw
		if K.clear_k(room, a) < 0.99:
			a += 0.45 * signf(float(b) + 0.001)
		var r := 12.15
		var p := Vector3(cos(a) * r, _h(a, r) - 0.1, sin(a) * r)
		xp.append(Transform3D(Basis(), p + Vector3(0, 2.0, 0)))
		xb.append(Transform3D(Basis(Vector3.UP, a + PI * 0.5 + 0.4), p))
	K.multi(room, K.prop_mesh("res://assets/models3d/arena/leo_column.glb"), xc, stone)
	var cloth := K.std("leo_cloth", Color(0.34, 0.2, 0.5), 0.8)
	cloth.cull_mode = BaseMaterial3D.CULL_DISABLED
	if not xp.is_empty():
		K.multi(room, K.pole_mesh(4.0), xp, gold)
		K.multi(room, K.banner_mesh(), xb, cloth)
	# kenar: alçak mermer bloklar (kamera tarafı), basamak kenarlarında kırık taşlar
	var xe := []
	for i in 16:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 16.0
		var d2 := Vector3(cos(a), 0, sin(a))
		var sc := rng.randf_range(0.28, 0.45) * K.clear_k(room, a)
		var r := rng.randf_range(12.0, 12.8)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.4, sc * 0.5, sc)), d2 * r + Vector3(0, _h(a, r) - 0.18, 0)))
	K.multi(room, K.rock_mesh(97, 0.35), xe, stone)
	# sıcak güneş lekeleri: sütun aralarından düşen ışık
	for th: float in [[-0.7, 0.6], [-0.3, 0.8], [-0.95, 0.2], [-0.9, -0.2, 0.5, 1.0]][v]:
		var a := atan2(K.BACK.z, K.BACK.x) + th
		K.light_pool(room, Vector3(cos(a), 0, sin(a)) * 10.2, Color(1.0, 0.78, 0.45), 3.4, 0.2, false)
	room._fireflies(Color(1.0, 0.85, 0.55))
	var ff = room.get_child(room.get_child_count() - 1)
	if ff is CPUParticles3D:
		ff.mesh = K.grain_mesh(0.04)
		ff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
