extends RefCounted
## arena_sagittarius.gd (Adım 15): KENTAUR BOZKIRI, yeni arena. Eski hali room_base.gd _arena_sagittarius (GameData.legacy_arena).
## Arena bozkırda yüksek bir tepenin düzlüğü. Kenar: kuru ot öbekleri, yontuk taşlar, sancaklar, kamp ateşi.
## Orta plan: tepenin yamacı, çadırlar ve kayalıklar. Uzak plan: sisle ayrılmış katmanlı sarı tepeler.
## Simge yapı: vadiden yükselen dev taş kentaur kemeri, üstünde gerili taş yay ve kora kesmiş ok; tepesi ekranın üst bandında.
## Işık: gün batımı, yandan sıcak güneş + serin dolgu; yer işaretinin kırmızısı kaybolmasın diye zemin az doygun.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [0.94, 1.07, Color(0.14, 0.06, 0.03), 0.42]


static func environment(room) -> void:
	var psky := ProceduralSkyMaterial.new()
	psky.sky_top_color = Color(0.26, 0.3, 0.5)
	psky.sky_horizon_color = Color(1.0, 0.66, 0.4)
	psky.sky_curve = 0.1
	psky.ground_horizon_color = Color(0.8, 0.56, 0.36)
	psky.ground_bottom_color = Color(0.3, 0.22, 0.16)
	psky.sun_angle_max = 8.0
	var sky := Sky.new()
	sky.sky_material = psky
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.62, 0.66)
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.4
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.35
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.86, 0.7, 0.56)
	env.fog_light_energy = 0.9
	env.fog_sun_scatter = 0.25
	env.fog_density = 0.004
	env.fog_sky_affect = 0.3
	# vadide alçak sis: uzak tepeler katman katman ayrılsın
	env.fog_height = -8.0
	env.fog_height_density = 0.018
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.86, 0.7)
	sun.light_energy = 1.15
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-26, 75, 0)   # yandan, ufka yakın: uzun gölgeler
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.55, 0.65, 0.95)
	fill.light_energy = 0.28
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-50, -120, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.9, 0.78, 0.65)
		env.volumetric_fog_density = 0.004


static func _h(a: float, r: float) -> float:
	# kenar şeridi biraz kabarık, sonra tepe yamacı aşağı; dalgalı
	var n := sin(a * 5.0 + 1.3) * 0.5 + sin(a * 11.0) * 0.25 + sin(a * 2.0 + r * 0.2) * 0.6
	if r < 12.3:
		return 0.04 + (r - 10.8) * 0.06 + n * 0.03
	var t := r - 12.3
	return 0.12 - t * 1.15 - t * t * 0.03 + n * clampf(t * 0.15, 0.0, 1.2)


static func _hv(a: float, r: float) -> float:
	# vadi: katmanlı alçak tepeler, uzaklaştıkça yükselen sırtlar
	var ridge := absf(sin(a * 3.0 + r * 0.05)) * 3.0 + absf(sin(a * 7.0 - r * 0.08)) * 1.5
	return -24.0 + ridge * clampf((r - 36.0) / 40.0, 0.0, 1.0) * 2.2 + sin(r * 0.11 + a * 2.0) * 2.0


