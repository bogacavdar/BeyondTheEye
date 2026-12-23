extends Control
## LÜTUF SEÇİMİ: gezegen ortada 3D olarak döner, ekran gezegenin rengiyle parlar,
## 3 lütuf kartı aşağıdan kayarak gelir. Birini seçersin. Seçim sırasında oyun durur.

signal picked(id: String)

var extra_card := false   # Adım 18, Yabancı olayı: bir sonraki lütuf seçiminde dördüncü kart
var force_duo := false    # Adım 18, Dilek Kuyusu: koşul varsa kartlardan biri kavuşum

const UI = preload("res://scripts/ui_style.gd")
const Boons = preload("res://scripts/boons.gd")
const GameData = preload("res://scripts/game_data.gd")
const PlanetView = preload("res://scripts/planet_view.gd")
const WBoons = preload("res://scripts/weapon_boons.gd")
const Weapons = preload("res://scripts/celestial_weapons.gd")

var _row: HBoxContainer
var _evo_line: Label
var _title: Label
var _sub: Label
var _glow: TextureRect
var _sky
var _planet_slot: CenterContainer
var _planet_view
var _col := Color(1, 0.85, 0.5)
var _t := 0.0
var _choosing := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = UI.theme()
	visible = false
	var bg := ColorRect.new()
	bg.color = Color(0.01, 0.015, 0.05, 0.86)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	# gezegen renginde büyük, yumuşak bir ışık
	_glow = TextureRect.new()
	var gt := GradientTexture2D.new()
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.33)
	gt.fill_to = Vector2(0.5, 1.0)
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 0.5))
	g.set_color(1, Color(1, 1, 1, 0.0))
	gt.gradient = g
	gt.width = 512
	gt.height = 512
	_glow.texture = gt
	_glow.stretch_mode = TextureRect.STRETCH_SCALE
	_glow.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_glow.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_glow)
	_sky = Starfield.new()
	_sky.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_sky)

	var cc := CenterContainer.new()
	cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(cc)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	cc.add_child(vb)
	_planet_slot = CenterContainer.new()
	_planet_slot.custom_minimum_size = Vector2(0, 300)
	vb.add_child(_planet_slot)
	_title = UI.label("", 54, UI.GOLD, 8)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(_title)
	_sub = UI.label("Choose a blessing", 22, UI.CREAM, 5)
	_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(_sub)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 10)
	vb.add_child(gap)
	_row = HBoxContainer.new()
	_row.add_theme_constant_override("separation", 30)
	_row.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_child(_row)
	# Adım 19: evrime yaklaşma satırı (kartların altında, küçük)
	_evo_line = UI.label("", 20 if GameData.input_mode != "touch" else 30, Color(0.85, 0.8, 1.0), 4)
	_evo_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_evo_line.name = "EvoLine"
	vb.add_child(_evo_line)


const ALTAR := [
	{"id": "altar_full", "altar": true, "planet": "Moon", "glyph": "\u25CF", "name": "Full Moon", "desc": "Heal 40% of your max health"},
	{"id": "altar_cres", "altar": true, "planet": "Moon", "glyph": "\u263D", "name": "Crescent", "desc": "Choose a planet blessing. No healing"},
	{"id": "altar_new", "altar": true, "planet": "Moon", "glyph": "\u25CB", "name": "New Moon", "desc": "For this run: -10 max health, +15% damage"},
]


