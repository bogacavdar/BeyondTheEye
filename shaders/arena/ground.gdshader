// ARENA ÇEVRE ZEMİNİ (Adım 15): kenar şeridi, yamaç ve vadi katmanları için ortak shader.
// Dünya koordinatından katmanlı gürültü (blok leke yok), eğime göre kaya/toprak, düz yerde ot/kar.
// Köşe rengi (COLOR.r) gölge/oyuk çarpanı: arena kenarına yakın temas gölgesi bununla verilir.
shader_type spatial;
render_mode cull_disabled;

uniform vec3 flat_a : source_color = vec3(0.5, 0.42, 0.25);
uniform vec3 flat_b : source_color = vec3(0.62, 0.52, 0.3);
uniform vec3 slope_c : source_color = vec3(0.42, 0.34, 0.26);
uniform vec3 speck_c : source_color = vec3(0.3, 0.24, 0.16);
uniform float scale = 0.18;
uniform float slope_k = 0.55;
uniform float rough = 0.9;
uniform float speck = 0.35;

varying vec3 wpos;
varying vec3 wnrm;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p) {
	float s = 0.0; float a = 0.5;
	mat2 r = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8));
	for (int i = 0; i < 5; i++) { s += a * vn(p); p = r * p * 2.03 + 11.7; a *= 0.5; }
	return s;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec2 p = wpos.xz * scale;
	vec2 w = vec2(fbm(p * 0.7 + 3.1), fbm(p * 0.7 + 8.3));
	float n = fbm(p + w * 1.6);
	vec3 c = mix(flat_a, flat_b, smoothstep(0.35, 0.7, n));
	float s = fbm(p * 4.0 + w);
	c = mix(c, speck_c, smoothstep(0.62, 0.8, s) * speck);
	float sl = 1.0 - clamp(wnrm.y, 0.0, 1.0);
	c = mix(c, slope_c * (0.8 + 0.4 * fbm(wpos.xy * 0.4 + wpos.zy * 0.3)), smoothstep(0.15, 0.6, sl * slope_k * 2.0));
	ALBEDO = c * COLOR.r;
	ROUGHNESS = rough;
}
