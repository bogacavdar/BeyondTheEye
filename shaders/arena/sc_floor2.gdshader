// ZEHİR DERİNLİKLERİ ZEMİNİ v2 (Adım 15 grup 2): çatlak obsidyen. Yontuk, camsı koyu mor-siyah plakalar (voronoi),
// aralarında soluk mor ışıyan ince çatlaklar; kül/toz adaları (mat gri-mor), gömülü kristal kırıntıları.
// Yeşil yok: zehir gölcükleri ve Akrep boss'u zeminden ayrılsın. Merkez 5 m sade, çatlak ışığı merkezde söner.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 obs_a : source_color = vec3(0.1, 0.09, 0.11);
uniform vec3 obs_b : source_color = vec3(0.17, 0.155, 0.19);
uniform vec3 ash : source_color = vec3(0.3, 0.27, 0.33);
uniform vec3 vein : source_color = vec3(0.65, 0.4, 1.0);
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float em, out float ro) {
	float r = length(p);
	vec2 w = vec2(fbm(p * 0.15 + 2.3), fbm(p * 0.15 + 7.7));
	vec4 v = vor(p * 0.55 + w * 0.5);
	float plate = smoothstep(0.02, 0.09, v.y);
	vec3 c = mix(obs_a, obs_b, h21(v.zw)) * (0.85 + 0.3 * fbm(p * 2.5 + v.zw));
	// konkoidal kırık parıltısı: plaka içinde kıvrık açık bantlar
	float conch = smoothstep(0.5, 0.7, fbm(p * 1.1 + v.zw * 3.0));
	c += vec3(0.03, 0.025, 0.04) * conch * plate;
	float crack = 1.0 - smoothstep(0.0, 0.035, v.y);
	float fine = 1.0 - smoothstep(0.0, 0.02, abs(fbm(p * 2.2 + v.zw * 2.0) - 0.5));
	fine *= step(0.55, h21(v.zw + 4.0)) * plate;
	c = mix(c, vec3(0.03, 0.02, 0.05), max(crack, fine * 0.7));
	float calm = smoothstep(3.0, 6.0, r);
	em = (crack * 0.8 + fine * 0.35) * (0.25 + 0.75 * smoothstep(0.45, 0.7, fbm(p * 0.35 + 5.0))) * calm;
	// kül adaları: mat, açık; plakaların üstüne savrulmuş
	float a = smoothstep(0.58, 0.7, fbm(p * 0.22 + w * 1.3 + 11.0));
	c = mix(c, ash * (0.75 + 0.4 * fbm(p * 4.0)), a * 0.85);
	em *= 1.0 - a;
	// kristal kırıntıları
	vec4 k = vor(p * 3.5);
	float sh = step(0.93, h21(k.zw)) * smoothstep(0.08, 0.02, k.x) * calm;
	c = mix(c, vec3(0.55, 0.4, 0.85), sh);
	em += sh * 0.4;
	ro = mix(0.28, 0.9, max(a, crack));
	float h = plate * (0.3 + 0.15 * h21(v.zw)) - a * 0.05;
	// orta bölüm bir kademe açık (kül-gri): koyu Akrep boss'u ve koyu düşmanlar üstünde seçilsin; kenara doğru koyulaşır
	c = mix(c * 1.55 + vec3(0.03, 0.025, 0.035), c, smoothstep(5.0, 9.5, r));
	c *= 1.0 - 0.35 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return h;
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 c; float em; float ro;
	vec2 p = wpos.xz;
	float h0 = height(p, c, em, ro);
	vec3 P = wpos + vec3(0.0, h0 * 0.3, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = ro;
	SPECULAR = 0.6;
	EMISSION = vein * em * 0.9;
}
