// DONMUŞ ZİRVE ZEMİNİ v2 (Adım 15): rüzgârla dalgalanmış sert kar (sastrugi), aralarda çatlak buz levhaları
// (içinde derin mavi, yüzeyde beyaz kırık çizgiler), kar altından çıkan koyu kaya; kabartma ve parıltı.
// Merkez (5 m) sakin; deniz keçileri koyu olduğu için zemin açık ama gözü yakmıyor.
shader_type spatial;
#include "res://shaders/arena/noise.gdshaderinc"

uniform vec3 snow_a : source_color = vec3(0.54, 0.56, 0.61);
uniform vec3 snow_b : source_color = vec3(0.62, 0.64, 0.68);
uniform vec3 ice : source_color = vec3(0.2, 0.38, 0.5);
uniform vec3 rockc : source_color = vec3(0.24, 0.26, 0.3);
uniform float arena_r = 11.0;

varying vec3 wpos;

float height(vec2 p, out vec3 col, out float icy) {
	float r = length(p);
	vec2 w = vec2(fbm(p * 0.1 + 1.7), fbm(p * 0.1 + 6.1));
	vec2 q = vec2(p.x * 0.7 + p.y * 0.7, -p.x * 0.7 + p.y * 0.7);
	float sas = fbm(vec2(q.x * 0.35, q.y * 1.6) + w * 2.0);       // rüzgâr dalgası
	float n = fbm(p * 0.2 + w * 1.5);
	vec3 c = mix(snow_a, snow_b, smoothstep(0.35, 0.7, sas));
	c *= 0.96 + 0.06 * fbm(p * 5.0);
	float h = sas * 0.22;
	// buz levhaları: voronoi hücreleri, kenarları kar
	vec4 v = vor(p * 0.32 + w * 0.6);
	float ic = step(0.6, h21(v.zw)) * smoothstep(0.05, 0.2, v.y) * smoothstep(0.42, 0.55, n);
	vec3 icec = mix(ice * 0.8, ice * 1.5, fbm(p * 1.2 + v.zw));
	float cr = 1.0 - smoothstep(0.0, 0.022, abs(fbm(p * 1.9 + v.zw * 3.0) - 0.5));
	float cr2 = 1.0 - smoothstep(0.0, 0.02, abs(vn(p * 3.5 + v.zw) - 0.5));
	icec = mix(icec, vec3(0.82, 0.93, 1.0), max(cr, cr2 * 0.6) * 0.75);
	c = mix(c, icec, ic);
	h -= ic * 0.15;
	// kar altından çıkan kaya
	float rk = smoothstep(0.7, 0.76, fbm(p * 0.45 + 13.0)) * (1.0 - ic);
	c = mix(c, rockc * (0.8 + 0.4 * fbm(p * 3.0)), rk * 0.85);
	h += rk * 0.3;
	float calm = 1.0 - smoothstep(3.5, 6.0, r);
	c = mix(c, snow_a * 0.92, calm * 0.5);
	c *= 1.0 - 0.14 * (1.0 - smoothstep(4.0, 8.0, r));   // merkez: nötr, açık kar (mavi düşmanlarla renk tonu da ayrılsın)
	c *= 1.0 - 0.25 * smoothstep(arena_r - 1.2, arena_r + 0.4, r);
	col = c;
	icy = ic;
	return h;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 c; vec3 c2; float ic; float i2;
	vec2 p = wpos.xz;
	float h0 = height(p, c, ic);
	vec3 P = wpos + vec3(0.0, h0 * 0.44999999999999996, 0.0);
	vec3 nw = normalize(cross(dFdy(P), dFdx(P)));
	if (nw.y < 0.0) { nw = -nw; }
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = mix(0.8, 0.18, ic);
	SPECULAR = mix(0.35, 0.75, ic);
}
