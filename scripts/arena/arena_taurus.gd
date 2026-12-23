extends RefCounted
## arena_taurus.gd (arena grup 4): BOĞA, yeni arena. Eski hali room_base.gd _environment_taurus/_arena_taurus (legacy_arena).
## Bulgu: pamuk ağaçlar ve düz çimen oyuncak gibi duruyordu, yeşil düşmanlar çime karışıyordu.
## Zemin: sıcak ve koyu çim, toprak açıklıkları ve eski taş yol (merkezde yuvarlak döşeme).
## Simge: kenarda yatan dev taş boğa başı ve yanında yıkık boğa tapınağı (basamak, kırık sütunlar, devrik lento).
## Kenar/orta plan: alçak kuru taş duvar, ahşap çit, çiçek açmış ağaçlar, buğday ve kır çiçekleri.
## Uzak plan: aşağıya inen teraslı otlaklar. Hepsi görsel; oynanış alanı aynı.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [0.97, 1.06, Color(0.05, 0.04, 0.02), 0.38]


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.2, 0.22, 0.12)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.7, 0.72, 0.62)
	env.ambient_light_energy = 0.85   # Adım 17 düzeltme: orta tonlar açık, bahar
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.4
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.3
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.3, 0.32, 0.2)
	env.fog_sky_affect = 0.2
	env.fog_light_energy = 1.0
	env.fog_density = 0.004
	env.fog_height = -6.0
	env.fog_height_density = 0.04
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.9, 0.74)   # öğleden sonra güneşi
	sun.light_energy = 1.2
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-48, 160, 0)
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.62, 0.72, 1.0)
	fill.light_energy = 0.22
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-30, -35, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.85, 0.85, 0.7)
		env.volumetric_fog_density = 0.005


