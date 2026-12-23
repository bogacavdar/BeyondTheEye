extends RefCounted
## Kılıç izi: kılıcın süpürdüğü yayı altın ışıktan bir şerit olarak çizer, sonra hızla söner.
## Açılar kahramanın gövdesine göre (0 = tam ileri, + = sola). Yayın dış kenarı ve en son süpürülen ucu daha parlak.
## Adım 19 düzeltmesi: iç dolgu kenarın %25'i kadar; parlaklık dıştaki ince şeritte. Geniş yaylar (ağır, dönüş)
## düşman gövdelerini ve kırmızı saldırı işaretlerini örtmesin.

const FILL := 0.25        # iç dolgunun dış kenara oranla opaklığı
const RIM_FRAC := 0.18    # parlak dış şeridin yarıçap aralığına oranı (en az RIM_MIN m)
const RIM_MIN := 0.16


static func make(a0: float, a1: float, r_in: float, r_out: float, color: Color, life := 0.2) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := maxi(10, int(absf(a1 - a0) * 14.0))
	var r_mid := maxf(r_in, r_out - maxf((r_out - r_in) * RIM_FRAC, RIM_MIN))
	var prev := []
	var prev_a := 0.0
	for i in segs + 1:
		var t := float(i) / float(segs)
		var ang := lerpf(a0, a1, t)
		var d := Vector3(-sin(ang), 0.0, -cos(ang))
		var ring := [d * r_in, d * r_mid, d * r_out]
		var a := 0.25 + 0.75 * t
		if i > 0:
			# iç dolgu: merkezde saydam, şeride doğru FILL'e çıkar
			_quad(st, prev[0], prev[1], ring[1], ring[0], Color(color, 0.0), Color(color, prev_a * FILL), Color(color, a * FILL), Color(color, 0.0))
			# dış şerit: FILL'den tam parlaklığa
			_quad(st, prev[1], prev[2], ring[2], ring[1], Color(color, prev_a * FILL), Color(color, prev_a), Color(color, a), Color(color, a * FILL))
		prev = ring
		prev_a = a
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Normal saydam karışım (eskiden eklemeli, ×1,6): eklemeli dolgu arenanın ışımasıyla %25'te bile beyaza yayılıyordu.
	# Şimdi %25 dolgu zeminin %75'ini gösterir; dış şerit hafifçe parlak (ışıma yalnız orada).
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color(1.15, 1.1, 1.0, 0.9)
	mi.material_override = m
	mi.ready.connect(func():
		var tw := mi.create_tween().set_parallel(true)
		tw.tween_property(m, "albedo_color:a", 0.0, life).set_ease(Tween.EASE_IN)
		tw.tween_property(mi, "scale", Vector3(1.08, 1.0, 1.08), life)
		tw.chain().tween_callback(mi.queue_free)
	)
	return mi


## Düz renkli yay şeridi (eklemeli değil: parlamaz, beyaza dönmez). Halka'nın uç bölgesi, Umut ve Sınır'ın parçaları.
## life <= 0: kendisi sönmez, çağıran yönetir.
static func band(a0: float, a1: float, r_in: float, r_out: float, color: Color, life := 0.3) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := maxi(8, int(absf(a1 - a0) * 16.0))
	var pi_ := Vector3.ZERO
	var po := Vector3.ZERO
	for i in segs + 1:
		var ang := lerpf(a0, a1, float(i) / float(segs))
		var d := Vector3(-sin(ang), 0.0, -cos(ang))
		if i > 0:
			_quad(st, pi_, po, d * r_out, d * r_in, color, color, color, color)
		pi_ = d * r_in
		po = d * r_out
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.vertex_color_use_as_albedo = true
	mi.material_override = m
	if life > 0.0:
		mi.ready.connect(func():
			var tw := mi.create_tween()
			tw.tween_interval(life * 0.5)
			tw.tween_property(m, "albedo_color:a", 0.0, life * 0.5)
			tw.tween_callback(mi.queue_free)
		)
	return mi


static func _quad(st: SurfaceTool, a_in: Vector3, a_out: Vector3, b_out: Vector3, b_in: Vector3, c_ai: Color, c_ao: Color, c_bo: Color, c_bi: Color) -> void:
	st.set_color(c_ai)
	st.add_vertex(a_in)
	st.set_color(c_ao)
	st.add_vertex(a_out)
	st.set_color(c_bo)
	st.add_vertex(b_out)
	st.set_color(c_ai)
	st.add_vertex(a_in)
	st.set_color(c_bo)
	st.add_vertex(b_out)
	st.set_color(c_bi)
	st.add_vertex(b_in)