func open(planet: String) -> void:
	var info: Dictionary = Boons.PLANETS.get(planet, Boons.PLANETS["Sun"])
	_col = info["color"]
	_glow.modulate = _col
	_sky.tint = _col
	_title.text = tr("BLESSING OF %s") % tr(String(info["name"]))
	_sub.text = "Choose a blessing"
	_title.add_theme_color_override("font_color", _col.lerp(Color.WHITE, 0.25))
	# dönen 3D gezegen
	if _planet_view != null and is_instance_valid(_planet_view):
		_planet_view.queue_free()
	_planet_view = PlanetView.new()
	_planet_view.planet = planet
	_planet_view.custom_minimum_size = Vector2(300, 300)
	_planet_slot.add_child(_planet_view)
	_planet_view.pivot_offset = Vector2(150, 150)
	_planet_view.scale = Vector2(0.4, 0.4)
	_planet_view.modulate.a = 0.0
	# kartlar
	for c in _row.get_children():
		c.queue_free()
	var cards := Boons.offer(planet, GameData.run_boons)
	if force_duo:
		force_duo = false
		var duos := Boons.duos_for(planet, GameData.run_boons)
		var has_duo := false
		for c in cards:
			if duos.has(c):
				has_duo = true
		if not duos.is_empty() and not has_duo:
			duos.shuffle()
			cards[cards.size() - 1] = duos[0]
	if extra_card or bool(GameData.run_hid.get("extra", false)):
		extra_card = false
		GameData.run_hid.erase("extra")
		for b in Boons.BOONS:
			if not GameData.run_boons.has(b["id"]) and not cards.has(b) and String(b["planet"]) == planet:
				cards.append(b)
				break
	if GameData.run_rising == "gemini":
		# İkizler yükseleni: dördüncü kart
		for b in Boons.BOONS:
			if not GameData.run_boons.has(b["id"]) and not cards.has(b) and String(b["planet"]) == planet:
				cards.append(b)
				break
	var i := 0
	for b in cards:
		var card := _card(b)
		_row.add_child(card)
		card.modulate.a = 0.0
		card.scale = Vector2(0.85, 0.85)
		var ct := card.create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
		ct.tween_property(card, "modulate:a", 1.0, 0.35).set_delay(0.35 + 0.12 * float(i))
		ct.tween_property(card, "scale", Vector2.ONE, 0.45).set_delay(0.35 + 0.12 * float(i)).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		i += 1
	_fit_cards.call_deferred()
	_update_evo_line()
	visible = true
	_choosing = true
	modulate.a = 0.0
	var tw := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
	tw.tween_property(self, "modulate:a", 1.0, 0.3)
	tw.tween_property(_planet_view, "scale", Vector2.ONE, 0.7).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_planet_view, "modulate:a", 1.0, 0.5)
	get_tree().paused = true
	Sfx.play("parry", -10.0, 0.0, 0, 0.8)
	Sfx.play("coin", -10.0, 0.0, 0, 0.6)


## SİLAH USTALIĞI: silaha özel 3 dönüşüm (yuvası kartın üstünde yazar)
func open_weapon(weapon: String) -> void:
	var wi: Dictionary = GameData.weapon_info(weapon)
	_col = wi["color"]
	_glow.modulate = _col
	_sky.tint = _col
	_title.text = tr("MASTERY OF THE %s") % tr(weapon)
	_title.add_theme_color_override("font_color", _col.lerp(Color.WHITE, 0.25))
	_sub.text = tr("Choose a transformation. One per slot each run")
	if _planet_view != null and is_instance_valid(_planet_view):
		_planet_view.queue_free()
	# dönen silah görseli yerine büyük parlak yıldız sembolü
	var star := UI.label("\u2605\uFE0E", 150, _col, 8)
	star.add_theme_font_override("font", UI.symbol_font())
	star.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	star.pivot_offset = Vector2(75, 90)
	_planet_view = star
	_planet_slot.add_child(star)
	star.scale = Vector2(0.4, 0.4)
	star.modulate.a = 0.0
	for c in _row.get_children():
		c.queue_free()
	var cards := WBoons.offer(weapon, GameData.run_boons)
	var i := 0
	for b in cards:
		var card := _card(b)
		_row.add_child(card)
		card.modulate.a = 0.0
		card.scale = Vector2(0.85, 0.85)
		var ct := card.create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
		ct.tween_property(card, "modulate:a", 1.0, 0.35).set_delay(0.35 + 0.12 * float(i))
		ct.tween_property(card, "scale", Vector2.ONE, 0.45).set_delay(0.35 + 0.12 * float(i)).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		i += 1
	_fit_cards.call_deferred()
	_update_evo_line()
	visible = true
	_choosing = true
	modulate.a = 0.0
	var tw := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
	tw.tween_property(self, "modulate:a", 1.0, 0.3)
	tw.tween_property(star, "scale", Vector2.ONE, 0.7).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(star, "modulate:a", 1.0, 0.5)
	get_tree().paused = true
	Sfx.play("parry", -8.0, 0.0, 0, 0.6)
	Sfx.play("heavyhit", -12.0, 0.0, 0, 0.7)


