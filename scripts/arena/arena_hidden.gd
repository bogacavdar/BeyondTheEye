extends RefCounted
## arena_hidden.gd (Adım 18): beş gizli oda, sönük yıldız ve küçük kesik halkalı kapı.
## Her oda bölgenin rengiyle boyanır ama kendi tonu ve kendi büyük, alçak simge yapısıyla ayrışır (kamera 42°):
##  Arşiv: yere yatık dev yıldız haritası (on iki dilim, biri kazınmış), devrik raflar, kürsüde parlayan yaprak
##  Ayna Kuyusu: zeminle bir, cilalı koyu ayna havuzu, gümüş taş kenar
##  Savuşturma Sınavı: ortada alçak tunç kürsü, çevresinde on kısa altın direk (karşılanan vuruşta yanar)
##  Dilek Kuyusu: geniş taş kuyu, iki sunak (can / toz), arkada yedi gezegen taşı
##  Sessiz Bahçe: yosun zemin, halka halka yıldız çiçekleri (tek MultiMesh), alçak taş seki
## Zemin sakin (düşük karşıtlık), çevre boş kara değil: alçak arazi halkası, taşlar ve gökyüzü. Tekrarlanan parçalar MultiMesh.

const K := preload("res://scripts/arena/arena_kit.gd")
const GameData := preload("res://scripts/game_data.gd")
const VoidMark := preload("res://scripts/void_mark.gd")
const GRADE := [1.0, 1.04, Color(0.03, 0.03, 0.06), 0.36]
const FOE_RIM := [Color(0.8, 0.88, 1.0), 0.6]
const ZONE_COL := {
	"aries": Color(1.0, 0.45, 0.28), "taurus": Color(0.55, 0.95, 0.45), "gemini": Color(0.6, 0.8, 1.0),
	"cancer": Color(0.5, 0.88, 1.0), "leo": Color(1.0, 0.8, 0.4), "virgo": Color(0.5, 1.0, 0.82),
	"libra": Color(0.45, 0.95, 0.8), "scorpio": Color(0.55, 0.95, 0.35), "sagittarius": Color(0.72, 0.58, 1.0),
	"capricorn": Color(0.45, 0.95, 0.9), "aquarius": Color(0.6, 0.85, 1.0), "pisces": Color(0.85, 0.65, 1.0),
}
## oda tonu: [zemin, koyu, gök ufku, anahtar ışık, ortam]
const TONE := {
	"archive": [Color(0.62, 0.54, 0.42), Color(0.3, 0.24, 0.18), Color(0.55, 0.42, 0.3), Color(1.0, 0.86, 0.66), Color(0.55, 0.5, 0.45)],
	"mirror": [Color(0.24, 0.28, 0.36), Color(0.1, 0.12, 0.18), Color(0.3, 0.4, 0.55), Color(0.8, 0.88, 1.0), Color(0.42, 0.48, 0.6)],
	"trial": [Color(0.5, 0.31, 0.25), Color(0.22, 0.1, 0.08), Color(0.56, 0.3, 0.22), Color(1.0, 0.8, 0.58), Color(0.56, 0.42, 0.38)],   # pişmiş kil: arşivin kâğıt renginden ayrı
	"wish": [Color(0.4, 0.36, 0.48), Color(0.16, 0.13, 0.22), Color(0.42, 0.32, 0.55), Color(0.92, 0.84, 1.0), Color(0.48, 0.44, 0.58)],
	"garden": [Color(0.34, 0.46, 0.3), Color(0.14, 0.2, 0.12), Color(0.4, 0.55, 0.42), Color(1.0, 0.96, 0.85), Color(0.5, 0.56, 0.48)],
}
const SILVER := Color(0.86, 0.9, 1.0)
const FLOWER_BUD := 0.4   # kapalı çiçeğin ölçeği (açıkken 1.0; Adım 18 düzeltme: çiçek 0,7 m yarıçap)


static func accent(zone: String) -> Color:
	return ZONE_COL.get(zone, Color(0.9, 0.85, 0.7))


static func environment(room, kind: String) -> void:
	var t: Array = TONE.get(kind, TONE["archive"])
	var ac := accent(String(room.zone))
	var sky_m := ProceduralSkyMaterial.new()
	sky_m.sky_top_color = Color(0.04, 0.05, 0.1).lerp(ac * 0.2, 0.3)
	sky_m.sky_horizon_color = (t[2] as Color).lerp(ac, 0.2)
	sky_m.ground_horizon_color = (t[2] as Color) * 0.7
	sky_m.ground_bottom_color = (t[1] as Color) * 0.5
	sky_m.sky_curve = 0.15
	var sky := Sky.new()
	sky.sky_material = sky_m
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = t[4]
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.2
	env.ssao_enabled = true
	env.fog_enabled = true
	env.fog_light_color = (t[2] as Color) * 0.6
	env.fog_light_energy = 0.8
	env.fog_density = 0.007
	env.fog_sky_affect = 0.3
	var we := WorldEnvironment.new()
	we.environment = env
	room.add_child(we)
	var key := DirectionalLight3D.new()
	key.light_color = t[3]
	key.light_energy = 1.05
	key.shadow_enabled = not GameData.is_web()
	key.rotation_degrees = Vector3(-52, 145, 0)
	room.add_child(key)
	var fill := DirectionalLight3D.new()
	fill.light_color = ac.lerp(Color.WHITE, 0.5)
	fill.light_energy = 0.25
	fill.rotation_degrees = Vector3(-30, -35, 0)
	room.add_child(fill)


static func post_grade(_room, env: Environment) -> void:
	if env.volumetric_fog_enabled:
		env.volumetric_fog_density = 0.006


