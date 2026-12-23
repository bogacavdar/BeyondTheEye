shader_type spatial;
// Dilek Kuyusu (Adım 18 düzeltme): kuyu ağzındaki tek diskte sahte derinlik. Bakış ışını silindir duvarına
// çarptığı yerde taş halkalar, derine indikçe ışık; dipte parlak gezegen ışığı. Ek ağ, ışık ve gölge yok.
render_mode unshaded, cull_back;
uniform float radius = 2.25;
uniform float depth = 4.5;
uniform vec4 wall_c : source_color = vec4(0.2, 0.16, 0.3, 1.0);
uniform vec4 glow_c : source_color = vec4(0.72, 0.56, 1.0, 1.0);
uniform vec4 gold_c : source_color = vec4(1.0, 0.84, 0.5, 1.0);
varying vec3 wp;
varying vec3 ctr;

float h21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ctr = MODEL_MATRIX[3].xyz;
}

void fragment() {
	vec3 dir = normalize(wp - CAMERA_POSITION_WORLD);
	vec2 p = wp.xz - ctr.xz;
	vec2 d = dir.xz;
	float a = max(dot(d, d), 1e-5);
	float b = 2.0 * dot(p, d);
	float c = dot(p, p) - radius * radius;
	float t = (-b + sqrt(max(b * b - 4.0 * a * c, 0.0))) / (2.0 * a);
	float dy = max(-dir.y, 1e-3);
	float y = dy * t;
	vec3 col;
	if (y > depth) {
		float tb = depth / dy;
		vec2 q = p + d * tb;
		float r = length(q) / radius;
		col = mix(gold_c.rgb * 2.4, glow_c.rgb * 1.8, smoothstep(0.0, 0.9, r));
		float tw = h21(floor(q * 6.0));
		col += gold_c.rgb * step(0.93, tw) * 0.8;
	} else {
		vec2 q = p + d * t;
		float ang = atan(q.y, q.x) / 6.2831853;
		float row = floor(y * 2.4);
		float bx = fract(ang * 9.0 + row * 0.5);
		float by = fract(y * 2.4);
		float joint = step(0.1, by) * mix(0.9, 1.0, step(0.03, bx) * step(bx, 0.985));
		float k = clamp(y / depth, 0.0, 1.0);
		vec3 stone = wall_c.rgb * (0.85 + 0.2 * h21(vec2(row, 3.7)));
		col = mix(wall_c.rgb * 0.35, stone, joint);
		col *= mix(0.45, 1.0, k);
		col = mix(col, glow_c.rgb * 1.7, smoothstep(0.15, 1.0, k));
		// kuyu boyunca halka halka yanan altın şeritler
		col += gold_c.rgb * smoothstep(0.86, 0.97, fract(y * 0.9)) * (1.0 - smoothstep(0.97, 1.0, fract(y * 0.9))) * (0.5 + 0.9 * k);
	}
	ALBEDO = col;
}