## Adım 19: EVRİM KARTI. Boss yenilince ödülden önce; koşulu tutan evrimler (bir ya da iki) ve "Şimdi değil".
func open_evo(evos: Array) -> void:
	var Evo = load("res://scripts/evolutions.gd")
	var e0: Dictionary = evos[0]
	_col = e0["col"]
	_glow.modulate = _col
	_sky.tint = _col
	_title.text = tr("EVOLUTION OF THE %s") % tr(String(e0["weapon"]))
	_title.add_theme_color_override("font_color", _col.lerp(Color.WHITE, 0.25))
	_sub.text = tr("Your weapon can change for the rest of this run")
	if _planet_view != null and is_instance_valid(_planet_view):
		_planet_view.queue_free()
	var star := UI.label("\u2726\uFE0E", 150, _col, 8)
	star.add_theme_font_override("font", UI.symbol_font())
	star.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	star.pivot_offset = Vector2(75, 90)
	_planet_view = star
	_planet_slot.add_child(star)
	star.scale = Vector2(0.4, 0.4)
	star.modulate.a = 0.0
	for c in _row.get_children():
		c.queue_free()
	var cards: Array = []
	var ids: Array = []
	for e in evos:
		cards.append(Evo.card(e))
		ids.append(String(e["id"]))
	cards.append(Evo.skip_card())
	Evo.mark_seen(ids)
	var i := 0
	for b in cards:
		var card := _card(b)
		_row.add_child(card)
		card.modulate.a = 0.0
		card.scale = Vector2(0.85, 0.85)
		var ct := card.create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
		ct.tween_property(card, "modulate:a", 1.0 if String(b["id"]) != "evo_skip" else 0.75, 0.35).set_delay(0.35 + 0.12 * float(i))
		ct.tween_property(card, "scale", Vector2.ONE, 0.45).set_delay(0.35 + 0.12 * float(i)).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		i += 1
	_fit_cards.call_deferred()
	_evo_line.text = ""
	visible = true
	_choosing = true
	modulate.a = 0.0
	var tw := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
	tw.tween_property(self, "modulate:a", 1.0, 0.3)
	tw.tween_property(star, "scale", Vector2.ONE, 0.7).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(star, "modulate:a", 1.0, 0.5)
	get_tree().paused = true
	Sfx.play("evo_card", -6.0, 0.0, 0)


## Adım 19: ustalık ve lütuf kartlarının altında evrime yaklaşma satırı
func _update_evo_line() -> void:
	var Evo = load("res://scripts/evolutions.gd")
	_evo_line.text = Evo.progress_line(GameData.chosen_weapon, GameData.run_boons)