## Ortak taban: sakin zemin, alçak kenar taşları, dışarıda alçak arazi halkası (boş kara yok)
static func _base(room, kind: String) -> void:
	var t: Array = TONE.get(kind, TONE["archive"])
	var ac := accent(String(room.zone))
	var key := kind + "_" + String(room.zone)
	var floor_m := K.shader_mat("hd_floor_" + key, "res://shaders/arena/stone.gdshader", {
		"base_c": (t[0] as Color).lerp(ac, 0.08), "dark_c": (t[0] as Color).lerp(t[1], 0.35), "top_c": (t[0] as Color) * 1.04,
		"top_k": 0.2, "scale": 0.35, "rough": 0.8})
	var top := CylinderMesh.new()
	top.top_radius = K.ARENA_R + 0.7
	top.bottom_radius = K.ARENA_R + 0.7
	top.height = 1.0
	top.radial_segments = 96
	K.add(room, top, Transform3D(Basis(), Vector3(0, -0.5, 0)), floor_m, false)
	# ince kenar çizgisi (bölge renginde)
	var edge := TorusMesh.new()
	edge.inner_radius = K.ARENA_R + 0.15
	edge.outer_radius = K.ARENA_R + 0.3
	edge.rings = 96
	K.add(room, edge, Transform3D(Basis().scaled(Vector3(1, 0.25, 1)), Vector3(0, 0.02, 0)), K.glow("hd_edge_" + key, ac.lerp(Color.WHITE, 0.4) * 0.8, 0.5), false)
	# kenar taşları: alçak, kameraya yakın yarıda daha alçak (görüşü kapatmasın)
	var stone_m := K.shader_mat("hd_stone_" + key, "res://shaders/arena/stone.gdshader", {
		"base_c": (t[0] as Color) * 0.8, "dark_c": t[1], "top_c": (t[0] as Color).lerp(ac, 0.15), "top_k": 0.35, "scale": 0.6, "rough": 0.85})
	var xs := []
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(key)
	for i in 36:
		var a := TAU * (float(i) + rng.randf_range(-0.2, 0.2)) / 36.0
		var d := Vector3(cos(a), 0, sin(a))
		var near := d.dot(K.BACK) < -0.2
		var h := rng.randf_range(0.25, 0.4) if near else rng.randf_range(0.45, 1.0)
		var w := rng.randf_range(0.8, 1.3)
		xs.append(Transform3D(Basis(Vector3.UP, -a).scaled(Vector3(w, h, 0.7)), d * (K.ARENA_R + 0.95) + Vector3(0, h * 0.4, 0)))
	K.multi(room, K.rock_mesh(7, 0.8), xs, stone_m, false)
	# dış arazi halkası
	var ground_m := K.std("hd_ground_" + key, (t[1] as Color).lerp(t[0], 0.4) * 0.8, 0.95)
	var ann := CylinderMesh.new()
	ann.top_radius = 34.0
	ann.bottom_radius = 34.0
	ann.height = 0.4
	ann.radial_segments = 64
	K.add(room, ann, Transform3D(Basis(), Vector3(0, -0.55, 0)), ground_m, false)
	var far := []
	for i in 22:
		var a := rng.randf() * TAU
		var r := rng.randf_range(14.0, 26.0)
		var s := rng.randf_range(0.8, 2.4)
		far.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s * 1.3, s * 0.6, s)), Vector3(cos(a) * r, -0.3 + s * 0.2, sin(a) * r)))
	K.multi(room, K.rock_mesh(11, 0.7), far, stone_m, false)


static func arena(room, kind: String) -> Dictionary:
	_base(room, kind)
	match kind:
		"archive":
			return _archive(room)
		"mirror":
			return _mirror(room)
		"trial":
			return _trial(room)
		"wish":
			return _wish(room)
		"garden":
			return _garden(room)
	return {}


static func _cyl(r: float, h: float, segs := 48, r2 := -1.0) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = r
	c.bottom_radius = r if r2 < 0.0 else r2
	c.height = h
	c.radial_segments = segs
	return c


static func _box(s: Vector3) -> BoxMesh:
	var b := BoxMesh.new()
	b.size = s
	return b