static func arena(room) -> void:
	var v := K.variant(room)
	var rng := RandomNumberGenerator.new()
	rng.seed = 4100 + int(room.room_i) * 13
	# zemin (aynı platform)
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("sag_floor2", "res://shaders/arena/sag_floor2.gdshader", {}))
	room._floor_glyph("♐", Color(0.75, 0.6, 1.0, 0.75))
	# kenar + yamaç: düzensiz iç kontur (10,8-11,5 m), temas gölgesi içte
	var ground := K.shader_mat("sag_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.47, 0.42, 0.3), "flat_b": Color(0.58, 0.51, 0.34), "slope_c": Color(0.45, 0.37, 0.3),
		"speck_c": Color(0.34, 0.27, 0.18), "scale": 0.16, "slope_k": 0.8})
	var inner := func(a: float) -> float: return 11.1 + 0.32 * sin(a * 7.0 + 0.4) + 0.18 * sin(a * 17.0 + 2.0)
	var shade := func(_a: float, r: float) -> float: return clampf(0.62 + (r - 10.9) * 0.4, 0.62, 1.0)
	K.add(room, K.ring([0.0, 11.7, 12.3, 13.2, 14.5, 16.5, 19.0, 22.5, 27.0, 32.0, 38.0], _h, 120, inner, shade), Transform3D(), ground)
	# uzak vadi: ayrı malzeme (sise karışan açık sarı)
	var far := K.shader_mat("sag_far", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.66, 0.54, 0.32), "flat_b": Color(0.78, 0.64, 0.38), "slope_c": Color(0.6, 0.45, 0.3),
		"speck_c": Color(0.5, 0.4, 0.26), "scale": 0.05, "slope_k": 0.6, "speck": 0.2})
	K.add(room, K.ring([36.0, 44.0, 54.0, 66.0, 82.0, 105.0, 140.0, 190.0], _hv, 72, func(_a: float) -> float: return 36.0), Transform3D(), far, false)
	# simge yapı: kentaur kemeri (kenara yakın, tepesi platformun ~2 m üstünde; gövdesi uçurumdan yükselir)
	var ang: float = [0.0, -0.42, 0.42, 0.0][v]
	var boss := v == 3
	var D := 17.5 if boss else 17.0
	var s := 0.95 if boss else 0.8
	var dir := K.BACK.rotated(Vector3.UP, ang)
	var stone := K.shader_mat("sag_stone", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.66, 0.58, 0.48), "dark_c": Color(0.34, 0.28, 0.23), "top_c": Color(0.55, 0.52, 0.34), "top_k": 0.45, "scale": 0.45})
	var bronze := K.std("sag_bronze", Color(0.62, 0.4, 0.2), 0.45)
	bronze.metallic = 0.7
	var lm = K.landmark_at(room, "res://assets/models3d/arena/sag_arch.glb", dir, D, s, 3.4 if boss else 2.8,
		{"Stone": stone, "Accent": bronze, "Glow": K.glow("sag_glow", Color(1.0, 0.55, 0.22), 3.0)})
	var pos: Vector3 = lm.position
	# kemerin dibinde kayalık (vadiden yükseldiği yer)
	var rk := K.shader_mat("sag_rock", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.56, 0.46, 0.36), "dark_c": Color(0.28, 0.22, 0.17), "top_c": Color(0.6, 0.52, 0.3), "top_k": 0.6, "scale": 0.35})
	var xr := []
	for i in 9:
		var p := pos + dir.rotated(Vector3.UP, PI * 0.5) * rng.randf_range(-10.0, 10.0) + dir * rng.randf_range(-3.0, 3.0)
		p.y = _hv(atan2(p.z, p.x), 38.0) + 2.0 if p.length() > 34.0 else pos.y + rng.randf_range(2.0, 6.0)
		xr.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(1, 0.8, 1) * rng.randf_range(2.5, 4.5)), p))
	K.multi(room, K.rock_mesh(11), xr, rk, false)
	# kenar kayaları: arkada iri, kamera tarafında alçak; çeşide göre kümelenir
	var xe := []
	var cluster: float = [0.0, -0.9, 0.9, 0.0][v]
	for i in 22:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 22.0
		var d2 := Vector3(cos(a), 0, sin(a))
		var backness := d2.dot(K.BACK)
		var near := backness < -0.25
		var bias := 1.0 + 0.6 * maxf(0.0, cos(a - atan2(K.BACK.z, K.BACK.x) - cluster))
		var sc := (rng.randf_range(0.35, 0.6) if near else rng.randf_range(0.55, 1.15) * bias) * K.clear_k(room, a)
		var r := rng.randf_range(11.8, 13.0)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.2, sc * (0.6 if near else 0.9), sc)), d2 * r + Vector3(0, _h(a, r) - 0.1, 0)))
	K.multi(room, K.rock_mesh(23, 0.8), xe, rk)
	# kuru ot öbekleri: kenarda yoğun, yamaçta seyrek
	var grass := K.shader_mat("sag_grass", "res://shaders/arena/grass.gdshader", {"base_c": Color(0.36, 0.3, 0.16), "tip_c": Color(0.86, 0.72, 0.42)})
	var xg := []
	for i in 420:
		var a := rng.randf() * TAU
		var r := 11.0 + pow(rng.randf(), 1.6) * 9.0
		if r < inner.call(a) + 0.15:
			r = inner.call(a) + 0.15 + rng.randf() * 0.5
		var sc := rng.randf_range(0.7, 1.4)
		xg.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc, sc * rng.randf_range(0.8, 1.3), sc)), Vector3(cos(a) * r, _h(a, r), sin(a) * r)))
	K.multi(room, K.tuft_mesh(0.6, 7), xg, grass, false)
	# sancaklar (mor-lacivert, altın kenar): kırmızı kullanılmaz, uyarı kırmızısıyla karışmasın
	var cloth := K.std("sag_cloth", Color(0.36, 0.22, 0.55), 0.8)
	cloth.cull_mode = BaseMaterial3D.CULL_DISABLED
	var wood := K.shader_mat("sag_wood", "res://shaders/arena/stone.gdshader", {"base_c": Color(0.42, 0.3, 0.2), "dark_c": Color(0.22, 0.15, 0.1), "top_k": 0.0, "streak": 1.0, "scale": 1.2})
	var bang: Array = [[-0.55, -0.3], [0.2, 0.55, 0.85], [-0.85, -0.2, 0.3], [-0.9, -0.55, -0.2, 0.2, 0.55, 0.9]][v]
	var xp := []
	var xb := []
	for b in bang:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(b)
		if K.clear_k(room, a) < 0.99:
			a += 0.5 * signf(float(b) - ang + 0.001)   # simge yapının önünü kapatmasın
		var r := 12.0
		var p := Vector3(cos(a) * r, _h(a, r) - 0.1, sin(a) * r)
		xp.append(Transform3D(Basis(), p + Vector3(0, 2.0, 0)))
		xb.append(Transform3D(Basis(Vector3.UP, a + PI * 0.5 + 0.4), p))
	K.multi(room, K.pole_mesh(4.0), xp, wood)
	K.multi(room, K.banner_mesh(), xb, cloth)
	# kamp ateşi(leri): taş çember, alev, kor, ışık (yalnız orta/yüksek kalitede)
	var fires: Array = [[0.75], [], [-0.25], [-1.0, 1.0]][v]
	for fa in fires:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(fa)
		_campfire(room, Vector3(cos(a) * 12.6, _h(a, 12.6), sin(a) * 12.6), rk, rng)
	# orta plan: yamaçta çadırlar ve kalkan yığınları (çeşit 1 ve boss)
	if v == 1 or v == 3:
		var canvas := K.shader_mat("sag_canvas", "res://shaders/arena/stone.gdshader", {"base_c": Color(0.72, 0.6, 0.45), "dark_c": Color(0.45, 0.35, 0.26), "top_k": 0.0, "scale": 0.8})
		var xt := []
		for i in 4:
			var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.1, 1.1)
			var r := rng.randf_range(15.5, 18.5)
			var sc := rng.randf_range(1.0, 1.5)
			xt.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * sc), Vector3(cos(a) * r, _h(a, r) - 0.15, sin(a) * r)))
		K.multi(room, _tent_mesh(), xt, canvas)
	if v == 2:
		# yıkık dikilitaş parçaları kenarda
		var xo := []
		for i in 5:
			var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.2, 1.2)
			var r := rng.randf_range(12.0, 13.2)
			xo.append(Transform3D(Basis(Vector3(rng.randf_range(-0.3, 0.3), 1, rng.randf_range(-0.3, 0.3)).normalized(), rng.randf() * TAU).scaled(Vector3(0.6, 2.4, 0.5)), Vector3(cos(a) * r, _h(a, r) + 0.6, sin(a) * r)))
		K.multi(room, K.rock_mesh(37, 1.0), xo, rk)
	room._wind()


