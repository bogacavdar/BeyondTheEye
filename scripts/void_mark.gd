## BOŞ ON ÜÇÜNCÜ YER motifi (Adım 17 düzeltme, HIKAYE.md): açılıştaki boşluk, zafer kadranı, Anılar sayfasının ortası,
## Balık'ın ad anı ve gizli kapı aynı görsel dili kullanır: yumuşak kenarlı koyu leke, üstünde tek yerinden kesik ince
## altın halka ve halkanın çevresinde on üç noktadan biri eksik on iki nokta.

const GAP_ANGLE := -PI * 0.5 + TAU * 8.0 / 13.0   # kesik, Akrep ile Yay arasına denk gelen yerde
const GAP_HALF := 0.34


## ci: çizilen tuval, c: merkez, r: halka yarıçapı, a: saydamlık, ring: halka rengi
static func draw(ci: CanvasItem, c: Vector2, r: float, a: float, ring := Color(0.78, 0.66, 0.36), blot := true) -> void:
	if a <= 0.005:
		return
	if blot:
		# koyu leke: içe doğru koyulaşan halkalar (kenarı yumuşak)
		for i in 10:
			var f := 1.0 - float(i) / 10.0
			ci.draw_circle(c, r * (0.55 + 0.95 * f), Color(0.0, 0.0, 0.015, 0.13 * a))
		ci.draw_circle(c, r * 0.86, Color(0.0, 0.0, 0.01, 0.55 * a))
	# kesik halka
	var w := maxf(r * 0.045, 1.5)
	ci.draw_arc(c, r, GAP_ANGLE + GAP_HALF, GAP_ANGLE + TAU - GAP_HALF, 96, Color(ring.r, ring.g, ring.b, 0.85 * a), w, true)
	ci.draw_arc(c, r * 0.9, GAP_ANGLE + GAP_HALF * 1.3, GAP_ANGLE + TAU - GAP_HALF * 1.3, 96, Color(ring.r, ring.g, ring.b, 0.3 * a), w * 0.5, true)
	# on üç yer, biri boş
	for j in 13:
		var ang := -PI * 0.5 + TAU * float(j) / 13.0
		var p := c + Vector2(cos(ang), sin(ang)) * r * 1.16
		if j == 8:
			ci.draw_arc(p, r * 0.05, 0.0, TAU, 16, Color(ring.r, ring.g, ring.b, 0.35 * a), maxf(w * 0.4, 1.0), true)
		else:
			ci.draw_circle(p, r * 0.045, Color(ring.r, ring.g, ring.b, 0.8 * a))


## On üçüncü takımyıldızının gerçek biçimi (yıldızların sağ açıklık/yükselim değerlerinden, birim ~20°):
## doğu solda, merkez yaklaşık 17s 06d / -3°. Baş yukarıda, gövde uzun beşgen.
const STARS13 := [
	Vector2(-0.36, -0.78),   # 0 α (baş)
	Vector2(0.10, -0.62),    # 1 κ
	Vector2(-0.47, -0.38),   # 2 β
	Vector2(-0.52, -0.29),   # 3 γ
	Vector2(0.65, 0.03),     # 4 δ
	Vector2(0.60, 0.08),     # 5 ε
	Vector2(0.36, 0.38),     # 6 ζ
	Vector2(-0.05, 0.64),    # 7 η
	Vector2(-0.66, 0.34),    # 8 ν
	Vector2(-0.20, 1.10),    # 9 θ
	Vector2(0.44, -0.25),    # 10 λ
]
const SEGS13 := [0, 1, 0, 2, 2, 3, 1, 10, 10, 4, 4, 5, 5, 6, 6, 7, 7, 2, 7, 9, 3, 8]