## ARŞİV: yatık dev yıldız haritası (r 3.6), on iki dilim, bir dilim kazınmış; devrik raflar; kürsü ve yaprak
static func _archive(room) -> Dictionary:
	var ac := accent(String(room.zone))
	var wood := K.shader_mat("hd_wood", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.36, 0.24, 0.15), "dark_c": Color(0.16, 0.1, 0.06), "top_c": Color(0.42, 0.3, 0.2), "top_k": 0.2, "scale": 1.2, "rough": 0.8, "streak": 1.0})
	var brass := K.std("hd_brass", Color(0.78, 0.6, 0.3), 0.35)
	brass.metallic = 0.8
	var paper := K.std("hd_paper", Color(0.86, 0.8, 0.66), 0.9)
	# harita diski: koyu lacivert, altın dilim çizgileri
	K.add(room, _cyl(3.8, 0.5, 72), Transform3D(Basis(), Vector3(0, 0.25, 0)), wood, true)
	K.add(room, _cyl(3.5, 0.06, 72), Transform3D(Basis(), Vector3(0, 0.52, 0)), K.std("hd_chart", Color(0.08, 0.1, 0.2), 0.7), false)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 12:
		var a := TAU * float(i) / 12.0
		var d := Vector3(cos(a), 0, sin(a))
		var s := Vector3(-d.z, 0, d.x) * 0.025
		for v in [d * 0.5 - s, d * 3.4 - s, d * 3.4 + s, d * 0.5 - s, d * 3.4 + s, d * 0.5 + s]:
			st.add_vertex(v + Vector3(0, 0.56, 0))
	K.add(room, st.commit(), Transform3D(), K.glow("hd_chartline", Color(0.85, 0.7, 0.4), 0.6), false)
	K.add(room, VoidMark.ring_mesh(3.42, 0.06, 0.03, 0.0, 0.0, 96), Transform3D(Basis(), Vector3(0, 0.56, 0)), brass, false)
	K.add(room, VoidMark.ring_mesh(0.5, 0.05, 0.03, 0.0, 0.0, 32), Transform3D(Basis(), Vector3(0, 0.56, 0)), brass, false)
	# her dilimde birkaç yıldız (tek MultiMesh)
	var stars := []
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	for i in 12:
		for j in 4:
			var a := TAU * (float(i) + rng.randf_range(0.2, 0.8)) / 12.0
			var r := rng.randf_range(1.0, 3.1)
			stars.append(Transform3D(Basis().scaled(Vector3.ONE * rng.randf_range(0.6, 1.2)), Vector3(cos(a) * r, 0.58, sin(a) * r)))
	var sm := SphereMesh.new()
	sm.radius = 0.06
	sm.height = 0.04
	K.multi(room, sm, stars, K.glow("hd_chartstar", Color(1.0, 0.92, 0.7), 1.4), false)
	# kazınmış dilim: on ikinin arasında, kameraya bakan yarıda (koyu çizikler)
	var sa := atan2(-K.BACK.z, -K.BACK.x) + PI * 0.18
	var scr := SurfaceTool.new()
	scr.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 9:
		var a0 := sa + (float(k) - 4.0) * 0.05
		var d0 := Vector3(cos(a0), 0, sin(a0))
		var d1 := Vector3(cos(a0 + 0.08), 0, sin(a0 + 0.08))
		var s0 := Vector3(-d0.z, 0, d0.x) * 0.03
		var p0 := d0 * 0.9
		var p1 := d1 * 3.2
		for v in [p0 - s0, p1 - s0, p1 + s0, p0 - s0, p1 + s0, p0 + s0]:
			scr.add_vertex(v + Vector3(0, 0.575, 0))
	K.add(room, scr.commit(), Transform3D(), K.std("hd_scratch", Color(0.01, 0.01, 0.02), 1.0), false)
	# Adım 18 düzeltme: uzak yarıda arenanın dışında yüksek kitaplıklar (her sırt ayrı renk ve boyda, tek MultiMesh);
	# kameraya yakın yarıda yalnız iki devrik raf kalır (görüşü kapatmasın)
	var unit := _box(Vector3.ONE)
	var frame := []
	var books := []
	var bcols := []
	var spines := [Color(0.48, 0.12, 0.1), Color(0.14, 0.22, 0.42), Color(0.16, 0.32, 0.18), Color(0.62, 0.46, 0.16),
		Color(0.32, 0.18, 0.1), Color(0.3, 0.14, 0.34), Color(0.1, 0.09, 0.1), Color(0.55, 0.5, 0.4), Color(0.2, 0.36, 0.38)]
	for i in 9:
		var a := atan2(K.BACK.z, K.BACK.x) + (float(i) - 4.0) * 0.27
		var d := Vector3(cos(a), 0, sin(a))
		var c0 := d * 13.1
		var yaw := atan2(-d.x, -d.z)
		var bs := Basis(Vector3.UP, yaw)
		var hgt := 3.6 if i % 2 == 0 else 3.1
		var w := 2.7
		frame.append(Transform3D(bs.scaled(Vector3(w, hgt, 0.1)), c0 + bs * Vector3(0, hgt * 0.5, -0.32)))
		for sx in [-1.0, 1.0]:
			frame.append(Transform3D(bs.scaled(Vector3(0.12, hgt + 0.1, 0.7)), c0 + bs * Vector3(sx * (w * 0.5 + 0.06), hgt * 0.5, 0)))
		var rows := int(hgt / 0.62)
		for rI in rows + 1:
			var yb := 0.08 + float(rI) * (hgt - 0.1) / float(rows)
			frame.append(Transform3D(bs.scaled(Vector3(w, 0.07, 0.66)), c0 + bs * Vector3(0, yb, 0)))
			if rI == rows:
				continue
			var x := -w * 0.5 + 0.04
			while x < w * 0.5 - 0.12:
				var bw := rng.randf_range(0.06, 0.15)
				var bh := rng.randf_range(0.3, 0.5)
				var lean := 0.0 if rng.randf() > 0.12 else rng.randf_range(0.15, 0.3)
				if rng.randf() < 0.07:
					x += 0.2
					continue
				var bb := bs * Basis(Vector3.BACK, -lean)
				books.append(Transform3D(bb.scaled(Vector3(bw, bh, rng.randf_range(0.38, 0.52))), c0 + bs * Vector3(x + bw * 0.5, yb + 0.035 + bh * 0.5, 0.02)))
				var sc: Color = spines[rng.randi() % spines.size()]
				bcols.append(sc * rng.randf_range(0.8, 1.15))
				x += bw + 0.01
	K.multi(room, unit, frame, wood, false)
	var bm := StandardMaterial3D.new()
	bm.vertex_color_use_as_albedo = true
	bm.roughness = 0.75
	var bmm := MultiMesh.new()
	bmm.transform_format = MultiMesh.TRANSFORM_3D
	bmm.use_colors = true
	bmm.mesh = unit
	bmm.instance_count = books.size()
	for i in books.size():
		bmm.set_instance_transform(i, books[i])
		bmm.set_instance_color(i, bcols[i])
	var bmi := MultiMeshInstance3D.new()
	bmi.multimesh = bmm
	bmi.material_override = bm
	bmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	room.add_child(bmi)
	var shelves := []
	var fallen := []
	for i in 2:
		var a := atan2(-K.BACK.z, -K.BACK.x) + (-0.75 if i == 0 else 0.8)
		var d := Vector3(cos(a), 0, sin(a))
		var r := 8.4
		shelves.append(Transform3D(Basis(Vector3.UP, -a + 0.3), d * r + Vector3(0, 0.35, 0)))
		for b in 4:
			fallen.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU), d * r + Vector3(rng.randf_range(-1.3, 1.3), 0.08, rng.randf_range(-1.3, 1.3))))
	K.multi(room, _box(Vector3(2.8, 0.7, 0.9)), shelves, wood, true)
	K.multi(room, _box(Vector3(0.5, 0.14, 0.36)), fallen, K.std("hd_book", Color(0.42, 0.14, 0.12).lerp(ac, 0.2), 0.8), false)
	# ortada açık kitap ve mumlar (alçak, haritanın göbeğinde)
	var cov := K.std("hd_cover", Color(0.38, 0.1, 0.08), 0.6)
	K.add(room, _box(Vector3(1.15, 0.06, 0.8)), Transform3D(Basis(Vector3.UP, 0.35), Vector3(0, 0.6, 0)), cov, false)
	var pg := K.std("hd_page", Color(0.93, 0.88, 0.74), 0.9)
	pg.emission_enabled = true
	pg.emission = Color(1.0, 0.9, 0.7)
	pg.emission_energy_multiplier = 0.25
	var pq := QuadMesh.new()
	pq.size = Vector2(0.52, 0.72)
	pq.orientation = PlaneMesh.FACE_Y
	var ink := []
	for sd in [-1.0, 1.0]:
		var pb := Basis(Vector3.UP, 0.35) * Basis(Vector3.BACK, -sd * 0.16)
		K.add(room, pq, Transform3D(pb, Vector3(0, 0.66, 0) + Basis(Vector3.UP, 0.35) * Vector3(sd * 0.28, 0, 0)), pg, false)
		for ln in 7:
			var lp0 := Basis(Vector3.UP, 0.35) * Vector3(sd * 0.28, 0, -0.24 + float(ln) * 0.075)
			ink.append(Transform3D(pb.scaled(Vector3(0.36 if ln % 3 != 2 else 0.22, 0.004, 0.014)), Vector3(0, 0.672, 0) + lp0))
	K.multi(room, unit, ink, K.std("hd_ink", Color(0.2, 0.14, 0.1), 0.9), false)
	var wax := K.std("hd_wax", Color(0.92, 0.88, 0.76), 0.7)
	var cand := []
	var flames := []
	for k in 5:
		var a := TAU * float(k) / 5.0 + 0.4
		var hh := 0.18 + 0.1 * float((k * 3) % 4)
		var cp := Vector3(cos(a) * 0.95, 0.57, sin(a) * 0.95)
		cand.append(Transform3D(Basis().scaled(Vector3(0.11, hh, 0.11)), cp + Vector3(0, hh * 0.5, 0)))
		flames.append(Transform3D(Basis().scaled(Vector3(0.06, 0.13, 0.06)), cp + Vector3(0, hh + 0.08, 0)))
	K.multi(room, _cyl(0.5, 1.0, 10), cand, wax, false)
	var fs := SphereMesh.new()
	fs.radius = 0.5
	fs.height = 1.0
	fs.radial_segments = 8
	fs.rings = 4
	K.multi(room, fs, flames, K.glow("hd_flame", Color(1.0, 0.7, 0.3), 3.5), false)
	var sheets := []
	for i in 26:
		var a := rng.randf() * TAU
		var r := rng.randf_range(4.2, 9.5)
		sheets.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU), Vector3(cos(a) * r, 0.015, sin(a) * r)))
	var q := QuadMesh.new()
	q.size = Vector2(0.42, 0.56)
	q.orientation = PlaneMesh.FACE_Y
	K.multi(room, q, sheets, paper, false)
	# kürsü: haritanın kameraya bakan önünde; üstünde parlayan yaprak
	var lp := Vector3(0, 0, 4.9)
	K.add(room, _cyl(0.55, 0.3, 24), Transform3D(Basis(), lp + Vector3(0, 0.15, 0)), wood, true)
	K.add(room, _cyl(0.16, 0.9, 12), Transform3D(Basis(), lp + Vector3(0, 0.6, 0)), wood, true)
	K.add(room, _box(Vector3(0.9, 0.08, 0.6)), Transform3D(Basis(Vector3.RIGHT, 0.4), lp + Vector3(0, 1.1, 0)), wood, true)
	var leaf := K.add(room, q, Transform3D(Basis(Vector3.RIGHT, 0.4).scaled(Vector3(1.1, 1, 1.1)), lp + Vector3(0, 1.16, 0)), K.glow("hd_leaf", Color(1.0, 0.92, 0.7), 1.6), false)
	K.light_pool(room, Vector3.ZERO, Color(1.0, 0.82, 0.55), 4.5, 0.9)
	K.light_pool(room, lp, Color(1.0, 0.86, 0.6), 1.6, 1.1)
	return {"lectern": lp, "leaf": leaf}


