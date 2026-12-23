extends RefCounted
## arena_void.gd (Adım 20): BOŞ ON ÜÇÜNCÜ. Işığı sönmüş, kimsenin adını anmadığı bir Gözlemevi.
## Gözlemevi'nin parçalarıyla kurulur (hub.gd: çarklı zemin, boşlukta asılı ters koni, altın bantlı sütunlar, gezegen
## düzeneği), hepsi sönmüş ve kırık. Alçak ve geniş: sütunlar kısa, kameraya yakın taraf açık; kamera 42°.
## Renk: soluk fildişi, koyu yeşil, sönük altın. Ortada kesik halka ve koyu leke (void_mark.gd ortak motifi).
## Kesik, kameranın baktığı uzak kenara (Akrep ile Yay'ın arasına denk gelen yöne) döner.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const VoidMark := preload("res://scripts/void_mark.gd")
const GRADE := [0.92, 1.06, Color(0.0, 0.03, 0.02), 0.46]
const FOE_RIM := [Color(0.92, 0.88, 0.72), 0.55]   # gölgenin kenarı fildişi ışıkla ayrılsın
const IVORY := Color(0.86, 0.83, 0.72)
const GREEN := Color(0.06, 0.13, 0.09)
const DIMGOLD := Color(0.62, 0.52, 0.26)


static func gap_angle() -> float:
	return atan2(K.BACK.z, K.BACK.x)


