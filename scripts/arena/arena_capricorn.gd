extends RefCounted
## arena_capricorn.gd (Adım 15): DONMUŞ ZİRVE, yeni arena. Eski hali room_base.gd _arena_capricorn (GameData.legacy_arena).
## Arena sivri bir zirvenin karlı düzlüğü. Kenar: rüzgârın yığdığı kar, yontulmuş buzlu kayalar, buz kristali kümeleri.
## Orta plan: dik kayalık yamaç (kar örtülü sırtlar). Uzak plan: bulut sisinin altında sıra sıra dağ sırtları.
## Simge yapı: vadiden yükselen buzlu dev keçi boynuzu kemeri; tepesi ekranın üst bandında.
## Üçgen: eski kar yağışı 160 tane x 2048 üçgenlik küre (SphereMesh varsayılanı) gölgeyle 6,9 M üçgen ediyordu; tane artık 24 üçgen.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const GRADE := [0.95, 1.08, Color(0.05, 0.09, 0.16), 0.38]


static func environment(room) -> void:
	var psky := ProceduralSkyMaterial.new()
	psky.sky_top_color = Color(0.22, 0.32, 0.5)
	psky.sky_horizon_color = Color(0.72, 0.78, 0.86)
	psky.sky_curve = 0.15
	psky.ground_horizon_color = Color(0.6, 0.66, 0.74)
	psky.ground_bottom_color = Color(0.3, 0.35, 0.42)
	psky.sun_angle_max = 4.0
	var sky := Sky.new()
	sky.sky_material = psky
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.58, 0.66, 0.78)
	env.ambient_light_energy = 0.72
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.45
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.3
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.7, 0.78, 0.88)
	env.fog_light_energy = 0.85
	env.fog_density = 0.004
	env.fog_sky_affect = 0.25
	env.fog_height = -14.0
	env.fog_height_density = 0.012   # bulut denizi: dağ sırtları kat kat sisten çıkar
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.95, 0.88)
	sun.light_energy = 0.95
	sun.shadow_enabled = not GameData.is_web()
	sun.rotation_degrees = Vector3(-34, 150, 0)
	room.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.55, 0.7, 1.0)
	fill.light_energy = 0.25
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-45, -40, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_density = 0.007


static func _h(a: float, r: float) -> float:
	var n := sin(a * 6.0 + 0.7) * 0.5 + sin(a * 13.0 + 1.1) * 0.3
	if r < 12.6:
		return 0.05 + maxf(0.0, r - 11.2) * 0.22 + n * 0.08   # kar yığıntısı: kenara doğru kabarır
	var t := r - 12.6
	return 0.36 - t * 1.6 - t * t * 0.02 + n * clampf(t * 0.25, 0.0, 2.5) + absf(sin(a * 9.0 + r * 0.3)) * clampf(t * 0.12, 0.0, 1.8)


static func _hv(a: float, r: float) -> float:
	var ridge := absf(sin(a * 4.0 + r * 0.04))
	var ridge2 := absf(sin(a * 9.0 - r * 0.07 + 1.0))
	return -44.0 + pow(ridge, 3.0) * 22.0 * clampf((r - 40.0) / 30.0, 0.0, 1.0) + ridge2 * 6.0


