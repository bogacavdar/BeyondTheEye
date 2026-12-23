extends RefCounted
## arena_gemini.gd (arena grup 4): İKİZLER, yeni arena. Eski hali room_base.gd _environment_gemini/_arena_gemini (legacy_arena).
## Bulgu: beyaz gök ve bembeyaz zemin patlıyordu, işaretler soluyordu. Gök görünmez; zemin aynalı iki yarım:
## gündüz mermeri (orta tonda sıcak gri) ve gece mermeri (derin mavi), damarlı, arada dalgalı altın sınır.
## Simge: kenarda birbirine uzanan iki dev heykel (biri gündüz, biri gece mermeri), elleri arka kenarın üstünde buluşur.
## Kenar/orta plan: kırık mermer korkuluk, iki renkte bayraklar. Uzak plan: aşağıda kat kat bulut ve uçan adalar.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [0.95, 1.06, Color(0.03, 0.04, 0.08), 0.4]
const FOE_RIM := [Color(0.82, 0.88, 1.0), 0.9]   # ortak ince düşman kenar ışığı: iki yarımda da gövde ayrılsın


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.72, 0.75, 0.88)
	env.fog_sky_affect = 0.0
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.62, 0.72)
	env.ambient_light_energy = 0.72
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.45
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.3
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.5, 0.52, 0.66)
	env.fog_light_energy = 1.0
	env.fog_density = 0.004
	env.fog_height = -6.0
	env.fog_height_density = 0.05
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.88, 0.7)   # gündüz yanından sıcak (Adım 17 düzeltme: daha sıcak ve aydınlık)
	sun.light_energy = 1.08
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-50, 150, 0)
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.55, 0.65, 1.0)   # gece yanından soğuk
	fill.light_energy = 0.35
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-35, -40, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.75, 0.78, 0.92)
		env.volumetric_fog_density = 0.005


