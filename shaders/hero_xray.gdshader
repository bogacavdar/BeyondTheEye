// KAHRAMAN GÖRÜNÜRLÜĞÜ: iri düşmanın arkasında kalan kumaş parçaları düz turkuaz siluet olarak çizilir.
// Kahramanın kendi parçaları birbirini örtünce çizilmez: örten yüzey en az `gap` metre önde olmalı.
shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, shadows_disabled, cull_back;

uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec4 col : source_color = vec4(0.35, 0.9, 1.0, 1.0);
uniform float strength = 0.6;
uniform float gap = 0.9;

void fragment() {
	float d = texture(depth_tex, SCREEN_UV).r;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 ndc = vec3(SCREEN_UV, d) * 2.0 - 1.0;
#else
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, d);
#endif
	vec4 v = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	float front = VERTEX.z * -1.0 - (v.z / v.w) * -1.0;
	ALBEDO = col.rgb;
	ALPHA = strength * smoothstep(gap, gap + 0.25, front);
}