static func arena(room) -> void:
	var v := K.variant(room)
	var rng := RandomNumberGenerator.new()
	rng.seed = 4600 + int(room.room_i) * 17
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("cap_floor2", "res://shaders/arena/cap_floor2.gdshader", {}))
	room._floor_glyph("♑", Color(0.4, 1.0, 0.9, 0.75))
	var ground := K.shader_mat("cap_ground", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.66, 0.71, 0.78), "flat_b": Color(0.8, 0.84, 0.9), "slope_c": Color(0.27, 0.29, 0.33),
		"speck_c": Color(0.5, 0.56, 0.64), "scale": 0.2, "slope_k": 1.1, "rough": 0.75})
	var inner := func(a: float) -> float: return 11.05 + 0.35 * sin(a * 6.0 + 1.0) + 0.15 * sin(a * 19.0)
	var shade := func(_a: float, r: float) -> float: return clampf(0.7 + (r - 10.9) * 0.35, 0.7, 1.0)
	K.add(room, K.ring([0.0, 11.8, 12.6, 13.4, 14.5, 16.0, 18.5, 22.0, 27.0, 34.0, 42.0], _h, 120, inner, shade), Transform3D(), ground)
	var far := K.shader_mat("cap_far", "res://shaders/arena/ground.gdshader", {
		"flat_a": Color(0.72, 0.77, 0.84), "flat_b": Color(0.85, 0.88, 0.93), "slope_c": Color(0.3, 0.33, 0.4),
		"speck_c": Color(0.55, 0.6, 0.68), "scale": 0.04, "slope_k": 1.3, "speck": 0.15})
	K.add(room, K.ring([40.0, 50.0, 62.0, 78.0, 98.0, 125.0, 170.0], _hv, 90, func(_a: float) -> float: return 40.0), Transform3D(), far, false)
	# simge yapı: buzlu keçi boynuzu kemeri (kenara yakın, tepesi platformun ~2 m üstünde)
	var ang: float = [0.0, -0.45, 0.45, 0.0][v]
	var boss := v == 3
	var D := 18.0 if boss else 17.0
	var s := 1.35 if boss else 1.1
	var dir := K.BACK.rotated(Vector3.UP, ang)
	var hornm := K.shader_mat("cap_horn", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.74, 0.69, 0.6), "dark_c": Color(0.4, 0.36, 0.32), "top_c": Color(0.9, 0.94, 1.0), "top_k": 0.75, "scale": 0.6})
	var rock := K.shader_mat("cap_rock", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.36, 0.38, 0.43), "dark_c": Color(0.17, 0.18, 0.22), "top_c": Color(0.88, 0.92, 0.98), "top_k": 0.85, "scale": 0.4})
	var ice := K.std("cap_ice", Color(0.55, 0.8, 0.95), 0.12)
	ice.metallic = 0.1
	ice.emission_enabled = true
	ice.emission = Color(0.25, 0.55, 0.75)
	ice.emission_energy_multiplier = 0.35
	var lm = K.landmark_at(room, "res://assets/models3d/arena/cap_horns.glb", dir, D, s, 3.4 if boss else 2.8,
		{"Stone": rock, "Accent": hornm, "Ice": ice, "Glow": K.glow("cap_glow", Color(0.5, 0.95, 1.0), 2.5)})
	var pos: Vector3 = lm.position
	# boynuz dibinde kayalık
	var xr := []
	for i in 8:
		var p := pos + dir.rotated(Vector3.UP, PI * 0.5) * rng.randf_range(-14.0, 14.0) + dir * rng.randf_range(-4.0, 4.0)
		p.y = pos.y + rng.randf_range(-2.0, 4.0)
		xr.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(1, 0.9, 1) * rng.randf_range(3.0, 5.5)), p))
	K.multi(room, K.rock_mesh(41, 0.9), xr, rock, false)
	# kenar: yontulmuş buzlu kayalar (düz küp yok), arkada iri
	var xe := []
	var cluster: float = [0.0, -0.8, 0.8, 0.0][v]
	for i in 20:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 20.0
		var d2 := Vector3(cos(a), 0, sin(a))
		var near := d2.dot(K.BACK) < -0.25
		var bias := 1.0 + 0.7 * maxf(0.0, cos(a - atan2(K.BACK.z, K.BACK.x) - cluster))
		var sc := (rng.randf_range(0.35, 0.55) if near else rng.randf_range(0.6, 1.3) * bias) * K.clear_k(room, a)
		var r := rng.randf_range(11.9, 13.2)
		xe.append(Transform3D(Basis(Vector3(rng.randf_range(-0.2, 0.2), 1, rng.randf_range(-0.2, 0.2)).normalized(), rng.randf() * TAU).scaled(Vector3(sc, sc * (0.6 if near else 1.1), sc * 0.9)), d2 * r + Vector3(0, _h(a, r) - 0.15, 0)))
	K.multi(room, K.rock_mesh(29, 0.85), xe, rock)
	# buz kristali kümeleri (ışıklı uçlar), arkada
	var crys := K.glow("cap_crys", Color(0.45, 0.9, 1.0), 1.4)
	var xc := []
	var nclus: int = [3, 2, 4, 6][v]
	for c in nclus:
		var a := atan2(K.BACK.z, K.BACK.x) + rng.randf_range(-1.2, 1.2)
		var base := Vector3(cos(a), 0, sin(a)) * rng.randf_range(12.0, 12.8)
		base.y = _h(a, base.length()) - 0.1
		for k in 5:
			var tilt := Vector3(rng.randf_range(-0.5, 0.5), 1, rng.randf_range(-0.5, 0.5)).normalized()
			xc.append(Transform3D(Basis(Quaternion(Vector3.UP, tilt)).scaled(Vector3(0.22, rng.randf_range(0.8, 1.9), 0.22)), base + Vector3(rng.randf_range(-0.5, 0.5), 0, rng.randf_range(-0.5, 0.5))))
	K.multi(room, _shard_mesh(), xc, crys)
	# kar sırtları (sastrugi) kenarda: alçak, uzun yığıntılar
	var snowm := K.shader_mat("cap_drift", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.82, 0.86, 0.92), "dark_c": Color(0.6, 0.66, 0.76), "top_c": Color(0.92, 0.95, 1.0), "top_k": 0.6, "scale": 0.3, "rough": 0.7})
	var xd := []
	for i in 14:
		var a := TAU * float(i) / 14.0 + rng.randf_range(-0.2, 0.2)
		var r := rng.randf_range(11.4, 12.2)
		xd.append(Transform3D(Basis(Vector3.UP, -a).scaled(Vector3(0.5, 0.35, 1.8)), Vector3(cos(a) * r, _h(a, r) - 0.12, sin(a) * r)))
	K.multi(room, K.rock_mesh(53, 0.6), xd, snowm)
	# çeşit 2: yamaçtan inen kırık taş basamaklar; boss: kenarda iki ışıklı buz direği
	if v == 2:
		var xs := []
		var a0 := atan2(K.BACK.z, K.BACK.x) - 0.75
		for i in 7:
			var r := 12.0 + float(i) * 1.1
			xs.append(Transform3D(Basis(Vector3.UP, -a0).scaled(Vector3(0.8, 0.3, 1.6)), Vector3(cos(a0) * r, _h(a0, r) + 0.1, sin(a0) * r)))
		K.multi(room, K.rock_mesh(61, 0.5), xs, rock)
	if boss:
		var xb := []
		for sgn: float in [-1.0, 1.0]:
			var a := atan2(K.BACK.z, K.BACK.x) + sgn * 0.62
			var p := Vector3(cos(a), 0, sin(a)) * 12.3
			p.y = _h(a, 12.3) - 0.2
			xb.append(Transform3D(Basis().scaled(Vector3(0.7, 3.6, 0.7)), p))
		K.multi(room, _shard_mesh(), xb, K.glow("cap_pillar", Color(0.5, 0.95, 1.0), 2.2))
	_snowfall(room)


