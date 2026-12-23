extends RefCounted
## arena_virgo.gd (Adım 15): SESSİZ HASAT, yeni arena. Eski hali room_base.gd _arena_virgo (GameData.legacy_arena).
## Arena bir tepenin yosunlu taş döşemeli harman yeri. Kenar: kırık taş bordür, başak demetleri, fener direkleri.
## Orta plan: kameradan görünen, rüzgârda dalgalanan buğday tarlası basamakları. Uzak plan: sisle ayrılmış tarla sekileri.
## Simge yapı (grup 2 düzeltmesi): arka kenarı saran dev tunç orak ve yamaca yatık dev başak demeti (arena merkezli,
## alçak; kahraman merkezdeyken de okunur). Eski değirmen kameraya girmediği için kaldırıldı. Işık: soluk altın ay,
## fenerlerin altında zemine yayılan sıcak ışık havuzları (merkez serin, çevre sıcak: ışık derinliği).
## Zemin: 2 m hücreli dama düzeni aynen (dama saldırısının ipucu), yalnız taş döşeme görünüşünde.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [1.02, 1.06, Color(0.04, 0.08, 0.1), 0.42]


static func environment(room) -> void:
	var psky := ProceduralSkyMaterial.new()
	psky.sky_top_color = Color(0.05, 0.08, 0.18)
	psky.sky_horizon_color = Color(0.3, 0.42, 0.45)
	psky.sky_curve = 0.12
	psky.ground_horizon_color = Color(0.24, 0.3, 0.3)
	psky.ground_bottom_color = Color(0.05, 0.08, 0.1)
	psky.sun_angle_max = 0.0
	var sky := Sky.new()
	sky.sky_material = psky
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.48, 0.55, 0.58)
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.25
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.3, 0.38, 0.4)
	env.fog_light_energy = 0.8
	env.fog_density = 0.008
	env.fog_sky_affect = 0.15
	env.fog_height = -6.0
	env.fog_height_density = 0.025
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var moon := DirectionalLight3D.new()
	moon.light_color = Color(0.95, 0.88, 0.74)   # soluk altın ay
	moon.light_energy = 1.2
	moon.shadow_enabled = not GameData.is_web()
	moon.rotation_degrees = Vector3(-38, 120, 0)
	room.add_child(moon)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.5, 0.75, 0.8)
	fill.light_energy = 0.3
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-55, -60, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.5, 0.58, 0.55)
		env.volumetric_fog_density = 0.007


## Seki seki inen tarla: her basamak düz, aralarda kısa şev
static func _h(a: float, r: float) -> float:
	var n := sin(a * 5.0 + 0.3) * 0.3 + sin(a * 12.0) * 0.12
	var da := absf(wrapf(a - atan2(K.BACK.z, K.BACK.x), -PI, PI))
	var shelf := 1.0 - 0.75 * smoothstep(1.3, 0.7, da)   # arkada ilk seki sığ: orak ve demet üstüne yaslanır
	if r < 12.4:
		return 0.03 + n * 0.03
	var steps := [12.4, 16.0, 20.0, 25.0, 31.0, 38.0, 46.0]
	var y := 0.0
	for i in steps.size() - 1:
		var r0: float = steps[i]
		var r1: float = steps[i + 1]
		if r >= r0:
			var t := clampf((r - r0) / 0.9, 0.0, 1.0)   # şev 0,9 m
			y -= t * (1.6 + float(i) * 0.5) * (shelf if i == 0 else 1.0)
	return y + n * clampf((r - 12.4) * 0.1, 0.0, 0.8)


static func _hv(a: float, r: float) -> float:
	return -20.0 + sin(a * 3.0 + r * 0.06) * 3.0 + absf(sin(a * 7.0 - r * 0.05)) * 2.0