## AYNA KUYUSU: zeminle bir cilalı ayna havuzu (r 4.2), gümüş taş kenar; çevrede alçak ayna parçaları
static func _mirror(room) -> Dictionary:
	var ac := accent(String(room.zone))
	var mirror := StandardMaterial3D.new()
	mirror.albedo_color = Color(0.05, 0.07, 0.12)
	mirror.metallic = 1.0
	mirror.roughness = 0.04
	mirror.rim_enabled = true
	mirror.rim = 0.4
	K.add(room, _cyl(4.2, 0.04, 96), Transform3D(Basis(), Vector3(0, 0.02, 0)), mirror, false)
	var silver := K.std("hd_silver", Color(0.72, 0.76, 0.84), 0.3)
	silver.metallic = 0.9
	K.add(room, VoidMark.ring_mesh(4.35, 0.22, 0.14, 0.0, 0.0, 128), Transform3D(Basis(), Vector3(0, 0.07, 0)), silver, false)
	K.add(room, VoidMark.ring_mesh(4.0, 0.03, 0.02, 0.0, 0.0, 128), Transform3D(Basis(), Vector3(0, 0.05, 0)), K.glow("hd_mirline", ac.lerp(SILVER, 0.6), 1.2), false)
	# kenarda yatık ayna levhaları (alçak, eğik)
	var xs := []
	var rng := RandomNumberGenerator.new()
	rng.seed = 33
	for i in 9:
		var a := TAU * (float(i) + 0.5) / 9.0
		var d := Vector3(cos(a), 0, sin(a))
		var tilt := Basis(Vector3.UP, -a + PI * 0.5).rotated(Vector3(-d.z, 0, d.x), 1.15)
		xs.append(Transform3D(tilt, d * rng.randf_range(7.2, 8.8) + Vector3(0, 0.45, 0)))
	K.multi(room, _box(Vector3(1.6, 1.1, 0.08)), xs, mirror, false)
	K.multi(room, _box(Vector3(1.75, 1.25, 0.05)), xs, silver, false)
	K.light_pool(room, Vector3.ZERO, ac.lerp(SILVER, 0.7), 5.0, 0.7)
	return {"pool": Vector3.ZERO}