## AY SUNAĞI (GDD §9.1): Dolunay iyileştirir, Hilal lütuf verir, Yeniay can karşılığı hasar verir
func open_altar() -> void:
	_col = Color(0.6, 0.7, 1.0)
	_glow.modulate = _col
	_sky.tint = _col
	_title.text = tr("MOON ALTAR")
	_title.add_theme_color_override("font_color", _col.lerp(Color.WHITE, 0.25))
	_sub.text = tr("Choose a phase of the Moon")
	if _planet_view != null and is_instance_valid(_planet_view):
		_planet_view.queue_free()
	# dönen silah görseli yerine büyük parlak yıldız sembolü
	var star := UI.label("\u263D\uFE0E", 150, _col, 8)
	star.add_theme_font_override("font", UI.symbol_font())
	star.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	star.pivot_offset = Vector2(75, 90)
	_planet_view = star
	_planet_slot.add_child(star)
	star.scale = Vector2(0.4, 0.4)
	star.modulate.a = 0.0
	for c in _row.get_children():
		c.queue_free()
	var cards := ALTAR
	var i := 0
	for b in cards:
		var card := _card(b)
		_row.add_child(card)
		card.modulate.a = 0.0
		card.scale = Vector2(0.85, 0.85)
		var ct := card.create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
		ct.tween_property(card, "modulate:a", 1.0, 0.35).set_delay(0.35 + 0.12 * float(i))
		ct.tween_property(card, "scale", Vector2.ONE, 0.45).set_delay(0.35 + 0.12 * float(i)).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		i += 1
	_fit_cards.call_deferred()
	_evo_line.text = ""
	visible = true
	_choosing = true
	modulate.a = 0.0
	var tw := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
	tw.tween_property(self, "modulate:a", 1.0, 0.3)
	tw.tween_property(star, "scale", Vector2.ONE, 0.7).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(star, "modulate:a", 1.0, 0.5)
	get_tree().paused = true
	Sfx.play("parry", -8.0, 0.0, 0, 0.6)
	Sfx.play("coin", -10.0, 0.0, 0, 0.5)


func _process(delta: float) -> void:
	if not visible:
		return
	_t += delta
	_glow.modulate.a = 0.75 + 0.25 * sin(_t * 1.6)


