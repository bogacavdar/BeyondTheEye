extends RefCounted
## GİZLİ FİNAL: SEÇİM ve İKİ SON (Adım 20, HIKAYE.md §8). Metinler story.gd'de (NAMELESS, ENDINGS, CHOICE_TEXT).
## Seçim: iki işaret. Her birinin bedeli seçimden önce tek satırda yazar; seçim onay ister. İkisi de iyi ya da kötü
## diye sunulmaz: aynı boy, aynı renk ağırlığı, aynı yerleşim. Aynı ekranda iki oyuncu: seçim ortak, ikisi de onaylar.
## Çevrim içinde seçimi host yapar; client "Kurucu seçiyor" görür (sonu iki kayda da yazılır: room_base.gd).
## Sonlar 15-25 sn, tuşla geçilir. Yeni müzik yok.

const UI = preload("res://scripts/ui_style.gd")
const Story = preload("res://scripts/story.gd")
const VoidMark = preload("res://scripts/void_mark.gd")
const KEYS := ["name", "nameless"]


class ChoiceUI extends Control:
	signal chosen(e: String)
	var coop := false
	var p2 = null
	var wait_host := false
	var sel := 0
	var confirming := false
	var ok := [false, false]
	var t := 0.0
	var done := false
	var _title: Font
	var _sf: Font
	var _p2x := 0.0

	func _ready() -> void:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_STOP
		process_mode = Node.PROCESS_MODE_ALWAYS
		_title = UI.font()
		_sf = UI.story_font()

	func _process(delta: float) -> void:
		t += delta
		queue_redraw()

	func _physics_process(_delta: float) -> void:
		if wait_host or done or t < 0.8:
			return
		var lr := 0
		if Input.is_action_just_pressed("move_left") or Input.is_action_just_pressed("ui_left"):
			lr = -1
		elif Input.is_action_just_pressed("move_right") or Input.is_action_just_pressed("ui_right"):
			lr = 1
		var a2 := false
		if coop and p2 != null and is_instance_valid(p2):
			var x: float = p2._mv().x
			if absf(x) > 0.6 and absf(_p2x) <= 0.6:
				lr = 1 if x > 0.0 else -1
			_p2x = x
			a2 = p2._jp("interact")
		var a1 := Input.is_action_just_pressed("interact") or Input.is_action_just_pressed("ui_accept")
		var back := Input.is_action_just_pressed("ui_cancel")
		pick(lr, a1, a2, back)

	## Seçim mantığı (testler de bunu çağırır): lr sola/sağa, a1/a2 oyuncuların onayı, back geri
	func pick(lr: int, a1: bool, a2: bool, back: bool) -> void:
		if done:
			return
		if not confirming:
			if lr != 0:
				sel = clampi(sel + lr, 0, 1)
			if a1 or a2:
				confirming = true
				ok = [false, false]
			return
		if back or lr != 0:
			confirming = false
			ok = [false, false]
			if lr != 0:
				sel = clampi(sel + lr, 0, 1)
			return
		if a1:
			ok[0] = true
		if a2:
			ok[1] = true
		if ok[0] and (not coop or ok[1]):
			done = true
			chosen.emit(KEYS[sel])

	func _mouse_pick(pos: Vector2) -> int:
		var s := size
		for i in 2:
			var c := Vector2(s.x * (0.32 + 0.36 * float(i)), s.y * 0.47)
			if pos.distance_to(c) < s.y * 0.2:
				return i
		return -1

	func _gui_input(ev: InputEvent) -> void:
		if wait_host or done or t < 0.8:
			return
		if ev is InputEventMouseMotion and not confirming:
			var i := _mouse_pick(ev.position)
			if i >= 0:
				sel = i
		elif ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
			var i := _mouse_pick(ev.position)
			if i >= 0 and i != sel:
				pick(i - sel, false, false, false)
			elif i >= 0 or confirming:
				pick(0, true, false, false)

	func _txt(s: String, c: Vector2, fs: int, col: Color, f: Font, outline := true) -> void:
		var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		if outline:
			draw_string_outline(f, Vector2(c.x - w * 0.5, c.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, Color(0, 0, 0.02, 0.8 * col.a))
		draw_string(f, Vector2(c.x - w * 0.5, c.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)

	func _fit(s: String, fs: int, maxw: float, f: Font) -> int:
		while fs > 18 and f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > maxw:
			fs -= 1
		return fs

	func _draw() -> void:
		var s := size
		var k := s.y / 1080.0
		var a := clampf(t * 1.5, 0.0, 1.0)
		draw_rect(Rect2(Vector2.ZERO, s), Color(0.005, 0.012, 0.01, 0.86 * a))
		_txt(Story.t(Story.CHOICE_TEXT["ask"]), Vector2(s.x * 0.5, s.y * 0.17), int(64 * k), Color(0.95, 0.88, 0.62, a), _title)
		for i in 2:
			var key: String = KEYS[i]
			var e: Dictionary = Story.ENDINGS[key]
			var c := Vector2(s.x * (0.32 + 0.36 * float(i)), s.y * 0.43)
			var on := sel == i
			var la := a * (1.0 if on else 0.55)
			var r := 110.0 * k
			# işaret: ikisi de aynı motiften; biri halkayı kapatır, öteki ışığı on ikiye dağıtır (aynı ağırlıkta)
			if on:
				draw_circle(c, r * 1.55, Color(0.95, 0.88, 0.62, 0.06 * a))
			if key == "name":
				VoidMark.draw(self, c, r, la * 0.9)
				VoidMark.draw_stars13(self, c, r * 0.8, la, Color(0.95, 0.86, 0.55))
			else:
				VoidMark.draw(self, c, r, la * 0.9)
				for j in 12:
					var ang := -PI * 0.5 + TAU * (float(j) + 0.5) / 12.0 + t * 0.15
					var pp := c + Vector2(cos(ang), sin(ang)) * r * (0.45 + 0.12 * sin(t * 2.0 + float(j)))
					draw_circle(pp, 4.0 * k, Color(0.95, 0.92, 0.8, 0.85 * la))
			var lab := Story.t(e["label"])
			_txt(lab, c + Vector2(0, r * 1.55 + 40.0 * k), int(52 * k), Color(0.95, 0.88, 0.62, la), _title)
			var cost := Story.t(e["cost"])
			var fs := _fit(cost, int(30 * k), s.x * 0.34, _sf)
			_txt(cost, c + Vector2(0, r * 1.55 + 96.0 * k), fs, Color(0.94, 0.92, 0.84, la), _sf)
			if on:
				var y := c.y + r * 1.55 + 120.0 * k
				draw_line(Vector2(c.x - 150.0 * k, y), Vector2(c.x + 150.0 * k, y), Color(0.95, 0.88, 0.62, 0.8 * a), 2.0)
		var key_a := "X" if load("res://scripts/game_data.gd").input_mode == "pad" else "E"
		var key_b := "B" if key_a == "X" else "Esc"
		var y2 := s.y * 0.86
		if wait_host:
			_txt(Story.t(Story.CHOICE_TEXT["host"]), Vector2(s.x * 0.5, y2), int(32 * k), Color(0.85, 0.88, 1.0, a * (0.6 + 0.4 * sin(t * 2.5))), _sf)
		elif confirming:
			var q := Story.t(Story.ENDINGS[KEYS[sel]]["label"]) + " · " + Story.t(Story.CHOICE_TEXT["confirm"]) % [key_a, key_b]
			draw_rect(Rect2(s.x * 0.18, y2 - 44.0 * k, s.x * 0.64, 64.0 * k), Color(0.0, 0.0, 0.0, 0.6 * a))
			_txt(q, Vector2(s.x * 0.5, y2), _fit(q, int(32 * k), s.x * 0.6, _sf), Color(1.0, 0.94, 0.78, a), _sf)
			if coop:
				var parts: Array = []
				for p in 2:
					parts.append((Story.t(Story.CHOICE_TEXT["p"]) % (p + 1)) + (" ✓" if ok[p] else " …"))
				_txt("   ".join(parts) + "   —   " + Story.t(Story.CHOICE_TEXT["both"]), Vector2(s.x * 0.5, y2 + 50.0 * k), int(30 * k), Color(0.85, 0.88, 1.0, a), _sf)
		else:
			var hint := "◀ ▶   [%s]" % key_a
			_txt(hint, Vector2(s.x * 0.5, y2), int(30 * k), Color(0.8, 0.82, 0.92, 0.8 * a), _sf)


## Son sahnesi: açılıştaki gök (aynı yerler, aynı takımyıldızları), yazısız; yalnız sondaki söz(ler)
class EndScene extends "res://scripts/story_intro.gd":
	var ending := "name"
	var _ports := {}

	func dur() -> float:
		return 18.5 if ending == "name" else 21.0

	func _process(delta: float) -> void:
		t += delta
		if _end < 0.0 and t >= dur() - 1.0:
			_end = t
		if _end >= 0.0 and t - _end > 1.0:
			finished.emit()
			queue_free()
			return
		queue_redraw()

	## 12'li düzen: boşluk kapanınca on iki takımyıldızı eşit aralığa yayılır
	func pos12(i: int) -> Vector2:
		var s := get_viewport_rect().size
		var a := PI + TAU * (float(i) + 0.33) / 12.0 - TAU * 0.5 / 13.0
		return Vector2(s.x * (0.5 + 0.40 * cos(a)), s.y * (0.5 + 0.33 * sin(a)))

	func _sign_at(i: int, close: float) -> Vector2:
		return slot_pos(_sign_slot(i)).lerp(pos12(i), close)

	func _draw_sign(i: int, o: Vector2, a: float, boost: float) -> void:
		var k := get_viewport_rect().size.y / 1080.0
		var c: Dictionary = BirthChart.CONSTELLATIONS[i]
		var pts: Array = c["pts"]
		var segs: Array = c["segs"]
		var r := 87.0 * k
		var col: Color = COLS[i]
		for q in range(0, segs.size(), 2):
			draw_line(o + pts[segs[q]] * r, o + pts[segs[q + 1]] * r, Color(col.r, col.g, col.b, (0.45 + 0.3 * boost) * a), 1.8 * k)
		for pi in pts.size():
			var p: Vector2 = pts[pi]
			var br := 0.55 + 0.45 * fposmod(sin(float(pi * 7 + i * 13)) * 43758.55, 1.0)
			draw_circle(o + p * r, 9.0 * k * (1.0 + boost) * br, Color(col.r, col.g, col.b, 0.12 * a))
			draw_circle(o + p * r, 2.6 * k * (1.0 + 0.5 * boost) * br, Color(1, 1, 1, 0.95 * a * br))
		var g := String(Story.GLYPH[Story.SIGNS[i]]) + "︎"
		var gf := UI.symbol_font()
		var gw := gf.get_string_size(g, HORIZONTAL_ALIGNMENT_LEFT, -1, int(26 * k)).x
		draw_string(gf, o + Vector2(-gw * 0.5, r + 44.0 * k), g, HORIZONTAL_ALIGNMENT_LEFT, -1, int(26 * k), Color(col.r, col.g, col.b, 0.55 * a))

	func _say(who: Array, line: Array, at: float, ptex_id: String, y: float) -> void:
		var s := get_viewport_rect().size
		var k := s.y / 1080.0
		var fade := 1.0 if _end < 0.0 else clampf(1.0 - (t - _end), 0.0, 1.0)
		var la := clampf((t - at) * 1.5, 0.0, 1.0) * fade
		if la <= 0.01:
			if _ports.has(ptex_id):
				_ports[ptex_id].modulate.a = 0.0
			return
		var txt := "“" + Story.t(line) + "”"
		var fs := int(34 * k)
		var w := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var tex = load("res://scripts/portraits.gd").tex(ptex_id)
		var ph := 150.0 * k
		var pw := 0.0
		if tex != null:
			pw = ph * float(tex.get_width()) / float(maxi(tex.get_height(), 1))
		var total := pw + 26.0 * k + maxf(w, 200.0 * k)
		var x0 := s.x * 0.5 - total * 0.5
		draw_rect(Rect2(x0 - 30.0 * k, y - ph * 0.5 - 14.0 * k, total + 60.0 * k, ph + 28.0 * k), Color(0.003, 0.006, 0.02, 0.72 * la))
		if tex != null:
			# doku bu sınıfın _draw'ında beyaz çıkıyordu (Adım 20 çekimi); portre çocuk TextureRect ile
			var tr_: TextureRect = _ports.get(ptex_id)
			if tr_ == null:
				tr_ = TextureRect.new()
				tr_.texture = tex
				tr_.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				tr_.stretch_mode = TextureRect.STRETCH_SCALE
				tr_.mouse_filter = Control.MOUSE_FILTER_IGNORE
				add_child(tr_)
				_ports[ptex_id] = tr_
			tr_.position = Vector2(x0, y - ph * 0.5)
			tr_.size = Vector2(pw, ph)
			tr_.modulate = Color(1, 1, 1, la)
		var tx := x0 + pw + 26.0 * k
		draw_string(UI.font(), Vector2(tx, y - 18.0 * k), Story.t(who), HORIZONTAL_ALIGNMENT_LEFT, -1, int(26 * k), Color(0.95, 0.86, 0.55, 0.9 * la))
		draw_string_outline(_font, Vector2(tx, y + 30.0 * k), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, Color(0, 0, 0.02, 0.8 * la))
		draw_string(_font, Vector2(tx, y + 30.0 * k), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.98, 0.95, 0.86, la))

	func _draw() -> void:
		var s := get_viewport_rect().size
		var k := s.y / 1080.0
		var fade := clampf(t * 1.2, 0.0, 1.0) * (1.0 if _end < 0.0 else clampf(1.0 - (t - _end), 0.0, 1.0))
		draw_rect(Rect2(Vector2.ZERO, s), Color(0.005, 0.008, 0.03, fade))
		var gap := slot_pos(8)
		var focus := s * 0.5
		for st in _stars:
			var p := Vector2(st[0].x * s.x, st[0].y * s.y)
			var tw := 0.45 + 0.35 * sin(t * 1.3 + float(st[2]) * 20.0)
			draw_circle(p, float(st[1]) * k, Color(0.82, 0.86, 1.0, tw * (0.25 + 0.5 * float(st[3])) * fade))
		for d in _dust:
			var p := Vector2(d[0].x * s.x, d[0].y * s.y)
			var a := (0.05 + 0.1 * float(d[2])) * (1.0 - clampf(float(d[3]) * 6.0, 0.0, 0.85)) * fade
			draw_circle(p, float(d[1]) * k * 0.7, Color(0.95, 0.92, 1.0, a))
		var on := clampf((t - 0.6) * 0.9, 0.0, 1.0) * fade
		if ending == "name":
			# Adım 20 düzeltme: on üçüncü takımyıldızı önce ekranın ortasında büyük yanar (ad altında), sonra küçülüp
			# Akrep ile Yay arasındaki yerine, çembere yerleşir; orada halka kapanır.
			var settle := smoothstep(9.6, 12.2, t)
			var dim12 := 1.0 - 0.55 * smoothstep(2.0, 3.0, t) * (1.0 - smoothstep(10.0, 12.0, t))
			for i in 12:
				_draw_sign(i, slot_pos(_sign_slot(i)), on * dim12, 0.0)
			var k1 := smoothstep(2.6, 7.0, t)
			VoidMark.draw(self, gap, 58.0 * k, on * (1.0 - smoothstep(2.0, 3.0, t)) * 0.9)
			var col := Color(0.98, 0.88, 0.58)
			var cpos := focus.lerp(gap, settle * settle * (3.0 - 2.0 * settle))
			var r13 := lerpf(290.0, 92.0, settle) * k
			var sw := lerpf(4.0, 2.2, settle) * k
			var segs := VoidMark.SEGS13
			var nseg := int(floor(k1 * float(segs.size() / 2)))
			var glow := 1.0 + 0.6 * (1.0 - settle)
			for q in range(0, mini(nseg, segs.size() / 2) * 2, 2):
				draw_line(cpos + VoidMark.STARS13[segs[q]] * r13, cpos + VoidMark.STARS13[segs[q + 1]] * r13, Color(col.r, col.g, col.b, 0.85 * on), sw, true)
			for i in VoidMark.STARS13.size():
				var sa := clampf((t - 2.6 - 0.32 * float(i)) * 2.0, 0.0, 1.0) * on
				draw_circle(cpos + VoidMark.STARS13[i] * r13, 12.0 * k * glow * lerpf(2.2, 1.0, settle), Color(col.r, col.g, col.b, 0.18 * sa))
				draw_circle(cpos + VoidMark.STARS13[i] * r13, 3.4 * k * lerpf(2.0, 1.0, settle), Color(1, 1, 1, sa))
			if t > 11.6:
				draw_arc(gap, 58.0 * k * (r13 / (92.0 * k)), 0.0, TAU, 96, Color(col.r, col.g, col.b, 0.8 * on * smoothstep(11.6, 12.6, t)), 2.6 * k, true)
			var na := clampf((t - 7.2) * 1.0, 0.0, 1.0) * fade * (1.0 - smoothstep(9.4, 10.4, t))
			if na > 0.01:
				var nm := Story.t(Story.NAME)
				var nf := UI.font()
				var nfs := int(84 * k)
				var nw := nf.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x
				draw_string(nf, Vector2(s.x * 0.5 - nw * 0.5, focus.y + 290.0 * k * 1.12 + 90.0 * k), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs, Color(0.98, 0.88, 0.58, na))
			var e: Dictionary = Story.ENDINGS["name"]
			_say(e["say"][0][0], e["say"][0][1], 12.8, "ayana", s.y * 0.8)
		else:
			var close := smoothstep(7.5, 10.5, t)
			# ışık on ikiye dağılır: her takımyıldızına bir ışık gider, varınca parlar
			for i in 12:
				var arrive := 4.1 + 0.25 * float(i)
				var boost := clampf(1.0 - absf(t - arrive - 0.5) * 1.2, 0.0, 1.0) if t > arrive else 0.0
				_draw_sign(i, _sign_at(i, close), on, boost + 0.3 * clampf(t - arrive, 0.0, 1.0))
			var core := clampf((t - 1.5) * 1.0, 0.0, 1.0) * (1.0 - smoothstep(3.2, 4.2, t))
			VoidMark.draw(self, gap, 58.0 * k * (1.0 - 0.8 * close), on * (1.0 - smoothstep(6.0, 9.5, t)) * 0.9)
			draw_circle(gap, 14.0 * k, Color(0.98, 0.95, 0.85, 0.9 * core * on))
			draw_circle(gap, 30.0 * k, Color(0.98, 0.95, 0.85, 0.2 * core * on))
			for i in 12:
				var u := clampf((t - 3.2) / (0.9 + 0.25 * float(i)), 0.0, 1.0)
				if u <= 0.0 or u >= 1.0:
					continue
				var dst := _sign_at(i, close)
				var p := gap.lerp(dst, u * u * (3.0 - 2.0 * u)) + Vector2(0, -sin(u * PI) * 60.0 * k)
				draw_circle(p, 5.0 * k, Color(1.0, 0.97, 0.88, on))
				draw_circle(p, 13.0 * k, Color(1.0, 0.97, 0.88, 0.2 * on))
			var e2: Dictionary = Story.ENDINGS["nameless"]
			_say(e2["say"][0][0], e2["say"][0][1], 11.0, "saturn", s.y * 0.74)
			_say(e2["say"][1][0], e2["say"][1][1], 14.5, "ayana", s.y * 0.9)
		if t > 1.0 and _end < 0.0:
			var sk := Story.skip_line()
			var fs2 := int(20 * k)
			var w2 := _font.get_string_size(sk, HORIZONTAL_ALIGNMENT_LEFT, -1, fs2).x
			draw_string(_font, Vector2(s.x - w2 - 40.0 * k, s.y - 36.0 * k), sk, HORIZONTAL_ALIGNMENT_LEFT, -1, fs2, Color(0.75, 0.77, 0.9, 0.65 * fade))
