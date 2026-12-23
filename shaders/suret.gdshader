shader_type spatial;
// Adım 19: suret ve kararma malzemesi. Gövde koyu ya da renkli yarı saydam, kenarı Fresnel ile parlak.
// Derin Rüya (turkuaz), Tutulma (siyah gövde, mor kenar; düşmanın üstüne örtü katmanı), Işık ve Gölge, Gece Yarısı.
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled;

uniform vec4 body : source_color = vec4(0.02, 0.02, 0.05, 0.6);
uniform vec4 rim : source_color = vec4(0.6, 0.35, 1.0, 1.0);
uniform float rim_pow = 2.2;
uniform float rim_gain = 1.4;
uniform float fade = 1.0;

void fragment() {
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), rim_pow);
	float r = clamp(f * rim_gain, 0.0, 1.0);
	ALBEDO = mix(body.rgb, rim.rgb, r);
	ALPHA = clamp(mix(body.a, rim.a, r), 0.0, 1.0) * fade;
}