func _card(b: Dictionary) -> Button:
	var is_w := b.has("weapon")
	var pinfo: Dictionary = Boons.PLANETS[b["planet"]] if not is_w else {"glyph": "\u2605", "color": _col}
	var col: Color = pinfo["color"]
	if b.has("type"):
		col = Color(1.0, 0.85, 0.45) if b["type"] == "conj" else Color(1.0, 0.5, 0.6)
	var btn := Button.new()
	# telefonda kart yazıları ~1,5 kat, kart 1,25 kat geniş (dört kart 16:9'da da sığar)
	var tk := 1.5 if GameData.input_mode == "touch" else 1.0
	var cw := 425.0 if tk > 1.0 else 340.0
	btn.custom_minimum_size = Vector2(cw, 280)
	btn.focus_mode = Control.FOCUS_NONE
	btn.pivot_offset = Vector2(cw * 0.5, 140)
	btn.add_theme_stylebox_override("normal", _card_box(Color(0.04, 0.06, 0.17, 0.97), Color(col.r, col.g, col.b, 0.85), 3))
	btn.add_theme_stylebox_override("hover", _card_box(Color(col.r * 0.25, col.g * 0.25, col.b * 0.3 + 0.08, 0.98), col.lerp(Color.WHITE, 0.3), 4))
	btn.add_theme_stylebox_override("pressed", _card_box(Color(col.r * 0.35, col.g * 0.35, col.b * 0.4, 1.0), Color.WHITE, 4))
	var vb := VBoxContainer.new()
	vb.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vb.offset_left = 24
	vb.offset_right = -24
	vb.offset_top = 20
	vb.offset_bottom = -20
	vb.add_theme_constant_override("separation", 10)
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	btn.add_child(vb)
	var gtxt := String(b.get("glyph", pinfo["glyph"])) + "︎"
	if b.has("type"):
		# kavuşum ☌ / karşıtlık ☍: iki gezegen simgesi
		var p2: Dictionary = Boons.PLANETS[b["planet2"]]
		gtxt = String(pinfo["glyph"]) + ("☌" if b["type"] == "conj" else "☍") + String(p2["glyph"]) + "︎"
	var g := UI.label(gtxt, int(56 * tk), col, 6)
	g.add_theme_font_override("font", UI.symbol_font())
	g.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(g)
	if b.has("type"):
		var dt := UI.label(tr("CONJUNCTION") if b["type"] == "conj" else tr("OPPOSITION"), int(18 * tk), Color(1.0, 0.9, 0.55) if b["type"] == "conj" else Color(1.0, 0.55, 0.6), 4)
		dt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		dt.mouse_filter = Control.MOUSE_FILTER_IGNORE
		vb.add_child(dt)
	elif b.has("evo"):
		# Adım 19: evrim kartı etiketi (silahın adı)
		var wn := String(b.get("weapon_name", ""))
		if wn != "":
			var et := UI.label(tr("EVOLUTION") + " · " + tr(wn), int(16 * tk), col, 4)
			et.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			et.mouse_filter = Control.MOUSE_FILTER_IGNORE
			vb.add_child(et)
	elif not is_w and not b.has("altar"):
		var Elm = load("res://scripts/elements.gd")
		var el := String(Elm.PLANET_EL.get(String(b["planet"]), ""))
		if el != "":
			var ei: Dictionary = Elm.INFO[el]
			var et := UI.label(tr("%s ELEMENT") % tr(String(ei["name"])), int(16 * tk), ei["col"], 4)
			et.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			et.mouse_filter = Control.MOUSE_FILTER_IGNORE
			vb.add_child(et)
	if is_w:
		# yuva etiketi: SALDIRI / AĞIR / YETENEKLER / ATILMA
		var sl: Dictionary = WBoons.SLOTS[b["slot"]]
		var tag := UI.label(tr(String(sl["name"])), int(18 * tk), sl["col"], 4)
		tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
		vb.add_child(tag)
	var n := UI.label(String(b["name"]), int(28 * tk), col.lerp(Color.WHITE, 0.35), 5)
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	n.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(n)
	var line := ColorRect.new()
	line.color = Color(col.r, col.g, col.b, 0.6)
	line.custom_minimum_size = Vector2(200, 2)
	line.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(line)
	var d := UI.label(String(b["desc"]), int(20 * tk), UI.CREAM, 4)
	d.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	d.custom_minimum_size = Vector2(cw - 50.0, 0)
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(d)
	if String(b["id"]) == "altar_new":
		# GDD §9.1 [CEO KARARI, 2026-12-05]: bu koşuda alınmış Yeniay toplamı
		var nn: int = GameData.run_boons.count("altar_new")
		if nn > 0:
			var tot := UI.label(tr("So far: -%d health / +%d%% damage") % [10 * nn, 15 * nn], 18, Color(0.75, 0.82, 1.0), 4)
			tot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			tot.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			tot.custom_minimum_size = Vector2(cw - 50.0, 0)
			tot.mouse_filter = Control.MOUSE_FILTER_IGNORE
			tot.name = "AltarTotal"
			vb.add_child(tot)
	btn.add_theme_stylebox_override("focus", _card_box(Color(0, 0, 0, 0), col.lerp(Color.WHITE, 0.5), 5))
	btn.focus_entered.connect(_hover.bind(btn, true))
	btn.focus_exited.connect(_hover.bind(btn, false))
	btn.mouse_entered.connect(_hover.bind(btn, true))
	btn.mouse_exited.connect(_hover.bind(btn, false))
	btn.pressed.connect(_choose.bind(String(b["id"]), btn))
	return btn


