extends RefCounted
## Kılıç izi: önde kalın ve parlak, arkaya doğru incelen hilal. Uç hızla süpürür, gövde dumanlı çizgiler halinde dağılır.
## Açılar kahramanın gövdesine göre (0 = tam ileri, + = sola). Tam daire (TAU) dışa açılan şok halkası olur.
## Düz karışım kullanır (eklemeli değil): açık zeminde ve kalabalıkta beyaz lekeye dönmez.

const CODE := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform vec4 col : source_color = vec4(1.0);
uniform float age = 0.0;
uniform float gain = 1.0;
uniform bool full = false;
uniform bool still = false;
uniform float len = 3.0;
uniform float span = 2.0;      // iç-dış yarıçap farkı (m): kenar kalınlığı metreyle ölçülür
float hs(vec2 q){ q=fract(q*vec2(123.34,345.45)); q+=dot(q,q+34.345); return fract(q.x*q.y); }
float vn(vec2 q){ vec2 i=floor(q); vec2 f=fract(q); f=f*f*(3.0-2.0*f);
    return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y); }
void fragment(){
    float t=UV.x; float v=UV.y;
    float lead=(still||full) ? 1.0 : min(1.0,0.45+age*3.2);
    float k=clamp(t/lead,0.0,1.0);
    float shape=full ? 0.5 : (still ? sin(clamp(k,0.0,1.0)*3.14159) : pow(k,1.4)*(1.0-smoothstep(0.93,1.0,k)));
    float th=full ? mix(0.55,0.12,age) : 0.60*shape+0.02;
    float outer=full ? mix(0.55,1.0,1.0-pow(1.0-age,3.0)) : 1.0;
    float x=(v-(outer-th))/max(th,0.001);            // 0 = hilalin içi, 1 = keskin dış kenar
    float aa=max(fwidth(x),0.01);
    float in_=smoothstep(0.0,0.35,x)*(1.0-smoothstep(1.0-aa,1.0,x));
    float n=vn(vec2(t*len*0.9,v*16.0))*0.65+vn(vec2(t*len*3.0+7.0,v*34.0))*0.35;
    float wear=still ? 0.0 : smoothstep(0.18,1.0,age);
    float keep=smoothstep(wear*1.15-0.22,wear*1.15+0.02,n*0.55+x*0.40+k*0.12);
    float w=max(th*span,0.05);
    float edge=smoothstep(1.0-min(0.24/w,0.6),1.0-min(0.07/w,0.2),x);
    float a=in_*keep*(0.30+0.40*n*x)+in_*keep*edge*0.75;
    ALBEDO=mix(col.rgb*(0.75+0.35*n),mix(col.rgb,vec3(1.0),0.78)*1.18,edge);
    ALPHA=clamp(a,0.0,1.0)*step(t,lead)*(1.0-wear*wear)*gain*col.a;
}
"""
static var _sh: Shader


static func make(a0: float, a1: float, r_in: float, r_out: float, color: Color, life := 0.2) -> MeshInstance3D:
	if _sh == null:
		_sh = Shader.new()
		_sh.code = CODE
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := maxi(12, int(absf(a1 - a0) * 14.0))
	for i in segs + 1:
		var t := float(i) / float(segs)
		var ang := lerpf(a0, a1, t)
		var d := Vector3(-sin(ang), 0.0, -cos(ang))
		st.set_uv(Vector2(t, 0.0))
		st.add_vertex(d * r_in)
		st.set_uv(Vector2(t, 1.0))
		st.add_vertex(d * r_out)
		if i > 0:
			var b := i * 2
			for q in [b - 2, b - 1, b + 1, b - 2, b + 1, b]:
				st.add_index(q)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ShaderMaterial.new()
	m.shader = _sh
	m.set_shader_parameter("col", color)
	m.set_shader_parameter("full", absf(a1 - a0) > 6.2)
	m.set_shader_parameter("still", life > 2.0)   # uçan hilal ve dalgalar: sönmeyi çağıran yönetir
	m.set_shader_parameter("len", absf(a1 - a0) * r_out)
	m.set_shader_parameter("span", r_out - r_in)
	mi.material_override = m
	mi.ready.connect(func():
		var tw := mi.create_tween()
		if life <= 2.0:
			tw.tween_method(func(k: float): m.set_shader_parameter("age", k), 0.0, 1.0, life * 1.25)
		else:
			tw.tween_interval(life)
		tw.tween_callback(mi.queue_free)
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
