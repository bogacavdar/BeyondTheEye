extends CanvasLayer
## DOKUNMATİK KONTROLLER (telefon/tablet)
## Sol yarıda yüzen sanal çubuk (dokunduğun yer merkez olur), sağda saldırı kümesi.
## Nişan otomatik: en yakın düşmana döner (hero._pad_aim).
##  - Ekranın sağ yarısına TEK DOKUNUŞ: o noktaya saldırır (yakındaki düşmana yapışır)
##  - ÇİFT DOKUNUŞ: o yöne atılır
##  - Yetenek düğmesini SÜRÜKLE: hedef göstergesi çıkar, bırakınca oraya atar; sürüklemeden bırakırsan otomatik nişan
## Her düğme bir giriş eylemine basar/bırakır; böylece oyunun geri kalanı klavyeyle aynı şekilde çalışır.

const UI = preload("res://scripts/ui_style.gd")
const CombatHud = preload("res://scripts/combat_hud.gd")

var hub_mode := false          # gözlemevi: saldırı yerine etkileşim düğmesi
var hero = null                # bekleme sürelerini göstermek için
var hud = null                 # dövüş odası: KULLAN düğmesi yalnızca kapı menzilinde (hud.prompt dolu) görünür (T-15)
var highlight: Array = []
var combat_idle := false       # T-29: kapılar çıkmış, düşman yok: saldırı yayı %25 saydam ve dokunulmaz
const ARC_ACTIONS := ["heavy", "skill_1", "skill_2", "skill_3", "parry"]      # öğretici: etrafında altın halka parlayacak eylemler ("move" = sol çubuk)

var _view: Control
var _arc_view: Control
var _buttons: Array = []       # [{action, label, pos, r, sub}]
var _touch := {}               # parmak no -> düğme indeksi ya da -1 (çubuk)
var _stick_idx := -999
var _stick_c := Vector2.ZERO
var _stick_v := Vector2.ZERO
var _pressed := {}             # düğme indeksi -> true
var _skill_drag := {}          # parmak no -> {"i": düğme, "cur": konum}
var _last_tap_t := -10.0
var _last_tap_p := Vector2.ZERO
var _clock := 0.0
const DRAG_MIN := 35.0         # bundan kısa sürükleme = otomatik nişan
const DRAG_MAX := 210.0        # tam menzil için sürükleme uzunluğu (piksel)
const SKILL_RANGE := 10.0      # yetenek hedefinin en uzak mesafesi (m)


func _ready() -> void:
	layer = 40
	# duraklatma sırasında da parmak bırakmalarını duymalı (yoksa çubuk basılı kalır)
	process_mode = Node.PROCESS_MODE_ALWAYS
	_view = Control.new()
	_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view.draw.connect(_draw_view)
	add_child(_view)
	_arc_view = Control.new()
	_arc_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	_arc_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_arc_view.draw.connect(_draw_arc_view)
	add_child(_arc_view)
	get_viewport().size_changed.connect(_layout)
	_layout()


func _layout() -> void:
	# Düzen ekran yüksekliğine göre ölçeklenir (u = 1 birim); saldırı düğmesinin etrafında bir yay:
	# ağır, 1, 2, 3, parry yayın üstünde; atılma sağ üstte; gözlemevinde ayrıca KULLAN
	var s := _view.get_viewport_rect().size
	var W := s.x
	var H := s.y
	var u := H / 1080.0
	_buttons.clear()
	var c := Vector2(W - 235.0 * u, H - 235.0 * u)
	_buttons.append({"action": "fire", "label": "⚔", "pos": c, "r": 112.0 * u, "sub": "ATTACK"})
	var arc := [["heavy", "Q", "HEAVY", -1], ["skill_1", "1", "", 0], ["skill_2", "2", "", 1], ["skill_3", "3", "", 2], ["parry", "◈", "PARRY", -1]]
	for i in arc.size():
		var ang := deg_to_rad(168.0 + 24.0 * float(i))
		var b := {"action": arc[i][0], "label": arc[i][1], "pos": c + Vector2(cos(ang), sin(ang)) * 272.0 * u, "r": 56.0 * u, "sub": arc[i][2]}
		if int(arc[i][3]) >= 0:
			b["skill"] = int(arc[i][3])
		_buttons.append(b)
	_buttons.append({"action": "dash", "label": "»", "pos": Vector2(W - 100.0 * u, H - 440.0 * u), "r": 66.0 * u, "sub": "DASH"})
	_buttons.append({"action": "interact", "label": "", "pos": Vector2(W - 120.0 * u, H - 640.0 * u), "r": 66.0 * u, "sub": "USE"})
	_buttons.append({"action": "pause", "label": "II", "pos": Vector2(W - 80.0 * u, 160.0 * u), "r": 46.0 * u, "sub": ""})
	_view.queue_redraw()
	if _arc_view != null:
		_arc_view.queue_redraw()


