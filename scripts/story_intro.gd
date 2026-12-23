extends Control
## AÇILIŞ (Adım 17, HIKAYE.md §4): yeni kayıtta bir kez, Gözlemevi'ne ilk girişte. En çok 18,5 sn, tuşla geçilir.
## Karanlık; on iki takımyıldızı (Doğum Haritası'ndaki gerçek biçimleri) sırayla yanar, sonra tek tek söner.
## Akrep ile Yay'ın arasında bir yer boş kalır; hiçbir yazı onu açıklamaz.

const UI = preload("res://scripts/ui_style.gd")
const Story = preload("res://scripts/story.gd")
const BirthChart = preload("res://scripts/birth_chart.gd")
const VoidMark = preload("res://scripts/void_mark.gd")

signal finished

const DUR := 18.5
const LIGHT_AT := 1.2       # ilk takımyıldızı
const LIGHT_STEP := 0.55
const OUT_AT := 9.4         # sönmeye başlar
const OUT_STEP := 0.22
const LINES_AT := [2.6, 6.2, 12.0]
const COLS := [Color(1.0, 0.5, 0.35), Color(0.6, 1.0, 0.5), Color(0.7, 0.85, 1.0), Color(0.6, 0.92, 1.0), Color(1.0, 0.82, 0.45), Color(0.6, 1.0, 0.85),
	Color(0.55, 1.0, 0.85), Color(0.6, 1.0, 0.4), Color(0.78, 0.62, 1.0), Color(0.55, 1.0, 0.92), Color(0.65, 0.9, 1.0), Color(0.88, 0.7, 1.0)]

var t := 0.0
var _end := -1.0
var _font: Font
var _stars: Array = []


var _dust: Array = []


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	_font = UI.story_font()
	var rng := RandomNumberGenerator.new()
	rng.seed = 1313
	# arka yıldızlar: üç derinlik (uzak sönük küçük, yakın parlak)
	for i in 260:
		var d := rng.randf()
		_stars.append([Vector2(rng.randf(), rng.randf()), lerpf(0.5, 2.2, d * d), rng.randf(), d])
	# samanyolu: çapraz bir şerit boyunca toz ve sis
	for i in 900:
		var u := rng.randf()
		var off := rng.randfn(0.0, 0.07)
		_dust.append([Vector2(u, 0.86 - 0.62 * u + off), rng.randf_range(0.4, 1.3), rng.randf(), absf(off)])


const DEPTH := [1.0, 0.82, 0.95, 0.7, 1.0, 0.78, 0.9, 1.0, 0.74, 0.88, 0.8, 0.96]


## Takımyıldızı yerleri: ekranı saran bir gök çemberinde on üç yer; sekizinci (Akrep ile Yay arası) boş
func slot_pos(j: int) -> Vector2:
	var s := get_viewport_rect().size
	var a := PI + TAU * float(j) / 13.0
	return Vector2(s.x * (0.5 + 0.40 * cos(a)), s.y * (0.5 + 0.33 * sin(a)))


## Kamera: ikinci cümlede boşluğa yavaşça yaklaşır
func _zoom() -> float:
	return 1.0 + 0.9 * smoothstep(LINES_AT[1] - 0.2, LINES_AT[2] - 1.0, t)


func _sign_slot(i: int) -> int:
	return i if i <= 7 else i + 1


func _process(delta: float) -> void:
	t += delta
	if _end < 0.0 and t >= DUR - 1.0:
		_end = t
	if _end >= 0.0 and t - _end > 1.0:
		finished.emit()
		queue_free()
		return
	queue_redraw()


func _input(event: InputEvent) -> void:
	if t < 0.5 or _end >= 0.0:
		return
	if (event is InputEventKey and event.pressed and not event.echo) or (event is InputEventMouseButton and event.pressed) \
			or (event is InputEventJoypadButton and event.pressed) or (event is InputEventScreenTouch and event.pressed):
		_end = t
		get_viewport().set_input_as_handled()


func _alpha_sign(i: int) -> float:
	var on := clampf((t - (LIGHT_AT + LIGHT_STEP * float(i))) * 2.5, 0.0, 1.0)
	var off := clampf((t - (OUT_AT + OUT_STEP * float(11 - i))) * 3.0, 0.0, 1.0)
	return on * (1.0 - off * 0.88)


