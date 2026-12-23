shader_type spatial;
// Adım 19: Kara Dolunay çekim alanı. Zemindeki diskte merkeze doğru akan mor sarmal kollar.
// Saydam, ışıksız, derinlik yazmaz; dış halkada söner. Mobilde tek kutupsal hesap, doku yok.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 col : source_color = vec4(0.55, 0.42, 1.0, 1.0);
uniform float alpha = 0.35;
uniform float arms = 3.0;
uniform float twist = 5.0;
uniform float speed = 1.4;
uniform float fade = 1.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float a = atan(p.y, p.x);
	// kollar merkeze doğru akar: yarıçap zamanla artan fazla kayar
	float s = sin(a * arms + r * twist * 6.2831 * 0.5 + TIME * speed * 6.2831 * 0.5);
	float arm = smoothstep(0.35, 1.0, s);
	float edge = smoothstep(1.0, 0.8, r) * smoothstep(0.08, 0.3, r);
	ALBEDO = col.rgb * (0.7 + 0.3 * arm);
	ALPHA = alpha * (0.25 + arm * 0.75) * edge * fade;
}
