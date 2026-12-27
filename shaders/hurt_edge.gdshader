shader_type canvas_item;
// Vurulma kenarı: ekranın kenarından içeri yumuşakça sönen kırmızı. `side` vuruşun geldiği yönü biraz öne çıkarır.
uniform float power = 0.0;
uniform vec2 side = vec2(0.0);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = pow(pow(abs(p.x), 3.0) + pow(abs(p.y), 3.0), 1.0 / 3.0);
	float edge = smoothstep(0.82, 1.26, d);
	float lean = 1.0 + 0.6 * dot(p, side);
	COLOR = vec4(0.75, 0.05, 0.1, clamp(edge * lean * power, 0.0, 0.7));
}