## SAVUŞTURMA SINAVI: ortada alçak tunç kürsü (r 2.2), on kısa altın direk çember üstünde (r 6.6)
static func _trial(room) -> Dictionary:
	var bronze := K.std("hd_bronze", Color(0.55, 0.38, 0.2), 0.4)
	bronze.metallic = 0.7
	var gold := K.std("hd_tgold", Color(0.85, 0.68, 0.32), 0.3)
	gold.metallic = 0.85
	K.add(room, _cyl(2.4, 0.36, 64, 2.6), Transform3D(Basis(), Vector3(0, 0.18, 0)), bronze, true)
	K.add(room, VoidMark.ring_mesh(2.0, 0.1, 0.05, 0.0, 0.0, 96), Transform3D(Basis(), Vector3(0, 0.38, 0)), gold, false)
	K.add(room, VoidMark.ring_mesh(6.6, 0.12, 0.05, 0.0, 0.0, 128), Transform3D(Basis(), Vector3(0, 0.03, 0)), gold, false)
	var posts := []
	var pos := []
	for i in 10:
		var a := TAU * float(i) / 10.0 - PI * 0.5
		var p := Vector3(cos(a), 0, sin(a)) * 6.6
		pos.append(p)
		posts.append(Transform3D(Basis(), p + Vector3(0, 0.45, 0)))
	K.multi(room, _cyl(0.32, 0.9, 6, 0.42), posts, bronze, true)
	# direk başları: her biri ayrı (karşılanınca yanar)
	var caps: Array = []
	var cm := SphereMesh.new()
	cm.radius = 0.26
	cm.height = 0.4
	for i in 10:
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.3, 0.25, 0.15)
		m.emission_enabled = true
		m.emission = Color(1.0, 0.8, 0.35)
		m.emission_energy_multiplier = 0.0
		caps.append(K.add(room, cm, Transform3D(Basis(), (pos[i] as Vector3) + Vector3(0, 1.05, 0)), m, false))
	K.light_pool(room, Vector3.ZERO, Color(1.0, 0.82, 0.5), 3.5, 0.9)
	return {"posts": pos, "caps": caps}


