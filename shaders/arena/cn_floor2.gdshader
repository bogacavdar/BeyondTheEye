// AY KIYISI ZEMİNİ v2 (Adım 15 grup 3): ıslak koyu bazalt levhalar ve sıcak kum. İç 5,8 m sade (düz, ılık kum);
// dışa doğru bazalt kayalar kumdan çıkar, aralarında gelgit gölcükleri (ıslak, parlak, lacivert), kenarda köpüklü
// kıyı çizgisi (yavaş soluyan), gümüş midye ve inci benekleri. Renk: gümüş, lacivert, sıcak kum (Balık'tan ayrı).
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 sand_a : source_color = vec3(0.3, 0.27, 0.23);
uniform vec3 sand_b : source_color = vec3(0.35, 0.31, 0.26);
uniform vec3 basalt : source_color = vec3(0.12, 0.13, 0.16);
uniform vec3 pool_c : source_color = vec3(0.05, 0.08, 0.16);
uniform vec3 foam_c : source_color = vec3(0.85, 0.88, 0.92);
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float wet) {
	float r = length(p);
	vec2 w = vec2(fbm(p * 0.14 + 3.1), fbm(p * 0.14 + 8.4));
	// kum: rüzgâr dalgacıkları
	float rip = 0.5 + 0.5 * sin(dot(p, vec2(0.9, 2.1)) * 2.2 + fbm(p * 0.6) * 6.0);
	vec3 c = mix(sand_a, sand_b, fbm(p * 0.5 + w)) * (0.95 + 0.06 * rip);
	// bazalt adaları: kenara doğru artar, iç 5,8 m'de yok
	vec4 v = vor(p * 0.5 + w * 0.6);
	float out_k = smoothstep(5.8, 8.5, r);
	float isl = smoothstep(0.5, 0.62, fbm(p * 0.22 + w * 1.4 + 2.0) + 0.25 * out_k) * out_k;
	float plate = smoothstep(0.03, 0.1, v.y);
	vec3 b = basalt * (0.8 + 0.4 * h21(v.zw)) * (0.9 + 0.2 * fbm(p * 2.0));
	b = mix(b * 0.5, b, plate);
	c = mix(c, b, isl);
	// ıslak kum (bazalt çevresi koyulaşır)
	float damp = smoothstep(0.35, 0.6, fbm(p * 0.22 + w * 1.4 + 2.0) + 0.25 * out_k) * out_k;
	c *= 1.0 - 0.3 * damp * (1.0 - isl);
	// gelgit gölcükleri: bazalt içinde çukurlar
	float pool = smoothstep(0.6, 0.66, fbm(p * 0.45 + 13.0)) * isl * step(6.5, r);
	c = mix(c, pool_c * (0.85 + 0.3 * fbm(p * 2.5)), pool);
	wet = max(pool, damp * 0.6 + isl * 0.4);
	// midye ve inci benekleri
	vec4 k = vor(p * 2.4);
	float sh = step(0.93, h21(k.zw)) * smoothstep(0.1, 0.03, k.x) * out_k * (1.0 - pool);
	c = mix(c, vec3(0.75, 0.76, 0.8), sh * 0.8);
	// kıyı köpüğü: kenara yakın, yavaş nefes alan çizgi
	float fl = arena_r - 1.0 + 0.35 * sin(TIME * 0.6 + fbm(p * 0.4) * 4.0) + 0.3 * fbm(p * 0.8);
	float foam = (1.0 - smoothstep(0.0, 0.35, abs(r - fl))) * (0.6 + 0.4 * fbm(p * 3.0 + TIME * 0.2));
	foam *= smoothstep(0.35, 0.6, fbm(p * 0.25 + vec2(TIME * 0.05, 0.0)));   // kesik kesik köpük
	c = mix(c, foam_c, foam * 0.5);
	wet = max(wet, foam * 0.5 + smoothstep(fl - 0.2, fl + 0.6, r) * 0.6);
	float h = isl * plate * 0.32 - pool * 0.12 + rip * 0.03 * (1.0 - isl);
	c *= 1.0 - 0.3 * smoothstep(arena_r - 0.8, arena_r + 0.4, r);
	col = c;
	return h;
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 c; float wet;
	vec2 p = wpos.xz;
	float h0 = height(p, c, wet);
	vec3 P = wpos + vec3(0.0, h0 * 0.3, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	vec3 nv = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	NORMAL = normalize(mix(nv, normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz), wet * 0.6));
	ALBEDO = c;
	ROUGHNESS = mix(0.85, 0.12, wet);
	SPECULAR = mix(0.4, 0.8, wet);
}