static func environment(room) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.012, 0.03, 0.022)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.66, 0.58)
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.2
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.05, 0.11, 0.08)
	env.fog_light_energy = 1.0
	env.fog_density = 0.006
	env.fog_height = -3.0
	env.fog_height_density = 0.05
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var key := DirectionalLight3D.new()
	key.light_color = Color(0.95, 0.92, 0.8)
	key.light_energy = 1.0
	key.shadow_enabled = not GameData.is_web()
	key.rotation_degrees = Vector3(-55, 140, 0)
	room.add_child(key)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.55, 0.8, 0.65)
	fill.light_energy = 0.3
	fill.shadow_enabled = false
	fill.rotation_degrees = Vector3(-30, -40, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_albedo = Color(0.35, 0.5, 0.4)
		env.volumetric_fog_density = 0.008


static func arena(room) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1313
	var gap := gap_angle()
	var gdir := Vector3(cos(gap), 0, sin(gap))
	# zemin: sönmüş çark
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.6
	top.bottom_radius = K.ARENA_R + 0.6
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), K.shader_mat("vd_floor", "res://shaders/arena/void_floor.gdshader", {"gap_angle": gap, "platform_r": K.ARENA_R + 0.6}), false)
	var gold := K.std("vd_gold", DIMGOLD, 0.45)
	gold.metallic = 0.75
	var ivory_stone := K.shader_mat("vd_ivory", "res://shaders/arena/stone.gdshader", {
		"base_c": IVORY * 0.82, "dark_c": Color(0.36, 0.38, 0.32), "top_c": IVORY, "top_k": 0.4, "scale": 0.7, "rough": 0.55})
	var green_stone := K.shader_mat("vd_green", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.1, 0.2, 0.15), "dark_c": Color(0.03, 0.07, 0.05), "top_c": Color(0.22, 0.3, 0.22), "top_k": 0.35, "scale": 0.6, "rough": 0.5})
	# kenarda kesik altın halka (Gözlemevi'nin kenar halkası, bir yerinden kopuk)
	K.add(room, VoidMark.ring_mesh(K.ARENA_R + 0.45, 0.22, 0.08, gap, 0.12, 128), Transform3D(Basis(), Vector3(0, 0.0, 0)), gold, false)
	# ortada motif: koyu leke ve kesik halka
	var blot := K.add(room, VoidMark.blot_mesh(3.4), Transform3D(Basis(), Vector3(0, 0.03, 0)), VoidMark.blot_mat(), false)
	blot.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var ring_m := K.glow("vd_ring", Color(0.78, 0.66, 0.36), 0.7)
	K.add(room, VoidMark.ring_mesh(2.2, 0.14, 0.05, gap), Transform3D(Basis(), Vector3(0, 0.04, 0)), ring_m, false)
	K.add(room, VoidMark.ring_mesh(1.95, 0.05, 0.04, gap, VoidMark.GAP_HALF * 1.3), Transform3D(Basis(), Vector3(0, 0.04, 0)), gold, false)
	# on üç yerden on ikisinde küçük taş nokta (tek MultiMesh); on üçüncü (boşluk) yalnız kesik çember
	var dots := []
	for j in range(1, 13):
		var a := gap + TAU * float(j) / 13.0
		dots.append(Transform3D(Basis(), Vector3(cos(a), 0, sin(a)) * 2.55 + Vector3(0, 0.05, 0)))
	var dot := SphereMesh.new()
	dot.radius = 0.08
	dot.height = 0.08
	dot.radial_segments = 12
	dot.rings = 6
	K.multi(room, dot, dots, gold, false)
	K.add(room, VoidMark.ring_mesh(0.13, 0.03, 0.03, gap, 0.5, 24), Transform3D(Basis(), gdir * 2.55 + Vector3(0, 0.04, 0)), gold, false)
	# zemine oyulmuş on iki burç (Gözlemevi sırası); Akrep ile Yay'ın arasındaki on üçüncü dilim boş, kesik bir yuva
	var zg := ["♐", "♑", "♒", "♓", "♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏"]
	for h in 12:
		var a := gap + TAU * float(h + 1) / 13.0
		var l := Label3D.new()
		l.text = zg[h] + "︎"
		l.font = load("res://scripts/ui_style.gd").symbol_font()
		l.font_size = 192
		l.pixel_size = 0.0085
		l.modulate = Color(0.05, 0.11, 0.08, 0.82)
		l.outline_size = 10
		l.outline_modulate = Color(DIMGOLD.r, DIMGOLD.g, DIMGOLD.b, 0.55)
		l.shaded = false
		l.double_sided = true
		l.position = Vector3(cos(a), 0, sin(a)) * 7.3 + Vector3(0, 0.025, 0)
		l.rotation = Vector3(-PI * 0.5, PI * 0.25, 0)
		room.add_child(l)
	# on üçüncü yuva: kesik altın çember, içi koyu (adı oyulmamış)
	var sock := K.std("vd_socket", Color(0.02, 0.05, 0.035), 0.9)
	var sd := CylinderMesh.new()
	sd.top_radius = 0.78
	sd.bottom_radius = 0.78
	sd.height = 0.02
	sd.radial_segments = 40
	K.add(room, sd, Transform3D(Basis(), gdir * 7.3 + Vector3(0, 0.012, 0)), sock, false)
	K.add(room, VoidMark.ring_mesh(0.86, 0.07, 0.04, gap + PI, 0.35, 48), Transform3D(Basis(), gdir * 7.3 + Vector3(0, 0.03, 0)), gold, false)
	# platformun altı: boşlukta asılı ters koni (Gözlemevi'ndeki gibi), sönmüş küre
	var under := CylinderMesh.new()
	under.top_radius = K.ARENA_R + 0.3
	under.bottom_radius = 2.2
	under.height = 8.0
	under.radial_segments = 64
	K.add(room, under, Transform3D(Basis(), Vector3(0, -5.0, 0)), green_stone, false)
	for k in 3:
		var band := TorusMesh.new()
		band.inner_radius = lerpf(K.ARENA_R - 0.2, 3.5, float(k + 1) / 4.0)
		band.outer_radius = band.inner_radius + 0.12
		K.add(room, band, Transform3D(Basis(), Vector3(0, -1.1 - float(k) * 1.9, 0)), gold, false)
	var dead_sun := SphereMesh.new()
	dead_sun.radius = 0.9
	dead_sun.height = 1.8
	K.add(room, dead_sun, Transform3D(Basis(), Vector3(0, -9.6, 0)), ivory_stone, false)
	# sütunlar: Gözlemevi'nin sütunları, koyu yeşil, sönük altın bantlı; küreler sönmüş. Alçak: kırık, kısa.
	# Kameraya yakın yarıda yalnız kaideler kalır (görüşü kapatmasın). Aynı parçalar tek MultiMesh'te.
	var shaft := K.std("vd_shaft", Color(0.07, 0.14, 0.1), 0.5)
	var x_base := []
	var x_shaft := []
	var x_cap := []
	var x_orb := []
	var x_drum := []
	var x_rock := []
	for i in 10:
		var a := TAU * (float(i) + 0.5) / 10.0
		var d := Vector3(cos(a), 0, sin(a))
		var p := d * 12.6
		var near := d.dot(K.BACK) < -0.15
		var h: float = 0.4 if near else float([3.2, 1.6, 2.4, 1.1, 2.8][i % 5])
		x_base.append(Transform3D(Basis(), p + Vector3(0, 0.15, 0)))
		if near:
			continue
		x_shaft.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(1, h, 1)), p + Vector3(0, 0.3 + h * 0.5, 0)))
		if h > 3.0:
			x_cap.append(Transform3D(Basis(), p + Vector3(0, 0.3 + h + 0.12, 0)))
			x_orb.append(Transform3D(Basis(), p + Vector3(0, 0.3 + h + 0.5, 0)))
		else:
			var side := Vector3(-d.z, 0, d.x) * (1.0 if i % 2 == 0 else -1.0)
			var lay := Basis(side.cross(Vector3.UP).normalized(), PI * 0.5)
			x_drum.append(Transform3D(lay.rotated(Vector3.UP, rng.randf_range(-0.4, 0.4)), p + side * 1.3 + d * 0.6 + Vector3(0, 0.36, 0)))
			x_rock.append(Transform3D(Basis().scaled(Vector3(0.42, 0.35, 0.42)), p + Vector3(0, 0.3 + h, 0)))
	var base_m := CylinderMesh.new()
	base_m.top_radius = 0.55
	base_m.bottom_radius = 0.6
	base_m.height = 0.3
	K.multi(room, base_m, x_base, gold, false)
	var shaft_m := CylinderMesh.new()
	shaft_m.top_radius = 0.36
	shaft_m.bottom_radius = 0.4
	shaft_m.height = 1.0
	K.multi(room, shaft_m, x_shaft, shaft)
	var cap_m := CylinderMesh.new()
	cap_m.top_radius = 0.55
	cap_m.bottom_radius = 0.42
	cap_m.height = 0.25
	K.multi(room, cap_m, x_cap, gold, false)
	var orb_m := SphereMesh.new()
	orb_m.radius = 0.22
	orb_m.height = 0.44
	K.multi(room, orb_m, x_orb, ivory_stone, false)
	var drum_m := CylinderMesh.new()
	drum_m.top_radius = 0.36
	drum_m.bottom_radius = 0.38
	drum_m.height = 1.5
	K.multi(room, drum_m, x_drum, shaft)
	K.multi(room, K.rock_mesh(300, 0.8), x_rock, green_stone, false)
	# gezegen düzeneğinin kalıntısı: devrilmiş yörünge halkaları ve sönmüş gezegenler (arka yarıda, kenarın dışında)
	var hoops := [[-0.55, 13.6, 2.6, 0.5], [0.15, 14.6, 3.6, -0.35], [0.7, 13.9, 2.0, 0.8]]
	var x_hoop := []
	for hp in hoops:
		var a: float = gap + float(hp[0])
		var d := Vector3(cos(a), 0, sin(a))
		var b := Basis(Vector3(-d.z, 0, d.x), PI * 0.5 - float(hp[3])).rotated(Vector3.UP, float(hp[3]))
		x_hoop.append(Transform3D(b.scaled(Vector3.ONE * float(hp[2])), d * float(hp[1]) + Vector3(0, float(hp[2]) * 0.35 - 0.6, 0)))
	var hoop_m := TorusMesh.new()
	hoop_m.inner_radius = 1.0
	hoop_m.outer_radius = 1.045
	hoop_m.rings = 64
	K.multi(room, hoop_m, x_hoop, gold, false)
	var x_sp := [[], []]
	for i in 7:
		var a := gap + rng.randf_range(-1.5, 1.5)
		var r := rng.randf_range(12.2, 16.0)
		var rad := rng.randf_range(0.25, 0.75)
		x_sp[i % 2].append(Transform3D(Basis().scaled(Vector3.ONE * rad), Vector3(cos(a), 0, sin(a)) * r + Vector3(0, rad * 0.6 - 0.15, 0)))
	var sp_m := SphereMesh.new()
	sp_m.radius = 1.0
	sp_m.height = 2.0
	K.multi(room, sp_m, x_sp[0], ivory_stone, false)
	K.multi(room, sp_m, x_sp[1], green_stone, false)
	_instruments(room, gap, gold, ivory_stone, green_stone)
	_shards(room, gap, rng)
	# kenar dışında yıkıntı taşları (alçak), boşlukta sönük yıldızlar
	var xr := []
	for i in 26:
		var a := TAU * (float(i) + rng.randf_range(-0.3, 0.3)) / 26.0
		var d := Vector3(cos(a), 0, sin(a))
		var near := d.dot(K.BACK) < -0.25
		var sc := rng.randf_range(0.25, 0.4) if near else rng.randf_range(0.4, 0.8)
		xr.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc * 1.3, sc * 0.55, sc)), d * rng.randf_range(11.8, 12.4) + Vector3(0, -0.1, 0)))
	K.multi(room, K.rock_mesh(131, 0.6), xr, ivory_stone, false)
	var xs := []
	for i in 90:
		var a := rng.randf() * TAU
		var r := rng.randf_range(22.0, 60.0)
		xs.append(Transform3D(Basis().scaled(Vector3.ONE * rng.randf_range(2.0, 5.0)), Vector3(cos(a) * r, rng.randf_range(-30.0, -8.0), sin(a) * r)))
	K.multi(room, K.grain_mesh(0.06), xs, K.glow("vd_star", Color(0.85, 0.9, 0.8), 1.2), false)
	# sönük altın ışık havuzları: ortada ve boşluk yönünde
	K.light_pool(room, Vector3.ZERO, Color(0.9, 0.78, 0.45), 4.2, 0.18, true)
	K.light_pool(room, gdir * 8.4, Color(0.7, 0.85, 0.7), 2.6, 0.12, false)


