// GÜNEŞ SARAYI ZEMİNİ v2 (Adım 15 grup 3): nötr, düşük kontrastlı, eskitilmiş mermer mozaik (küçük taşlar,
// koyu serin gri, aşınmış yerlerde hafif koyu), güneş ışınları yalnız ince altın kakma çizgiler (merkezden 12 ışın, ince
// halka). Kırmızı ve altın saldırı işaretleri zeminden ayrılsın diye zemin doygunluğu düşük, kakma çok ince.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 tess_a : source_color = vec3(0.19, 0.2, 0.25);
uniform vec3 tess_b : source_color = vec3(0.23, 0.24, 0.29);
uniform vec3 grout : source_color = vec3(0.11, 0.11, 0.14);
uniform vec3 gold : source_color = vec3(0.82, 0.62, 0.3);
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float met) {
	float r = length(p);
	float a = atan(p.y, p.x);
	// mozaik: küçük düzensiz taşlar (voronoi), halkalar halinde hafif yön
	vec4 v = vor(p * 3.2 + vec2(fbm(p * 0.3), fbm(p * 0.3 + 4.0)) * 0.6);
	float t = smoothstep(0.02, 0.09, v.y);
	vec3 c = mix(tess_a, tess_b, h21(v.zw)) * (0.93 + 0.1 * h21(v.zw + 3.0));
	// geniş aşınma ve leke (eskitme)
	float wear = fbm(p * 0.18 + 2.0);
	c *= 0.9 + 0.14 * wear;
	c = mix(c, c * vec3(0.92, 0.88, 0.82), smoothstep(0.55, 0.75, fbm(p * 0.35 + 9.0)) * 0.6);
	// eksik taşlar (kenara doğru)
	float miss = step(0.965, h21(v.zw + 11.0)) * smoothstep(4.0, 8.0, r);
	c = mix(mix(grout, c, t), grout * 0.8, miss);
	// güneş ışınları: ince altın kakma, merkezde sönük başlar
	float ray = abs(fract(a / 6.28318 * 12.0 + 0.5) - 0.5) * 6.28318 / 12.0 * r;
	float rays = (1.0 - smoothstep(0.03, 0.06, ray)) * smoothstep(2.4, 3.2, r) * (1.0 - smoothstep(arena_r - 0.6, arena_r - 0.2, r));
	float ring = (1.0 - smoothstep(0.025, 0.05, abs(r - 2.3))) + (1.0 - smoothstep(0.03, 0.06, abs(r - (arena_r - 0.4))));
	float g = clamp(max(rays, ring), 0.0, 1.0);
	// 16 düzeltme: kakma işaretin altından sönük (yarı karışım, mat)
	c = mix(c, gold * (0.6 + 0.2 * fbm(p * 5.0)), g * 0.5);
	met = g * 0.45;
	float h = t * 0.12 - miss * 0.08 + g * 0.02;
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
	ROUGHNESS = mix(0.6, 0.3, met);
	SPECULAR = 0.5;
}
