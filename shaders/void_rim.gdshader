// void_rim.gdshader (Adım 20 düzeltme): Adsız'ın kenarında soğuk gümüş ışık. Ana malzemenin üstüne next_pass olarak eklenir.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back;

uniform vec4 rim_col : source_color = vec4(0.70, 0.82, 0.95, 1.0);
uniform float power = 2.4;
uniform float strength = 1.3;
uniform float fade = 1.0;

void fragment() {
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), power);
	ALBEDO = rim_col.rgb * f * strength * fade;
}