## Devrilmiş gözlemevi aletleri, kenarın dışında alçakta (görüşü kapatmaz): yatan dürbün, devrik usturlap diski,
## kırık çeyrek daire yayı, yerde yatan küre halkası
static func _instruments(room, gap: float, gold: Material, ivory: Material, green: Material) -> void:
	var places := [[-1.05, 14.2], [0.95, 14.0], [-2.1, 13.4], [2.2, 13.6], [1.55, 15.2]]
	# 1) yatan dürbün: uzun koni gövde, altın bilezikler, kırık sehpa
	var a: float = gap + float(places[0][0])
	var d := Vector3(cos(a), 0, sin(a))
	var side := Vector3(-d.z, 0, d.x)
	var tube := CylinderMesh.new()
	tube.top_radius = 0.42
	tube.bottom_radius = 0.7
	tube.height = 5.2
	var tb := Basis(side, PI * 0.5 - 0.12).rotated(Vector3.UP, 0.35)
	var c := d * float(places[0][1]) + Vector3(0, 0.25, 0)
	K.add(room, tube, Transform3D(tb, c), green)
	var cuff := TorusMesh.new()
	cuff.inner_radius = 0.5
	cuff.outer_radius = 0.66
	for k in [-1.6, 0.2, 2.2]:
		K.add(room, cuff, Transform3D(tb, c + tb.y * float(k) * (1.0 if k != 0.2 else 1.0)), gold, false)
	var leg := CylinderMesh.new()
	leg.top_radius = 0.07
	leg.bottom_radius = 0.09
	leg.height = 2.4
	K.add(room, leg, Transform3D(Basis(side, 1.1), c + d * 1.2 + Vector3(0, 0.3, 0)), gold, false)
	# 2) devrik usturlap: büyük disk, kenarı yere dayalı, üstünde kesik halka ve dikmeler
	a = gap + float(places[1][0])
	d = Vector3(cos(a), 0, sin(a))
	side = Vector3(-d.z, 0, d.x)
	var disc := CylinderMesh.new()
	disc.top_radius = 2.1
	disc.bottom_radius = 2.1
	disc.height = 0.18
	disc.radial_segments = 48
	var db := Basis(side, PI * 0.5 - 0.5)
	var dc := d * float(places[1][1]) + Vector3(0, 1.2, 0)
	K.add(room, disc, Transform3D(db, dc), ivory, false)
	K.add(room, VoidMark.ring_mesh(1.75, 0.1, 0.08, 0.6, 0.3, 64), Transform3D(db, dc + db.y * 0.12), gold, false)
	var spoke := BoxMesh.new()
	spoke.size = Vector3(3.4, 0.06, 0.08)
	for k in 3:
		K.add(room, spoke, Transform3D(db * Basis(Vector3.UP, float(k) * PI / 3.0), dc + db.y * 0.13), gold, false)
	# 3) kırık çeyrek daire: yerde yatan yay ve kopmuş kolu
	a = gap + float(places[2][0])
	d = Vector3(cos(a), 0, sin(a))
	K.add(room, VoidMark.ring_mesh(1.8, 0.16, 0.14, 0.0, PI * 0.75, 48), Transform3D(Basis(Vector3.UP, a), d * float(places[2][1]) + Vector3(0, 0.08, 0)), gold, false)
	var arm := BoxMesh.new()
	arm.size = Vector3(2.2, 0.12, 0.16)
	K.add(room, arm, Transform3D(Basis(Vector3.UP, a + 0.7), d * float(places[2][1]) + Vector3(0.4, 0.07, 0.3)), gold, false)
	# 4) yerde yatan küre halkası (armilla): iç içe iki halka, yana devrik
	a = gap + float(places[3][0])
	d = Vector3(cos(a), 0, sin(a))
	side = Vector3(-d.z, 0, d.x)
	var hr := TorusMesh.new()
	hr.inner_radius = 1.45
	hr.outer_radius = 1.56
	hr.rings = 48
	var ac := d * float(places[3][1]) + Vector3(0, 0.9, 0)
	K.add(room, hr, Transform3D(Basis(side, 1.2), ac), gold, false)
	K.add(room, hr, Transform3D(Basis(d, 1.0).scaled(Vector3.ONE * 0.8), ac + Vector3(0, -0.15, 0)), gold, false)
	var core := SphereMesh.new()
	core.radius = 0.35
	core.height = 0.7
	K.add(room, core, Transform3D(Basis(), ac + Vector3(0, -0.55, 0)), ivory, false)


