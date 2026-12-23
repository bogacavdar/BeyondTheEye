shader_type spatial;
// Adım 19: akış yönünde kayan saydam su (Ters Akıntı, Derin Akıntı). UV.y akış ekseni; kenarlarda köpük.
// Işıksız, derinlik yazmaz; saldırı işaretlerinin altında kalacak kadar saydam. Mobilde tek doku okuması yok.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 water : source_color = vec4(0.3, 0.65, 1.0, 1.0);
uniform vec4 foam : source_color = vec4(0.75, 0.92, 1.0, 1.0);
uniform float alpha = 0.4;
uniform float speed = 1.6;       // akış hızı (UV/sn)
uniform float stretch = 3.0;     // uzunluk boyunca dalga sayısı
uniform float fade = 1.0;        // betikten söndürme

void fragment() {
	float y = UV.y * stretch - TIME * speed;
	float x = UV.x;
	// eğik, akan dalga çizgileri
	float w1 = sin((y + sin(x * 6.2831 + TIME) * 0.15) * 6.2831);
	float w2 = sin((y * 1.7 + x * 0.6) * 6.2831 + 1.3);
	float wave = smoothstep(0.55, 1.0, w1) * 0.7 + smoothstep(0.7, 1.0, w2) * 0.5;
	// kenar köpüğü: iki yan kenarda, akışla kırpışan
	float edge = 1.0 - min(x, 1.0 - x) * 2.0;
	float fm = smoothstep(0.72, 0.95, edge) * (0.6 + 0.4 * sin(y * 12.0));
	// uçlarda yumuşak bitiş
	float ends = smoothstep(0.0, 0.08, UV.y) * smoothstep(1.0, 0.9, UV.y);
	vec3 c = mix(water.rgb, foam.rgb, clamp(wave * 0.6 + fm, 0.0, 1.0));
	ALBEDO = c;
	ALPHA = clamp(alpha * (0.55 + wave * 0.5 + fm * 0.8), 0.0, 1.0) * ends * fade;
}
