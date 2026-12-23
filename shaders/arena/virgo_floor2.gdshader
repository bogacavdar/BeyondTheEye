// SESSİZ HASAT ZEMİNİ v2 (Adım 15): aynı 2 m hücreli dama düzeni (dama saldırısının ipucu korunur), ama
// yosunlu taş döşeme: her levha biraz farklı ton ve yükseklikte, yontuk kenarlı, çatlaklı; derzlerde yosun ve toprak.
// Dama ayrımı koyu/açık taş farkıyla okunur. Merkez dairesi ince oyma taş halka.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 tile_a : source_color = vec3(0.15, 0.19, 0.17);
uniform vec3 tile_b : source_color = vec3(0.21, 0.26, 0.24);
uniform vec3 moss : source_color = vec3(0.16, 0.26, 0.12);
uniform vec3 grout : source_color = vec3(0.08, 0.1, 0.08);
uniform vec3 gold : source_color = vec3(0.55, 0.8, 0.74);   // oyma halka: soluk deniz yeşili (altın parry işaretiyle karışmasın)
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float em) {
	float r = length(p);
	vec2 cell = floor(p / 2.0);
	vec2 f = fract(p / 2.0);
	float chk = mod(cell.x + cell.y, 2.0);
	// yontuk kenar: hücre sınırına gürültü
	float e = 0.06 + 0.05 * fbm(p * 2.2 + cell * 7.0);
	float gd = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
	float tile = smoothstep(e * 0.45, e, gd);
	vec3 c = mix(tile_a, tile_b, chk);
	c *= 0.86 + 0.22 * h21(cell) + 0.18 * (fbm(p * 1.3 + cell * 3.0) - 0.5);
	// taş damarı ve çatlak
	c *= 0.92 + 0.12 * fbm(vec2(p.x * 3.0, p.y * 0.8) + cell);
	float cr = (1.0 - smoothstep(0.0, 0.03, abs(fbm(p * 1.5 + cell * 5.0) - 0.5))) * step(0.55, h21(cell + 7.0));
	c = mix(c, c * 0.45, cr * 0.8);
	// aşınma: kenarlara yakın açık, ortası koyu cila
	c *= 1.0 + 0.12 * (1.0 - smoothstep(0.08, 0.3, gd));
	// yosun: derzden levhaya taşan
	float mz = smoothstep(0.55, 0.75, fbm(p * 0.8 + 2.0)) * (1.0 - smoothstep(0.0, 0.22, gd));
	vec3 gc = mix(grout, moss * (0.8 + 0.4 * fbm(p * 6.0)), smoothstep(0.4, 0.6, fbm(p * 2.0)));
	c = mix(gc, c, tile);
	c = mix(c, moss * (0.85 + 0.3 * fbm(p * 5.0)), mz * 0.75);
	float h = tile * (0.2 + 0.08 * h21(cell + 1.0)) - cr * 0.05;
	// kırık/çökük/yosunlu levhalar: hücrelerin ~%17'si (merkez 4 m sade); hücre düzeni ve dama ayrımı aynı
	float brk = step(h21(cell + 31.0), 0.17) * step(4.0, r);
	float kind = h21(cell + 47.0);
	if (brk > 0.5) {
		if (kind < 0.36) {
			// kırık: levhanın içinde çatlak ağı, parçalar arası koyu derz
			vec4 vv = vor(p * 1.7 + cell * 5.0);
			float crk = 1.0 - smoothstep(0.0, 0.06, vv.y);
			c = mix(c, grout * 0.9, crk * 0.9);
			c *= 0.9 + 0.2 * h21(vv.zw);
			h -= crk * 0.08 * tile;
		} else if (kind < 0.68) {
			// çökük: levha aşağıda, kenarı gölgeli
			c *= mix(0.55, 0.82, smoothstep(0.0, 0.3, gd));
			h -= 0.14 * tile;
		} else {
			// yosun basmış: levhanın çoğu yosun, arası toprak
			float mv = smoothstep(0.3, 0.6, fbm(p * 2.6 + cell * 9.0));
			c = mix(c, moss * (0.85 + 0.45 * fbm(p * 6.0)), mv * 0.9);
			h += mv * 0.03;
		}
	}
	// merkez dairesi: oyma taş halka (hafif altın)
	float ring = 1.0 - smoothstep(0.04, 0.09, abs(r - 3.0));
	c = mix(c, gold * 0.45, ring * 0.6);
	em = ring * 0.08;
	// merkez 7 m: koyu ve az doygun (kırmızı/altın uyarılar öne çıksın)
	float calm = 1.0 - smoothstep(4.0, 7.5, r);
	c = mix(c, vec3(dot(c, vec3(0.33))), calm * 0.35) * (1.0 - 0.3 * calm);
	c *= 1.0 - 0.3 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return h;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 c; vec3 c2; float em; float e2;
	vec2 p = wpos.xz;
	float h0 = height(p, c, em);
	vec3 P = wpos + vec3(0.0, h0 * 0.375, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	EMISSION = gold * em;
	ROUGHNESS = 0.7;
}
