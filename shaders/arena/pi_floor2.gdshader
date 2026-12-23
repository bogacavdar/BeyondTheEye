// RÜYA DENİZİ ZEMİNİ v2 (Adım 15 grup 2): sedefli koyu taş. Dalganın yuvarladığı geniş taş yüzey (voronoi yumuşak
// levhalar), soluk turkuaz-pembe sedef parıltısı, gelgit gölcükleri (ıslak, koyu, parlak adalar),
// kabuk ve midye benekleri. Mercan rengi yalnız ufak beneklerde. Merkez 4 m sade.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 stone_a : source_color = vec3(0.06, 0.1, 0.14);
uniform vec3 stone_b : source_color = vec3(0.1, 0.15, 0.19);
uniform vec3 pool_c : source_color = vec3(0.06, 0.2, 0.24);
uniform vec3 coral : source_color = vec3(0.9, 0.45, 0.4);
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float wet, out float nac) {
	float r = length(p);
	vec2 w = vec2(fbm(p * 0.12 + 1.1), fbm(p * 0.12 + 5.3));
	vec4 v = vor(p * 0.42 + w * 0.7);
	float plate = smoothstep(0.03, 0.16, v.y);
	vec3 c = mix(stone_a, stone_b, h21(v.zw)) * (0.85 + 0.3 * fbm(p * 1.6 + v.zw));
	// dalga izi: plaka içinde ince akış çizgileri
	float flow = smoothstep(0.45, 0.5, fract(fbm(p * vec2(0.6, 1.8) + w * 2.0) * 5.0));
	c *= 0.95 + 0.08 * flow;
	nac = plate * smoothstep(0.5, 0.8, fbm(p * 0.7 + 9.0));
	// gelgit gölcükleri (merkez dışı)
	float pool = smoothstep(0.62, 0.68, fbm(p * 0.28 + w + 17.0)) * step(4.5, r);
	c = mix(c, pool_c * (0.85 + 0.3 * fbm(p * 3.0)), pool);
	wet = pool;
	// kabuk/midye benekleri, ufak mercan kırıntısı
	vec4 k = vor(p * 2.6);
	float shell = step(0.9, h21(k.zw)) * smoothstep(0.1, 0.03, k.x) * (1.0 - pool) * step(4.0, r);
	c = mix(c, vec3(0.78, 0.76, 0.72), shell * 0.8);
	float cor = step(0.975, h21(k.zw + 7.0)) * smoothstep(0.12, 0.04, k.x) * (1.0 - pool) * step(5.0, r);
	c = mix(c, coral, cor * 0.85);
	c = mix(c * 0.5, c, plate);
	float h = plate * (0.35 + 0.1 * h21(v.zw)) - pool * 0.12 + shell * 0.04;
	c *= 1.0 - 0.3 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return h;
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 c; float wet; float nac;
	vec2 p = wpos.xz;
	float h0 = height(p, c, wet, nac);
	vec3 P = wpos + vec3(0.0, h0 * 0.3, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	vec3 nv = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	NORMAL = normalize(mix(nv, normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz), wet * 0.8));
	// sedef: bakış açısına göre kayan ton (ince film)
	float fr = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	// sedef: soluk turkuaz-pembe, geniş ve yumuşak geçiş (gökkuşağı/yağ lekesi yok)
	vec3 nacre = mix(vec3(0.03, 0.06, 0.06), vec3(0.06, 0.04, 0.05), smoothstep(0.35, 0.65, fbm(p * 0.25 + 3.0)));
	ALBEDO = c + nacre * nac * (0.6 + 0.6 * fr);
	ROUGHNESS = mix(0.55, 0.12, wet);
	SPECULAR = mix(0.5, 0.8, wet);
}
