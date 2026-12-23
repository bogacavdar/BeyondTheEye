extends RefCounted
## arena_aquarius.gd (Adım 15 grup 2): FIRTINA GÖZLEMEVİ, yeni arena. Eski hali room_base.gd _arena_aquarius (GameData.legacy_arena).
## Kamera bulgusu: gök görünmez, derinlik aşağı doğru. Arena bulutların üstünde, halka halka levhalı mat astronomik taş
## döşemeli gözlemevi düzlüğü. Simge: arenayı saran alçak dev pirinç gökküre halkaları (arena merkezli; arkada yükselir,
## önde platformun altına dalar), bakır korkuluk ve bobin kuleleri. Orta plan: kayalık yamaç, havada süzülen kaya
## parçaları. Uzak plan: aşağıda iki kat fırtına bulutu, içinde çakan şimşek (sisle ayrık).
## Zemindeki şimşek damarları yalnız tehlike anında yanar: bölgenin yıldırım uyarısı (Blast) odaya eklenince yükselir.
## Renk: pirinç, gri, elektrik mavisi (Balık'ın turkuaz-mercan-sedefinden ilk bakışta ayrılsın).

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const FOE_RIM := [Color(0.78, 0.86, 1.0), 0.9]   # ortak ince düşman kenar ışığı (renk, güç)
const GRADE := [0.96, 1.07, Color(0.03, 0.04, 0.1), 0.42]
const BOLT := Color(0.65, 0.9, 1.0)   # room_base.gd Kova yıldırımının rengi


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.1, 0.11, 0.16)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.62, 0.72)
	env.ambient_light_energy = 0.85
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.15
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.3, 0.33, 0.42)
	env.fog_light_energy = 1.0
	env.fog_density = 0.005
	env.fog_height = -7.0
	env.fog_height_density = 0.025
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(0.85, 0.88, 1.0)
	sun.light_energy = 1.0
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-55, 125, 0)
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.5, 0.7, 1.0)
	fill.light_energy = 0.3
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-30, -50, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.5, 0.55, 0.65)
		env.volumetric_fog_density = 0.007


static func _h(a: float, r: float) -> float:
	var n := sin(a * 6.0 + 1.3) * 0.35 + sin(a * 15.0) * 0.15
	if r < 12.3:
		return 0.03 + n * 0.03
	var t := r - 12.3
	return -t * 1.25 - t * t * 0.03 + n * clampf(t * 0.2, 0.0, 1.5) - absf(sin(a * 7.0 + r * 0.25)) * clampf(t * 0.15, 0.0, 2.0)


