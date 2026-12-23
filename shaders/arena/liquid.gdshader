// liquid.gdshader (Adım 15 grup 2): aşağıdaki ışıklı sıvı katmanı (Akrep zehir gölleri, Balık derin su). Gürültüyle
// kayan dalga, içten ışıma (kenarı koyu, ortası parlak), köpük çizgileri. Yalnız uzak plan: oynanışa dokunmaz.
shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/arena/noise.gdshaderinc"
uniform vec3 deep : source_color = vec3(0.02, 0.1, 0.12);
uniform vec3 glow_c : source_color = vec3(0.2, 0.9, 0.85);
uniform float glow_k = 1.2;
uniform float scale = 0.08;
uniform float speed = 0.04;
uniform float foam = 0.5;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = wpos.xz * scale;
	float t = TIME * speed;
	float n1 = fbm(p + vec2(t, -t * 0.7));
	float n2 = fbm(p * 2.3 - vec2(t * 1.3, t * 0.4) + 7.0);
	float n = n1 * 0.6 + n2 * 0.4;
	float caust = pow(1.0 - abs(n2 - 0.5) * 2.0, 6.0);
	float edge = smoothstep(0.75, 0.95, fbm(wpos.xz * 0.02 + 3.0));
	vec3 c = deep * (0.8 + 0.4 * n);
	ALBEDO = c;
	ROUGHNESS = 0.08;
	SPECULAR = 0.7;
	float k = (0.35 + 0.65 * smoothstep(0.35, 0.7, n)) * (1.0 - edge * 0.6);
	EMISSION = glow_c * glow_k * (k * 0.5 + caust * foam);
	vec3 nn = normalize(vec3((n1 - 0.5) * 0.6, 1.0, (n2 - 0.5) * 0.6));
	NORMAL = normalize((VIEW_MATRIX * vec4(nn, 0.0)).xyz);
}
