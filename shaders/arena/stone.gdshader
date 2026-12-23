// ARENA SİMGE YAPI TAŞI (Adım 15): triplanar katmanlı gürültüyle aşınmış taş/boynuz/ahşap.
// Üst yüzeylere bölge örtüsü (yosun, kar, kum) düşer; oyuklar koyulaşır. Düz renk maket görünüşü olmasın.
shader_type spatial;

uniform vec3 base_c : source_color = vec3(0.6, 0.5, 0.38);
uniform vec3 dark_c : source_color = vec3(0.32, 0.26, 0.2);
uniform vec3 top_c : source_color = vec3(0.55, 0.5, 0.3);
uniform float top_k = 0.5;
uniform float scale = 0.55;
uniform float rough = 0.85;
uniform float streak = 0.0;   // ahşap: boyuna lif

varying vec3 wpos;
varying vec3 wnrm;

float hash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float vn(vec3 p) {
	vec3 i = floor(p); vec3 f = fract(p);
	vec3 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), u.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), u.x), u.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), u.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), u.x), u.y), u.z);
}
float fbm(vec3 p) {
	float s = 0.0; float a = 0.5;
	for (int i = 0; i < 4; i++) { s += a * vn(p); p = p * 2.07 + 5.3; a *= 0.5; }
	return s;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 q = wpos * scale;
	if (streak > 0.0) { q = vec3(q.x * 4.0, q.y * 0.4, q.z * 4.0); }
	float n = fbm(q);
	float d = fbm(q * 3.1 + 2.0);
	vec3 c = mix(dark_c, base_c, smoothstep(0.25, 0.7, n));
	c *= 0.85 + 0.3 * d;
	// ince çatlaklar
	float cr = 1.0 - smoothstep(0.0, 0.03, abs(fbm(q * 1.7 + 9.0) - 0.5));
	c = mix(c, dark_c * 0.6, cr * 0.6);
	// üst örtü
	float up = smoothstep(0.45, 0.85, wnrm.y + (n - 0.5) * 0.6);
	c = mix(c, top_c * (0.85 + 0.3 * d), up * top_k);
	ALBEDO = c;
	ROUGHNESS = rough;
}