## Telefon arka plana gidince ya da oyun duraklayınca basılı kalan her şeyi bırak
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_reset_all()


func _reset_all() -> void:
	_set_stick(Vector2.ZERO)
	_stick_idx = -999
	for i in _pressed.keys():
		Input.action_release(String(_buttons[i]["action"]))
	_pressed.clear()
	_touch.clear()
	_skill_drag.clear()
	Input.action_release("sprint")


var _was_paused := false


func _process(d: float) -> void:
	_clock += d
	# oyun duraklayınca (menü, lütuf seçimi) basılı kalanları bırak
	var p := get_tree().paused
	if p and not _was_paused:
		_reset_all()
	_was_paused = p
	_view.queue_redraw()
	if _arc_view != null:
		_arc_view.queue_redraw()


func _input(event: InputEvent) -> void:
	if get_tree().paused:
		# menüler açıkken dokunuşlar düğmelere gitsin (bırakmalar yine işlenir)
		return
	if event is InputEventScreenTouch:
		var st := event as InputEventScreenTouch
		if st.pressed and not st.canceled:
			# aynı parmak için bırakma kaybolduysa önce eskisini temizle
			if _touch.has(st.index):
				var old: int = _touch[st.index]
				if old >= 0:
					_release(old)
				elif st.index == _stick_idx:
					_set_stick(Vector2.ZERO)
					_stick_idx = -999
				_touch.erase(st.index)
				_skill_drag.erase(st.index)
			var bi := _button_at(st.position)
			if bi >= 0:
				_touch[st.index] = bi
				if _buttons[bi].has("skill"):
					# yetenek: basınca değil bırakınca atılır (sürükleyerek nişan alınabilsin)
					_skill_drag[st.index] = {"i": bi, "cur": st.position}
					_pressed[bi] = true
				else:
					_press(bi)
			elif st.position.x < _view.get_viewport_rect().size.x * 0.45:
				if _stick_idx == -999:
					_touch[st.index] = -1
					_stick_idx = st.index
					_stick_c = st.position
					_stick_v = Vector2.ZERO
			else:
				_tap(st.position)
		else:
			if _skill_drag.has(st.index):
				_release_skill(st.index)
				_touch.erase(st.index)
			elif _touch.has(st.index):
				var bi2: int = _touch[st.index]
				if bi2 >= 0:
					_release(bi2)
				else:
					_set_stick(Vector2.ZERO)
					_stick_idx = -999
				_touch.erase(st.index)
	elif event is InputEventScreenDrag:
		var dr := event as InputEventScreenDrag
		if _skill_drag.has(dr.index):
			_skill_drag[dr.index]["cur"] = dr.position
		elif dr.index == _stick_idx:
			var v := (dr.position - _stick_c) / 120.0
			if v.length() > 1.0:
				# parmak çok uzaklaşırsa merkez peşinden gelir
				_stick_c = dr.position - v.normalized() * 120.0
				v = v.normalized()
			_set_stick(v)