## DİLEK KUYUSU: geniş taş kuyu (r 2.6), içi koyu su ve kıvılcımlar; iki sunak; arkada yedi gezegen taşı
static func _wish(room) -> Dictionary:
	var ac := accent(String(room.zone))
	var t: Array = TONE["wish"]
	var stone := K.shader_mat("hd_wellstone", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.5, 0.46, 0.55), "dark_c": Color(0.2, 0.18, 0.25), "top_c": Color(0.62, 0.58, 0.66), "top_k": 0.4, "scale": 0.8, "rough": 0.85})
	K.add(room, _cyl(2.7, 0.8, 64, 2.9), Transform3D(Basis(), Vector3(0, 0.4, 0)), stone, true)
	# Adım 18 düzeltme: kuyunun ağzı ışıklı derinlik (tek disk, sahte derinlik gölgelendiricisi) ve altın ağız halkası
	var water := ShaderMaterial.new()
	water.shader = load("res://shaders/arena/well_depth.gdshader")
	water.set_shader_parameter("glow_c", Color(0.72, 0.56, 1.0).lerp(ac, 0.15))
	K.add(room, _cyl(2.25, 0.04, 64), Transform3D(Basis(), Vector3(0, 0.83, 0)), water, false)   # taş kapağın 3 cm üstünde (eskiden çakışıp dilim dilim titriyordu)
	K.add(room, VoidMark.ring_mesh(2.3, 0.07, 0.04, 0.0, 0.0, 96), Transform3D(Basis(), Vector3(0, 0.86, 0)), K.glow("hd_wellrim", Color(1.0, 0.84, 0.5), 1.2), false)
	var sp := []
	var rng := RandomNumberGenerator.new()
	rng.seed = 21
	for i in 18:
		var a := rng.randf() * TAU
		var r := rng.randf_range(0.2, 2.0)
		sp.append(Transform3D(Basis().scaled(Vector3.ONE * rng.randf_range(0.5, 1.2)), Vector3(cos(a) * r, 0.88, sin(a) * r)))
	var sm := SphereMesh.new()
	sm.radius = 0.05
	sm.height = 0.1
	K.multi(room, sm, sp, K.glow("hd_wishspark", Color(1.0, 0.85, 0.5), 2.4), false)
	# sunaklar: solda kızıl kâse (can), sağda altın kâse (toz); kameraya bakan yanda
	var bowls := [Vector3(-3.9, 0, 2.6), Vector3(3.9, 0, 2.6)]
	var cols := [Color(0.95, 0.25, 0.22), Color(1.0, 0.8, 0.35)]
	for i in 2:
		var p: Vector3 = bowls[i]
		K.add(room, _cyl(0.5, 0.7, 20, 0.62), Transform3D(Basis(), p + Vector3(0, 0.35, 0)), stone, true)
		K.add(room, _cyl(0.62, 0.22, 24, 0.3), Transform3D(Basis(), p + Vector3(0, 0.81, 0)), K.std("hd_bowl%d" % i, (cols[i] as Color) * 0.55, 0.4), false)
		K.add(room, _cyl(0.5, 0.02, 24), Transform3D(Basis(), p + Vector3(0, 0.92, 0)), K.glow("hd_bowlg%d" % i, cols[i], 1.4), false)
	# yedi gezegen taşı: kuyunun arkasında yay üstünde; Adım 18 düzeltme: her biri ayrı biçim ve boyda, gezegen rengine çalan taş
	var planets := ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]
	var ppos := []
	var B = load("res://scripts/boons.gd")
	var labels: Array = []
	var tops := [2.2, 1.7, 2.4, 1.6, 1.9, 1.4, 1.9]
	for i in 7:
		var a := PI * (1.25 + 0.5 * float(i) / 6.0) - PI * 0.5
		var dv := Vector3(cos(a), 0, sin(a))
		var p := dv * 7.0
		ppos.append(p)
		var pl: Dictionary = B.PLANETS[planets[i]]
		var pc: Color = pl["color"]
		var sm2 := K.shader_mat("hd_pstone%d" % i, "res://shaders/arena/stone.gdshader", {
			"base_c": Color(0.5, 0.46, 0.55).lerp(pc, 0.3), "dark_c": Color(0.18, 0.16, 0.22).lerp(pc, 0.12), "top_c": Color(0.66, 0.62, 0.7).lerp(pc, 0.4), "top_k": 0.45, "scale": 0.8, "rough": 0.8})
		var yb := Basis(Vector3.UP, -a)
		match i:
			0:   # Güneş: yuvarlak sütun, üstünde altın disk
				K.add(room, _cyl(0.5, 2.0, 20, 0.62), Transform3D(yb, p + Vector3(0, 1.0, 0)), sm2, true)
				K.add(room, _cyl(0.42, 0.08, 24), Transform3D(Basis(Vector3.RIGHT, PI * 0.5) * yb, p + Vector3(0, 2.0, 0) - dv * 0.0), K.glow("hd_sundisk", pc, 1.0), false)
			1:   # Ay: yuvarlatılmış iri kaya
				K.add(room, K.rock_mesh(31, 0.95), Transform3D(yb.scaled(Vector3(1.1, 1.6, 0.95)), p + Vector3(0, 0.6, 0)), sm2, true)
			2:   # Merkür: ince sivri dikilitaş
				K.add(room, _cyl(0.08, 2.4, 4, 0.42), Transform3D(yb.rotated(Vector3.UP, PI * 0.25), p + Vector3(0, 1.2, 0)), sm2, true)
			3:   # Venüs: geniş, oval başlı levha
				K.add(room, _box(Vector3(1.4, 1.2, 0.42)), Transform3D(yb, p + Vector3(0, 0.6, 0)), sm2, true)
				K.add(room, _cyl(0.7, 0.42, 24), Transform3D(yb * Basis(Vector3.RIGHT, PI * 0.5), p + Vector3(0, 1.2, 0)), sm2, true)
			4:   # Mars: kırık, sivri kaya
				K.add(room, K.rock_mesh(47, 0.55), Transform3D(yb.scaled(Vector3(1.0, 2.0, 0.9)), p + Vector3(0, 0.8, 0)), sm2, true)
			5:   # Jüpiter: iri basık davul
				K.add(room, _cyl(0.9, 1.1, 24, 1.0), Transform3D(yb, p + Vector3(0, 0.55, 0)), sm2, true)
				K.add(room, VoidMark.ring_mesh(0.92, 0.05, 0.06, 0.0, 0.0, 48), Transform3D(Basis(), p + Vector3(0, 0.75, 0)), sm2, false)
			6:   # Satürn: kaide üstünde taş küre ve halkası
				K.add(room, _box(Vector3(0.9, 0.9, 0.9)), Transform3D(yb, p + Vector3(0, 0.45, 0)), sm2, true)
				var sp2 := SphereMesh.new()
				sp2.radius = 0.55
				sp2.height = 1.1
				K.add(room, sp2, Transform3D(yb, p + Vector3(0, 1.45, 0)), sm2, true)
				K.add(room, VoidMark.ring_mesh(0.85, 0.08, 0.03, 0.0, 0.0, 48), Transform3D(Basis(Vector3.RIGHT, 0.4), p + Vector3(0, 1.45, 0)), sm2, false)
		var l := Label3D.new()
		l.text = String(pl["glyph"]) + "︎"
		l.font = load("res://scripts/ui_style.gd").symbol_font()
		l.font_size = 128
		l.pixel_size = 0.006
		l.modulate = pc * 0.5
		l.outline_size = 8
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.position = p + Vector3(0, float(tops[i]) + 0.55, 0)
		l.shaded = false
		room.add_child(l)
		labels.append(l)
	K.light_pool(room, Vector3.ZERO, Color(0.8, 0.7, 1.0).lerp(ac, 0.2), 4.0, 0.8)
	return {"bowls": bowls, "planets": planets, "planet_pos": ppos, "labels": labels}


