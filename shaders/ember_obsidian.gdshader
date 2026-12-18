shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D rock : source_color, filter_linear_mipmap;
uniform sampler2D magma : source_color, filter_linear_mipmap;
uniform sampler2D polish : filter_linear_mipmap;
uniform float flash = 0.0;
uniform float burn = 0.0;
uniform float warning = 0.0;

void fragment() {
	vec3 heat = texture(magma, UV).rgb;
	float crust = texture(polish, UV).g;
	ALBEDO = texture(rock, UV).rgb;
	ROUGHNESS = clamp(crust, 0.19, 0.87);
	METALLIC = 0.26;
	float pulse = 0.94 + 0.06 * sin(TIME * 2.6);
	EMISSION = heat * (2.2 * pulse + burn) * (1.0 - 0.64 * warning);
	EMISSION += vec3(1.0, 0.91, 0.75) * flash * flash * 3.8;
	EMISSION += vec3(0.24, 0.038, 0.004) * burn;
}