func _draw() -> void:
	var s := get_viewport_rect().size
	var k := s.y / 1080.0
	var fade := clampf(t * 1.5, 0.0, 1.0) * (1.0 if _end < 0.0 else clampf(1.0 - (t - _end), 0.0, 1.0))
	draw_rect(Rect2(Vector2.ZERO, s), Color(0.005, 0.008, 0.03, fade))
	var gap := slot_pos(8)
	var z := _zoom()
	var focus := s * 0.5 + (gap - s * 0.5) * clampf((z - 1.0) / 0.9, 0.0, 1.0)
	# uzak katmanlar daha az yaklaşır (derinlik)
	for st in _stars:
		var zz := 1.0 + (z - 1.0) * (0.25 + 0.75 * float(st[3]))
		var p := focus + (Vector2(st[0].x * s.x, st[0].y * s.y) - focus) * zz
		var tw := 0.45 + 0.35 * sin(t * 1.3 + float(st[2]) * 20.0)
		draw_circle(p, float(st[1]) * k, Color(0.82, 0.86, 1.0, tw * (0.25 + 0.5 * float(st[3])) * fade))
	for d in _dust:
		var zz := 1.0 + (z - 1.0) * 0.3
		var p := focus + (Vector2(d[0].x * s.x, d[0].y * s.y) - focus) * zz
		var a := (0.05 + 0.1 * float(d[2])) * (1.0 - clampf(float(d[3]) * 6.0, 0.0, 0.85)) * fade
		draw_circle(p, float(d[1]) * k * 2.2, Color(0.75, 0.72, 0.95, a * 0.35))
		draw_circle(p, float(d[1]) * k * 0.7, Color(0.95, 0.92, 1.0, a))
	draw_set_transform(focus * (1.0 - z), 0.0, Vector2(z, z))
	# boş on üçüncü yer: ortak motif
	var ga := clampf((t - 3.0) * 0.6, 0.0, 1.0) * fade * (1.0 if t < OUT_AT + 2.0 else 1.0)
	VoidMark.draw(self, gap, 58.0 * k, ga * 0.9)
	for i in 12:
		var a := _alpha_sign(i) * fade
		if a <= 0.01:
			continue
		var c: Dictionary = BirthChart.CONSTELLATIONS[i]
		var pts: Array = c["pts"]
		var segs: Array = c["segs"]
		var o := slot_pos(_sign_slot(i))
		var r := 87.0 * k
		var flick := 1.0 + 0.6 * clampf(1.0 - (t - (LIGHT_AT + LIGHT_STEP * float(i))) * 2.0, 0.0, 1.0)
		var col: Color = COLS[i]
		var dp: float = DEPTH[i]
		for q in range(0, segs.size(), 2):
			draw_line(o + pts[segs[q]] * r, o + pts[segs[q + 1]] * r, Color(col.r, col.g, col.b, 0.5 * a * dp), 1.8 * k)
		for pi in pts.size():
			var p: Vector2 = pts[pi]
			var br := 0.55 + 0.45 * fposmod(sin(float(pi * 7 + i * 13)) * 43758.55, 1.0)
			draw_circle(o + p * r, 9.0 * k * flick * br, Color(col.r, col.g, col.b, 0.12 * a * dp))
			draw_circle(o + p * r, 4.5 * k * flick * br, Color(col.r, col.g, col.b, 0.3 * a * dp))
			draw_circle(o + p * r, 2.6 * k * flick * br, Color(1, 1, 1, 0.95 * a * br))
		var g := String(Story.GLYPH[Story.SIGNS[i]]) + "︎"
		var gf := UI.symbol_font()
		var gw := gf.get_string_size(g, HORIZONTAL_ALIGNMENT_LEFT, -1, int(26 * k)).x
		draw_string(gf, o + Vector2(-gw * 0.5, r + 44.0 * k), g, HORIZONTAL_ALIGNMENT_LEFT, -1, int(26 * k), Color(col.r, col.g, col.b, 0.5 * a))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# söz satırları: ortada, koyu zemin üstünde
	for li in 3:
		var la: float = clampf((t - float(LINES_AT[li])) * 1.2, 0.0, 1.0) * fade
		if li < 2:
			la *= clampf(1.0 - (t - 11.2) * 1.2, 0.0, 1.0)
		if la <= 0.01:
			continue
		var txt := Story.t(Story.INTRO[li])
		var fs := int(34 * k)
		while fs > 16 and _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > s.x * 0.7:
			fs -= 1
		var w := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var y := s.y * (0.45 + (0.06 * float(li) if li < 2 else 0.03))
		draw_rect(Rect2(s.x * 0.5 - w * 0.5 - 30.0 * k, y - fs - 10.0 * k, w + 60.0 * k, fs + 26.0 * k), Color(0.003, 0.005, 0.02, 0.7 * la))
		var col := Color(0.95, 0.92, 0.84, la) if li < 2 else Color(1.0, 0.86, 0.55, la)
		draw_string_outline(_font, Vector2(s.x * 0.5 - w * 0.5, y), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, Color(0.0, 0.0, 0.02, 0.8 * la))
		draw_string(_font, Vector2(s.x * 0.5 - w * 0.5, y), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
	if t > 1.0 and _end < 0.0:
		var sk := Story.skip_line()
		var fs2 := int(20 * k)
		var w2 := _font.get_string_size(sk, HORIZONTAL_ALIGNMENT_LEFT, -1, fs2).x
		draw_string(_font, Vector2(s.x - w2 - 40.0 * k, s.y - 36.0 * k), sk, HORIZONTAL_ALIGNMENT_LEFT, -1, fs2, Color(0.75, 0.77, 0.9, 0.65 * fade))
