// KENTAUR BOZKIRI ZEMİNİ v2 (Adım 15): kuru, kısa bozkır otu; çiğnenmiş toprak yol halkası; aralarda aşınmış
// yassı taşlar (derzleri koyu, kenarları yontuk); hafif kabartma. Merkez (5 m) sakin, kırmızı ve mor uyarılar için
// zemin orta-koyu ve az doygun tutuldu.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 grass_a : source_color = vec3(0.25, 0.28, 0.2);
uniform vec3 grass_b : source_color = vec3(0.33, 0.35, 0.24);
uniform vec3 dirt : source_color = vec3(0.27, 0.24, 0.2);
uniform vec3 stone : source_color = vec3(0.38, 0.37, 0.35);
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col) {
	float r = length(p);
	vec2 w = vec2(fbm(p * 0.12 + 3.1), fbm(p * 0.12 + 8.3));
	float n = fbm(p * 0.22 + w * 1.4);
	float fine = fbm(p * vec2(2.2, 0.7) + w * 2.0);   // rüzgâra yatmış ot lifi
	vec3 c = mix(grass_a, grass_b, smoothstep(0.35, 0.68, n));
	c *= 0.86 + 0.24 * fine;
	// kuru ot öbekleri (koyu sarı)
	c = mix(c, vec3(0.52, 0.47, 0.32), smoothstep(0.66, 0.78, fbm(p * 0.9 + 4.0)) * 0.45);
	// toprak yol: r ~ 8 çevresinde dalgalı halka + birkaç çiğnenmiş leke
	float path = 1.0 - smoothstep(0.6, 1.4, abs(r - 8.2 - (fbm(p * 0.15) - 0.5) * 2.5));
	float trod = smoothstep(0.62, 0.72, fbm(p * 0.18 + 21.0));
	float dm = max(path * 0.55, trod * 0.6) * smoothstep(0.3, 0.55, fbm(p * 1.3 + 5.0) + 0.2);
	vec3 dc = dirt * (0.8 + 0.35 * fbm(p * 3.0));
	// tekerlek / toynak izi: yol boyunca ince koyu çizgiler
	dc *= 1.0 - 0.25 * (1.0 - smoothstep(0.0, 0.08, abs(fract((r - 8.2) * 1.4) - 0.5) - 0.38)) * path;
	c = mix(c, dc, dm);
	float h = n * 0.4 + fine * 0.15 - dm * 0.12;
	// yassı taşlar (voronoi), yalnız seyrek hücrelerde
	vec4 v = vor(p * 0.75);
	float pick = step(0.91, h21(v.zw)) * (1.0 - smoothstep(4.0, 6.0, length(p)) * 0.0);
	float sti = pick * smoothstep(0.03, 0.12, v.y) * 0.85;
	vec3 sc = stone * (0.78 + 0.3 * h21(v.zw + 3.0) + 0.15 * fbm(p * 4.0));
	sc = mix(sc, sc * 0.55, 1.0 - smoothstep(0.0, 0.035, abs(fbm(p * 2.6 + v.zw) - 0.5)));   // çatlak
	c = mix(c, sc, sti);
	c *= 1.0 - pick * (1.0 - smoothstep(0.0, 0.05, v.y)) * 0.45;   // taş dibinde temas gölgesi
	h += sti * 0.25;
	// merkez sakin
	float calm = 1.0 - smoothstep(3.5, 6.0, r);
	c = mix(c, mix(grass_a, grass_b, 0.45) * 0.92, calm * 0.6);
	// kenara doğru koyulaşma (kenar şeridiyle temas)
	c *= 1.0 - 0.3 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return h;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 c; vec3 c2;
	vec2 p = wpos.xz;
	float h0 = height(p, c);
	vec3 P = wpos + vec3(0.0, h0 * 0.5249999999999999, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = 0.92;
}
