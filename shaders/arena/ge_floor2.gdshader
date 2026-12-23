// İKİZLER ZEMİNİ v2 (arena grup 4): aynalı iki yarım. Bir yanda gündüz mermeri (sıcak açık gri, beyaz değil:
// işaretler okunsun diye orta tonda), öbür yanda gece mermeri (derin mavi); ikisi de damarlı, büyük levhalar halinde.
// Aradaki sınır dalgalı, ince altın şerit. Merkez sade.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

// Adım 17 düzeltme: gündüz yanı sıcak fildişi-bal mermer (gri değil), damarlar sıcak kahve
uniform vec3 day_a : source_color = vec3(0.6, 0.55, 0.45);
uniform vec3 day_b : source_color = vec3(0.67, 0.61, 0.5);
uniform vec3 night_a : source_color = vec3(0.12, 0.15, 0.3);
uniform vec3 night_b : source_color = vec3(0.16, 0.19, 0.36);
uniform vec3 gold : source_color = vec3(0.82, 0.62, 0.28);
uniform float arena_r = 11.0;
uniform float split_rot = 0.0;
uniform float day_k = 1.0;   // boss odasında gündüz yarısı bir kademe koyu (açık zırhlı ikizler ayrılsın)

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float met) {
	float r = length(p);
	float cs = cos(split_rot); float sn = sin(split_rot);
	vec2 q = vec2(cs * p.x - sn * p.y, sn * p.x + cs * p.y);
	float s = q.x + sin(q.y * 0.55) * 0.9;     // dalgalı sınır
	float side = smoothstep(-0.02, 0.02, s);
	// büyük mermer levhalar (kare ızgara, hafif kaymış)
	vec2 g = fract(q * 0.42) - 0.5;
	float seam = 1.0 - smoothstep(0.47, 0.49, max(abs(g.x), abs(g.y)));
	vec2 id = floor(q * 0.42);
	// damarlar: kıvrımlı ince çizgiler
	float vv = fbm(p * 0.5 + vec2(fbm(p * 0.2 + id), fbm(p * 0.2 - id)) * 2.5);
	float vein = 1.0 - smoothstep(0.0, 0.03, abs(vv - 0.5));
	float vein2 = 1.0 - smoothstep(0.0, 0.015, abs(fbm(p * 1.3 + 7.0) - 0.5));
	vec3 dc = mix(day_a, day_b, h21(id)) * (0.94 + 0.08 * fbm(p * 3.0)) * day_k;
	vec3 nc = mix(night_a, night_b, h21(id + 3.0)) * (0.92 + 0.1 * fbm(p * 3.0));
	dc = mix(dc, vec3(0.5, 0.4, 0.28) * day_k, max(vein, vein2 * 0.5) * 0.55);   // gündüz: sıcak kahve damar
	nc = mix(nc, vec3(0.42, 0.5, 0.78), max(vein, vein2 * 0.5) * 0.25);  // gece: soluk mavi damar
	vec3 c = mix(nc, dc, side);
	c *= mix(0.78, 1.0, seam);
	// altın sınır şeridi
	float b = 1.0 - smoothstep(0.06, 0.1, abs(s));
	b *= 1.0 - smoothstep(arena_r - 0.3, arena_r, r);
	c = mix(c, gold, b);
	met = b;
	c *= 1.0 - 0.22 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return seam * 0.04 + b * 0.03;
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 c; float met;
	vec2 p = wpos.xz;
	float h0 = height(p, c, met);
	vec3 P = wpos + vec3(0.0, h0 * 0.4, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	METALLIC = met * 0.8;
	ROUGHNESS = mix(0.4, 0.3, met);
	SPECULAR = 0.55;
}
