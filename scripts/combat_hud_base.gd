extends Control
## DÖVÜŞ ARAYÜZÜ
## Sol üst: can (altın çerçeveli bar) ve yıldız tozu. Üst orta: dalga.
## Alt orta: 3 yetenek (1, 2, 3) + atılma ve parry; bekleme süresi dolan dilim olarak görünür.
## Vurulunca ekran kenarları kısa süre kızıl yanar. Oda bitince/ölünce ortada büyük yazı.

const UI = preload("res://scripts/ui_style.gd")
const Boons = preload("res://scripts/boons.gd")
const GameData = preload("res://scripts/game_data.gd")
const Elements = preload("res://scripts/elements.gd")
var zone_el := ""          # bu bölgenin elementi (room.gd verir)

var hero = null
var hero2 = null          # İKİZLER: 2. oyuncu
var revive := {}          # yerde yatan kahraman -> kaldırma ilerlemesi
var dust := 0
var wave := 0
var wave_total := 1
var room := 1
var room_total := 3
var reward := ""
var hub_mode := false    # Gözlemevi: sadece yetenek çubuğu
var tutorial_mode := false
var cleared := false        # oda temizlendi (T-29: DALGA gizli)
var door_hint := ""         # ilk kapı ipucu (§19.3, T-29: ODA şeridinin altında)   # Öğretici Oda (GDD §14.3): oda/dalga/element/ödül yazıları ve ilk ipucu satırı gizli
var tut_slots: Array = []    # öğretici: parlayacak yetenek çubuğu slotları (0-2 Q/E/R, 3 RMB, 4 SPACE, 5 SHIFT)
var boss = null
var _boss_shown := 1.0
var prompt := ""
var prompt_glyph := ""
var prompt_color := Color(0.95, 0.82, 0.45)
var _font: Font
var _sym: Font
var _hurt := 0.0
var _banner_t := 0.0
var _banner_a := ""
var _banner_b := ""
var _dead_t := -1.0
var _dead_earned := 0
var _t := 0.0
var _hp_shown := 1.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = UI.font()
	_sym = UI.symbol_font()


## REHBERLİK KARTI (GDD §19.2): sağ ortada, oyunu durdurmaz; sıradaki kartlar arka arkaya gelir
var _hint_q: Array = []
var _hint: Dictionary = {}
var _hint_t := 0.0


func show_hint(title: String, text: String, col: Color, dur: float) -> void:
	_hint_q.append({"title": title, "text": text, "col": col, "dur": dur})


func _tick_hint(delta: float) -> void:
	if not _hint.is_empty():
		_hint_t += delta
		if _hint_t >= float(_hint["dur"]):
			_hint = {}
	if _hint.is_empty() and not _hint_q.is_empty():
		_hint = _hint_q.pop_front()
		_hint_t = 0.0


