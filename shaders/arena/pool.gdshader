// pool.gdshader (Adım 15): yere düşen ışık havuzu. Işıksız, toplamalı, yumuşak kenarlı disk; düşük kalitede de ışık derinliği verir.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;   // sis eklenmesin: yoksa dörtgen köşeleri sis rengiyle belirir
#include "res://shaders/arena/noise.gdshaderinc"
uniform vec3 col : source_color = vec3(1.0, 0.75, 0.4);
uniform float energy = 0.5;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float k = pow(1.0 - smoothstep(0.0, 1.0, d), 1.8) * (0.85 + 0.3 * fbm(wpos.xz * 1.5));
	ALBEDO = col * k * energy;
}