## Boş alana dokunuş: tek -> saldırı, çift -> atılma
func _tap(p: Vector2) -> void:
	if hero == null or not is_instance_valid(hero) or not hero.has_method("ground_point"):
		return
	var gp: Vector3 = hero.ground_point(p)
	if _clock - _last_tap_t < 0.3 and p.distance_to(_last_tap_p) < 160.0:
		_last_tap_t = -10.0
		hero.touch_dash(gp)
		return
	_last_tap_t = _clock
	_last_tap_p = p
	hero.touch_aim(gp, 0.35)
	_pulse("fire")


func _pulse(action: String) -> void:
	Input.action_press(action)
	get_tree().create_timer(0.08, true, false, true).timeout.connect(Input.action_release.bind(action))


## Sürüklenen yeteneğin dünyadaki hedefi (sürükleme kısaysa null)
func _skill_target(idx: int):
	if not _skill_drag.has(idx) or hero == null or not is_instance_valid(hero) or hero.camera == null:
		return null
	var sd: Dictionary = _skill_drag[idx]
	var b: Dictionary = _buttons[int(sd["i"])]
	var v: Vector2 = sd["cur"] - b["pos"]
	if v.length() < DRAG_MIN:
		return null
	var basis: Basis = hero.camera.global_transform.basis
	var fwd := -basis.z
	fwd.y = 0.0
	fwd = fwd.normalized()
	var right := basis.x
	right.y = 0.0
	right = right.normalized()
	var dir := (right * v.x - fwd * v.y).normalized()
	var dist := clampf((v.length() - DRAG_MIN) / (DRAG_MAX - DRAG_MIN), 0.05, 1.0) * SKILL_RANGE
	var hp: Vector3 = hero.global_position
	return Vector3(hp.x, 0.0, hp.z) + dir * dist


func _release_skill(idx: int) -> void:
	var sd: Dictionary = _skill_drag[idx]
	var bi: int = sd["i"]
	var tgt = _skill_target(idx)
	if tgt != null and hero.has_method("touch_aim"):
		hero.touch_aim(tgt, 0.45)
	_skill_drag.erase(idx)
	_pressed.erase(bi)
	_pulse(String(_buttons[bi]["action"]))


## KULLAN düğmesi: Gözlemevi'nde hep, dövüş odasında yalnızca etkileşim menzilinde (T-15)
func _use_visible() -> bool:
	if hub_mode:
		return true
	return hud != null and is_instance_valid(hud) and String(hud.prompt) != ""


## T-61: ekrandaki bir daire (madalyon) herhangi bir dokunmatik düğmenin alanına (alt yazısı dahil) düşüyor mu
func overlaps(p: Vector2, r: float) -> bool:
	for b in _buttons:
		var bp: Vector2 = b["pos"]
		var br: float = float(b["r"])
		if p.distance_to(bp) < r + br + 10.0 or p.distance_to(bp + Vector2(0, br + 22.0)) < r + 20.0:
			return true
	return false


func _button_at(p: Vector2) -> int:
	for i in _buttons.size():
		var b: Dictionary = _buttons[i]
		if String(b["action"]) == "interact" and not _use_visible():
			continue
		if combat_idle and ARC_ACTIONS.has(String(b["action"])):
			continue
		if p.distance_to(b["pos"]) <= float(b["r"]) * 1.15:
			return i
	return -1


func _press(i: int) -> void:
	_pressed[i] = true
	Input.action_press(String(_buttons[i]["action"]))


func _release(i: int) -> void:
	_pressed.erase(i)
	Input.action_release(String(_buttons[i]["action"]))


func _set_stick(v: Vector2) -> void:
	_stick_v = v
	# çubuk sonuna kadar itilince koş
	if v.length() > 0.97:
		Input.action_press("sprint")
	else:
		Input.action_release("sprint")
	var dz := 0.15
	_axis_action("move_right", v.x if v.x > dz else 0.0)
	_axis_action("move_left", -v.x if v.x < -dz else 0.0)
	_axis_action("move_down", v.y if v.y > dz else 0.0)
	_axis_action("move_up", -v.y if v.y < -dz else 0.0)