## Kart metni kartın altına taşmasın: en uzun içeriğe göre bütün kartlar aynı boyda uzar
func _fit_cards() -> void:
	var need := 280.0
	for cn in _row.get_children():
		var card := cn as Control
		if card == null or card.is_queued_for_deletion() or card.get_child_count() == 0:
			continue
		var vb: VBoxContainer = card.get_child(0)
		var h := 40.0
		var n := 0
		for c in vb.get_children():
			var ch: Control = c
			if ch is Label and (ch as Label).autowrap_mode != TextServer.AUTOWRAP_OFF:
				var lb := ch as Label
				var w: float = card.custom_minimum_size.x - 48.0
				var f: Font = lb.get_theme_font("font")
				var fs: int = lb.get_theme_font_size("font_size")
				var sz: Vector2 = f.get_multiline_string_size(tr(lb.text), HORIZONTAL_ALIGNMENT_CENTER, w, fs)
				h += sz.y + 4.0
			else:
				h += ch.get_combined_minimum_size().y
			n += 1
		h += float(maxi(n - 1, 0)) * float(vb.get_theme_constant("separation"))
		need = maxf(need, ceilf(h))
	for cn in _row.get_children():
		var card := cn as Control
		if card != null and not card.is_queued_for_deletion():
			card.custom_minimum_size.y = need
			card.pivot_offset = Vector2(card.custom_minimum_size.x * 0.5, need * 0.5)


func _card_box(bg: Color, border: Color, w: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(w)
	s.set_corner_radius_all(14)
	s.shadow_color = Color(border.r, border.g, border.b, 0.35)
	s.shadow_size = 14
	s.content_margin_left = 20
	s.content_margin_right = 20
	s.content_margin_top = 20
	s.content_margin_bottom = 20
	return s


func _hover(btn: Control, on: bool) -> void:
	if not _choosing:
		return
	var tw := btn.create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(btn, "scale", Vector2.ONE * (1.06 if on else 1.0), 0.12).set_ease(Tween.EASE_OUT)
	if on:
		Sfx.play("switch", -16.0, 0.05, 40, 1.6)


func _choose(id: String, btn: Control) -> void:
	if not _choosing:
		return
	_choosing = false
	if (not id.begins_with("altar_") or id == "altar_new") and id != "evo_skip":
		GameData.run_boons.append(id)   # Yeniay run boyunca sayılır (hero.gd)
	if id.begins_with("cj_") or id.begins_with("op_"):
		load("res://scripts/achievements.gd").unlock("DUO")
	Sfx.play("parry", -6.0, 0.0, 0, 1.2)
	Sfx.play("heavyhit", -12.0, 0.0, 0, 1.4)
	var tw := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).set_parallel(true)
	tw.tween_property(btn, "scale", Vector2.ONE * 1.15, 0.2).set_ease(Tween.EASE_OUT)
	for c in _row.get_children():
		if c != btn:
			tw.tween_property(c, "modulate:a", 0.0, 0.2)
	tw.chain().tween_property(self, "modulate:a", 0.0, 0.25)
	tw.chain().tween_callback(_finish.bind(id))


func _finish(id: String) -> void:
	visible = false
	modulate.a = 1.0
	get_tree().paused = false
	picked.emit(id)


## Arka planda gezegen renginde göz kırpan yıldızlar
class Starfield extends Control:
	var tint := Color(1, 0.85, 0.5)
	var _pts: Array = []
	var _t := 0.0

	func _ready() -> void:
		process_mode = Node.PROCESS_MODE_ALWAYS
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		for i in 140:
			_pts.append([Vector2(randf(), randf()), randf_range(0.8, 2.6), randf() * TAU, randf_range(0.6, 2.0)])

	func _process(delta: float) -> void:
		_t += delta
		queue_redraw()

	func _draw() -> void:
		for p in _pts:
			var pos: Vector2 = p[0]
			var tw := 0.4 + 0.6 * sin(_t * float(p[3]) + float(p[2]))
			var c := tint.lerp(Color.WHITE, 0.5)
			draw_circle(Vector2(pos.x * size.x, pos.y * size.y), float(p[1]), Color(c.r, c.g, c.b, 0.25 + 0.5 * tw))
