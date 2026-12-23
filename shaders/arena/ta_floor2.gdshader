// BOĞA ZEMİNİ v2 (arena grup 4): sıcak ve koyu çim (zeytin-okra), yer yer toprak ve eski taş yol.
// Yol: arenayı çapraz geçen iki şerit ve merkezde yuvarlak taş döşeme; taşlar aşınmış, aralarından çim çıkar.
// Çim düşmanların yeşilinden sıcak ve koyu; kırmızı/altın işaret çim üstünde de taşta da ayrılsın.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

// Adım 17 düzeltme: orta tonlar ~%25 açık, zeytin/çimen yeşili geri geldi; toprak yalnız patika çevresinde;
// merkezde çiçek ve taç yaprakları (bahar, bereket).
uniform vec3 grass_a : source_color = vec3(0.17, 0.22, 0.08);
uniform vec3 grass_b : source_color = vec3(0.24, 0.29, 0.1);
uniform vec3 soil : source_color = vec3(0.26, 0.19, 0.12);
uniform vec3 stone_a : source_color = vec3(0.27, 0.25, 0.21);
uniform vec3 stone_b : source_color = vec3(0.32, 0.3, 0.25);
uniform float arena_r = 11.0;
uniform float road_rot = 0.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col) {
	float r = length(p);
	vec2 w = vec2(fbm(p * 0.15 + 2.0), fbm(p * 0.15 + 7.0));
	// çim: geniş sıcak/koyu lekeler, ince ot dokusu
	vec3 c = mix(grass_a, grass_b, smoothstep(0.3, 0.75, fbm(p * 0.22 + w)));
	c *= 0.86 + 0.22 * fbm(p * 7.0 + w * 3.0);
	// eski taş yol: döndürülmüş eksenlerde iki şerit + merkez döşeme
	float cs = cos(road_rot); float sn = sin(road_rot);
	vec2 q = vec2(cs * p.x - sn * p.y, sn * p.x + cs * p.y);
	float wob = (fbm(q * 0.3 + 4.0) - 0.5) * 1.2;
	// toprak: yalnız patikanın çevresinde (yolun iki yanı ve merkez döşemenin kenarı)
	float near = max(1.0 - smoothstep(0.9, 2.1, abs(q.x + wob)), 1.0 - smoothstep(0.8, 1.9, abs(q.y - wob * 0.7)));
	near = max(near, 1.0 - smoothstep(2.8, 3.8, r));
	float so = smoothstep(0.42, 0.62, fbm(p * 0.5 + 21.0 + w)) * near;
	c = mix(c, soil * (0.9 + 0.25 * fbm(p * 4.0)), so * 0.8);
	float road = max(1.0 - smoothstep(0.75, 0.95, abs(q.x + wob)), 1.0 - smoothstep(0.6, 0.8, abs(q.y - wob * 0.7)));
	road = max(road, 1.0 - smoothstep(2.6, 2.9, r));
	road *= 1.0 - smoothstep(arena_r - 1.6, arena_r - 0.6, r);
	vec4 v = vor(p * 1.7 + w * 0.5);
	float gap = smoothstep(0.03, 0.09, v.y);
	float lost = step(0.72, h21(v.zw + 5.0)) + smoothstep(0.62, 0.72, fbm(p * 0.6 + 3.0));   // eksik taşlar, çime gömülmüş
	float st = road * gap * (1.0 - clamp(lost, 0.0, 1.0));
	vec3 sc = mix(stone_a, stone_b, h21(v.zw)) * (0.9 + 0.12 * fbm(p * 5.0 + v.zw));
	c = mix(c, sc, st);
	c = mix(c, c * 0.8, road * (1.0 - gap));   // derzde koyu çim
	// çiçekler (çimde) ve taç yaprakları (taşta da): merkez çevresinde yoğun, kenara doğru seyrek
	// öbek öbek: fbm lekelerinin içinde çiçek kümeleri; her öbek tek renk (pembe, sarı, beyaz)
	float fz = 1.0 - smoothstep(3.5, 10.0, r) * 0.7;
	float patch_ = smoothstep(0.5, 0.62, fbm(p * 0.35 + 13.0)) * fz;
	float pc = h21(floor(p * 0.25) + 3.0);
	vec3 fcol = pc > 0.66 ? vec3(0.98, 0.93, 0.82) : (pc > 0.33 ? vec3(0.98, 0.78, 0.25) : vec3(0.93, 0.5, 0.66));
	vec4 fv = vor(p * 2.4 + 40.0);
	float head = 1.0 - smoothstep(0.1, 0.17, fv.x);
	float ctr = 1.0 - smoothstep(0.03, 0.06, fv.x);
	float fl = head * step(0.35, h21(fv.zw + 9.0)) * patch_ * (1.0 - st);
	c = mix(c, mix(fcol, vec3(0.95, 0.75, 0.2), ctr), fl * 0.92);
	// rüzgârla taşa ve çime dağılmış pembe taç yaprakları
	vec4 pv = vor(p * 1.9 + 77.0);
	float pet = (1.0 - smoothstep(0.05, 0.09, pv.x)) * step(0.8, h21(pv.zw)) * fz;
	c = mix(c, vec3(0.95, 0.66, 0.74), pet * 0.8);
	c *= 1.0 - 0.22 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return st * 0.12 + fbm(p * 2.0) * 0.03;
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 c;
	vec2 p = wpos.xz;
	float h0 = height(p, c);
	vec3 P = wpos + vec3(0.0, h0 * 0.4, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = 0.88;
	SPECULAR = 0.3;
}
