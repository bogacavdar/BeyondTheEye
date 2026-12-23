shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D rock : source_color, filter_linear_mipmap;
uniform sampler2D magma : source_color, filter_linear_mipmap;
uniform sampler2D polish : filter_linear_mipmap;
uniform float flash = 0.0;
uniform float burn = 0.0;
uniform float warning = 0.0;
uniform float metal = 0.26;
// İyileşme ışıması (Hasır Dev): yenilenirken ışık damarları güçlenir, gövde eski modeldeki renkle ışır.
uniform float heal = 0.0;
uniform vec3 heal_col = vec3(0.3, 1.0, 0.85);
// Cam (Kova): 1 olunca rock dokusunun alfa kanalı cam maskesi olur (alfa 0.5 = cam); maskeli yerde pürüzsüz, güçlü yansımalı, kenarda
// fresnel ışığı veren cam okunur. Varsayılan 0: diğer düşmanlar değişmez.
uniform float glass = 0.0;
uniform vec3 glass_col = vec3(0.55, 0.9, 1.0);
// Metal haritası (revizyon 3): 1 olunca polish dokusunun mavi kanalı piksel başına metalliktir (glTF metal/pürüz düzeni).
// Varsayılan 0: diğer düşmanlar değişmez.
uniform float metal_map = 0.0;
// Görünürlük: kenar ışığı ve gölge taban aydınlığı (Koç ve Akrep odaları). Varsayılan 0: diğer düşmanlar değişmez.
uniform float rim = 0.0;
uniform vec3 rim_col = vec3(0.6, 0.65, 0.85);
uniform float lift = 0.0;
// Baş dolgusu: gözlerin çevresindeki kürede (xyz merkez, w yarıçap) kameraya bakan yüzler kendi renginde hafif aydınlanır.
uniform vec4 head = vec4(0.0, 0.0, 0.0, 0.0);
uniform float fill = 0.0;
varying vec3 lp;

void vertex() {
	lp = VERTEX;
}

void fragment() {
	vec3 heat = texture(magma, UV).rgb;
	float crust = texture(polish, UV).g;
	ALBEDO = texture(rock, UV).rgb;
	ROUGHNESS = clamp(crust, 0.19, 0.87);
	METALLIC = mix(metal, texture(polish, UV).b, metal_map);
	float gm = glass * clamp((1.0 - texture(rock, UV).a) * 2.0, 0.0, 1.0);
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO *= 1.0 - 0.3 * gm;
	ROUGHNESS = mix(ROUGHNESS, 0.05, gm);
	METALLIC = mix(METALLIC, 0.0, gm);
	SPECULAR = mix(0.5, 1.0, gm);
	float pulse = 0.94 + 0.06 * sin(TIME * 2.6);
	vec3 lit = heat * (2.2 * pulse + burn) * (1.0 - 0.64 * warning);
	float lm = max(lit.r, max(lit.g, lit.b));
	EMISSION = lit / (1.0 + 0.75 * lm);   // parlama sınırı: ışıyan yer beyaza patlamaz, ana rengi kalır
	EMISSION += vec3(1.0, 0.91, 0.75) * flash * flash * 3.8;
	EMISSION += vec3(0.24, 0.038, 0.004) * burn;
	EMISSION += heat * heal * 2.0 + heal_col * heal * 0.35;
	EMISSION += glass_col * gm * (0.12 + 1.5 * fr);
	EMISSION += rim_col * (rim * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.2) + lift * (0.35 + 0.65 * clamp(NORMAL.y, 0.0, 1.0)));
	if (fill > 0.0) {
		float hw = 1.0 - smoothstep(head.w * 0.65, head.w, distance(lp, head.xyz));
		EMISSION += ALBEDO * fill * hw * (0.3 + 0.7 * clamp(dot(NORMAL, VIEW), 0.0, 1.0));
	}
}