func _wrap(t: String, fs: int, max_w: float) -> Array:
	var lines: Array = []
	var line := ""
	for wd in t.split(" "):
		var test: String = wd if line == "" else line + " " + wd
		if _font.get_string_size(test, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > max_w and line != "":
			lines.append(line)
			line = wd
		else:
			line = test
	if line != "":
		lines.append(line)
	return lines


func _draw_hint() -> void:
	if _hint.is_empty():
		return
	var a := clampf(_hint_t * 4.0, 0.0, 1.0) * clampf((float(_hint["dur"]) - _hint_t) * 2.0, 0.0, 1.0)
	var w := 440.0
	var lines := _wrap(tr(String(_hint["text"])), 17, w - 40.0)
	var h := 62.0 + 24.0 * float(lines.size())
	var r := Rect2(size.x - 40.0 - w, size.y * 0.42 - h * 0.5, w, h)
	var col: Color = _hint["col"]
	draw_rect(r, Color(0.02, 0.03, 0.1, 0.86 * a))
	draw_rect(r, _a(col, 0.9 * a), false, 1.5)
	_text(tr(String(_hint["title"])), Vector2(r.position.x + 20.0, r.position.y + 34.0), 22, _a(col, a), false)
	for i in lines.size():
		_text(String(lines[i]), Vector2(r.position.x + 20.0, r.position.y + 62.0 + 24.0 * float(i)), 17, _a(UI.CREAM, a), false)


func hurt_flash() -> void:
	_hurt = 1.0


## Boss giriş kartı: dev sembol, ad ve unvan; altın çizgiler iki yana açılır
var _card_t := -1.0
var _card := {}


func boss_card(glyph: String, title: String, col: Color) -> void:
	_card = {"glyph": glyph, "title": title, "col": col}
	# portre (varsa): kartın solunda
	var zones := {"♈": "aries", "♉": "taurus", "♊": "gemini", "♋": "cancer", "♌": "leo", "♍": "virgo",
		"♎": "libra", "♏": "scorpio", "♐": "sagittarius", "♑": "capricorn", "♒": "aquarius", "♓": "pisces"}
	_card["tex"] = load("res://scripts/portraits.gd").tex(String(zones.get(glyph, "")))
	_card_t = 0.0
	_banner_t = 0.0


func banner(a: String, b := "") -> void:
	Net.send_banner(a, b)
	_banner_a = a
	_banner_b = b
	_banner_t = 4.0


func death_screen(earned: int) -> void:
	_dead_t = 0.0
	_dead_earned = earned


func _process(delta: float) -> void:
	_t += delta
	var vs := get_viewport_rect().size
	position = Vector2.ZERO
	size = vs
	_hurt = maxf(_hurt - delta * 2.2, 0.0)
	_banner_t = maxf(_banner_t - delta, 0.0)
	_tick_hint(delta)
	if _card_t >= 0.0:
		_card_t += delta
		if _card_t > 3.2:
			_card_t = -1.0
	if _dead_t >= 0.0:
		_dead_t += delta
	if hero != null and is_instance_valid(hero):
		_hp_shown = lerpf(_hp_shown, hero.hp / hero.max_hp, minf(6.0 * delta, 1.0))
	queue_redraw()


func _text(s: String, pos: Vector2, fsize: int, col: Color, center := true, f: Font = null, key_name := false) -> void:
	var ff := f if f != null else _font
	if key_name:
		# tuş adları dilin büyük harf kuralından muaf (Türkçede "Shift" -> "SHİFT" olmasın): İngilizce şekillendir
		var tl := TextLine.new()
		tl.add_string(s, ff, fsize, "en")
		var x0 := pos.x - (tl.get_size().x * 0.5 if center else 0.0)
		var top := Vector2(x0, pos.y - tl.get_line_ascent())
		tl.draw_outline(get_canvas_item(), top, 6, Color(0.02, 0.03, 0.1, 0.85))
		tl.draw(get_canvas_item(), top, col)
		return
	var w := ff.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x
	var x := pos.x - (w * 0.5 if center else 0.0)
	draw_string_outline(ff, Vector2(x, pos.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, 6, Color(0.02, 0.03, 0.1, 0.85))
	draw_string(ff, Vector2(x, pos.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, col)


## Cümle içindeki tuş adları (büyük harf dönüşümünden muaf: Türkçede "Shift" -> "SHİFT" olmasın)
const KEY_NAMES := ["Shift"]


## Yazıyı çizer; içindeki tuş adlarını İngilizce, geri kalanını oyunun diliyle şekillendirir
func _text_keys(s: String, pos: Vector2, fsize: int, col: Color, keys: Array) -> void:
	var tl := TextLine.new()
	var lang := TranslationServer.get_locale()
	var rest := s
	while rest != "":
		var best := -1
		var bk := ""
		for k in keys:
			var i := rest.find(String(k))
			if i >= 0 and (best < 0 or i < best):
				best = i
				bk = String(k)
		if best < 0:
			tl.add_string(rest, _font, fsize, lang)
			break
		if best > 0:
			tl.add_string(rest.substr(0, best), _font, fsize, lang)
		tl.add_string(bk, _font, fsize, "en")
		rest = rest.substr(best + bk.length())
	var top := Vector2(pos.x - tl.get_size().x * 0.5, pos.y - tl.get_line_ascent())
	tl.draw_outline(get_canvas_item(), top, 6, Color(0.02, 0.03, 0.1, 0.85))
	tl.draw(get_canvas_item(), top, col)


## Parlak arenalarda okunsun diye yazının arkasına koyu yarı saydam şerit (T-21)
func _strip(s: String, pos: Vector2, fsize: int, lines := 1) -> void:
	var w := _font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x + 60.0
	_strip_rect(Rect2(pos.x - w * 0.5, pos.y - float(fsize) - 6.0, w, float(fsize) + 16.0 + (30.0 if lines > 1 else 0.0)))


func _strip_rect(r: Rect2) -> void:
	draw_rect(r, Color(0.01, 0.015, 0.05, 0.85))


func _a(c: Color, a: float) -> Color:
	return Color(c.r, c.g, c.b, a)


func _draw() -> void:
	if hero == null or not is_instance_valid(hero):
		return
	if hub_mode:
		if GameData.input_mode != "touch":
			_draw_slots()
		return
	var gold := UI.GOLD
	# --- vurulma kenarı
	if _hurt > 0.0:
		var e := 90.0
		var c := Color(0.75, 0.1, 0.15, 0.45 * _hurt)
		draw_rect(Rect2(0, 0, size.x, e), c)
		draw_rect(Rect2(0, size.y - e, size.x, e), c)
		draw_rect(Rect2(0, 0, e, size.y), c)
		draw_rect(Rect2(size.x - e, 0, e, size.y), c)

	# --- can
	var bx := Vector2(40, 40)
	var bw := 360.0
	var bh := 22.0
	draw_rect(Rect2(bx - Vector2(4, 4), Vector2(bw + 8, bh + 8)), Color(0.02, 0.03, 0.1, 0.85))
	var frac := clampf(hero.hp / hero.max_hp, 0.0, 1.0)
	draw_rect(Rect2(bx, Vector2(bw * _hp_shown, bh)), Color(1.0, 0.95, 0.8, 0.6))
	var col := gold if frac > 0.3 else Color(1.0, 0.45 + 0.2 * sin(_t * 8.0), 0.35)
	draw_rect(Rect2(bx, Vector2(bw * frac, bh)), col)
	if hero.shield > 0.0:
		var sf := clampf(hero.shield / hero.max_hp, 0.0, 1.0)
		draw_rect(Rect2(bx + Vector2(0, bh - 6.0), Vector2(bw * sf, 6.0)), Color(0.6, 0.85, 1.0))
	draw_rect(Rect2(bx - Vector2(4, 4), Vector2(bw + 8, bh + 8)), gold, false, 2.0)
	_text("%d / %d" % [int(ceil(hero.hp)), int(hero.max_hp)], bx + Vector2(bw * 0.5, bh - 3.0), 18, UI.CREAM)
	# İKİZLER: 2. oyuncunun can çubuğu sağ üstte
	if hero2 != null and is_instance_valid(hero2):
		var b2 := Vector2(size.x - 40.0 - bw, 96.0)
		var p2c := Color(0.75, 0.55, 1.0)
		draw_rect(Rect2(b2 - Vector2(4, 4), Vector2(bw + 8, bh + 8)), Color(0.02, 0.03, 0.1, 0.85))
		var f2 := clampf(hero2.hp / hero2.max_hp, 0.0, 1.0)
		draw_rect(Rect2(b2, Vector2(bw * f2, bh)), p2c if not hero2.dead else Color(0.4, 0.4, 0.45))
		draw_rect(Rect2(b2 - Vector2(4, 4), Vector2(bw + 8, bh + 8)), p2c, false, 2.0)
		_text("P2  %d / %d" % [int(ceil(hero2.hp)), int(hero2.max_hp)], b2 + Vector2(bw * 0.5, bh - 3.0), 18, UI.CREAM)
		_text("P1", bx + Vector2(-22, bh - 3.0), 16, gold)
	# yerde yatanların üstünde kaldırma halkası
	var cam := get_viewport().get_camera_3d()
	if cam != null:
		for h in revive:
			if h == null or not is_instance_valid(h) or not h.dead:
				continue
			var sp: Vector2 = cam.unproject_position(h.global_position + Vector3(0, 1.6, 0))
			var pr := clampf(float(revive[h]) / 2.5, 0.0, 1.0)
			draw_arc(sp, 26.0, 0.0, TAU, 32, Color(1, 1, 1, 0.25), 4.0)
			draw_arc(sp, 26.0, -PI * 0.5, -PI * 0.5 + TAU * pr, 32, gold, 5.0)
			_text(tr("REVIVE"), sp + Vector2(0, 50), 15, UI.CREAM)
	var carding := _card_t >= 0.0 and not _card.is_empty()   # T-18: boss kartı süresince sol üst yazılar ve boss çubuğu gizli
	if not tutorial_mode and not carding:
		# OYN-24: sol üst bilgi bloğunun arkasına Gözlemevi'ndeki gibi koyu şerit
		var nl := 2
		if GameData.run_cycle > 0:
			nl += 1
		if GameData.run_rising != "":
			nl += 1
		if zone_el != "":
			nl += 1
			if GameData.hero_el != "" and Elements.mult(GameData.hero_el, GameData.hero_el_n, zone_el) != 1.0:
				nl += 1
		_strip_rect(Rect2(bx + Vector2(-12.0, bh + 12.0), Vector2(maxf(bw + 24.0, 400.0), 18.0 + 24.0 * float(nl) + 12.0)))
		_text(tr("%d stardust") % dust, bx + Vector2(0, bh + 38.0), 20, UI.CREAM, false)
		_draw_elements(bx + Vector2(0, bh + 68.0))

	# --- dalga
	if boss != null and is_instance_valid(boss) and not boss.dead:
		if not carding:
			_draw_boss_bar()
	elif not tutorial_mode:
		var ct := tr("CHAMBER %d / %d") % [room, room_total]
		_strip(ct, Vector2(size.x * 0.5, 44), 26, 2 if (wave > 0 and not cleared) else 1)
		_text(ct, Vector2(size.x * 0.5, 44), 26, gold)
	if not tutorial_mode:
		_draw_reward_and_boons()
	if wave > 0 and boss == null and not tutorial_mode and not cleared:
		_text(tr("WAVE %d / %d") % [mini(wave, wave_total), wave_total], Vector2(size.x * 0.5, 74), 18, UI.CREAM)

	if GameData.input_mode != "touch":
		_draw_slots()
	_draw_combo()

	# --- ilk kapı ipucu (T-29): ODA şeridinin altında, 1080p'de üstten >= 120 px
	if door_hint != "":
		var dh := tr(door_hint)
		var dy := maxf(120.0, 120.0 * size.y / 1080.0) + 14.0
		_strip(dh, Vector2(size.x * 0.5, dy), 22)
		_text(dh, Vector2(size.x * 0.5, dy), 22, UI.GOLD)
	# --- etkileşim ipucu
	if prompt != "":
		_draw_prompt()
	_draw_hint()

	# --- büyük duyuru
	if _banner_t > 0.0:
		var a := clampf(_banner_t, 0.0, 1.0) * clampf((4.0 - _banner_t) * 3.0, 0.0, 1.0)
		_text(tr(_banner_a), Vector2(size.x * 0.5, size.y * 0.32), 56, _a(gold, a))
		if _banner_b != "":
			_text(_banner_b, Vector2(size.x * 0.5, size.y * 0.32 + 48.0), 24, _a(UI.CREAM, a))

	# --- boss giriş kartı
	if _card_t >= 0.0 and not _card.is_empty():
		var ca := clampf(_card_t * 3.0, 0.0, 1.0) * clampf((3.2 - _card_t) * 2.0, 0.0, 1.0)
		var cc: Color = _card["col"]
		var cy := size.y * 0.3
		# T-18: şerit portreyi içine alır (1080p'de 320 px), üst kenar >= 150 px, portrenin sol kenarı >= 440 px
		var k := size.y / 1080.0
		var band_h := 320.0 * k
		var band_top := maxf(150.0 * k, cy - band_h * 0.5)
		draw_rect(Rect2(0, band_top, size.x, band_h), Color(0.01, 0.015, 0.05, 0.6 * ca))
		var ptex = _card.get("tex")
		if ptex != null:
			var ph := band_h
			var pw: float = ph * float(ptex.get_width()) / float(maxi(ptex.get_height(), 1))
			var slide := (1.0 - clampf(_card_t * 2.5, 0.0, 1.0)) * 120.0 * k
			var px := maxf(440.0 * k, size.x * 0.5 - 360.0 * k - pw - slide)
			draw_texture_rect(ptex, Rect2(px, band_top, pw, ph), false, Color(1, 1, 1, ca))
		var parts := String(_card["title"]).split("  ·  ")
		var gf := UI.symbol_font()
		_text(String(_card["glyph"]) + "︎", Vector2(size.x * 0.5, cy - 30.0), 84, _a(cc, ca), true, gf)
		_text(tr(parts[0]) if parts.size() > 0 else "", Vector2(size.x * 0.5, cy + 34.0), 64, _a(gold, ca))
		if parts.size() > 1:
			_text(tr(parts[1]), Vector2(size.x * 0.5, cy + 74.0), 26, _a(UI.CREAM, ca))
		var lw := minf(_card_t * 1.6, 1.0) * size.x * 0.32
		draw_line(Vector2(size.x * 0.5 - lw, cy + 92.0), Vector2(size.x * 0.5 + lw, cy + 92.0), _a(gold, ca), 2.0)

	# --- ölüm ekranı
	if _dead_t >= 0.0:
		var a := clampf(_dead_t * 1.2, 0.0, 1.0)
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.01, 0.015, 0.05, 0.7 * a))
		_text(tr("THE STARS DIM"), Vector2(size.x * 0.5, size.y * 0.45), 64, _a(gold, a))
		_text(tr("Stardust gathered: %d") % _dead_earned, Vector2(size.x * 0.5, size.y * 0.45 + 56.0), 24, _a(UI.CREAM, a))
		_text(tr("Light new stars in your Birth Chart and return stronger"), Vector2(size.x * 0.5, size.y * 0.45 + 100.0), 20, _a(gold, a * 0.85))

	# --- kontroller (ilk saniyelerde)
	if _t < 15.0 and not tutorial_mode:
		var a := clampf(15.0 - _t, 0.0, 1.0)
		var hint_txt := tr("LMB attack  ·  RMB heavy  ·  Shift parry (gold warnings)  ·  Space dash, hold to sprint (red warnings)  ·  Q E R skills")
		if GameData.input_mode == "pad":
			hint_txt = tr("X attack  ·  Y heavy  ·  B parry (gold warnings)  ·  A dash (red warnings)  ·  LT sprint  ·  LB RB RT skills")
		if GameData.input_mode != "touch":
			var hw := _font.get_string_size(hint_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 70.0
			draw_rect(Rect2(size.x * 0.5 - hw * 0.5, size.y - 196.0 - 22.0, hw, 32.0), Color(0.01, 0.015, 0.05, 0.85 * a))   # OYN-24
			_text_keys(hint_txt, Vector2(size.x * 0.5, size.y - 196.0), 16, _a(UI.CREAM, 0.85 * a), KEY_NAMES)


## KOMBO SAYACI: sağ kenarda, ekranın ortasının biraz üstünde; 3 isabetten sonra görünür, isabetlerle büyür,
## pencere bitince söner. Sayının altındaki ince çizgi kalan süreyi gösterir.
func _draw_combo() -> void:
	var n := int(hero.get("combo_count")) if hero.get("combo_count") != null else 0
	var ct := float(hero.get("combo_t")) if hero.get("combo_t") != null else 0.0
	if n < 3 or ct <= 0.0:
		return
	var a := clampf(ct / 0.35, 0.0, 1.0)
	var pop := float(hero.combo_pop)
	var fs := int(30.0 + minf(float(n), 30.0) * 0.6 + pop * 10.0)
	var col := UI.GOLD.lerp(Color(1.0, 0.55, 0.3), clampf(float(n - 3) / 25.0, 0.0, 1.0))
	var s := tr("%d HITS") % n
	var w := _font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var right := size.x - 56.0
	var y := size.y * 0.38
	_text(s, Vector2(right - w, y), fs, _a(col, a), false)
	var bw := 150.0
	var frac := clampf(ct / 1.5, 0.0, 1.0)
	draw_rect(Rect2(right - bw, y + 12.0, bw, 4.0), Color(0.02, 0.03, 0.1, 0.6 * a))
	draw_rect(Rect2(right - bw * frac, y + 12.0, bw * frac, 4.0), _a(col, 0.9 * a))


## Element bilgisi: senin elementin (lütuflardan) ve bölgenin elementi; üstünlük durumu
func _draw_elements(p: Vector2) -> void:
	if GameData.run_cycle > 0:
		_text("∞  " + tr("ENDLESS SKY") + " · " + tr("CYCLE") + " %d" % GameData.run_cycle, p, 17, Color(0.85, 0.65, 1.0), false)
		p.y += 24.0
	if GameData.run_rising != "":
		var r: Dictionary = load("res://scripts/risings.gd").get_rising(GameData.run_rising)
		if not r.is_empty():
			_text(tr(String(r["name"])), p, 17, r["col"], false)
			p.y += 24.0
	var he := GameData.hero_el
	if zone_el != "":
		var zi: Dictionary = Elements.INFO[zone_el]
		_text(tr("Foes: %s") % tr(String(zi["name"])), p, 19, zi["col"], false)
		p.y += 24.0
	if he == "":
		_text(tr("Your element: none (take planet blessings)"), p, 16, _a(UI.CREAM, 0.6), false)
		return
	var hi: Dictionary = Elements.INFO[he]
	var line := tr("Your element: %s ×%d") % [tr(String(hi["name"])), mini(GameData.hero_el_n, 3)]
	_text(line, p, 19, hi["col"], false)
	if zone_el != "":
		var m: float = Elements.mult(he, GameData.hero_el_n, zone_el)
		if m > 1.0:
			_text(tr("STRONG  +%d%%") % int(round((m - 1.0) * 100.0)), p + Vector2(0, 24), 17, Color(0.6, 1.0, 0.5), false)
		elif m < 1.0:
			_text(tr("WEAK  -%d%%") % int(round((1.0 - m) * 100.0)), p + Vector2(0, 24), 17, Color(1.0, 0.5, 0.4), false)


func _draw_slots() -> void:
	var gold := UI.GOLD
	# --- yetenekler ve hareketler: simge, üstünde tuş rozeti, altında çerçeveli ad kutusu
	var slots := [
		["Q", 0, "starfall", ""], ["E", 1, "wave", ""], ["R", 2, "path", ""], ["RMB", -3, "heavy", "HEAVY ATTACK"],
		["SPACE", -1, "dash", "DASH"], ["SHIFT", -2, "parry", "PARRY"],
	]
	if GameData.input_mode == "pad":
		var pk := ["LB", "RB", "RT", "Y", "A", "B"]
		for i in slots.size():
			slots[i][0] = pk[i]
	var sw := 72.0
	var gap := 80.0
	var total := sw * slots.size() + gap * (slots.size() - 1) + 30.0
	var x0 := size.x * 0.5 - total * 0.5
	var y0 := size.y - 158.0
	var back := Rect2(x0 - 22.0, y0 - 26.0, total + 44.0, sw + 26.0 + 10.0 + 50.0 + 14.0)
	draw_rect(back, Color(0.02, 0.03, 0.1, 0.55))
	draw_rect(back, _a(gold, 0.35), false, 1.0)
	for i in slots.size():
		var sl: Array = slots[i]
		var x := x0 + float(i) * (sw + gap) + (30.0 if i >= 4 else 0.0)
		var c := Vector2(x + sw * 0.5, y0 + sw * 0.5)
		var frac_cd := 0.0
		var idx: int = sl[1]
		var name_txt := tr(String(sl[3]))
		if idx >= 0:
			frac_cd = float(hero.skill_cd[idx]) / float(hero.SKILL_CD[idx])
			name_txt = tr(String(hero.kit["skills"][idx]["name"]))
		elif idx == -3:
			frac_cd = clampf(hero.heavy_cd / hero.heavy_cd_max, 0.0, 1.0) if hero.heavy_cd_max > 0.0 else 0.0
		elif idx == -1:
			frac_cd = clampf(hero.dash_cd / maxf(hero.dash_cd_full, 0.01), 0.0, 1.0)
		else:
			frac_cd = clampf(hero._parry_cd / hero.PARRY_COOLDOWN, 0.0, 1.0)
		var is_ready := frac_cd <= 0.0
		if tut_slots.has(i):
			# öğretici: bu adımın slotu nefes alan altın bir haleyle parlar
			var pulse := 0.5 + 0.5 * sin(_t * 6.0)
			draw_circle(c, sw * 0.5 + 16.0 + 4.0 * pulse, _a(gold, 0.18 + 0.2 * pulse))
			draw_arc(c, sw * 0.5 + 12.0 + 4.0 * pulse, 0.0, TAU, 48, _a(gold, 0.7 + 0.3 * pulse), 3.0, true)
		draw_circle(c, sw * 0.5 + 3.0, Color(0.02, 0.03, 0.1, 0.9))
		draw_circle(c, sw * 0.5, Color(0.05, 0.08, 0.2, 0.95))
		var icon_kind := String(sl[2])
		if idx >= 0:
			icon_kind = String(hero.kit["skills"][idx]["type"])
		_icon(icon_kind, c, sw * 0.28, gold if is_ready else _a(gold, 0.35))
		if not is_ready:
			# kalan süre: saat yönünde azalan karanlık dilim
			var pts := PackedVector2Array([c])
			var n := 32
			for k in n + 1:
				var a := -PI * 0.5 + TAU * frac_cd * float(k) / float(n)
				pts.append(c + Vector2(cos(a), sin(a)) * (sw * 0.5 - 2.0))
			if pts.size() >= 3:
				draw_colored_polygon(pts, Color(0.0, 0.0, 0.05, 0.55))
		draw_arc(c, sw * 0.5, 0.0, TAU, 48, gold if is_ready else _a(gold, 0.45), 3.0 if is_ready else 1.5, true)
		if idx == -1 and hero.dash_max > 1:
			# atılma hakları: simgenin altında dolu/boş noktalar
			for k in hero.dash_max:
				var pp := c + Vector2((float(k) - float(hero.dash_max - 1) * 0.5) * 14.0, sw * 0.5 - 11.0)
				draw_circle(pp, 5.0, Color(0.02, 0.03, 0.1, 0.95))
				if k < hero.dash_charges:
					draw_circle(pp, 4.0, gold)
				else:
					draw_arc(pp, 4.0, 0.0, TAU, 16, _a(gold, 0.6), 1.2, true)
		_key_badge(tr(String(sl[0])), c + Vector2(0, -sw * 0.5 - 2.0), is_ready, String(sl[0]))
		_name_box(name_txt, Vector2(c.x, y0 + sw + 10.0), sw + gap - 10.0, is_ready)


## Simgenin üstündeki tuş rozeti
func _key_badge(t: String, center: Vector2, lit: bool, raw := "") -> void:
	var fs := 14
	var w := maxf(_font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 16.0, 76.0)
	var r := Rect2(center.x - w * 0.5, center.y - 12.0, w, 24.0)
	draw_rect(r, Color(0.08, 0.1, 0.26, 0.98))
	draw_rect(r, UI.GOLD if lit else _a(UI.GOLD, 0.5), false, 1.5)
	_text(t, Vector2(center.x, center.y + 6.0), fs, UI.CREAM, true, null, t == raw)


## Simgenin altındaki çerçeveli ad kutusu (uzun adlar iki satıra bölünür)
func _name_box(t: String, top_center: Vector2, max_w: float, lit: bool) -> void:
	var fs := 14
	var lines: Array = []
	var words := t.split(" ")
	var line := ""
	for wd in words:
		var test: String = wd if line == "" else line + " " + wd
		if _font.get_string_size(test, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > max_w - 16.0 and line != "":
			lines.append(line)
			line = wd
		else:
			line = test
	if line != "":
		lines.append(line)
	# hepsi aynı boy: sabit genişlik, iki satırlık sabit yükseklik, yazı dikeyde ortalı
	var w := max_w - 6.0
	var h := 50.0
	var r := Rect2(top_center.x - w * 0.5, top_center.y, w, h)
	draw_rect(r, Color(0.03, 0.045, 0.13, 0.95))
	draw_rect(r, UI.GOLD if lit else _a(UI.GOLD, 0.45), false, 1.5)
	var lh := 19.0
	var y0 := top_center.y + h * 0.5 - lh * float(lines.size()) * 0.5 + 14.0
	for k in lines.size():
		_text(String(lines[k]), Vector2(top_center.x, y0 + lh * float(k)), fs, UI.GOLD if lit else _a(UI.CREAM, 0.6))


## Kapı ipucu: çerçeveli kutu, E tuşu, ödül sembolü ve adı
func _draw_prompt() -> void:
	var gold := UI.GOLD
	var txt := tr(prompt)
	var fs := 32
	var tw := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var glyph_w := 56.0 if prompt_glyph != "" else 0.0
	# etkileşim tuşu giriş kipine göre (T-14, §14.5): E / X; dokunmatikte tuş kutusu çizilmez (KULLAN düğmesi var)
	var key := "X" if GameData.input_mode == "pad" else "E"
	var show_key := GameData.input_mode != "touch"
	var key_w := 52.0 if show_key else -18.0
	var pad := 26.0
	var w := pad + key_w + 18.0 + glyph_w + tw + pad
	var h := 70.0
	var pulse := 0.75 + 0.25 * sin(_t * 4.0)
	var r := Rect2(size.x * 0.5 - w * 0.5, size.y - 270.0, w, h)
	draw_rect(r.grow(6.0), Color(prompt_color.r, prompt_color.g, prompt_color.b, 0.18 * pulse))
	draw_rect(r, Color(0.03, 0.045, 0.13, 0.95))
	draw_rect(r, gold, false, 2.5)
	var kx := r.position.x + pad
	if show_key:
		var kr := Rect2(kx, r.position.y + (h - 44.0) * 0.5, key_w - 8.0, 44.0)
		draw_rect(kr, Color(0.1, 0.12, 0.3))
		draw_rect(kr, gold, false, 2.0)
		_text(key, kr.get_center() + Vector2(0, 10), 26, gold, true, null, true)
	var x := kx + key_w + 18.0
	if prompt_glyph != "":
		_text(prompt_glyph + "\uFE0E", Vector2(x + 22.0, r.position.y + h * 0.5 + 14.0), 38, prompt_color, true, _sym)
		x += glyph_w
	_text(txt, Vector2(x, r.position.y + h * 0.5 + 11.0), fs, gold, false)


func _draw_boss_bar() -> void:
	var gold := UI.GOLD
	var w := minf(size.x * 0.5, 820.0)
	var x := size.x * 0.5 - w * 0.5
	var y := 52.0
	var h := 20.0
	_boss_shown = lerpf(_boss_shown, boss.hp / boss.max_hp, 0.08)
	var f := clampf(boss.hp / boss.max_hp, 0.0, 1.0)
	draw_rect(Rect2(x - 4, y - 4, w + 8, h + 8), Color(0.02, 0.03, 0.1, 0.9))
	draw_rect(Rect2(x, y, w * clampf(_boss_shown, 0.0, 1.0), h), Color(1.0, 0.9, 0.7, 0.5))
	draw_rect(Rect2(x, y, w * f, h), Color(0.85, 0.2, 0.12) if boss.phase < 3 else Color(1.0, 0.1 + 0.15 * sin(_t * 10.0), 0.08))
	# evre işaretleri (%60, %25)
	# Terazi'nin denge göstergesi
	if boss.get("balance") != null:
		var lim := float(boss.max_hp) * 0.07
		var bv := clampf(float(boss.balance) / lim, -1.0, 1.0)
		var cx := x + w * 0.5
		draw_rect(Rect2(x + w * 0.25, y + h + 10.0, w * 0.5, 6.0), Color(0.05, 0.08, 0.15, 0.8))
		var col_b := Color(0.4, 1.0, 0.8) if absf(bv) < 0.7 else Color(1.0, 0.45, 0.5)
		draw_rect(Rect2(cx, y + h + 10.0, w * 0.25 * bv, 6.0), col_b)
		draw_line(Vector2(cx, y + h + 6.0), Vector2(cx, y + h + 20.0), gold, 2.0)
	var bkind := String(boss.get("kind")) if boss.get("kind") != null else "aries"
	var marks: Array = [0.65, 0.3] if bkind in ["taurus", "cancer", "leo", "virgo", "libra", "sagittarius", "capricorn", "aquarius", "pisces"] else ([0.6, 0.3] if bkind == "gemini" else [0.6, 0.25])
	for m in marks:
		draw_line(Vector2(x + w * m, y - 4), Vector2(x + w * m, y + h + 4), gold, 2.0)
	draw_rect(Rect2(x - 4, y - 4, w + 8, h + 8), gold, false, 2.0)
	var bg := {"aries": "\u2648", "taurus": "\u2649", "gemini": "\u264A", "cancer": "\u264B", "leo": "\u264C", "virgo": "\u264D", "libra": "\u264E", "scorpio": "\u264F", "sagittarius": "\u2650", "capricorn": "\u2651", "aquarius": "\u2652", "pisces": "\u2653"}
	var bk = boss.get("kind")
	_text(String(bg.get(String(bk) if bk != null else "aries", "\u2648")) + "\uFE0E", Vector2(x - 34, y + 18), 30, gold, true, _sym)
	var btitle: String = String(boss.get("title")) if boss.get("title") != null else "ARIES  ·  THE RAM'S FURY"
	_text(tr(btitle), Vector2(size.x * 0.5, y - 12), 22, gold)


## Sağ üst: bu odanın ödülü ve alınan lütuflar
func _draw_reward_and_boons() -> void:
	var gold := UI.GOLD
	var x := size.x - 40.0
	var y := 46.0
	var rname := ""   # §19.3 / T-21: simgenin altında ödülün adı
	if reward.begins_with("boon:"):
		var pl: Dictionary = Boons.PLANETS.get(reward.substr(5), {})
		if not pl.is_empty():
			var col: Color = pl["color"]
			_text(tr("REWARD"), Vector2(x - 120, y), 14, _a(UI.CREAM, 0.7))
			_text(String(pl["glyph"]) + "\uFE0E", Vector2(x - 20, y + 6), 32, col, true, _sym)
			rname = tr("BLESSING OF %s") % tr(reward.substr(5).to_upper())
	elif reward == "weapon":
		_text(tr("REWARD"), Vector2(x - 120, y), 14, _a(UI.CREAM, 0.7))
		_text("\u2605\uFE0E", Vector2(x - 20, y + 6), 30, hero.kit["color"] if hero != null else gold, true, _sym)
		rname = tr("WEAPON MASTERY")
	elif reward == "dust":
		_text(tr("REWARD"), Vector2(x - 120, y), 14, _a(UI.CREAM, 0.7))
		_text("\u2726\uFE0E", Vector2(x - 20, y + 6), 30, gold, true, _sym)
		rname = tr("STARDUST")
	elif reward == "rest":
		_text(tr("REWARD"), Vector2(x - 120, y), 14, _a(UI.CREAM, 0.7))
		rname = tr("MOON ALTAR")
	if rname != "":
		var nw := _font.get_string_size(rname, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
		_strip_rect(Rect2(x - nw - 10.0, y + 22.0, nw + 16.0, 24.0))
		_text(rname, Vector2(x - nw, y + 40.0), 16, gold, false)
	# alınan lütuflar: gezegen sembolleri sıra halinde
	var bx := x - 20.0
	var by := y + (78.0 if rname != "" else 50.0)
	var i := 0
	for id in GameData.run_boons:
		var b := Boons.get_boon(String(id))
		if b.is_empty():
			continue
		var pl2: Dictionary = Boons.PLANETS[b["planet"]]
		_text(String(pl2["glyph"]) + "\uFE0E", Vector2(bx - float(i % 6) * 30.0, by + float(i / 6) * 32.0), 24, pl2["color"], true, _sym)
		i += 1


## Basit çizilmiş simgeler
func _icon(kind: String, c: Vector2, r: float, col: Color) -> void:
	draw_icon(self, kind, c, r, col)


## Simge çizimi (HUD yetenek çubuğu ve dokunmatik düğmeler ortak kullanır, T-16)
static func draw_icon(ci: CanvasItem, kind: String, c: Vector2, r: float, col: Color) -> void:
	match kind:
		"starfall":
			# düşen yıldız: yıldız + kuyruk
			ci.draw_line(c + Vector2(-r * 1.0, -r * 1.0), c + Vector2(-r * 0.2, -r * 0.2), col, 2.0, true)
			ci.draw_line(c + Vector2(-r * 0.6, -r * 1.1), c + Vector2(0, -r * 0.4), _ca(col, col.a * 0.6), 1.5, true)
			ci.draw_colored_polygon(_star(c + Vector2(r * 0.25, r * 0.25), r * 0.75, r * 0.32, 5), col)
		"wave":
			# hilal
			ci.draw_arc(c, r, -PI * 0.75, PI * 0.75, 24, col, 4.0, true)
			ci.draw_arc(c + Vector2(-r * 0.25, 0), r * 0.85, -PI * 0.6, PI * 0.6, 24, _ca(col, col.a * 0.5), 2.0, true)
		"path":
			# birbirine bağlı üç yıldız
			var p1 := c + Vector2(-r, r * 0.5)
			var p2 := c + Vector2(0, -r * 0.6)
			var p3 := c + Vector2(r, r * 0.3)
			ci.draw_line(p1, p2, col, 2.0, true)
			ci.draw_line(p2, p3, col, 2.0, true)
			for p in [p1, p2, p3]:
				ci.draw_colored_polygon(_star(p, r * 0.35, r * 0.15, 4), col)
		"boomerang":
			ci.draw_arc(c, r, -0.4, PI + 0.4, 24, col, 4.0, true)
			ci.draw_arc(c + Vector2(0, r * 0.35), r * 0.75, -0.2, PI + 0.2, 24, _ca(col, col.a * 0.5), 2.0, true)
		"vortex":
			for k in 3:
				ci.draw_arc(c, r * (0.35 + 0.3 * float(k)), float(k) * 2.1, float(k) * 2.1 + 3.6, 20, col, 2.5, true)
		"eclipse":
			ci.draw_circle(c, r * 0.85, col)
			ci.draw_circle(c + Vector2(r * 0.35, -r * 0.15), r * 0.75, Color(0.05, 0.08, 0.2))
			ci.draw_arc(c, r * 1.05, 0.0, TAU, 32, _ca(col, col.a * 0.6), 1.5, true)
		"cone":
			# ileri püskürme
			var pts := PackedVector2Array([c + Vector2(-r, r * 0.1), c + Vector2(r, -r * 0.7), c + Vector2(r, r * 0.9)])
			ci.draw_colored_polygon(pts, _ca(col, col.a * 0.8))
		"burst_self", "burst_aim":
			# çevreye patlama: merkez + ışınlar
			ci.draw_circle(c, r * 0.45, col)
			for k in 8:
				var a := TAU * float(k) / 8.0
				ci.draw_line(c + Vector2(cos(a), sin(a)) * r * 0.6, c + Vector2(cos(a), sin(a)) * r * 1.0, col, 2.0, true)
		"aura":
			# hale: halka içinde nokta (T-21)
			ci.draw_arc(c, r * 0.9, 0.0, TAU, 32, col, 3.0, true)
			ci.draw_arc(c, r * 0.62, 0.0, TAU, 28, _ca(col, col.a * 0.5), 1.5, true)
			ci.draw_circle(c, r * 0.26, col)
		"charge", "leap", "disengage":
			ci.draw_line(c + Vector2(-r, r * 0.6), c + Vector2(r * 0.8, -r * 0.6), col, 3.5, true)
			ci.draw_colored_polygon(PackedVector2Array([c + Vector2(r, -r * 0.75), c + Vector2(r * 0.3, -r * 0.65), c + Vector2(r * 0.75, -r * 0.05)]), col)
		"line":
			for k in 4:
				ci.draw_circle(c + Vector2(-r + float(k) * r * 0.66, r * 0.4 - float(k) * r * 0.28), r * (0.14 + 0.05 * float(k)), col)
		"hook":
			ci.draw_line(c + Vector2(-r, r), c + Vector2(r * 0.2, -r * 0.2), col, 2.5, true)
			ci.draw_arc(c + Vector2(r * 0.45, -r * 0.2), r * 0.35, PI, TAU + 0.8, 16, col, 3.0, true)
		"orbit":
			ci.draw_arc(c, r * 0.85, 0.0, TAU, 32, _ca(col, col.a * 0.6), 1.5, true)
			ci.draw_circle(c, r * 0.3, col)
			ci.draw_circle(c + Vector2(r * 0.85, 0), r * 0.22, col)
			ci.draw_circle(c - Vector2(r * 0.85, 0), r * 0.22, col)
		"dash":
			for k in 3:
				var o := float(k) * r * 0.45
				ci.draw_line(c + Vector2(-r + o, -r * 0.6), c + Vector2(-r * 0.2 + o, 0), col, 2.5, true)
				ci.draw_line(c + Vector2(-r * 0.2 + o, 0), c + Vector2(-r + o, r * 0.6), col, 2.5, true)
		"heavy":
			# ağır saldırı: aşağı inen kalın ok + yer çizgisi ("çakma", T-21)
			ci.draw_line(c + Vector2(0, -r * 1.0), c + Vector2(0, r * 0.15), col, 5.0, true)
			ci.draw_colored_polygon(PackedVector2Array([c + Vector2(-r * 0.55, r * 0.05), c + Vector2(r * 0.55, r * 0.05), c + Vector2(0, r * 0.65)]), col)
			ci.draw_line(c + Vector2(-r * 1.0, r * 0.85), c + Vector2(r * 1.0, r * 0.85), col, 3.0, true)
			ci.draw_line(c + Vector2(-r * 0.75, r * 0.85), c + Vector2(-r * 0.95, r * 0.55), _ca(col, col.a * 0.6), 1.5, true)
			ci.draw_line(c + Vector2(r * 0.75, r * 0.85), c + Vector2(r * 0.95, r * 0.55), _ca(col, col.a * 0.6), 1.5, true)
		"parry":
			# kalkan
			var pts := PackedVector2Array([c + Vector2(-r * 0.8, -r * 0.8), c + Vector2(r * 0.8, -r * 0.8), c + Vector2(r * 0.8, 0), c + Vector2(0, r), c + Vector2(-r * 0.8, 0)])
			pts.append(pts[0])
			ci.draw_polyline(pts, col, 2.5, true)
			ci.draw_line(c + Vector2(0, -r * 0.6), c + Vector2(0, r * 0.6), col, 2.0, true)


static func _ca(c: Color, a: float) -> Color:
	return Color(c.r, c.g, c.b, a)


static func _star(c: Vector2, ro: float, ri: float, n: int) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for k in n * 2:
		var a := -PI * 0.5 + float(k) * PI / float(n)
		pts.append(c + Vector2(cos(a), sin(a)) * (ro if k % 2 == 0 else ri))
	return pts