## Alçakta, kenarın dışında kırık takımyıldızı parçaları: birkaç yıldız ve aralarında kopuk ışık çizgileri.
## Bütün çizgiler tek ağ, yıldızlar tek MultiMesh (iki çizim).
static func _shards(room, gap: float, rng: RandomNumberGenerator) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var stars := []
	for f in 9:
		var a := gap + PI + (float(f) - 4.0) * 0.62 + rng.randf_range(-0.15, 0.15)
		if f >= 7:
			a = gap + (float(f) - 7.5) * 0.9
		var r := rng.randf_range(14.5, 19.0)
		var c := Vector3(cos(a), 0, sin(a)) * r + Vector3(0, rng.randf_range(-2.5, -0.6), 0)
		var n := rng.randi_range(4, 6)
		var prev := Vector3.ZERO
		var pts := []
		for i in n:
			var p := c + Vector3(rng.randf_range(-2.4, 2.4), rng.randf_range(-0.6, 0.9), rng.randf_range(-2.4, 2.4))
			pts.append(p)
			stars.append(Transform3D(Basis().scaled(Vector3.ONE * rng.randf_range(0.7, 1.3)), p))
		for i in n - 1:
			if rng.randf() < 0.3:
				continue   # kopuk çizgi
			var p0: Vector3 = pts[i]
			var p1: Vector3 = pts[i + 1]
			var cut := rng.randf_range(0.6, 0.92) if rng.randf() < 0.5 else 1.0
			p1 = p0.lerp(p1, cut)
			var t := (p1 - p0).normalized()
			var u := t.cross(Vector3.UP).normalized() * 0.045
			var v := Vector3.UP * 0.045
			for q in [[p0 - u, p0 + u, p1 + u], [p0 - u, p1 + u, p1 - u], [p0 - v, p0 + v, p1 + v], [p0 - v, p1 + v, p1 - v]]:
				for w in q:
					st.add_vertex(w)
	var lines := K.add(room, st.commit(), Transform3D(), K.glow("vd_cline", Color(0.78, 0.7, 0.45), 1.4), false)
	lines.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var sm := SphereMesh.new()
	sm.radius = 0.11
	sm.height = 0.22
	sm.radial_segments = 10
	sm.rings = 5
	K.multi(room, sm, stars, K.glow("vd_cstar", Color(1.0, 0.92, 0.7), 2.4), false)
