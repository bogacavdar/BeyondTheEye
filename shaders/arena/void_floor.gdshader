// BOŞ ON ÜÇÜNCÜ ZEMİNİ (Adım 20): ışığı sönmüş Gözlemevi zemini.
// observatory_floor.gdshader'ın aynı çark düzeni; lacivert yerine soluk fildişi mermer, koyu yeşil damar,
// sönük ve yer yer kopmuş altın kakma, çatlaklar. Çark on üç dilime bölünür; on üçüncü dilim (gap yönünde) boştur.
shader_type spatial;

uniform vec3 ivory : source_color = vec3(0.62, 0.6, 0.52);
uniform vec3 green : source_color = vec3(0.07, 0.14, 0.1);
uniform vec3 gold : source_color = vec3(0.62, 0.52, 0.26);
uniform float gap_angle = -2.356;
uniform float platform_r = 11.6;

varying vec3 wpos;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float ring(float r, float center, float w) {
	return 1.0 - smoothstep(0.0, w, abs(r - center));
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = wpos.xz;
	float r = length(p);
	float a = atan(p.y, p.x);
	float da = abs(mod(a - gap_angle + PI, TAU) - PI);   // boşluk yönüne açısal uzaklık

	// fildişi mermer, koyu yeşil damarlar ve lekeler
	float m = noise(p * 0.55) * 0.6 + noise(p * 2.1) * 0.3;
	float vein = 1.0 - smoothstep(0.0, 0.035, abs(noise(p * 0.8 + 3.0) - 0.5));
	float vein2 = 1.0 - smoothstep(0.0, 0.02, abs(noise(p * 1.7 + 9.0) - 0.5));
	vec3 col = ivory * (0.84 + 0.18 * m);
	col = mix(col, green * 1.4, vein * 0.27 + vein2 * 0.15);   // damar karşıtlığı yarıya (20 düzeltme)
	float moss = smoothstep(0.55, 0.8, noise(p * 0.35 + 17.0));
	col = mix(col, green * 1.8, moss * 0.15);

	// çatlaklar: hücre sınırları (mermer levhalar kırılmış)
	vec2 g2 = p * 0.7;
	vec2 cell = floor(g2);
	vec2 fr = fract(g2);
	float md = 9.0;
	float md2 = 9.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 o = vec2(float(x), float(y));
			vec2 pt = o + vec2(hash(cell + o), hash(cell + o + 7.1)) - fr;
			float d = dot(pt, pt);
			if (d < md) { md2 = md; md = d; } else if (d < md2) { md2 = d; }
		}
	}
	float crack = 1.0 - smoothstep(0.0, 0.05, sqrt(md2) - sqrt(md));
	col *= 1.0 - crack * 0.22;

	// sönük altın kakma: halkalar, on üç dilim çizgisi; kopuk yerler
	float g = 0.0;
	g += ring(r, platform_r - 0.6, 0.05);
	g += ring(r, 8.2, 0.05);
	g += ring(r, 6.4, 0.05);
	float sector = TAU / 13.0;
	float ad = abs(mod(a - gap_angle + sector * 0.5, sector) - sector * 0.5) * r;
	if (r > 6.4 && r < 8.2) {
		g += 1.0 - smoothstep(0.0, 0.05, ad);
	}
	float lost = smoothstep(0.45, 0.62, noise(p * 0.9 + 31.0));   // kakmanın döküldüğü yerler
	g *= 1.0 - lost * 0.85;
	// boş on üçüncü dilim: kakma yok, mermer kararmış
	float empty = (1.0 - smoothstep(sector * 0.42, sector * 0.55, da)) * step(6.4, r) * step(r, 8.2);
	g *= 1.0 - empty;
	col = mix(col, green * 0.35, empty * 0.75);
	// ortada geniş koyu leke (motifin lekesi yerde de var)
	col *= mix(0.25, 1.0, smoothstep(1.2, 3.6, r));
	// yıldız noktaları: sönmüş, yalnız biraz parlak taş
	vec2 sc = floor(p * 1.5);
	if (hash(sc) > 0.95 && r < platform_r - 1.2 && r > 3.0) {
		vec2 f = fract(p * 1.5) - 0.5;
		g += (1.0 - smoothstep(0.0, 0.07, length(f))) * 0.5;
	}
	g = clamp(g, 0.0, 1.0);
	col = mix(col, gold, g * 0.85);
	ALBEDO = col;
	METALLIC = mix(0.0, 0.7, g);
	ROUGHNESS = mix(0.62, 0.42, g) + m * 0.1 + crack * 0.2;
	EMISSION = gold * g * 0.05;
}