func _axis_action(a: String, strength: float) -> void:
	if strength > 0.0:
		Input.action_press(a, clampf(strength, 0.0, 1.0))
	else:
		Input.action_release(a)


func _exit_tree() -> void:
	for a in ["move_right", "move_left", "move_up", "move_down"]:
		Input.action_release(a)
	for i in _pressed.keys():
		Input.action_release(String(_buttons[i]["action"]))
	for a in ["fire", "skill_1", "skill_2", "skill_3", "dash"]:
		Input.action_release(a)


# ---------------------------------------------------------------- çizim

func _draw_view() -> void:
	if get_tree().paused:
		return
	var gold := UI.GOLD
	var font := UI.font()
	var sym := UI.symbol_font()
	# çubuk
	if _stick_idx != -999:
		_view.draw_circle(_stick_c, 120.0, Color(0.02, 0.03, 0.1, 0.35))
		_view.draw_arc(_stick_c, 120.0, 0.0, TAU, 48, Color(gold.r, gold.g, gold.b, 0.5), 3.0)
		_view.draw_circle(_stick_c + _stick_v * 120.0, 52.0, Color(gold.r, gold.g, gold.b, 0.55))
	else:
		var s := _view.get_viewport_rect().size
		var c := Vector2(250, s.y - 250)
		_view.draw_arc(c, 120.0, 0.0, TAU, 48, Color(gold.r, gold.g, gold.b, 0.18), 2.0)
		_view.draw_circle(c, 46.0, Color(gold.r, gold.g, gold.b, 0.15))
	# öğretici vurgusu: sol çubuk
	if highlight.has("move"):
		var pulse0 := 0.5 + 0.5 * sin(_clock * 6.0)
		var sc := _stick_c if _stick_idx != -999 else Vector2(250, _view.get_viewport_rect().size.y - 250)
		_view.draw_arc(sc, 136.0 + 8.0 * pulse0, 0.0, TAU, 56, Color(gold.r, gold.g, gold.b, 0.6 + 0.4 * pulse0), 5.0)
	# yetenek hedef göstergesi
	for k in _skill_drag.keys():
		var sd: Dictionary = _skill_drag[k]
		var bp: Vector2 = _buttons[int(sd["i"])]["pos"]
		var cur: Vector2 = sd["cur"]
		_view.draw_line(bp, cur, Color(gold.r, gold.g, gold.b, 0.5), 3.0)
		_view.draw_circle(cur, 26.0, Color(gold.r, gold.g, gold.b, 0.5))
		var tgt = _skill_target(k)
		if tgt != null and hero.camera != null:
			var cam: Camera3D = hero.camera
			var hs := cam.unproject_position(hero.global_position + Vector3(0, 0.1, 0))
			var ts := cam.unproject_position(tgt + Vector3(0, 0.1, 0))
			_view.draw_line(hs, ts, Color(1.0, 0.95, 0.7, 0.8), 4.0)
			_view.draw_arc(ts, 46.0, 0.0, TAU, 40, Color(1.0, 0.95, 0.7, 0.95), 4.0)
			_view.draw_circle(ts, 10.0, Color(1.0, 0.95, 0.7, 0.9))
	for i in _buttons.size():
		var b: Dictionary = _buttons[i]
		if String(b["action"]) == "interact" and not _use_visible():
			continue
		if ARC_ACTIONS.has(String(b["action"])):
			continue   # saldırı yayı ayrı katmanda (T-29: kapı zamanında %25 saydam)
		_draw_button(_view, i)


## Saldırı yayı: ayrı katman, kapı zamanında %25 saydam
func _draw_arc_view() -> void:
	if get_tree().paused:
		return
	_arc_view.modulate.a = 0.25 if combat_idle else 1.0
	for i in _buttons.size():
		if ARC_ACTIONS.has(String(_buttons[i]["action"])):
			_draw_button(_arc_view, i)


