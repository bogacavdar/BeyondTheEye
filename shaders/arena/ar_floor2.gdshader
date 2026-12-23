// KOÇ ZEMİNİ v2 (arena grup 4): soğuk koyu gri bazalt. İri altıgenimsi bazalt plakalar (voronoi), aralarında ince koyu derz,
// yüzeyde hafif pürüz ve aşınma. Lav yalnız kenara yakın çatlaklarda (r > 7) ve ince; merkez sade. Isı (heat) yalnız
// çatlak ışığını büyütür (boss 1,35, dinlenme 0,55). Sıcak renkli düşmanlar ve kırmızı işaret soğuk griden ayrılsın.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 bas_a : source_color = vec3(0.105, 0.115, 0.155);
uniform vec3 bas_b : source_color = vec3(0.14, 0.15, 0.19);
uniform vec3 joint : source_color = vec3(0.08, 0.08, 0.09);
uniform vec3 lava : source_color = vec3(1.0, 0.36, 0.08);
uniform float heat = 1.0;
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float hot) {
	float r = length(p);
	vec4 v = vor(p * 0.62 + vec2(fbm(p * 0.2), fbm(p * 0.2 + 5.0)) * 0.35);
	float t = smoothstep(0.03, 0.1, v.y);
	vec3 c = mix(bas_a, bas_b, h21(v.zw)) * (0.92 + 0.1 * fbm(p * 2.4 + v.zw * 7.0));
	c *= 0.93 + 0.1 * fbm(p * 0.25 + 3.0);
	// plaka yüzünde ince gözenek ve soğuma çizgileri
	c *= 1.0 - 0.08 * smoothstep(0.6, 0.75, fbm(p * 6.0 + v.zw));
	// Adım 17 düzeltme: plakaların kenarı açık, ortası hafif kubbe: taşın hacmi okunsun; merkez bir kademe açık
	c *= 1.0 + 0.22 * (smoothstep(0.03, 0.07, v.y) - smoothstep(0.07, 0.2, v.y));
	c *= 1.0 + 0.32 * (1.0 - smoothstep(2.5, 8.0, r));
	c = mix(joint, c, t);
	// lav: yalnız dış halkada, bazı derzlerde, dalgalı
	float edge = smoothstep(7.0, 9.5, r) * (1.0 - smoothstep(arena_r + 0.1, arena_r + 0.4, r));
	float pick = step(0.7, h21(v.zw + 2.0)) * smoothstep(0.35, 0.6, fbm(p * 0.4 + 11.0));
	float crack = (1.0 - smoothstep(0.0, 0.035, v.y)) * edge * pick;
	float pulse = 0.85 + 0.15 * sin(TIME * 1.3 + r * 0.7);
	hot = crack * heat * pulse;
	c = mix(c, lava * 0.35, crack);
	c *= mix(1.0, 0.9, smoothstep(1.1, 1.3, heat));   // boss odası: zemin bir kademe koyu (işaretler parlak kalsın)
	// kenar şeridi: koyu, hafif sıcak
	c *= 1.0 - 0.3 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return t * 0.16 + smoothstep(0.08, 0.45, v.y) * 0.1;
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 c; float hot;
	vec2 p = wpos.xz;
	float h0 = height(p, c, hot);
	vec3 P = wpos + vec3(0.0, h0 * 0.75, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	EMISSION = lava * hot * 2.2;
	ROUGHNESS = 0.78;
	SPECULAR = 0.35;
}