static func arena(room) -> void:
	var v := K.variant(room)
	var rng := RandomNumberGenerator.new()
	rng.seed = 2600 + int(room.room_i) * 19
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("virgo_floor2", "res://shaders/arena/virgo_floor2.gdshader", {}))
	room._floor_glyph("♍", Color(0.6, 1.0, 0.9, 0.7))
	var field := K.shader_mat("virgo_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.46, 0.38, 0.19), "flat_b": Color(0.58, 0.48, 0.24), "slope_c": Color(0.25, 0.22, 0.15),
		"speck_c": Color(0.22, 0.2, 0.12), "scale": 0.2, "slope_k": 1.0})
	var inner := func(a: float) -> float: return 11.15 + 0.28 * sin(a * 8.0 + 0.6) + 0.15 * sin(a * 21.0)
	var shade := func(_a: float, r: float) -> float: return clampf(0.6 + (r - 10.9) * 0.4, 0.6, 1.0)
	K.add(room, K.ring([0.0, 12.0, 12.4, 13.2, 15.9, 16.9, 19.9, 20.9, 24.9, 25.9, 30.9, 31.9, 37.9, 38.9, 45.9, 46.9], _h, 120, inner, shade), Transform3D(), field)
	var far := K.shader_mat("virgo_far", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.3, 0.3, 0.2), "flat_b": Color(0.4, 0.38, 0.24), "slope_c": Color(0.2, 0.22, 0.18),
		"speck_c": Color(0.25, 0.25, 0.16), "scale": 0.05, "slope_k": 0.8, "speck": 0.2})
	K.add(room, K.ring([44.0, 55.0, 70.0, 90.0, 120.0, 170.0], _hv, 72, func(_a: float) -> float: return 44.0), Transform3D(), far, false)
	# simge yapı: dev orak ve başak demeti (arena merkezli; çeşide göre döner, boss'ta biraz büyük)
	var yaw: float = [0.0, -0.35, 0.35, 0.0][v]
	var boss := v == 3
	var stone := K.shader_mat("virgo_stone", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.62, 0.62, 0.55), "dark_c": Color(0.3, 0.31, 0.27), "top_c": Color(0.26, 0.38, 0.18), "top_k": 0.7, "scale": 0.5})
	var wood := K.shader_mat("virgo_wood", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.5, 0.36, 0.22), "dark_c": Color(0.24, 0.16, 0.1), "top_c": Color(0.4, 0.34, 0.2), "top_k": 0.2, "streak": 1.0, "scale": 1.0})
	var bronze := K.shader_mat("virgo_bronze", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.86, 0.72, 0.46), "dark_c": Color(0.42, 0.3, 0.17), "top_c": Color(0.95, 0.85, 0.62), "top_k": 0.5, "scale": 0.9, "rough": 0.35})
	var sheafm := K.shader_mat("virgo_sheafs", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.86, 0.7, 0.38), "dark_c": Color(0.5, 0.38, 0.18), "top_c": Color(0.95, 0.82, 0.5), "top_k": 0.4, "streak": 1.0, "scale": 1.2})
	K.ring_landmark(room, "res://assets/models3d/arena/virgo_seal.glb", yaw, 1.04 if boss else 1.0,
		{"Accent": bronze, "Glow": K.glow("virgo_inlay", Color(1.0, 0.8, 0.4), 2.2), "Wood": wood, "Sheaf": sheafm, "Rope": wood, "Stone": stone})
	var dir := K.BACK.rotated(Vector3.UP, yaw)
	var pos := dir * 19.0 + Vector3(0, -6.0, 0)
	# değirmen kaidesini saran tepe
	var rk := K.shader_mat("virgo_rock", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.42, 0.42, 0.36), "dark_c": Color(0.2, 0.2, 0.17), "top_c": Color(0.24, 0.34, 0.16), "top_k": 0.8, "scale": 0.4})
	var xr := []
	for i in 7:
		var aa := atan2(dir.z, dir.x) + rng.randf_range(-1.4, 1.4)
		var rr := rng.randf_range(17.0, 24.0)
		var p := Vector3(cos(aa) * rr, 0, sin(aa) * rr)
		p.y = _h(aa, rr) - rng.randf_range(0.8, 1.6)
		xr.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(1, 0.6, 1) * rng.randf_range(3.0, 5.0)), p))
	K.multi(room, K.rock_mesh(71, 0.7), xr, rk, false)
	# buğday tarlası: sekilerde yoğun, kenarda kısa; rüzgârda dalga
	var wheat := K.shader_mat("virgo_wheat", "res://shaders/arena/grass.gdshader", {"base_c": Color(0.45, 0.38, 0.17), "tip_c": Color(1.0, 0.88, 0.52), "sway": 0.16, "wave": 0.25})
	var xw := []
	var nfield := 2400 if not GameData.is_web() else 1000
	for i in nfield:
		var a := rng.randf() * TAU
		var r := 12.6 + pow(rng.randf(), 1.15) * 22.0
		var y := _h(a, r)
		# şev üstüne ekme
		if absf(_h(a, r + 0.5) - y) > 0.2:
			continue
		var sc := rng.randf_range(0.9, 1.4)
		xw.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc, sc * rng.randf_range(1.0, 1.5), sc)), Vector3(cos(a) * r, y, sin(a) * r)))
	K.multi(room, K.tuft_mesh(0.9, 6), xw, wheat, false)
	# kenar: kırık taş bordür (yassı yontuk taşlar), kamera tarafında alçak
	var xe := []
	for i in 40:
		var a := TAU * (float(i) + rng.randf_range(-0.25, 0.25)) / 40.0
		if rng.randf() < 0.18:
			continue   # kırık: aralarda boşluk
		var r: float = inner.call(a) + 0.55
		var near := Vector3(cos(a), 0, sin(a)).dot(K.BACK) < -0.25
		var sc := rng.randf_range(0.35, 0.55) * K.clear_k(room, a)
		xe.append(Transform3D(Basis(Vector3.UP, -a + rng.randf_range(-0.2, 0.2)).scaled(Vector3(sc * 0.8, sc * (0.45 if near else 0.7), sc * 1.6)), Vector3(cos(a) * r, _h(a, r) - 0.05, sin(a) * r)))
	K.multi(room, K.rock_mesh(83, 0.6), xe, rk)
	# başak demetleri ve fener direkleri (arka yarıda), çeşide göre
	var sheaf := K.shader_mat("virgo_sheafg", "res://shaders/arena/grass.gdshader", {"base_c": Color(0.5, 0.4, 0.18), "tip_c": Color(1.0, 0.85, 0.48), "sway": 0.04})
	var xs := []
	var nsh: int = [6, 10, 4, 12][v]
	for i in nsh:
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.4, 1.4)
		var r := rng.randf_range(12.2, 13.0)
		xs.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(1.6, 1.9, 1.6)), Vector3(cos(a) * r, _h(a, r), sin(a) * r)))
	K.multi(room, K.tuft_mesh(0.9, 12), xs, sheaf)
	var lamps: Array = [[-1.35, -0.7, 0.7, 1.35], [-1.2, -0.3, 0.9, 1.5], [-1.5, -0.9, 0.2, 1.1], [-1.45, -1.0, -0.5, 0.5, 1.0, 1.45]][v]
	var xp := []
	var xl := []
	for la in lamps:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(la)
		var p := Vector3(cos(a), 0, sin(a)) * 12.1
		p.y = _h(a, 12.1)
		xp.append(Transform3D(Basis(), p + Vector3(0, 1.4, 0)))
		xl.append(Transform3D(Basis().scaled(Vector3.ONE * 0.22), p + Vector3(0, 2.85, 0)))
		# fenerin altında sıcak ışık havuzu (arenanın kenar şeridine taşar)
		K.light_pool(room, Vector3(cos(a), 0, sin(a)) * 11.0, Color(1.0, 0.72, 0.38), 3.2, 0.26, xp.size() <= 4)
	K.multi(room, K.pole_mesh(2.8), xp, wood)
	K.multi(room, K.rock_mesh(91, 1.2), xl, K.glow("virgo_lamp", Color(1.0, 0.8, 0.45), 3.0), false)
	# çeşit 1: saman yığınları yamaçta; çeşit 2: taş kuyu/sunak kenarda
	if v == 1 or v == 3:
		var xh := []
		for i in 5:
			var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.2, 1.2)
			var r := rng.randf_range(14.0, 18.0)
			xh.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(1.3, 1.1, 1.3)), Vector3(cos(a) * r, _h(a, r) + 0.3, sin(a) * r)))
		K.multi(room, K.rock_mesh(97, 1.0), xh, K.shader_mat("virgo_hay", "res://shaders/arena/stone.gdshader", {"base_c": Color(0.78, 0.62, 0.3), "dark_c": Color(0.45, 0.34, 0.15), "top_k": 0.0, "streak": 1.0, "scale": 2.0}))
	if v == 2:
		var a := atan2(K.BACK.z, K.BACK.x) + 0.75
		var p := Vector3(cos(a), 0, sin(a)) * 12.8
		p.y = _h(a, 12.8)
		var xk := []
		for k in 9:
			var b := TAU * float(k) / 9.0
			xk.append(Transform3D(Basis(Vector3.UP, -b).scaled(Vector3(0.35, 0.5, 0.5)), p + Vector3(cos(b), 0.2, sin(b)) * 0.75))
		K.multi(room, K.rock_mesh(99, 0.8), xk, rk)
	# kırık levhaların derzlerinden çıkan ot (hücre kenarlarında; merkez 4 m sade)
	var xg := []
	for i in 46:
		var cx := float(rng.randi_range(-5, 5)) * 2.0
		var cz := float(rng.randi_range(-5, 5)) * 2.0 + rng.randf_range(0.2, 1.8)
		var p := Vector3(cx, 0.0, cz) if rng.randf() < 0.5 else Vector3(cz, 0.0, cx)
		if p.length() < 4.5 or p.length() > 10.3:
			continue
		xg.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.5, 0.8)), p))
	K.multi(room, K.tuft_mesh(0.5, 6), xg, K.shader_mat("virgo_weed", "res://shaders/arena/grass.gdshader", {"base_c": Color(0.12, 0.2, 0.08), "tip_c": Color(0.5, 0.6, 0.25), "sway": 0.05}), false)
	room._fireflies(Color(1.0, 0.85, 0.5))
	var ff = room.get_child(room.get_child_count() - 1)
	if ff is CPUParticles3D:
		ff.mesh = K.grain_mesh(0.04)   # varsayılan küre 2048 üçgen; tane 24 üçgen
		ff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _cloth() -> StandardMaterial3D:
	var m := K.std("virgo_cloth", Color(0.42, 0.36, 0.27), 0.95)   # eski, isli kanat bezi (beyaz levha gibi parlamasın)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m