## SESSİZ BAHÇE: yosun zemin üstünde halka halka yıldız çiçekleri (tek MultiMesh, her çiçek ayrı açılır)
static func _garden(room) -> Dictionary:
	var ac := accent(String(room.zone))
	var moss := K.std("hd_moss", Color(0.22, 0.34, 0.2), 0.95)
	# çiçek yatakları: alçak toprak halkaları
	var soil := K.std("hd_soil", Color(0.2, 0.15, 0.1), 0.95)
	for r in [3.2, 6.4]:
		K.add(room, VoidMark.ring_mesh(r, 0.75, 0.12, 0.0, 0.0, 96), Transform3D(Basis(), Vector3(0, 0.0, 0)), soil, false)
	K.add(room, _cyl(1.6, 0.06, 48), Transform3D(Basis(), Vector3(0, 0.03, 0)), moss, false)
	# alçak taş seki (kameradan uzak yarıda)
	var stone := K.shader_mat("hd_gstone", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.52, 0.52, 0.46), "dark_c": Color(0.24, 0.24, 0.2), "top_c": Color(0.4, 0.5, 0.32), "top_k": 0.5, "scale": 0.7, "rough": 0.9})
	K.add(room, _box(Vector3(2.4, 0.42, 0.7)), Transform3D(Basis(Vector3.UP, PI * 0.25), K.BACK * 8.6 + Vector3(0, 0.21, 0)), stone, true)
	var rng := RandomNumberGenerator.new()
	rng.seed = 55
	# Adım 18 düzeltme: çim kümeleri, taş patika, kenar taşlarında sarmaşık. Dövüş alanındaki süs saydam geçişte,
	# derinlik yazmaz: saldırı işaretleri (render_priority 3) her zaman üstte kalır.
	var grass_m := StandardMaterial3D.new()
	grass_m.vertex_color_use_as_albedo = true
	grass_m.albedo_color = Color(0.36, 0.58, 0.28)
	grass_m.roughness = 0.9
	grass_m.cull_mode = BaseMaterial3D.CULL_DISABLED
	grass_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	grass_m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	var grass := []
	for i in 420:
		var a := rng.randf() * TAU
		var r := sqrt(rng.randf()) * 11.4
		var s := rng.randf_range(0.55, 0.9) if r < 10.0 else rng.randf_range(0.9, 1.4)
		grass.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s * 1.3, s, s * 1.3)), Vector3(cos(a) * r, 0.0, sin(a) * r)))
	K.multi(room, K.tuft_mesh(0.34, 9), grass, grass_m, false)
	# taş patika: kameraya yakın kenardan merkeze, oradan sekiye kıvrılarak
	var path := []
	for i in 26:
		var k := float(i) / 25.0
		var along := lerpf(-10.2, 10.2, k)
		var side := sin(k * PI * 1.4) * 2.4 - 1.2
		var pp := Vector3(-K.BACK.z, 0, K.BACK.x) * along - K.BACK * side
		if pp.length() < 1.8:
			continue
		var sz := rng.randf_range(0.55, 0.8)
		path.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sz * 1.3, 0.06, sz * 1.1)), pp + Vector3(0, 0.0, 0)))
	K.multi(room, K.rock_mesh(19, 0.3), path, K.shader_mat("hd_path", "res://shaders/arena/stone.gdshader", {
		"base_c": Color(0.74, 0.71, 0.62), "dark_c": Color(0.42, 0.4, 0.34), "top_c": Color(0.82, 0.79, 0.7), "top_k": 0.6, "scale": 0.9, "rough": 0.9}), false)
	# sarmaşık: kenar taşlarına ve sekiye sarılı yaprak kümeleri (tek MultiMesh)
	var ivy := []
	var lq := QuadMesh.new()
	lq.size = Vector2(0.36, 0.32)
	for i in 620:
		var a := rng.randf() * TAU
		var dv := Vector3(cos(a), 0, sin(a))
		var near := dv.dot(K.BACK) < -0.2
		var hmax := 0.4 if near else 0.95
		var p := dv * rng.randf_range(11.4, 12.4) + Vector3(0, rng.randf_range(0.05, hmax), 0)
		ivy.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).rotated(Vector3.RIGHT, rng.randf_range(-0.6, 0.6)), p))
	for i in 70:
		var p := K.BACK * 8.6 + Basis(Vector3.UP, PI * 0.25) * Vector3(rng.randf_range(-1.25, 1.25), rng.randf_range(0.05, 0.46), rng.randf_range(-0.4, 0.4))
		ivy.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).rotated(Vector3.RIGHT, rng.randf_range(-0.6, 0.6)), p))
	var ivy_m := K.std("hd_ivy", Color(0.2, 0.46, 0.17), 0.8)
	ivy_m.cull_mode = BaseMaterial3D.CULL_DISABLED
	K.multi(room, lq, ivy, ivy_m, false)
	var pos: Array = []
	for ring_r in [3.2, 6.4]:
		var n := 14 if ring_r < 4.0 else 24
		for i in n:
			var a := TAU * (float(i) + rng.randf_range(-0.25, 0.25)) / float(n)
			pos.append(Vector3(cos(a), 0, sin(a)) * (ring_r + rng.randf_range(-0.25, 0.25)))
	for i in 10:
		var a := rng.randf() * TAU
		pos.append(Vector3(cos(a), 0, sin(a)) * rng.randf_range(8.2, 9.8))
	# çiçek: beş yapraklı yıldız (kapalıyken küçük tomurcuk)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 5:
		var a0 := TAU * float(k) / 5.0
		var tip := Vector3(cos(a0), 0, sin(a0)) * 0.7
		var l := Vector3(cos(a0 - 0.5), 0.03, sin(a0 - 0.5)) * 0.24
		var rr := Vector3(cos(a0 + 0.5), 0.03, sin(a0 + 0.5)) * 0.24
		st.set_color(Color(1, 1, 1))
		st.add_vertex(Vector3(0, 0.06, 0))
		st.set_color(Color(0.8, 0.85, 1.0))
		st.add_vertex(l)
		st.add_vertex(tip)
		st.set_color(Color(1, 1, 1))
		st.add_vertex(Vector3(0, 0.06, 0))
		st.set_color(Color(0.8, 0.85, 1.0))
		st.add_vertex(tip)
		st.add_vertex(rr)
	st.generate_normals()
	var fm := StandardMaterial3D.new()
	fm.vertex_color_use_as_albedo = true
	fm.albedo_color = Color(0.95, 0.95, 1.0).lerp(ac, 0.25)
	fm.emission_enabled = true
	fm.emission = Color(0.9, 0.92, 1.0).lerp(ac, 0.3)
	fm.emission_energy_multiplier = 0.9
	fm.cull_mode = BaseMaterial3D.CULL_DISABLED
	fm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = st.commit()
	mm.instance_count = pos.size()
	var fcols := [Color(1, 1, 1), Color(1.0, 0.8, 0.88), Color(1.0, 0.92, 0.62), Color(0.78, 0.86, 1.0)]
	for i in pos.size():
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(FLOWER_BUD, 1, FLOWER_BUD)), (pos[i] as Vector3) + Vector3(0, 0.12, 0)))
		mm.set_instance_color(i, fcols[i % fcols.size()])
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = fm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	room.add_child(mi)
	# sapları ve yaprak demeti (tek MultiMesh)
	var tufts := []
	for p in pos:
		tufts.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * 0.8), p as Vector3))
	var lg := K.std("hd_leafg", Color(0.25, 0.45, 0.22), 0.8)
	lg.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	lg.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	K.multi(room, K.tuft_mesh(0.4, 6), tufts, lg, false)
	K.light_pool(room, Vector3.ZERO, Color(0.85, 1.0, 0.8).lerp(ac, 0.2), 6.0, 0.6)
	return {"flowers": mi, "flower_pos": pos}


