// ŞAFAK TERAZİSİ ZEMİNİ v2 (Adım 15 grup 3): satranç tahtası yok. İri, düşük kontrastlı, damarlı mermer levhalar
// (koyu arduvaz-yeşim tonları: kırmızı/altın işaretler öne çıksın), ince derzler; arenayı ikiye bölen altın kakma DENGE ÇİZGİSİ (kameraya göre
// sol/sağ yarı; Terazi'nin yarı arena saldırısının ipucu) ve uçlarında küçük altın üçgen, ince altın çevre halkası.
// Merkez sade: damarlar merkezde söner.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 marble_a : source_color = vec3(0.25, 0.28, 0.3);
uniform vec3 marble_b : source_color = vec3(0.29, 0.32, 0.34);
uniform vec3 marble_c : source_color = vec3(0.23, 0.3, 0.28);
uniform vec3 vein_c : source_color = vec3(0.44, 0.47, 0.48);
uniform vec3 gold : source_color = vec3(0.85, 0.64, 0.3);
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float met) {
	float r = length(p);
	vec2 w = vec2(fbm(p * 0.1 + 1.7), fbm(p * 0.1 + 6.1));
	vec4 v = vor(p * 0.26 + w * 0.5);                // iri levhalar (~4 m)
	float slab = smoothstep(0.015, 0.05, v.y);
	float id = h21(v.zw);
	vec3 c = id < 0.45 ? marble_a : (id < 0.85 ? marble_b : marble_c);
	c *= 0.95 + 0.08 * fbm(p * 0.8 + v.zw * 3.0);
	// damarlar: levha başına yönlü, ince, kenara doğru belirgin
	vec2 q = p + v.zw * 9.0;
	float vn1 = 1.0 - smoothstep(0.0, 0.025, abs(fbm(q * vec2(0.5, 1.3) + w * 2.0) - 0.5));
	float vn2 = 1.0 - smoothstep(0.0, 0.012, abs(fbm(q * 1.7 + 4.0) - 0.5));
	float calm = smoothstep(2.5, 6.0, r);
	c = mix(c, vein_c, (vn1 * 0.35 + vn2 * 0.2) * calm);
	c = mix(c * 0.8, c, slab);
	met = 0.0;
	// denge çizgisi: kamera ekseni boyunca (arka yön) uzanan altın kakma; sol ve sağ yarıyı ayırır
	vec2 ax = normalize(vec2(-1.0, -1.0));
	vec2 nrm = vec2(-ax.y, ax.x);
	float dl = abs(dot(p, nrm));
	float line = (1.0 - smoothstep(0.07, 0.11, dl)) * smoothstep(1.6, 2.2, r) * (1.0 - smoothstep(arena_r - 0.4, arena_r, r));
	float line2 = (1.0 - smoothstep(0.02, 0.04, abs(dl - 0.24))) * smoothstep(2.2, 2.6, r) * (1.0 - smoothstep(arena_r - 0.8, arena_r - 0.4, r));
	// uçlarda küçük üçgen (dayanak)
	float along = abs(dot(p, ax));
	float tri = step(arena_r - 1.6, along) * step(along, arena_r - 0.5) * step(dl, (along - (arena_r - 1.6)) * 0.45);
	float ring = 1.0 - smoothstep(0.03, 0.06, abs(r - (arena_r - 0.35)));
	float g = max(max(line, line2 * 0.8), max(tri, ring));
	c = mix(c, gold * (0.9 + 0.2 * fbm(p * 6.0)), g);
	met = g;
	float h = slab * (0.25 + 0.06 * id) + g * 0.03;
	c *= 1.0 - 0.25 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return h;
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 c; float met;
	vec2 p = wpos.xz;
	float h0 = height(p, c, met);
	vec3 P = wpos + vec3(0.0, h0 * 0.3, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	METALLIC = met * 0.8;
	ROUGHNESS = mix(0.35, 0.3, met);
	SPECULAR = 0.55;
}