static func _tent_mesh() -> ArrayMesh:
	if K._meshes.has("tent"):
		return K._meshes["tent"]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 7
	var apex := Vector3(0, 2.2, 0)
	for i in n:
		var a0 := TAU * float(i) / n
		var a1 := TAU * float(i + 1) / n
		var p0 := Vector3(cos(a0) * 1.6, 0, sin(a0) * 1.6)
		var p1 := Vector3(cos(a1) * 1.6, 0, sin(a1) * 1.6)
		var mid := (p0 + p1) * 0.5 * 0.88 + Vector3(0, 0.9, 0)   # kumaş içe sarkar
		for t in [[p0, mid, apex], [mid, p1, apex], [p0, p1, mid]]:
			for q in t:
				st.add_vertex(q)
	st.generate_normals()
	var m := st.commit()
	K._meshes["tent"] = m
	return m


static func _campfire(room, p: Vector3, rk: Material, rng: RandomNumberGenerator) -> void:
	var xs := []
	for i in 8:
		var a := TAU * float(i) / 8.0
		xs.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(0.22, 0.16, 0.2)), p + Vector3(cos(a) * 0.6, 0.02, sin(a) * 0.6)))
	K.multi(room, K.rock_mesh(5, 0.9), xs, rk)
	# alev: üç çapraz yaprak, ışıklı
	var fl := K.tuft_mesh(1.1, 5)
	K.add(room, fl, Transform3D(Basis().scaled(Vector3(1.3, 1.0, 1.3)), p), K.glow("sag_flame", Color(1.0, 0.55, 0.18), 3.5), false)
	var em := CPUParticles3D.new()
	em.amount = 16
	em.lifetime = 1.6
	em.mesh = K.grain_mesh(0.035)
	em.material_override = K.glow("sag_ember", Color(1.0, 0.6, 0.25), 4.0)
	em.direction = Vector3(0, 1, 0)
	em.spread = 18.0
	em.gravity = Vector3(0.4, 0.6, 0.2)
	em.initial_velocity_min = 0.6
	em.initial_velocity_max = 1.4
	em.position = p + Vector3(0, 0.5, 0)
	room.add_child(em)
	if int(GameData.gfx_quality) >= 1 and not GameData.is_web():
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.6, 0.3)
		l.light_energy = 1.4
		l.omni_range = 5.0
		l.shadow_enabled = false
		l.position = p + Vector3(0, 0.9, 0)
		room.add_child(l)