static func draw_stars13(ci: CanvasItem, c: Vector2, r: float, a: float, col := Color(0.95, 0.85, 0.55)) -> void:
	if a <= 0.005:
		return
	for q in range(0, SEGS13.size(), 2):
		ci.draw_line(c + STARS13[SEGS13[q]] * r, c + STARS13[SEGS13[q + 1]] * r, Color(col.r, col.g, col.b, 0.5 * a), maxf(r * 0.012, 1.5), true)
	for i in STARS13.size():
		var p: Vector2 = c + STARS13[i] * r
		var big := 1.0 if i in [0, 2, 7, 1] else 0.7
		ci.draw_circle(p, r * 0.045 * big, Color(col.r, col.g, col.b, 0.22 * a))
		ci.draw_circle(p, r * 0.018 * big, Color(1, 1, 1, 0.95 * a))


## Aynı motifin 3B hali (Adım 20: gizli kapı, Boş On Üçüncü'nün ortası, gölgenin yüzü, Gözlemevi izi).
## XZ düzleminde, +Y'ye bakan, tek yerinden kesik yassı halka şeridi. gap: kesiğin açısı (XZ'de atan2(z, x)).
static func ring_mesh(r: float, w: float, h: float, gap := -PI * 0.5, gap_half := GAP_HALF, segs := 72) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var a0 := gap + gap_half
	var span := TAU - gap_half * 2.0
	var ri := r - w * 0.5
	var ro := r + w * 0.5
	for i in segs:
		var u0 := a0 + span * float(i) / float(segs)
		var u1 := a0 + span * float(i + 1) / float(segs)
		var d0 := Vector3(cos(u0), 0, sin(u0))
		var d1 := Vector3(cos(u1), 0, sin(u1))
		var quads := [
			[d0 * ri + Vector3(0, h, 0), d0 * ro + Vector3(0, h, 0), d1 * ro + Vector3(0, h, 0), d1 * ri + Vector3(0, h, 0), Vector3.UP],
			[d0 * ro, d1 * ro, d1 * ro + Vector3(0, h, 0), d0 * ro + Vector3(0, h, 0), (d0 + d1).normalized()],
			[d1 * ri, d0 * ri, d0 * ri + Vector3(0, h, 0), d1 * ri + Vector3(0, h, 0), -(d0 + d1).normalized()],
		]
		for q in quads:
			st.set_normal(q[4])
			for idx in [0, 1, 2, 0, 2, 3]:
				st.add_vertex(q[idx])
	# kesiğin iki ucu kapalı
	for e in [[a0, -1.0], [a0 + span, 1.0]]:
		var d := Vector3(cos(float(e[0])), 0, sin(float(e[0])))
		var tn := Vector3(-d.z, 0, d.x) * float(e[1])
		st.set_normal(tn)
		var p := [d * ri, d * ro, d * ro + Vector3(0, h, 0), d * ri + Vector3(0, h, 0)]
		for idx in ([0, 2, 1, 0, 3, 2] if float(e[1]) > 0.0 else [0, 1, 2, 0, 2, 3]):
			st.add_vertex(p[idx])
	return st.commit()


## Koyu leke için yumuşak kenarlı yer diski (gölgelendiricisiz: köşe renkli, saydam)
static func blot_mesh(r: float, segs := 48) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := [[0.0, 0.92], [0.55, 0.85], [0.8, 0.55], [1.0, 0.0]]
	for k in rings.size() - 1:
		for i in segs:
			var u0 := TAU * float(i) / float(segs)
			var u1 := TAU * float(i + 1) / float(segs)
			var r0: float = rings[k][0] * r
			var r1: float = rings[k + 1][0] * r
			var c0 := Color(0, 0, 0, float(rings[k][1]))
			var c1 := Color(0, 0, 0, float(rings[k + 1][1]))
			var p := [Vector3(cos(u0), 0, sin(u0)) * r0, Vector3(cos(u0), 0, sin(u0)) * r1, Vector3(cos(u1), 0, sin(u1)) * r1, Vector3(cos(u1), 0, sin(u1)) * r0]
			var c := [c0, c1, c1, c0]
			for idx in [0, 2, 1, 0, 3, 2]:
				st.set_normal(Vector3.UP)
				st.set_color(c[idx])
				st.add_vertex(p[idx])
	return st.commit()


static func blot_mat() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color(0.0, 0.01, 0.005, 1.0)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m
