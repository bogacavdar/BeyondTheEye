shader_type spatial;
// Yetenek izi: parlaklık dış çemberde, orta saydam. Eklemeli düz disk açık zeminde bembeyaz oluyor,
// kahramanı ve saldırı uyarılarını örtüyordu.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 col : source_color = vec4(1.0, 0.8, 0.4, 1.0);
uniform float fade = 1.0;

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	if (r > 1.0) {
		discard;
	}
	float rim = smoothstep(0.80, 0.95, r) * smoothstep(1.0, 0.97, r);
	ALBEDO = col.rgb;
	ALPHA = (0.07 + 0.10 * smoothstep(0.3, 0.95, r) + 0.45 * rim) * fade;
}