static func arena(room) -> void:
	var v := K.variant(room)
	var boss := v == 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 5100 + int(room.room_i) * 29
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	var floor_m := K.shader_mat("aq_floor2", "res://shaders/arena/aq_floor2.gdshader", {})
	floor_m.set_shader_parameter("charge", 0.0)
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), floor_m)
	room._floor_glyph("♒", Color(0.6, 0.9, 1.0, 0.75))
	var ground := K.shader_mat("aq_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.34, 0.35, 0.4), "flat_b": Color(0.42, 0.43, 0.48), "slope_c": Color(0.18, 0.19, 0.23),
		"speck_c": Color(0.5, 0.48, 0.42), "scale": 0.22, "slope_k": 1.0, "rough": 0.85})
	var inner := func(a: float) -> float: return 11.1 + 0.25 * sin(a * 6.0 + 1.3) + 0.15 * sin(a * 19.0)
	var shade := func(_a: float, r: float) -> float: return clampf(0.62 + (r - 10.9) * 0.4, 0.62, 1.0)
	K.add(room, K.ring([0.0, 12.0, 12.3, 13.0, 14.0, 15.5, 17.5, 20.0, 24.0], _h, 120, inner, shade), Transform3D(), ground)
	# uzak plan: iki kat fırtına bulutu; üstteki katın içinde şimşek
	var cl1 := K.shader_mat("aq_cloud1", "res://shaders/arena/clouds.gdshader", {"top_c": Color(0.44, 0.47, 0.56), "low_c": Color(0.1, 0.11, 0.16), "scale": 0.035})
	var cl2 := K.shader_mat("aq_cloud2", "res://shaders/arena/clouds.gdshader", {"top_c": Color(0.22, 0.24, 0.32), "low_c": Color(0.05, 0.05, 0.09), "scale": 0.02, "speed": 0.006})
	for it in [[cl1, -15.0, 220.0], [cl2, -30.0, 320.0]]:
		var pm := PlaneMesh.new()
		pm.size = Vector2(float(it[2]), float(it[2]))
		pm.subdivide_width = 24
		pm.subdivide_depth = 24
		K.add(room, pm, Transform3D(Basis(), Vector3(0, float(it[1]), 0)), it[0], false)
	# simge yapı: alçak dev pirinç gökküre halkaları + bakır korkuluk + bobinler
	var yaw: float = [0.0, -0.3, 0.3, 0.0][v]
	var brass := K.std("aq_brass", Color(0.78, 0.6, 0.32), 0.32)
	brass.metallic = 0.85
	var copper := K.std("aq_copper", Color(0.72, 0.4, 0.24), 0.38)
	copper.metallic = 0.8
	var stone := K.shader_mat("aq_stone", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.42, 0.43, 0.47), "dark_c": Color(0.2, 0.21, 0.25), "top_c": Color(0.55, 0.55, 0.58), "top_k": 0.3, "scale": 0.5})
	K.ring_landmark(room, "res://assets/models3d/arena/aq_rings.glb", yaw, 1.04 if boss else 1.0,
		{"Accent": brass, "Copper": copper, "Stone": stone, "Glow": K.glow("aq_glow", Color(0.55, 0.85, 1.0), 2.6)})
	# orta plan: havada süzülen kaya parçaları (altında bakır bağ halkası yok: sade)
	var xf := []
	for i in [10, 14, 8, 16][v]:
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.7, 1.7)
		var r := rng.randf_range(16.0, 34.0)
		var y := -rng.randf_range(3.0, 12.0)
		var sc := rng.randf_range(1.0, 2.6)
		xf.append(Transform3D(Basis(Vector3(rng.randf_range(-0.3, 0.3), 1, rng.randf_range(-0.3, 0.3)).normalized(), rng.randf() * TAU).scaled(Vector3(sc * 1.3, sc * 0.8, sc)), Vector3(cos(a) * r, y, sin(a) * r)))
	K.multi(room, K.rock_mesh(19, 0.75), xf, stone, false)
	# kenar: yontuk taşlar (alçak), kamera tarafı daha alçak
	var xe := []
	for i in 22:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 22.0
		var d2 := Vector3(cos(a), 0, sin(a))
		var near := d2.dot(K.BACK) < -0.25
		var sc := (rng.randf_range(0.3, 0.45) if near else rng.randf_range(0.45, 0.8)) * K.clear_k(room, a)
		var r := rng.randf_range(12.2, 12.9)
		xe.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.3, sc * 0.6, sc)), d2 * r + Vector3(0, _h(a, r) - 0.15, 0)))
	K.multi(room, K.rock_mesh(23, 0.6), xe, stone)
	# boss: korkuluk önünde iki ışıklı gözlem kristali; çeşit 2: kırık teleskop kaidesi (yontuk taş + pirinç halka)
	if boss or v == 2:
		var xk := []
		for sgn: float in ([-1.0, 1.0] if boss else [1.0]):
			var a := atan2(K.BACK.z, K.BACK.x) + sgn * 0.75
			var p := Vector3(cos(a), 0, sin(a)) * 12.6
			p.y = _h(a, 12.6) - 0.2
			xk.append(Transform3D(Basis().scaled(Vector3(0.6, 2.8 if boss else 1.6, 0.6)), p))
		K.multi(room, preload("res://scripts/arena/arena_capricorn.gd")._shard_mesh(), xk, K.glow("aq_pillar", Color(0.55, 0.85, 1.0), 2.0))
	# kenar mavi ışık havuzları (bobin dipleri)
	for th: float in [-1.15, -0.35, 0.45, 1.2]:
		var a := atan2(K.BACK.z, K.BACK.x) + th + yaw * -1.0
		K.light_pool(room, Vector3(cos(a), 0, sin(a)) * 10.6, Color(0.5, 0.8, 1.0), 3.0, 0.2, false)
	_storm(room, cl1)
	_vein_hook(room, floor_m)
	room._wind()


## Bulutun içinde ara ara çakan şimşek: bulut gölgelendiricisinde parlama + uzakta ışık
static func _storm(room, cl: ShaderMaterial) -> void:
	var tm := Timer.new()
	tm.wait_time = 3.0
	tm.autostart = true
	room.add_child(tm)
	tm.timeout.connect(func():
		tm.wait_time = randf_range(2.5, 6.0)
		var aa := atan2(K.BACK.z, K.BACK.x) + randf_range(-1.2, 1.2)
		var at := Vector2(cos(aa), sin(aa)) * randf_range(25.0, 60.0)
		cl.set_shader_parameter("flash_at", at)
		var tw: Tween = room.create_tween()
		tw.tween_method(func(x: float): cl.set_shader_parameter("flash", x), 1.0, 0.0, 0.35)
		tw.tween_method(func(x: float): cl.set_shader_parameter("flash", x), 0.7, 0.0, 0.25))


## Zemindeki şimşek damarları yalnız tehlike anında: Kova yıldırım uyarısı (Blast, BOLT rengi) odaya eklenince
## damarlar uyarı süresince dolar, patlamada söner. Başka zamanda charge 0.
static func _vein_hook(room, m: ShaderMaterial) -> void:
	var HZ := preload("res://scripts/hazards.gd")
	room.child_entered_tree.connect(func(n: Node):
		if n.get_script() != HZ.Blast:
			return
		var c: Color = n.col
		if absf(c.r - BOLT.r) + absf(c.g - BOLT.g) + absf(c.b - BOLT.b) > 0.06:
			return
		var d: float = n.delay
		var tw: Tween = room.create_tween()
		tw.tween_method(func(x: float): m.set_shader_parameter("charge", x), 0.15, 1.0, maxf(0.1, d))
		tw.tween_method(func(x: float): m.set_shader_parameter("charge", x), 1.0, 0.0, 0.4))