## Teraslı otlak: kenardan sonra yumuşak basamaklar halinde aşağı inen çayırlar
static func _h(a: float, r: float) -> float:
	var n := sin(a * 3.0 + 0.4) * 0.3 + sin(a * 9.0) * 0.1
	if r < 12.4:
		return 0.03
	var y := -0.15
	for i in 4:
		var e := 13.0 + float(i) * 2.6 + sin(a * 2.0 + float(i) * 1.3) * 0.4
		y -= smoothstep(e, e + 0.5, r) * 1.1
	y -= maxf(0.0, r - 24.0) * 0.6
	return y + n * clampf((r - 12.5) * 0.25, 0.0, 1.0)


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 300 + int(room.room_i) * 37
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	var road: float = [0.35, 0.0, 0.7, 0.785][v]
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("ta_floor2_%d" % v, "res://shaders/arena/ta_floor2.gdshader", {"road_rot": road}))
	room._floor_glyph("♉", Color(0.85, 0.82, 0.7, 0.55))
	var meadow := K.shader_mat("ta_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.26, 0.31, 0.11), "flat_b": Color(0.35, 0.38, 0.15), "slope_c": Color(0.3, 0.24, 0.16),
		"speck_c": Color(0.5, 0.42, 0.2), "scale": 0.22, "slope_k": 0.5, "rough": 0.95, "speck": 0.3})
	var inner := func(_a: float) -> float: return 11.5
	var shade := func(_a: float, r: float) -> float: return clampf(0.72 + (r - 11.4) * 0.3, 0.72, 1.0)
	var rs := [0.0, 12.4]
	for i in 4:
		var e := 13.0 + float(i) * 2.6
		rs.append(e - 0.1)
		rs.append(e + 0.6)
	rs.append_array([24.0, 27.0, 32.0, 40.0])
	K.add(room, K.ring(rs, _h, 120, inner, shade), Transform3D(), meadow)
	# simge yapı: yatan taş boğa başı + yıkık tapınak
	var yaw: float = [0.0, -0.32, 0.3, 0.0][v]
	var stone := K.shader_mat("ta_lime", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.66, 0.62, 0.54), "dark_c": Color(0.4, 0.37, 0.31), "top_c": Color(0.42, 0.46, 0.24), "top_k": 0.45, "scale": 0.7, "rough": 0.9})
	var moss := K.std("ta_moss", Color(0.26, 0.32, 0.13), 0.95)
	var horn := K.shader_mat("ta_horn", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.6, 0.55, 0.45), "dark_c": Color(0.36, 0.32, 0.26), "top_c": Color(0.7, 0.66, 0.56), "top_k": 0.3, "scale": 1.2, "rough": 0.7, "streak": 0.5})
	K.ring_landmark(room, "res://assets/models3d/arena/taurus_bull.glb", yaw, 1.06 if boss else 1.0, {"Accent": horn, "Stone": stone, "Moss": moss})
	# tapınak sütunları kenarın öbür yanında da: üç düzen + boss
	var colset: Array = [[1.55, 2.2], [1.2, -2.1], [-2.3, 1.85], [1.35, 1.7, -2.2, 2.4]][v]
	var xc := []
	for c in colset:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(c) + yaw * 0.3
		var r := rng.randf_range(12.4, 12.9)
		xc.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.8, 1.0)), Vector3(cos(a) * r, _h(a, r) - 0.1, sin(a) * r)))
	K.multi(room, K.prop_mesh("res://assets/models3d/arena/taurus_column.glb"), xc, stone)
	# alçak kuru taş duvar (bir yay) ve ahşap çit (öbür yay); kamera tarafı boş kalır
	var wall_from: float = [0.9, 0.6, -2.2, 0.8][v]
	var xw := []
	for i in 9:
		var a: float = atan2(K.BACK.z, K.BACK.x) + wall_from + float(i) * 0.27 + yaw
		if K.clear_k(room, a) < 0.99:
			continue
		var r := 12.25
		xw.append(Transform3D(Basis(Vector3.UP, -a + PI * 0.5), Vector3(cos(a) * r, _h(a, r) - 0.08, sin(a) * r)))
	var drystone := K.shader_mat("ta_dry", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.5, 0.47, 0.41), "dark_c": Color(0.3, 0.28, 0.24), "top_c": Color(0.38, 0.42, 0.22), "top_k": 0.4, "scale": 1.6, "rough": 0.95})
	K.multi(room, K.prop_mesh("res://assets/models3d/arena/taurus_wall.glb"), xw, drystone)
	var fence_from: float = [-2.3, 1.1, 0.7, -2.55][v]
	var xf := []
	for i in 6:
		var a: float = atan2(K.BACK.z, K.BACK.x) + fence_from - float(i) * 0.22 + yaw
		var r := 12.4 + 0.2 * sin(float(i))
		xf.append(Transform3D(Basis(Vector3.UP, -a + PI * 0.5 + rng.randf_range(-0.08, 0.08)), Vector3(cos(a) * r, _h(a, r) - 0.05, sin(a) * r)))
	var wood := K.shader_mat("ta_wood", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.38, 0.28, 0.19), "dark_c": Color(0.2, 0.14, 0.1), "top_c": Color(0.45, 0.36, 0.26), "top_k": 0.2, "scale": 2.0, "rough": 0.9, "streak": 1.0})
	K.multi(room, K.prop_mesh("res://assets/models3d/arena/taurus_fence.glb"), xf, wood)
	# çiçek açmış ağaçlar: kenarda ve aşağıdaki teraslarda
	var bark := K.std("ta_bark", Color(0.27, 0.2, 0.15), 0.95)
	var blossom := K.std("ta_blossom", Color(0.95, 0.74, 0.8), 0.8)
	var blossom2 := K.std("ta_blossom2", Color(0.97, 0.9, 0.86), 0.8)
	var leaf := K.std("ta_leaf", Color(0.27, 0.36, 0.14), 0.9)
	var trees: Array = [[-1.25, 1.3, 2.75, -2.6], [-1.5, 1.0, 2.4, -2.35], [-1.1, 1.5, 2.6, -2.4], [-1.4, -0.95, 1.15, 1.55, 2.6, -2.5]][v]
	for tth in trees:
		var a: float = atan2(K.BACK.z, K.BACK.x) + float(tth) + yaw
		var r := rng.randf_range(13.2, 15.5)
		var s := rng.randf_range(0.9, 1.25)
		K.landmark(room, "res://assets/models3d/arena/taurus_tree.glb",
			Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s), Vector3(cos(a) * r, _h(a, r) - 0.1, sin(a) * r)),
			{"Wood": bark, "Blossom": blossom, "Blossom2": blossom2, "Leaf": leaf})
	# buğday tarlaları (teraslarda) ve kır çiçekleri (kenarda)
	var wheat := K.shader_mat("ta_wheat", "res://shaders/arena/grass.gdshader", {"base_c": Color(0.42, 0.34, 0.14), "tip_c": Color(0.95, 0.8, 0.45), "sway": 0.14, "wave": 0.3})
	var xh := []
	var nfield := 1800 if not GameData.is_web() else 700
	for i in nfield:
		var a := rng.randf() * TAU
		var r := rng.randf_range(13.0, 22.0)
		if sin(a * 3.0 + 1.0) < -0.1 or K.clear_k(room, a) < 0.99:
			continue
		xh.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.8, 1.2)), Vector3(cos(a) * r, _h(a, r) - 0.05, sin(a) * r)))
	K.multi(room, K.tuft_mesh(0.85, 6), xh, wheat, false)
	var grass := K.shader_mat("ta_grass", "res://shaders/arena/grass.gdshader", {"base_c": Color(0.2, 0.25, 0.08), "tip_c": Color(0.5, 0.58, 0.22), "sway": 0.08})
	var xg := []
	for i in 260:
		var a := rng.randf() * TAU
		var r := rng.randf_range(11.6, 13.2)
		xg.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.6, 1.0)), Vector3(cos(a) * r, _h(a, r) - 0.03, sin(a) * r)))
	K.multi(room, K.tuft_mesh(0.45, 6), xg, grass, false)
	for fc: Color in [Color(0.95, 0.85, 0.3), Color(0.92, 0.92, 0.95), Color(0.75, 0.55, 0.95)]:
		var fl := K.shader_mat("ta_flower_%s" % fc.to_html(false), "res://shaders/arena/grass.gdshader", {"base_c": Color(0.2, 0.24, 0.08), "tip_c": fc, "sway": 0.1})
		var xfl := []
		for i in 70:
			var a := rng.randf() * TAU
			var r := rng.randf_range(11.8, 15.0)
			xfl.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.5, 0.8)), Vector3(cos(a) * r, _h(a, r) - 0.02, sin(a) * r)))
		K.multi(room, K.tuft_mesh(0.35, 4), xfl, fl, false)
	# kenar: yarı gömülü eski taşlar
	var xe := []
	for i in 14:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 14.0
		var sc := rng.randf_range(0.3, 0.5) * K.clear_k(room, a)
		var r := rng.randf_range(11.9, 12.6)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.3, sc * 0.45, sc)), Vector3(cos(a) * r, _h(a, r) - 0.12, sin(a) * r)))
	K.multi(room, K.rock_mesh(23, 0.4), xe, drystone)
	room._petals()