static func _shard_mesh() -> ArrayMesh:
	if K._meshes.has("shard"):
		return K._meshes["shard"]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 6
	for i in n:
		var a0 := TAU * float(i) / n
		var a1 := TAU * float(i + 1) / n
		var b0 := Vector3(cos(a0), 0, sin(a0))
		var b1 := Vector3(cos(a1), 0, sin(a1))
		var m0 := b0 * 0.85 + Vector3(0, 0.7, 0)
		var m1 := b1 * 0.85 + Vector3(0, 0.7, 0)
		var tip := Vector3(0.1, 1.0, 0.05)
		for q in [b0, b1, m1, b0, m1, m0, m0, m1, tip]:
			st.add_vertex(q)
	st.generate_normals()
	var m := st.commit()
	K._meshes["shard"] = m
	return m


static func _snowfall(room) -> void:
	var p := CPUParticles3D.new()
	p.amount = 160 if not GameData.is_web() else 70
	p.lifetime = 6.0
	p.preprocess = 6.0
	p.mesh = K.grain_mesh(0.04)
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.material_override = Fx.emissive(Color(0.95, 0.97, 1.0), 1.2)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(K.ARENA_R + 4.0, 0.5, K.ARENA_R + 4.0)
	p.direction = Vector3(0.4, -1, 0.2)
	p.spread = 15.0
	p.gravity = Vector3(0.3, -0.6, 0)
	p.initial_velocity_min = 0.8
	p.initial_velocity_max = 1.6
	p.position = Vector3(0, 9.0, 0)
	room.add_child(p)
