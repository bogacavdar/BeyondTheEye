// clouds.gdshader (Adım 15 grup 2): Kova'da platformun altındaki fırtına bulutu katmanı. Akan katmanlı gürültü,
// kabarık tepeler açık, aralar koyu; flash (0-1) bulutun içinden şimşek ışığı verir (arena_aquarius.gd zamanlar).
shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/arena/noise.gdshaderinc"
uniform vec3 top_c : source_color = vec3(0.42, 0.45, 0.55);
uniform vec3 low_c : source_color = vec3(0.08, 0.09, 0.14);
uniform vec3 bolt : source_color = vec3(0.6, 0.85, 1.0);
uniform float flash = 0.0;
uniform vec2 flash_at = vec2(0.0, -30.0);
uniform float scale = 0.035;
uniform float speed = 0.01;
varying vec3 wpos;
void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float n = fbm(wpos.xz * 0.03 + vec2(TIME * 0.008, 0.0));
	VERTEX.y += (n - 0.5) * 6.0;
	wpos.y += (n - 0.5) * 6.0;
}
void fragment() {
	vec2 p = wpos.xz * scale;
	float t = TIME * speed;
	vec2 w = vec2(fbm(p + t), fbm(p - t + 4.0));
	float n = fbm(p * 1.6 + w * 1.8);
	float puff = smoothstep(0.35, 0.75, n);
	vec3 c = mix(low_c, top_c, puff);
	ALBEDO = c;
	ROUGHNESS = 1.0;
	float d = length(wpos.xz - flash_at);
	float fl = flash * exp(-d * 0.05) * (0.4 + puff);
	EMISSION = bolt * fl * 2.5 + c * 0.08;
}