func _draw_button(cv: Control, i: int) -> void:
	var gold := UI.GOLD
	var font := UI.font()
	var sym := UI.symbol_font()
	var b: Dictionary = _buttons[i]
	var p: Vector2 = b["pos"]
	var r: float = b["r"]
	var on := _pressed.has(i)
	var rd := 1.0
	if b.has("skill") and hero != null and is_instance_valid(hero):
		var idx: int = b["skill"]
		rd = 1.0 - clampf(float(hero.skill_cd[idx]) / float(hero.SKILL_CD[idx]), 0.0, 1.0)
	elif String(b["action"]) == "dash" and hero != null and is_instance_valid(hero) and hero.get("dash_cd") != null:
		rd = 1.0 if float(hero.dash_cd) <= 0.0 else 0.4
	elif String(b["action"]) == "heavy" and hero != null and is_instance_valid(hero) and float(hero.heavy_cd_max) > 0.0:
		rd = 1.0 - clampf(float(hero.heavy_cd) / float(hero.heavy_cd_max), 0.0, 1.0)
	if String(b["action"]) == "heavy" and hero != null and is_instance_valid(hero) and hero.get("fin") != null and hero.state != "finish" and hero.Finisher.target(hero) != null:
		# diz çökmüş düşman menzilde: ağır düğmesi bitirici olur
		rd = 1.0
		cv.draw_arc(p, r + 9.0, 0.0, TAU, 48, Color(hero.Poise.LINE, 0.75 + 0.25 * sin(_clock * 9.0)), 5.0)
	if highlight.has(String(b["action"])):
		var pulse := 0.5 + 0.5 * sin(_clock * 6.0)
		cv.draw_circle(p, r + 18.0 + 6.0 * pulse, Color(gold.r, gold.g, gold.b, 0.15 + 0.15 * pulse))
		cv.draw_arc(p, r + 14.0 + 6.0 * pulse, 0.0, TAU, 48, Color(gold.r, gold.g, gold.b, 0.6 + 0.4 * pulse), 5.0)
	var use_lit := String(b["action"]) == "interact" and not hub_mode
	if use_lit:
		# T-61: kapı menzilinde KULLAN tam parlak ve nabız halkalı
		var pu := 0.5 + 0.5 * sin(_clock * 6.0)
		cv.draw_circle(p, r + 16.0 + 8.0 * pu, Color(gold.r, gold.g, gold.b, 0.18 + 0.12 * pu))
		cv.draw_arc(p, r + 12.0 + 8.0 * pu, 0.0, TAU, 48, Color(gold.r, gold.g, gold.b, 0.7 + 0.3 * pu), 5.0)
	cv.draw_circle(p, r, Color(0.02, 0.03, 0.1, 0.85 if use_lit else (0.55 if on else 0.38)))
	if rd < 1.0:
		cv.draw_arc(p, r - 6.0, -PI * 0.5, -PI * 0.5 + TAU * rd, 48, Color(gold.r, gold.g, gold.b, 0.8), 6.0)
	cv.draw_arc(p, r, 0.0, TAU, 48, Color(gold.r, gold.g, gold.b, (0.95 if on else 0.6) * (1.0 if rd >= 1.0 else 0.5)), 3.0)
	var lbl := String(b["label"])
	var icon := ""
	if String(b["action"]) == "heavy":
		icon = "heavy"
	elif b.has("skill") and hero != null and is_instance_valid(hero) and hero.get("kit") != null:
		icon = String(hero.kit["skills"][int(b["skill"])]["type"])
	if icon != "":
		# T-16: ağır saldırı ve yetenek düğmelerinde HUD'daki simge
		CombatHud.draw_icon(cv, icon, p, r * 0.42, Color(1.0, 0.95, 0.85, 0.95 * (1.0 if rd >= 1.0 else 0.55)))
		lbl = ""
	var fs := int(r * 0.6)
	var f: Font = sym if lbl in ["⚔", "◈", "»", "»»"] else font
	var w := f.get_string_size(lbl, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	cv.draw_string(f, p + Vector2(-w * 0.5, fs * 0.35), lbl, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(1.0, 0.95, 0.85, 0.95 * (1.0 if rd >= 1.0 else 0.55)))
	var sub := tr(String(b["sub"]))
	if String(b["action"]) == "parry" and TranslationServer.get_locale().begins_with("tr"):
		sub = "SAVUŞTURMA"   # masaüstü beceri çubuğuyla aynı
	if b.has("skill") and hero != null and is_instance_valid(hero) and hero.get("kit") != null:
		sub = tr(String(hero.kit["skills"][int(b["skill"])]["name"]))
	if sub != "":
		# T-29: alt etiket en fazla 2r+16 px; sığmazsa yazı 14'e kadar küçülür, yine sığmazsa iki satır
		# telefon (Adım 18 sonrası): etiketler telefonda okunur boyda (eskisinin ~1,5 katı)
		var max_w := (2.0 * r + 16.0) * 1.5
		var sfs := 27
		while sfs > 21 and font.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x > max_w:
			sfs -= 1
		var sub_lines: Array = [sub]
		if font.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x > max_w and sub.contains(" "):
			var words := sub.split(" ")
			var half := int(ceil(words.size() / 2.0))
			sub_lines = [" ".join(words.slice(0, half)), " ".join(words.slice(half))]
		# Telefon (Adım 18 sonrası): yay üstündeki düğmelerin etiketi düğmenin altına değil, saldırı merkezinden dışarı
		# doğru yana yazılır; alttaki yazı komşu düğmenin dairesine biniyordu (TAKIMYILDIZI ADIMI, IŞIK DALGASI)
		if ARC_ACTIONS.has(String(b["action"])) and not use_lit:
			var c0: Vector2 = _buttons[0]["pos"]
			var dv := (p - c0).normalized()
			var bw := 0.0
			for sl0 in sub_lines:
				bw = maxf(bw, font.get_string_size(String(sl0), HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x)
			var bh := float(sub_lines.size()) * (sfs + 2.0)
			var an := p + dv * (r + 10.0)
			var tl := an + Vector2(-bw if dv.x < -0.35 else (-bw * 0.5 if absf(dv.x) <= 0.35 else 0.0), -bh if dv.y < -0.35 else (-bh * 0.5 if absf(dv.y) <= 0.35 else 0.0))
			for li in sub_lines.size():
				var sl := String(sub_lines[li])
				var sw := font.get_string_size(sl, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x
				var lx := tl.x + (bw - sw if dv.x < -0.35 else (bw - sw) * 0.5)
				cv.draw_string(font, Vector2(lx, tl.y + sfs * 0.85 + float(li) * (sfs + 2.0)), sl, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs, Color(gold.r, gold.g, gold.b, 0.75))
			return
		for li in sub_lines.size():
			var sl := String(sub_lines[li])
			var sw := font.get_string_size(sl, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x
			if use_lit:
				sfs = 36
				sw = font.get_string_size(sl, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x
				cv.draw_rect(Rect2(p + Vector2(-sw * 0.5 - 12.0, -sfs * 0.5 - 8.0), Vector2(sw + 24.0, sfs + 14.0)), Color(0.01, 0.015, 0.05, 0.92))
				cv.draw_rect(Rect2(p + Vector2(-sw * 0.5 - 12.0, -sfs * 0.5 - 8.0), Vector2(sw + 24.0, sfs + 14.0)), gold, false, 2.0)
				cv.draw_string(font, p + Vector2(-sw * 0.5, sfs * 0.4), sl, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs, Color(1.0, 0.95, 0.8))
				continue
			cv.draw_string(font, p + Vector2(-sw * 0.5, r + 22.0 + float(li) * (sfs + 2.0)), sl, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs, Color(gold.r, gold.g, gold.b, 0.75))
