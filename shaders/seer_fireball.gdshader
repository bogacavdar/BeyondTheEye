shader_type spatial;
render_mode cull_back, specular_disabled;
// Mars Kâhini ateş küresi: bakan yüzde sıcak çekirdek, kenarda turuncudan kırmızıya kor kabuk.
// Kendi ışımasını taşır, sahne ışığına muhtaç değildir.
uniform vec3 core_color : source_color = vec3(1.0, 0.86, 0.45);
uniform vec3 mid_color : source_color = vec3(1.0, 0.4, 0.04);
uniform vec3 rim_color : source_color = vec3(0.6, 0.05, 0.01);
uniform float energy = 2.4;

void fragment() {
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float n = sin(TIME * 7.0 + VERTEX.x * 23.0) * sin(TIME * 5.3 + VERTEX.y * 19.0) * 0.5 + 0.5;
	float t = clamp(1.0 - facing + (n - 0.5) * 0.18, 0.0, 1.0);
	vec3 c = mix(core_color, mid_color, smoothstep(0.05, 0.4, t));
	c = mix(c, rim_color, smoothstep(0.45, 0.95, t));
	ALBEDO = c * 0.25;
	ROUGHNESS = 1.0;
	EMISSION = c * energy * (0.9 + 0.2 * n);
}
