// ORTAK DÜŞMAN KENAR IŞIĞI (Adım 15 grup 3): yenilenen arenalarda düşman ve boss gövdelerine ince, eklemeli
// (add) siluet ışığı. Gövde rengini ve vuruş parlamasını bastırmaz (yalnız ekler); saldırı habercisi ayrı ağdır, dokunulmaz.
// Işıksız (unshaded), düşük kalitede de aynı çalışır.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

uniform vec3 col : source_color = vec3(0.75, 0.85, 1.0);
uniform float k = 0.5;
uniform float p = 2.5;

void fragment() {
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), p);
	ALBEDO = col * f * k;
}
