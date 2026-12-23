shader_type spatial;
// Dolunay olayı (Adım 18 düzeltme): zeminde büyük gümüş ay. Saydam, derinlik yazmaz; saldırı işaretleri
// (render_priority 3) üstüne çizilir. Kraterler ve koyu denizler yordamsal.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;
uniform vec4 col : source_color = vec4(0.74, 0.79, 0.92, 1.0);
// Adım 18 düzeltme 2: opaklık %40 düşük (0,34 → 0,2), kenar ince, kraterler hafif doku; zemindeki burç işareti seçilir
uniform float alpha = 0.2;
uniform float pulse = 0.0;

float h21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 uv = UV * 2.0 - 1.0;
	float r = length(uv);
	if (r > 1.0) discard;
	float sea = smoothstep(0.55, 0.75, vn(uv * 2.2 + 3.1) * 0.7 + vn(uv * 5.0) * 0.3);
	float cr = 0.0;
	for (int i = 0; i < 11; i++) {
		vec2 c = vec2(h21(vec2(float(i), 1.3)), h21(vec2(float(i), 7.9))) * 1.5 - 0.75;
		float s = 0.05 + 0.13 * h21(vec2(float(i), 3.1));
		float dd = length(uv - c) / s;
		cr += (1.0 - smoothstep(0.7, 1.0, dd)) * 0.22;
		cr -= smoothstep(0.85, 1.0, dd) * (1.0 - smoothstep(1.0, 1.15, dd)) * 0.18;
	}
	vec3 c3 = col.rgb * (1.0 - sea * 0.28 - clamp(cr, -0.3, 0.6) * 0.35);
	float rim = 1.0 - smoothstep(0.975, 1.0, r);
	float edge = smoothstep(0.955, 0.975, r) * (1.0 - smoothstep(0.975, 0.995, r));
	// ince doku: kraterler alfayı da hafifçe oynatır (düz beyaz örtü yerine)
	float tex = 1.0 - clamp(cr, -0.2, 0.4) * 0.5 - sea * 0.25;
	ALBEDO = c3 + vec3(0.18) * edge;
	ALPHA = (alpha * tex * (0.7 + 0.3 * (1.0 - r * r)) + edge * 0.22 + pulse * 0.15) * rim;
}