# ---------------------------------------------------------------- sönük yıldız ve küçük kapı

## Arenanın kenar süslerine uyan alçak taş beşik; üstünde sönük yıldız. Kameraya bakan uzak yarıda, kapı yerlerinden uzak.
static func star_pos(room_i: int) -> Vector3:
	var angs := [-2.75, -2.5, 2.85, 2.55, -0.62]
	var a: float = angs[room_i % angs.size()]
	return Vector3(cos(a), 0, sin(a)) * 9.6


static func faint_star(room, pos: Vector3) -> Node3D:
	var root := Node3D.new()
	room.add_child(root)
	root.position = pos
	var stone := K.std("hd_cradle", Color(0.32, 0.3, 0.34), 0.85)
	var base := MeshInstance3D.new()
	base.mesh = _cyl(0.45, 0.5, 12, 0.6)
	base.material_override = stone
	base.position.y = 0.25
	root.add_child(base)
	# Adım 18 düzeltme: küre yerine dört uçlu kristal yıldız (kameraya dönük, yüzeyli); kaidede ince altın halkalar
	var gold := K.std("hd_cradle_gold", Color(0.95, 0.75, 0.35), 0.3)
	gold.metallic = 0.9
	for gy in [0.5, 0.06]:
		var gr := TorusMesh.new()
		gr.inner_radius = 0.43 if gy > 0.3 else 0.58
		gr.outer_radius = gr.inner_radius + 0.04
		gr.rings = 32
		gr.ring_segments = 6
		var g := MeshInstance3D.new()
		g.mesh = gr
		g.material_override = gold
		g.position.y = gy
		root.add_child(g)
	for k in 4:
		var prong := MeshInstance3D.new()
		prong.mesh = _box(Vector3(0.035, 0.22, 0.035))
		prong.material_override = gold
		var pa := TAU * float(k) / 4.0 + PI * 0.25
		prong.position = Vector3(cos(pa) * 0.3, 0.6, sin(pa) * 0.3)
		prong.rotation = Vector3(-sin(pa) * 0.4, 0, cos(pa) * 0.4)
		root.add_child(prong)
	var star := MeshInstance3D.new()
	star.mesh = crystal_star()
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.3, 0.32, 0.4)
	m.metallic = 0.45
	m.roughness = 0.28
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.emission_enabled = true
	m.emission = Color(0.85, 0.9, 1.0)
	m.emission_energy_multiplier = 0.25
	star.material_override = m
	star.position.y = 1.05
	star.rotation.y = atan2(-K.BACK.x, -K.BACK.z)
	star.name = "Star"
	root.add_child(star)
	return root


## Dört uçlu kristal yıldız: dikey düzlemde dört uzun uç, araları kısa; önü ve arkası sırtlı (yüzeyli gölgelenir)
static func crystal_star(r := 0.5, inner := 0.13, depth := 0.13) -> ArrayMesh:
	var pts: Array = []
	for k in 8:
		var a := PI * 0.5 + TAU * float(k) / 8.0
		var rr := r if k % 2 == 0 else inner
		pts.append(Vector3(cos(a) * rr, sin(a) * rr, 0))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	for sd in [1.0, -1.0]:
		var c := Vector3(0, 0, depth * sd)
		for k in 8:
			var a: Vector3 = pts[k]
			var b: Vector3 = pts[(k + 1) % 8]
			if sd > 0.0:
				st.add_vertex(c)
				st.add_vertex(b)
				st.add_vertex(a)
			else:
				st.add_vertex(c)
				st.add_vertex(a)
				st.add_vertex(b)
	st.generate_normals()
	return st.commit()


## Küçük kesik halkalı kapı (gümüş; Adım 20'nin altın lekeli kapısından ayrı: küçük, içi açık mavi, kesikte bir yıldız)
static func hidden_door(room, pos: Vector3) -> Node3D:
	var root := Node3D.new()
	root.position = pos
	room.add_child(root)
	var ring := MeshInstance3D.new()
	ring.mesh = VoidMark.ring_mesh(0.95, 0.1, 0.1, PI * 0.5, 0.3, 64)
	ring.material_override = K.glow("hd_door", SILVER, 1.4)
	ring.rotation.x = PI * 0.5
	ring.position = Vector3(0, 1.15, 0)
	root.add_child(ring)
	var q := QuadMesh.new()
	q.size = Vector2(1.7, 1.7)
	var pm := ShaderMaterial.new()
	pm.shader = preload("res://shaders/portal.gdshader")
	var pmi := MeshInstance3D.new()
	pmi.mesh = q
	pmi.material_override = pm
	pmi.position = Vector3(0, 1.15, 0)
	pmi.scale = Vector3(0.75, 0.75, 0.75)
	root.add_child(pmi)
	var gs := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.09
	sm.height = 0.18
	gs.mesh = sm
	gs.material_override = K.glow("hd_doorstar", Color(1.0, 0.95, 0.8), 4.0)
	gs.position = Vector3(0, 2.1, 0)
	root.add_child(gs)
	var fr = load("res://scripts/star_skills.gd").ring(1.2, Color(SILVER.r, SILVER.g, SILVER.b, 0.5))
	fr.position.y = 0.05
	root.add_child(fr)
	var l := OmniLight3D.new()
	l.light_color = SILVER
	l.light_energy = 0.9
	l.omni_range = 4.0
	l.position = Vector3(0, 1.6, 0.8)
	root.add_child(l)
	root.scale = Vector3(0.01, 0.01, 0.01)
	root.create_tween().tween_property(root, "scale", Vector3.ONE, 0.9).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	return root
