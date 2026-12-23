// ARENA OT / BAŞAK ÖBEĞİ (Adım 15): köşe rengi kırmızı kanalı yükseklik (0,35 dip -> 1 uç); dipte koyu, uçta açık;
// rüzgârda dünya konumuna göre dalgalanır (tarla dalgası). MultiMesh ile çizilir.
shader_type spatial;
render_mode cull_disabled;

uniform vec3 base_c : source_color = vec3(0.3, 0.26, 0.14);
uniform vec3 tip_c : source_color = vec3(0.85, 0.72, 0.4);
uniform float sway = 0.12;
uniform float wave = 0.35;

varying float hgt;

void vertex() {
	hgt = COLOR.r;
	vec3 w = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float k = clamp((hgt - 0.35) / 0.65, 0.0, 1.0);
	float ph = TIME * 1.3 + w.x * wave + w.z * wave * 0.7;
	VERTEX.x += (sin(ph) * 0.7 + sin(ph * 2.3) * 0.3) * sway * k;
	VERTEX.z += cos(ph * 0.8) * sway * 0.5 * k;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	float k = clamp((hgt - 0.35) / 0.65, 0.0, 1.0);
	ALBEDO = mix(base_c, tip_c, k * k);
	ROUGHNESS = 0.9;
	BACKLIGHT = vec3(0.25) * k;
}
