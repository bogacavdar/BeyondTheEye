// FIRTINA GÖZLEMEVİ ZEMİNİ v2 (Adım 15 grup 2): mat astronomik taş döşeme. Halka halka dizili büyük levhalar (kutupsal
// derz: eş merkezli bantlar, ışınsal kesikler), iki taş cinsi (açık gri kireçtaşı, koyu bazalt adaları), pirinç kakma
// derece halkası ve işaret çizgileri. Şimşek damarları (dallanan çatlaklar) yalnız tehlike anında yanar: charge 0-1,
// arena_aquarius.gd yıldırım uyarısı başlayınca yükseltir. Merkez 4 m sade.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 lime : source_color = vec3(0.17, 0.19, 0.26);
uniform vec3 basalt : source_color = vec3(0.09, 0.1, 0.15);
uniform vec3 brass : source_color = vec3(0.72, 0.56, 0.3);
uniform vec3 bolt : source_color = vec3(0.6, 0.88, 1.0);
uniform float charge = 0.0;
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float em, out float met) {
	float r = length(p);
	float th = atan(p.y, p.x);
	// kutupsal levhalar: bant genişliği 2,2 m, her bantta farklı sayıda ışınsal kesik
	float band = floor(r / 2.2);
	float fr = fract(r / 2.2);
	float nseg = 6.0 + band * 5.0;
	float sa = (th / 6.28318 + 0.5) * nseg + h21(vec2(band, 3.0)) * 3.0;
	float seg = floor(sa);
	float fs = fract(sa);
	vec2 id = vec2(band, seg);
	float jr = min(fr, 1.0 - fr) * 2.2;
	float js = min(fs, 1.0 - fs) * (6.28318 * max(r, 0.5) / nseg);
	float jd = min(jr, js);
	float slab = smoothstep(0.03, 0.08, jd + (fbm(p * 3.0) - 0.5) * 0.03);
	if (r < 2.2) { slab = smoothstep(0.03, 0.08, 2.2 - r); id = vec2(0.0); }
	vec3 c = lime * (0.88 + 0.22 * h21(id)) * (0.9 + 0.18 * fbm(p * 1.8 + id * 5.0));
	float isl = step(0.72, h21(id + 9.0)) * step(4.0, r);
	c = mix(c, basalt * (0.9 + 0.25 * fbm(p * 3.0)), isl);
	// aşınma ve leke
	c *= 1.0 - 0.18 * smoothstep(0.55, 0.8, fbm(p * 0.6 + 3.0));
	c = mix(c * 0.45, c, slab);
	// pirinç kakma: r 7,6'da derece halkası + 12 işaret çizgisi
	float ring = 1.0 - smoothstep(0.05, 0.1, abs(r - 7.6));
	float tick = (1.0 - smoothstep(0.03, 0.06, abs(fract(th / 6.28318 * 72.0) - 0.5) * 6.28318 * r / 72.0)) * step(abs(r - 7.95), 0.3);
	float spoke = (1.0 - smoothstep(0.03, 0.07, abs(fract(th / 6.28318 * 12.0 + 0.5) - 0.5) * 6.28318 * r / 12.0)) * step(7.6, r) * step(r, 10.4);
	float inl = max(ring, max(tick, spoke * 0.8));
	c = mix(c, brass * (0.85 + 0.3 * fbm(p * 6.0)), inl);
	met = inl;
	// şimşek damarları: dallanan çatlaklar; yalnız charge ile yanar
	vec4 v = vor(p * 0.4 + vec2(fbm(p * 0.5), fbm(p * 0.5 + 3.0)) * 0.8);
	float vein = (1.0 - smoothstep(0.0, 0.025, v.y)) * step(0.35, h21(v.zw)) * step(4.0, r);
	float twig = (1.0 - smoothstep(0.0, 0.018, abs(fbm(p * 1.6 + v.zw) - 0.5))) * step(0.6, h21(v.zw + 2.0)) * step(4.0, r);
	float vv = max(vein, twig * 0.7);
	c = mix(c, c * 0.55, vv * 0.7);
	em = vv * charge;
	float h = slab * (0.25 + 0.1 * h21(id + 1.0)) - vv * 0.04 - inl * 0.02;
	c *= 1.0 - 0.3 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	return h;
}

void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 c; float em; float met;
	vec2 p = wpos.xz;
	float h0 = height(p, c, em, met);
	vec3 P = wpos + vec3(0.0, h0 * 0.3, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = mix(0.92, 0.38, met);
	METALLIC = met * 0.8;
	EMISSION = bolt * em * 3.0 * (0.6 + 0.4 * sin(TIME * 40.0 + wpos.x * 3.0 + wpos.z * 2.0));
}