## Gök tapınağı: kısa mermer kaide basamakları, sonra bulutlara inen kayalık dip
static func _h(a: float, r: float) -> float:
	var n := sin(a * 4.0 + 0.9) * 0.25 + sin(a * 10.0) * 0.1
	if r < 12.3:
		return 0.03
	var y := 0.0
	for i in 3:
		var e := 12.4 + float(i) * 1.3
		y -= smoothstep(e, e + 0.1, r) * 0.45
	y -= maxf(0.0, r - 16.5) * 1.6
	return y + n * clampf((r - 16.0) * 0.3, 0.0, 1.5)


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 500 + int(room.room_i) * 43
	var yaw: float = [0.0, -0.3, 0.3, 0.0][v]
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	# sınır, iki heykelin arasından geçsin (gündüz heykeli gündüz yarısında)
	var split := -(atan2(K.BACK.z, K.BACK.x) + yaw) + PI * 0.5
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("ge_floor2_%d" % v, "res://shaders/arena/ge_floor2.gdshader", {"split_rot": split, "day_k": 0.7 if boss else 1.0}))
	room._floor_glyph("♊", Color(0.85, 0.8, 0.62, 0.55))
	var dayst := K.shader_mat("ge_day", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.78, 0.75, 0.69), "dark_c": Color(0.52, 0.49, 0.45), "top_c": Color(0.86, 0.83, 0.78), "top_k": 0.3, "scale": 0.8, "rough": 0.45})
	var nightst := K.shader_mat("ge_night", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.17, 0.2, 0.33), "dark_c": Color(0.08, 0.09, 0.17), "top_c": Color(0.3, 0.34, 0.5), "top_k": 0.3, "scale": 0.8, "rough": 0.35})
	var cliff := K.shader_mat("ge_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.42, 0.41, 0.44), "flat_b": Color(0.5, 0.49, 0.5), "slope_c": Color(0.3, 0.3, 0.36),
		"speck_c": Color(0.6, 0.55, 0.42), "scale": 0.3, "slope_k": 0.7, "rough": 0.7, "speck": 0.12})
	var inner := func(_a: float) -> float: return 11.5
	var shade := func(_a: float, r: float) -> float: return clampf(0.72 + (r - 11.4) * 0.3, 0.72, 1.0)
	var rs := [0.0, 12.3]
	for i in 3:
		var e := 12.4 + float(i) * 1.3
		rs.append(e - 0.02)
		rs.append(e + 0.12)
	rs.append_array([16.5, 18.0, 21.0, 26.0])
	K.add(room, K.ring(rs, _h, 120, inner, shade), Transform3D(), cliff)
	# kat kat bulut: iki derinlikte
	var cl := K.shader_mat("ge_cloud", "res://shaders/arena/clouds.gdshader", {"top_c": Color(0.78, 0.8, 0.92), "low_c": Color(0.32, 0.34, 0.5), "scale": 0.03})
	var cl2 := K.shader_mat("ge_cloud2", "res://shaders/arena/clouds.gdshader", {"top_c": Color(0.55, 0.58, 0.75), "low_c": Color(0.18, 0.2, 0.34), "scale": 0.02, "speed": 0.006})
	var pm := PlaneMesh.new()
	pm.size = Vector2(240, 240)
	pm.subdivide_width = 24
	pm.subdivide_depth = 24
	K.add(room, pm, Transform3D(Basis(), Vector3(0, -12.0, 0)), cl, false)
	K.add(room, pm, Transform3D(Basis(), Vector3(0, -22.0, 0)), cl2, false)
	# simge yapı: birbirine uzanan iki dev heykel
	K.ring_landmark(room, "res://assets/models3d/arena/gemini_twins.glb", yaw, 1.06 if boss else 1.0,
		{"Day": dayst, "Night": nightst, "Accent": K.std("ge_gold", Color(0.85, 0.66, 0.3), 0.3), "Glow": K.glow("ge_spark", Color(0.8, 0.88, 1.0), 3.0)})
	# uçan adalar: aşağıda, bulutların üstünde
	var rockm := K.shader_mat("ge_isle", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.42, 0.4, 0.45), "dark_c": Color(0.22, 0.21, 0.27), "top_c": Color(0.55, 0.6, 0.66), "top_k": 0.5, "scale": 0.9, "rough": 0.8})
	var xi := []
	for i in (9 if boss else 7):
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.9, 1.9)
		var r := rng.randf_range(19.0, 30.0)
		var s := rng.randf_range(1.0, 2.2)
		xi.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s), Vector3(cos(a) * r, rng.randf_range(-9.0, -4.5), sin(a) * r)))
	K.multi(room, K.prop_mesh("res://assets/models3d/arena/gemini_isle.glb"), xi, rockm)
	# kırık mermer korkuluk: kenar boyunca parçalar, aralarda boşluk; kamera tarafında yok
	var xr := []
	var xr2 := []
	for i in 22:
		var a := TAU * float(i) / 22.0 + rng.randf_range(-0.04, 0.04)
		var d2 := Vector3(cos(a), 0, sin(a))
		if d2.dot(-K.BACK) > 0.45 or K.clear_k(room, a) < 0.99 or rng.randf() < 0.25:
			continue
		var r := 12.2
		var xf := Transform3D(Basis(Vector3.UP, -a + PI * 0.5), d2 * r + Vector3(0, _h(a, r) - 0.05, 0))
		# korkuluk rengi bulunduğu yarıya göre (gündüz / gece)
		var rel := wrapf(a - (atan2(K.BACK.z, K.BACK.x) + yaw), -PI, PI)
		(xr if rel > 0.0 else xr2).append(xf)
	var rail := K.prop_mesh("res://assets/models3d/arena/gemini_rail.glb")
	K.multi(room, rail, xr, nightst)
	K.multi(room, rail, xr2, dayst)
	# bayraklar: iki renk (gündüz altın-krem, gece lacivert)
	var banners: Array = [[-1.2, 1.2], [-0.95, 1.45], [-1.45, 0.95], [-1.3, -1.0, 1.0, 1.3]][v]
	var xp := []
	var xbd := []
	var xbn := []
	for b in banners:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(b) + yaw
		var r := 12.15
		var p := Vector3(cos(a) * r, _h(a, r) - 0.1, sin(a) * r)
		xp.append(Transform3D(Basis(), p + Vector3(0, 2.0, 0)))
		(xbn if float(b) > 0.0 else xbd).append(Transform3D(Basis(Vector3.UP, a + PI * 0.5 + 0.4), p))
	var gold := K.std("ge_gold", Color(0.85, 0.66, 0.3), 0.3)
	gold.metallic = 0.85
	K.multi(room, K.pole_mesh(4.0), xp, gold)
	var cd := K.std("ge_cloth_d", Color(0.86, 0.72, 0.4), 0.8)
	cd.cull_mode = BaseMaterial3D.CULL_DISABLED
	var cn := K.std("ge_cloth_n", Color(0.14, 0.18, 0.4), 0.8)
	cn.cull_mode = BaseMaterial3D.CULL_DISABLED
	if not xbd.is_empty():
		K.multi(room, K.banner_mesh(), xbd, cd)
	if not xbn.is_empty():
		K.multi(room, K.banner_mesh(), xbn, cn)
	room._fireflies(Color(0.85, 0.9, 1.0))
	var ff = room.get_child(room.get_child_count() - 1)
	if ff is CPUParticles3D:
		ff.mesh = K.grain_mesh(0.035)
		ff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
