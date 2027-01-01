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
var prompt_void := false     # Adım 20: gizli kapı / bırakma: ipucunda sembol yerine boş on üçüncü motifi
var prompt_fill := -1.0      # >= 0: basılı tutma ilerlemesi (0..1)
var hid_title := ""          # Adım 18: gizli odada ODA yazısının yerine odanın adı
var hid_line := ""           # Adım 18: odanın altında tek satır durum (sınav sayısı, kaçak yıldız süresi)
var _ev := {}
var _ev_t := -1.0
const EV_DUR := 2.4          # olay duyurusu: üst bantta ad + tek satır (§18.3: 2 sn, yarım saniyelik giriş/çıkışla)
var cinematic := false       # Adım 20 düzeltme: bırakma anı; arayüz tümüyle gizli, yalnız söz ve sade komut yazısı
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


## Adım 17 düzeltme: yetenek çubuğu, kontrol satırı, ödül/lütuf ve sol üst bilgi ayrı bir alt katmanda çizilir;
## hikâye kartı, ad anı ya da ölüm ekranı açıkken bu katman solar, kapanınca döner. Can çubukları ana katmanda kalır.
var _cv: CanvasItem = null
var _low: Control = null
var _low_a := 1.0


class LowLayer extends Control:
	var hud
	func _draw() -> void:
		if hud != null:
			hud._draw_low(self)


func story_busy() -> bool:
	return (_card_t >= 0.0 and not _card.is_empty() and lines_on_card()) or _pcard_t >= 0.0 or _name_t >= 0.0 or _dead_t >= 0.0 or name_scene


func lines_on_card() -> bool:
	return not (_card.get("lines", []) as Array).is_empty()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cv = self
	_low = LowLayer.new()
	_low.hud = self
	_low.name = "LowLayer"
	_low.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_low.show_behind_parent = true
	_low.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_low)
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


func _wrap(t: String, fs: int, max_w: float, f: Font = null) -> Array:
	var ff := f if f != null else _font
	var lines: Array = []
	var line := ""
	for wd in t.split(" "):
		var test: String = wd if line == "" else line + " " + wd
		if ff.get_string_size(test, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > max_w and line != "":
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
	# telefonda ipucu yazıları ~1,5 kat (dokunmatik kip)
	var tk := 1.5 if GameData.input_mode == "touch" else 1.0
	var w := 440.0 * (1.36 if tk > 1.0 else 1.0)
	var lfs := int(21.0 * tk)
	var lh := 28.0 * tk
	var hf := UI.story_font()
	var lines := _wrap(tr(String(_hint["text"])), lfs, w - 40.0, hf)
	var h := 62.0 * tk + lh * float(lines.size())
	var r := Rect2(size.x - 40.0 - w, size.y * 0.42 - h * 0.5, w, h)
	if GameData.input_mode == "touch":
		# telefon: sağ taraf dokunmatik düğmelerin (KULLAN, savuşturma yayı) yeri; ipucu soldaki bilgi kutusunun altına
		r.position = Vector2(28.0, 196.0)
	var col: Color = _hint["col"]
	_cv.draw_rect(r, Color(0.02, 0.03, 0.1, 0.86 * a))
	_cv.draw_rect(r, _a(col, 0.9 * a), false, 1.5)
	_text(tr(String(_hint["title"])), Vector2(r.position.x + 20.0, r.position.y + 34.0 * tk), int(22.0 * tk), _a(col, a), false)
	for i in lines.size():
		_text(String(lines[i]), Vector2(r.position.x + 20.0, r.position.y + 62.0 * tk + lh * float(i)), lfs, _a(UI.CREAM, a), false, hf)


## Vurulma kenarı arayüzün altındaki katmanda çizilir (combat_hud.gd)
func _draw_hurt_edge() -> void:
	pass


func hurt_flash() -> void:
	_hurt = 1.0


## Boss giriş kartı: dev sembol, ad ve unvan; altın çizgiler iki yana açılır
var _card_t := -1.0
var _card := {}


## Adım 17: kartta burcun sözü de var (lines). İlk karşılaşmada kart en çok 4 sn kalır ve tuşla geçilir (skippable).
signal card_skipped
var _card_dur := 3.2
var _card_skip := false


func boss_card(glyph: String, title: String, col: Color, lines: Array = [], dur := 3.2, skippable := false) -> void:
	_card = {"glyph": glyph, "title": title, "col": col, "lines": lines}
	_card_dur = dur
	_card_skip = skippable
	# portre (varsa): kartın solunda
	var zones := {"♈": "aries", "♉": "taurus", "♊": "gemini", "♋": "cancer", "♌": "leo", "♍": "virgo",
		"♎": "libra", "♏": "scorpio", "♐": "sagittarius", "♑": "capricorn", "♒": "aquarius", "♓": "pisces"}
	_card["tex"] = load("res://scripts/portraits.gd").tex("nameless" if glyph == "" else String(zones.get(glyph, "")))
	_card_t = 0.0
	_banner_t = 0.0


## Adım 20: gölgenin kısa sözü. Savaş sürerken üst bantta, hikâye yazısıyla (32 px), 4 sn.
var _say := ""
var _say_t := -1.0


var _say_wait := ""


## Büyük duyuru (evre başlığı) ekrandayken söz beklemeye alınır, duyuru bitince gelir (üst üste binmesin)
func say_line(text: String) -> void:
	if _banner_t > 0.4:
		_say_wait = text
		return
	_say = text
	_say_t = 0.0


func _draw_say() -> void:
	var k := size.y / 1080.0
	var a := clampf(_say_t * 3.0, 0.0, 1.0) * clampf((4.2 - _say_t) * 1.5, 0.0, 1.0)
	if a <= 0.01:
		return
	var q := "“" + _say + "”"
	var fs := _fit(q, int(32 * k + 0.5), size.x * 0.8, _sf())
	var w := _sf().get_string_size(q, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var y := size.y * 0.15   # 2. evre başlığının (banner) üstünde
	_cv.draw_rect(Rect2(size.x * 0.5 - w * 0.5 - 34.0 * k, y - fs - 12.0 * k, w + 68.0 * k, fs + 30.0 * k), Color(0.01, 0.02, 0.015, 0.78 * a))
	_text(q, Vector2(size.x * 0.5, y), fs, _a(Color(0.94, 0.9, 0.78), a), true, _sf())


func banner(a: String, b := "") -> void:
	Net.send_banner(a, b)
	_banner_a = a
	_banner_b = b
	_banner_t = 4.0


## Adım 18: olay ya da gizli oda duyurusu. Hikâye kartının yazı düzeni (koyu bant, hikâye yazı tipi), ama üst bantta.
func event_card(glyph: String, title: String, line: String, col: Color) -> void:
	_ev = {"glyph": glyph, "name": title, "line": line, "col": col}
	_ev_t = 0.0


func _draw_event_card(gold: Color) -> void:
	if size.y < 100.0:
		return   # ekransız/küçültülmüş durumda yazı boyutu sıfırlanır
	var a := clampf(_ev_t * 5.0, 0.0, 1.0) * clampf((EV_DUR - _ev_t) * 4.0, 0.0, 1.0)
	var k := size.y / 1080.0
	var top := 132.0 * k   # sol üstteki bilgi kutusunun altında
	var h := 132.0 * k
	_cv.draw_rect(Rect2(0, top, size.x, h), Color(0.01, 0.015, 0.05, 0.84 * a))
	_cv.draw_line(Vector2(0, top), Vector2(size.x, top), _a(gold, 0.5 * a), 1.5)
	_cv.draw_line(Vector2(0, top + h), Vector2(size.x, top + h), _a(gold, 0.5 * a), 1.5)
	var cc: Color = _ev["col"]
	var nfs := int(46 * k + 0.5)
	var nm := String(_ev["name"])
	var nw := _font.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x
	var gx := size.x * 0.5 - nw * 0.5 - 34.0 * k
	_text(String(_ev["glyph"]) + "︎", Vector2(gx, top + 56.0 * k), int(42 * k + 0.5), _a(cc, a), true, UI.symbol_font())
	_text(nm, Vector2(size.x * 0.5, top + 58.0 * k), nfs, _a(gold, a))
	var ln := String(_ev["line"])
	var lfs := _fit(ln, int(30 * k + 0.5), size.x * 0.86, _sf())
	_text(ln, Vector2(size.x * 0.5, top + 104.0 * k), lfs, _a(UI.CREAM, a), true, _sf())


func death_screen(earned: int, line := "") -> void:
	_dead_t = 0.0
	_dead_earned = earned
	_dead_line = line


var _dead_line := ""


## Arınma kartı (Adım 17): boss yenilince ekranın alt bandında portre, burç adı ve anı sözü
var _pcard := {}
var _pcard_t := -1.0
var _pcard_dur := 5.0


func purify_card(zone: String, glyph: String, sname: String, col: Color, lines: Array) -> void:
	_pcard = {"zone": zone, "glyph": glyph, "name": sname, "col": col, "lines": lines,
		"tex": load("res://scripts/portraits.gd").tex(zone)}
	_pcard_dur = minf(2.6 + 1.6 * float(lines.size()), 8.5)
	_pcard_t = 0.0


## Balık'ın son evresi (Adım 17): yankıların taşıdığı sözler üst şeritte birikir; on birincide ad çıkar
var _echo_n := 0
var _echo_sign := ""
var _echo_t := -1.0
var _name_t := -1.0
var name_scene := false   # Adım 17 düzeltme: Balık ad anı sahnesi (HUD tümüyle gizli)


func echo_word(i: int, sign_name: String) -> void:
	_echo_n = maxi(_echo_n, i + 1)
	_echo_sign = sign_name
	_echo_t = 0.0


## AD ANI (Adım 17 düzeltme): on birinci yankıda oda başlatır. Ekran kararır, HUD tümüyle gizlenir;
## iki söz, 1,5 sn sessizlik, sonra ad ortada büyük ve arkasında on üçüncü takımyıldızı. İlk seferden sonra tuşla geçilir.
const NS_DUR := 6.8
const NS_NAME_AT := 3.5
signal name_scene_done
var _ns_skip := false


func start_name_scene(skippable: bool) -> void:
	if _name_t >= 0.0:
		return
	_name_t = 0.0
	_ns_skip = skippable
	_echo_n = maxi(_echo_n, 10)


func _input(event: InputEvent) -> void:
	var press0: bool = (event is InputEventKey and event.pressed and not event.echo) or (event is InputEventMouseButton and event.pressed) \
		or (event is InputEventJoypadButton and event.pressed) or (event is InputEventScreenTouch and event.pressed)
	if press0 and _ns_skip and _name_t > 0.4 and _name_t < NS_DUR - 0.6:
		_ns_skip = false
		_name_t = NS_DUR - 0.5
		return
	if not _card_skip or _card_t < 0.35 or _card_t > _card_dur - 0.5:
		return
	var press: bool = (event is InputEventKey and event.pressed and not event.echo) or (event is InputEventMouseButton and event.pressed) \
		or (event is InputEventJoypadButton and event.pressed) or (event is InputEventScreenTouch and event.pressed)
	if press:
		_card_skip = false
		_card_t = _card_dur - 0.5
		card_skipped.emit()


func _process(delta: float) -> void:
	_t += delta
	var vs := get_viewport_rect().size
	position = Vector2.ZERO
	size = vs
	_hurt = maxf(_hurt - delta * 2.2, 0.0)
	_banner_t = maxf(_banner_t - delta, 0.0)
	if _say_t >= 0.0:
		_say_t += delta
		if _say_t > 4.3:
			_say_t = -1.0
	if _say_wait != "" and _banner_t <= 0.4:
		_say = _say_wait
		_say_wait = ""
		_say_t = 0.0
	_tick_hint(delta)
	if _card_t >= 0.0:
		_card_t += delta
		if _card_t > _card_dur:
			_card_t = -1.0
	if _ev_t >= 0.0:
		_ev_t += delta
		if _ev_t > EV_DUR:
			_ev_t = -1.0
	if _pcard_t >= 0.0:
		_pcard_t += delta
		if _pcard_t > _pcard_dur:
			_pcard_t = -1.0
	if _echo_t >= 0.0:
		_echo_t += delta
	if _name_t >= 0.0:
		_name_t += delta
		if _name_t > NS_DUR:
			_name_t = -1.0
			_echo_t = -1.0
			_ns_skip = false
			name_scene_done.emit()
	if _dead_t >= 0.0:
		_dead_t += delta
	_low_a = move_toward(_low_a, 0.0 if (story_busy() or cinematic) else 1.0, delta * 3.0)
	if _low != null:
		_low.modulate.a = _low_a
		_low.visible = _low_a > 0.01
		_low.size = vs
		_low.queue_redraw()
	if hero != null and is_instance_valid(hero):
		_hp_shown = lerpf(_hp_shown, hero.hp / hero.max_hp, minf(6.0 * delta, 1.0))
	queue_redraw()


func _text(s: String, pos: Vector2, fsize: int, col: Color, center := true, f: Font = null, key_name := false) -> void:
	if fsize < 1:
		return   # ölçek/boyut 0 iken (pencere küçültülmüş, telefonda ilk kare) yazı boyu 0 hatası vermesin
	var ff := f if f != null else _font
	if key_name:
		# tuş adları dilin büyük harf kuralından muaf (Türkçede "Shift" -> "SHİFT" olmasın): İngilizce şekillendir
		var tl := TextLine.new()
		tl.add_string(s, ff, fsize, "en")
		var x0 := pos.x - (tl.get_size().x * 0.5 if center else 0.0)
		var top := Vector2(x0, pos.y - tl.get_line_ascent())
		tl.draw_outline(_cv.get_canvas_item(), top, 6, Color(0.02, 0.03, 0.1, 0.85))
		tl.draw(_cv.get_canvas_item(), top, col)
		return
	var w := ff.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x
	var x := pos.x - (w * 0.5 if center else 0.0)
	_cv.draw_string_outline(ff, Vector2(x, pos.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, 6, Color(0.02, 0.03, 0.1, 0.85))
	_cv.draw_string(ff, Vector2(x, pos.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, col)


## Cümle içindeki tuş adları (büyük harf dönüşümünden muaf: Türkçede "Shift" -> "SHİFT" olmasın)
const KEY_NAMES := ["Shift"]


## Yazıyı çizer; içindeki tuş adlarını İngilizce, geri kalanını oyunun diliyle şekillendirir
func _text_keys(s: String, pos: Vector2, fsize: int, col: Color, keys: Array) -> void:
	if fsize < 1:
		return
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
	tl.draw_outline(_cv.get_canvas_item(), top, 6, Color(0.02, 0.03, 0.1, 0.85))
	tl.draw(_cv.get_canvas_item(), top, col)


## Parlak arenalarda okunsun diye yazının arkasına koyu yarı saydam şerit (T-21)
func _strip(s: String, pos: Vector2, fsize: int, lines := 1) -> void:
	var w := _font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x + 60.0
	_strip_rect(Rect2(pos.x - w * 0.5, pos.y - float(fsize) - 6.0, w, float(fsize) + 16.0 + (30.0 if lines > 1 else 0.0)))


func _strip_rect(r: Rect2) -> void:
	_cv.draw_rect(r, Color(0.01, 0.015, 0.05, 0.85))


func _a(c: Color, a: float) -> Color:
	return Color(c.r, c.g, c.b, a)


func _draw() -> void:
	_cv = self
	if hero == null or not is_instance_valid(hero):
		return
	if _name_t >= 0.0 and not hub_mode:
		_draw_name_scene()
		return
	if cinematic and not hub_mode:
		if prompt != "":
			_draw_prompt_plain()
		if _say_t >= 0.0:
			_draw_say()
		return
	if hub_mode:
		if GameData.input_mode != "touch" and not hero.frozen:   # Adım 17 düzeltme: panel açıkken (oyuncu donuk) çubuk paneli örtmesin
			_draw_slots()
		return
	var gold := UI.GOLD
	# --- vurulma kenarı
	if _hurt > 0.0:
		_draw_hurt_edge()

	# --- can
	var bx := Vector2(40, 40)
	var bw := 360.0
	var bh := 22.0
	_cv.draw_rect(Rect2(bx - Vector2(4, 4), Vector2(bw + 8, bh + 8)), Color(0.02, 0.03, 0.1, 0.85))
	var frac := clampf(hero.hp / hero.max_hp, 0.0, 1.0)
	_cv.draw_rect(Rect2(bx, Vector2(bw * _hp_shown, bh)), Color(1.0, 0.95, 0.8, 0.6))
	var col := gold if frac > 0.3 else Color(1.0, 0.45 + 0.2 * sin(_t * 8.0), 0.35)
	_cv.draw_rect(Rect2(bx, Vector2(bw * frac, bh)), col)
	if hero.shield > 0.0:
		var sf := clampf(hero.shield / hero.max_hp, 0.0, 1.0)
		_cv.draw_rect(Rect2(bx + Vector2(0, bh - 6.0), Vector2(bw * sf, 6.0)), Color(0.6, 0.85, 1.0))
	_cv.draw_rect(Rect2(bx - Vector2(4, 4), Vector2(bw + 8, bh + 8)), gold, false, 2.0)
	_text("%d / %d" % [int(ceil(hero.hp)), int(hero.max_hp)], bx + Vector2(bw * 0.5, bh - 3.0), 18, UI.CREAM)
	# İKİZLER: 2. oyuncunun can çubuğu sağ üstte
	if hero2 != null and is_instance_valid(hero2):
		var b2 := Vector2(size.x - 40.0 - bw, 96.0)
		var p2c := Color(0.75, 0.55, 1.0)
		_cv.draw_rect(Rect2(b2 - Vector2(4, 4), Vector2(bw + 8, bh + 8)), Color(0.02, 0.03, 0.1, 0.85))
		var f2 := clampf(hero2.hp / hero2.max_hp, 0.0, 1.0)
		_cv.draw_rect(Rect2(b2, Vector2(bw * f2, bh)), p2c if not hero2.dead else Color(0.4, 0.4, 0.45))
		_cv.draw_rect(Rect2(b2 - Vector2(4, 4), Vector2(bw + 8, bh + 8)), p2c, false, 2.0)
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
			_cv.draw_arc(sp, 26.0, 0.0, TAU, 32, Color(1, 1, 1, 0.25), 4.0)
			_cv.draw_arc(sp, 26.0, -PI * 0.5, -PI * 0.5 + TAU * pr, 32, gold, 5.0)
			_text(tr("REVIVE"), sp + Vector2(0, 50), 15, UI.CREAM)
	var carding := _card_t >= 0.0 and not _card.is_empty()   # T-18: boss kartı süresince sol üst yazılar ve boss çubuğu gizli
	# --- dalga
	if boss != null and is_instance_valid(boss) and not boss.dead:
		if not carding:
			_draw_boss_bar()
	elif hid_title != "":
		_strip(hid_title, Vector2(size.x * 0.5, 44), 26, 2 if hid_line != "" else 1)
		_text(hid_title, Vector2(size.x * 0.5, 44), 26, gold)
		if hid_line != "":
			_text(hid_line, Vector2(size.x * 0.5, 74), 18, UI.CREAM)
	elif not tutorial_mode:
		var ct := tr("CHAMBER %d / %d") % [room, room_total]
		_strip(ct, Vector2(size.x * 0.5, 44), 26, 2 if (wave > 0 and not cleared) else 1)
		_text(ct, Vector2(size.x * 0.5, 44), 26, gold)
	if hid_line != "" and hid_title == "":
		_strip(hid_line, Vector2(size.x * 0.5, 104), 18)
		_text(hid_line, Vector2(size.x * 0.5, 104), 18, UI.CREAM)
	if wave > 0 and boss == null and not tutorial_mode and not cleared and hid_title == "":
		_text(tr("WAVE %d / %d") % [mini(wave, wave_total), wave_total], Vector2(size.x * 0.5, 74), 18, UI.CREAM)

	_draw_combo()

	# --- ilk kapı ipucu (T-29): ODA şeridinin altında, 1080p'de üstten >= 120 px
	if door_hint != "":
		var dh := tr(door_hint)
		var dy := maxf(120.0, 120.0 * size.y / 1080.0) + 14.0
		var dfs := 33 if GameData.input_mode == "touch" else 22   # telefonda ~1,5 kat
		_strip(dh, Vector2(size.x * 0.5, dy), dfs)
		_text(dh, Vector2(size.x * 0.5, dy), dfs, UI.GOLD)
	# --- etkileşim ipucu
	if prompt != "":
		_draw_prompt()
	_draw_hint()

	if _say_t >= 0.0:
		_draw_say()
	# --- büyük duyuru
	if _banner_t > 0.0:
		# Adım 18 eki: evre başlığı arenanın ortasında saldırı işaretlerini örtüyordu; boss çubuğunun altındaki
		# üst banda, koyu şeridin üstüne alındı (savaş alanının dışında kalır)
		var a := clampf(_banner_t, 0.0, 1.0) * clampf((4.0 - _banner_t) * 3.0, 0.0, 1.0)
		var bk := maxf(size.y / 1080.0, 0.5)   # pencere boyu 0 iken (headless) yazı boyu 0 olmasın
		# boss varken üst bantta (boss çubuğunun altı); boss yokken eski yerinde (üst bantta kapı ipucu çubuğu var)
		var on_top: bool = boss != null and is_instance_valid(boss)
		# Adım 18 düzeltme 2: boss evresinde başlık ~%50 büyük, koyu yarı saydam bant, üstte ve altta ince altın çizgi.
		# Bandın üstü yerinde kalır (boss çubuğunun altı); bant aşağıya büyür, üst şeritte kalır, savaş alanına inmez.
		var bs := 1.5 if on_top else 1.0
		var by := (92.0 + 46.0 * bs) * bk if on_top else size.y * 0.32
		var bfs := int(46.0 * bs * bk + 0.5)
		var bnw := maxf(_font.get_string_size(tr(_banner_a), HORIZONTAL_ALIGNMENT_LEFT, -1, bfs).x, size.x * 0.3)
		var bnh := ((82.0 if _banner_b != "" else 58.0) * bs + (6.0 if on_top and _banner_b != "" else 0.0)) * bk
		var brc := Rect2(size.x * 0.5 - bnw * 0.5 - 40.0 * bk, by - 46.0 * bs * bk, bnw + 80.0 * bk, bnh)
		_cv.draw_rect(brc, Color(0.01, 0.02, 0.04, (0.88 if on_top else 0.8) * a))   # açık ve parlak zeminde de okunsun
		if on_top:
			var gl := _a(Color(gold.r, gold.g, gold.b, 0.8), a)
			_cv.draw_line(brc.position, brc.position + Vector2(brc.size.x, 0), gl, maxf(1.5 * bk, 1.0))
			_cv.draw_line(brc.position + Vector2(0, brc.size.y), brc.end, gl, maxf(1.5 * bk, 1.0))
		_text(tr(_banner_a), Vector2(size.x * 0.5, by), bfs, _a(gold, a))
		if _banner_b != "":
			_text(_banner_b, Vector2(size.x * 0.5, by + 30.0 * bs * bk), int(22.0 * (1.35 if on_top else 1.0) * bk + 0.5), _a(Color.WHITE, a), true, UI.story_font())

	if _ev_t >= 0.0 and not _ev.is_empty():
		_draw_event_card(gold)
	# --- boss giriş kartı
	if _card_t >= 0.0 and not _card.is_empty():
		_draw_boss_card(gold)
	if _pcard_t >= 0.0 and not _pcard.is_empty():
		_draw_purify_card(gold)
	if _echo_t >= 0.0 and _echo_n > 0:
		_draw_echo_words(gold)

	# --- ölüm ekranı
	if _dead_t >= 0.0:
		var a := clampf(_dead_t * 1.2, 0.0, 1.0)
		_cv.draw_rect(Rect2(Vector2.ZERO, size), Color(0.01, 0.015, 0.05, 0.7 * a))
		_text(tr("THE STARS DIM"), Vector2(size.x * 0.5, size.y * 0.45), 64, _a(gold, a))
		var dy := 0.0
		if _dead_line != "":
			# Adım 17: "yıldızlar söner" altında tek satır; sığmazsa küçülür
			var dfs := _fit(_dead_line, 32, size.x * 0.84, _sf())
			var la := clampf(_dead_t * 1.2 - 0.6, 0.0, 1.0)
			_text(_dead_line, Vector2(size.x * 0.5, size.y * 0.45 + 62.0), dfs, _a(Color(0.82, 0.86, 1.0), la), true, _sf())
			dy = 52.0
		_text(tr("Stardust gathered: %d") % _dead_earned, Vector2(size.x * 0.5, size.y * 0.45 + 56.0 + dy), 24, _a(UI.CREAM, a))
		_text(tr("Light new stars in your Birth Chart and return stronger"), Vector2(size.x * 0.5, size.y * 0.45 + 100.0 + dy), 20, _a(gold, a * 0.85))



## Alt katman (LowLayer._draw içinden): çizimler o katmanın tuvaline gider, katman bütün olarak solar
func _draw_low(layer: CanvasItem) -> void:
	if hero == null or not is_instance_valid(hero) or hub_mode:
		return
	_cv = layer
	var gold := UI.GOLD
	var bx := Vector2(40, 40)
	var bw := 360.0
	var bh := 22.0
	var carding := _card_t >= 0.0 and not _card.is_empty()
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

	if not tutorial_mode:
		_draw_reward_and_boons()
	if GameData.input_mode != "touch":
		_draw_slots()
	# --- kontroller (ilk saniyelerde)
	if _t < 15.0 and not tutorial_mode:
		var a := clampf(15.0 - _t, 0.0, 1.0)
		var hint_txt := tr("LMB attack  ·  RMB heavy  ·  Shift parry (gold warnings)  ·  Space dash, hold to sprint (red warnings)  ·  Q E R skills")
		if GameData.input_mode == "pad":
			hint_txt = tr("X attack  ·  Y heavy  ·  B parry (gold warnings)  ·  A dash (red warnings)  ·  LT sprint  ·  LB RB RT skills")
		if GameData.input_mode != "touch":
			var hw := _font.get_string_size(hint_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 70.0
			_cv.draw_rect(Rect2(size.x * 0.5 - hw * 0.5, size.y - 196.0 - 22.0, hw, 32.0), Color(0.01, 0.015, 0.05, 0.85 * a))   # OYN-24
			_text_keys(hint_txt, Vector2(size.x * 0.5, size.y - 196.0), 16, _a(UI.CREAM, 0.85 * a), KEY_NAMES)
	_cv = self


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
	var y := size.y * 0.3   # ipucu kartının üstünde (kart %36'da başlar)
	_strip_rect(Rect2(right - maxf(w, 150.0) - 14.0, y - float(fs) - 2.0, maxf(w, 150.0) + 28.0, float(fs) + 26.0))
	_text(s, Vector2(right - w, y), fs, _a(col, a), false)
	var bw := 150.0
	var frac := clampf(ct / 1.5, 0.0, 1.0)
	_cv.draw_rect(Rect2(right - bw, y + 12.0, bw, 4.0), Color(0.02, 0.03, 0.1, 0.6 * a))
	_cv.draw_rect(Rect2(right - bw * frac, y + 12.0, bw * frac, 4.0), _a(col, 0.9 * a))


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
	_cv.draw_rect(back, Color(0.02, 0.03, 0.1, 0.55))
	_cv.draw_rect(back, _a(gold, 0.35), false, 1.0)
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
			_cv.draw_circle(c, sw * 0.5 + 16.0 + 4.0 * pulse, _a(gold, 0.18 + 0.2 * pulse))
			_cv.draw_arc(c, sw * 0.5 + 12.0 + 4.0 * pulse, 0.0, TAU, 48, _a(gold, 0.7 + 0.3 * pulse), 3.0, true)
		_cv.draw_circle(c, sw * 0.5 + 3.0, Color(0.02, 0.03, 0.1, 0.9))
		_cv.draw_circle(c, sw * 0.5, Color(0.05, 0.08, 0.2, 0.95))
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
				_cv.draw_colored_polygon(pts, Color(0.0, 0.0, 0.05, 0.55))
		_cv.draw_arc(c, sw * 0.5, 0.0, TAU, 48, gold if is_ready else _a(gold, 0.45), 3.0 if is_ready else 1.5, true)
		if idx == -1 and hero.dash_max > 1:
			# atılma hakları: simgenin altında dolu/boş noktalar
			for k in hero.dash_max:
				var pp := c + Vector2((float(k) - float(hero.dash_max - 1) * 0.5) * 14.0, sw * 0.5 - 11.0)
				_cv.draw_circle(pp, 5.0, Color(0.02, 0.03, 0.1, 0.95))
				if k < hero.dash_charges:
					_cv.draw_circle(pp, 4.0, gold)
				else:
					_cv.draw_arc(pp, 4.0, 0.0, TAU, 16, _a(gold, 0.6), 1.2, true)
		_key_badge(tr(String(sl[0])), c + Vector2(0, -sw * 0.5 - 2.0), is_ready, String(sl[0]))
		_name_box(name_txt, Vector2(c.x, y0 + sw + 10.0), sw + gap - 10.0, is_ready)


## Simgenin üstündeki tuş rozeti
func _key_badge(t: String, center: Vector2, lit: bool, raw := "") -> void:
	var fs := 14
	var w := maxf(_font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 16.0, 76.0)
	var r := Rect2(center.x - w * 0.5, center.y - 12.0, w, 24.0)
	_cv.draw_rect(r, Color(0.08, 0.1, 0.26, 0.98))
	_cv.draw_rect(r, UI.GOLD if lit else _a(UI.GOLD, 0.5), false, 1.5)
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
	_cv.draw_rect(r, Color(0.03, 0.045, 0.13, 0.95))
	_cv.draw_rect(r, UI.GOLD if lit else _a(UI.GOLD, 0.45), false, 1.5)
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
	var glyph_w := 56.0 if (prompt_glyph != "" or prompt_void) else 0.0
	# etkileşim tuşu giriş kipine göre (T-14, §14.5): E / X; dokunmatikte tuş kutusu çizilmez (KULLAN düğmesi var)
	var key := "X" if GameData.input_mode == "pad" else "E"
	var show_key := GameData.input_mode != "touch"
	var key_w := 52.0 if show_key else -18.0
	var pad := 26.0
	var w := pad + key_w + 18.0 + glyph_w + tw + pad
	var h := 70.0
	var pulse := 0.75 + 0.25 * sin(_t * 4.0)
	var r := Rect2(size.x * 0.5 - w * 0.5, size.y - 270.0, w, h)
	_cv.draw_rect(r.grow(6.0), Color(prompt_color.r, prompt_color.g, prompt_color.b, 0.18 * pulse))
	_cv.draw_rect(r, Color(0.03, 0.045, 0.13, 0.95))
	_cv.draw_rect(r, gold, false, 2.5)
	var kx := r.position.x + pad
	if show_key:
		var kr := Rect2(kx, r.position.y + (h - 44.0) * 0.5, key_w - 8.0, 44.0)
		_cv.draw_rect(kr, Color(0.1, 0.12, 0.3))
		_cv.draw_rect(kr, gold, false, 2.0)
		_text(key, kr.get_center() + Vector2(0, 10), 26, gold, true, null, true)
	var x := kx + key_w + 18.0
	if prompt_void:
		load("res://scripts/void_mark.gd").draw(_cv, Vector2(x + 22.0, r.position.y + h * 0.5), 17.0, 1.0)
		x += glyph_w
	elif prompt_glyph != "":
		_text(prompt_glyph + "\uFE0E", Vector2(x + 22.0, r.position.y + h * 0.5 + 14.0), 38, prompt_color, true, _sym)
		x += glyph_w
	_text(txt, Vector2(x, r.position.y + h * 0.5 + 11.0), fs, gold, false)
	if prompt_fill >= 0.0:
		var fr := Rect2(r.position.x + 8.0, r.position.y + h - 9.0, (r.size.x - 16.0) * prompt_fill, 5.0)
		_cv.draw_rect(fr, Color(0.92, 0.88, 0.74, 0.9))


## Bırakma anının komut yazısı: küçük, kutusuz; altında ince dolum çizgisi ve boş on üçüncü motifi
func _draw_prompt_plain() -> void:
	var k := size.y / 1080.0
	var txt := tr(prompt)
	var fs := int(24 * k + 0.5)
	var tw := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var y := size.y * 0.8
	var a := 0.75 + 0.15 * sin(_t * 2.5)
	load("res://scripts/void_mark.gd").draw(_cv, Vector2(size.x * 0.5 - tw * 0.5 - 26.0 * k, y - fs * 0.35), 11.0 * k, a)
	_text(txt, Vector2(size.x * 0.5 + 8.0 * k, y), fs, Color(0.92, 0.88, 0.74, a))
	if prompt_fill >= 0.0:
		var w := tw + 40.0 * k
		var x0 := size.x * 0.5 - w * 0.5
		_cv.draw_rect(Rect2(x0, y + 12.0 * k, w, 2.0 * k), Color(0.92, 0.88, 0.74, 0.18))
		_cv.draw_rect(Rect2(x0, y + 12.0 * k, w * prompt_fill, 2.0 * k), Color(0.95, 0.8, 0.45, 0.95))


func _draw_boss_bar() -> void:
	var gold := UI.GOLD
	var w := minf(size.x * 0.5, 820.0)
	var x := size.x * 0.5 - w * 0.5
	var y := 52.0
	var h := 20.0
	_boss_shown = lerpf(_boss_shown, boss.hp / boss.max_hp, 0.08)
	var f := clampf(boss.hp / boss.max_hp, 0.0, 1.0)
	_cv.draw_rect(Rect2(x - 4, y - 4, w + 8, h + 8), Color(0.02, 0.03, 0.1, 0.9))
	_cv.draw_rect(Rect2(x, y, w * clampf(_boss_shown, 0.0, 1.0), h), Color(1.0, 0.9, 0.7, 0.5))
	_cv.draw_rect(Rect2(x, y, w * f, h), Color(0.85, 0.2, 0.12) if boss.phase < 3 else Color(1.0, 0.1 + 0.15 * sin(_t * 10.0), 0.08))
	# denge çizgisi (poise.gd): can çubuğunun hemen altında, ince ve soluk
	var ps = boss.get_node_or_null("Poise")
	if ps != null:
		_cv.draw_rect(Rect2(x, y + h + 5.0, w, 4.0), Color(0.03, 0.04, 0.09, 0.85))
		_cv.draw_rect(Rect2(x, y + h + 5.0, w * ps.shown(), 4.0), ps.LINE)
	# evre işaretleri (%60, %25)
	# Terazi'nin denge göstergesi
	if boss.get("balance") != null:
		var lim := float(boss.max_hp) * 0.07
		var bv := clampf(float(boss.balance) / lim, -1.0, 1.0)
		var cx := x + w * 0.5
		_cv.draw_rect(Rect2(x + w * 0.25, y + h + 10.0, w * 0.5, 6.0), Color(0.05, 0.08, 0.15, 0.8))
		var col_b := Color(0.4, 1.0, 0.8) if absf(bv) < 0.7 else Color(1.0, 0.45, 0.5)
		_cv.draw_rect(Rect2(cx, y + h + 10.0, w * 0.25 * bv, 6.0), col_b)
		_cv.draw_line(Vector2(cx, y + h + 6.0), Vector2(cx, y + h + 20.0), gold, 2.0)
	var bkind := String(boss.get("kind")) if boss.get("kind") != null else "aries"
	var marks: Array = [0.65, 0.3] if bkind in ["taurus", "cancer", "leo", "virgo", "libra", "sagittarius", "capricorn", "aquarius", "pisces"] else ([0.6, 0.3] if bkind == "gemini" else [0.6, 0.25])
	for m in marks:
		_cv.draw_line(Vector2(x + w * m, y - 4), Vector2(x + w * m, y + h + 4), gold, 2.0)
	_cv.draw_rect(Rect2(x - 4, y - 4, w + 8, h + 8), gold, false, 2.0)
	var bg := {"aries": "\u2648", "taurus": "\u2649", "gemini": "\u264A", "cancer": "\u264B", "leo": "\u264C", "virgo": "\u264D", "libra": "\u264E", "scorpio": "\u264F", "sagittarius": "\u2650", "capricorn": "\u2651", "aquarius": "\u2652", "pisces": "\u2653"}
	var bk = boss.get("kind")
	_text(String(bg.get(String(bk) if bk != null else "aries", "\u2648")) + "\uFE0E", Vector2(x - 34, y + 18), 30, gold, true, _sym)
	var btitle: String = String(boss.get("title")) if boss.get("title") != null else "ARIES  ·  THE RAM'S FURY"
	_strip(tr(btitle), Vector2(size.x * 0.5, y - 12), 22)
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
	# alınan lütuflar: gezegen başına tek simge ve adet (tek tek dizilince küçük ve sayılamaz oluyordu)
	var by := y + (84.0 if rname != "" else 56.0)
	var counts := {}
	for id in GameData.run_boons:
		var b := Boons.get_boon(String(id))
		if not b.is_empty():
			counts[b["planet"]] = int(counts.get(b["planet"], 0)) + 1
	if not counts.is_empty():
		var cols := mini(counts.size(), 4)
		_strip_rect(Rect2(x + 14.0 - 66.0 * float(cols), by - 32.0, 66.0 * float(cols), 42.0 * ceilf(counts.size() / 4.0) + 2.0))
	var i := 0
	for p in counts:
		var pl2: Dictionary = Boons.PLANETS[p]
		var at := Vector2(x - 34.0 - float(i % 4) * 66.0, by + float(i / 4) * 42.0)
		_text(String(pl2["glyph"]) + "\uFE0E", at, 32, pl2["color"], true, _sym)
		if int(counts[p]) > 1:
			_text(str(counts[p]), at + Vector2(16.0, 4.0), 20, UI.CREAM, false, UI.story_font())
		i += 1


## Basit çizilmiş simgeler
func _icon(kind: String, c: Vector2, r: float, col: Color) -> void:
	draw_icon(_cv, kind, c, r, col)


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


# ---------------------------------------------------------------- Adım 17: hikâye kartları

func _sf() -> Font:
	return UI.story_font()


## Yazı genişliğe sığmazsa yazı boyu küçülür (en az 15)
func _fit(t: String, fs: int, max_w: float, f: Font = null) -> int:
	var ff := f if f != null else _font
	var n := fs
	while n > 15 and ff.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x > max_w:
		n -= 1
	return n


## Satırları genişliğe sarar; toplam satır sayısı sınırı aşarsa yazı boyu küçülür. [yazı boyu, satırlar] döner
func _wrap_fit(lines: Array, fs: int, max_w: float, max_lines: int, f: Font = null) -> Array:
	var n := fs
	while true:
		var out: Array = []
		for l in lines:
			out.append(_wrap(String(l), n, max_w, f))
		var cnt := 0
		for o in out:
			cnt += (o as Array).size()
		if cnt <= max_lines or n <= 15:
			return [n, out]
		n -= 1
	return [fs, []]


## İkizler iki ses gibi konuşur: satırlar sırayla gelir, gündüz ve gece rengi
const VOICE_A := Color(1.0, 0.93, 0.78)
const VOICE_B := Color(0.72, 0.8, 1.0)


func _voice_col(zone: String, i: int) -> Color:
	if zone == "gemini":
		return VOICE_A if i % 2 == 0 else VOICE_B
	return UI.CREAM


## Hikâye kartları (Adım 17 düzeltme): sözler 1080p'de 32 px, düz büyük-küçük harfli kalın gövde yazısı;
## süslü yazı yalnız başlıkta (64 px). Koyu zemin, büyük portre. Şerit ekranın ortasına (boss) inmez.
func _draw_boss_card(gold: Color) -> void:
	var ca := clampf(_card_t * 3.0, 0.0, 1.0) * clampf((_card_dur - _card_t) * 2.0, 0.0, 1.0)
	var cc: Color = _card["col"]
	var k := size.y / 1080.0
	var lines: Array = _card.get("lines", [])
	var has_q := not lines.is_empty()
	var maxw := 760.0 * k
	var wf: Array = _wrap_fit(lines, int(32 * k + 0.5), maxw, 4, _sf())
	var fs: int = wf[0]
	var nrow := 0
	for o in wf[1]:
		nrow += (o as Array).size()
	var lh := float(fs) + 10.0 * k
	var band_top := 140.0 * k
	var band_h := (150.0 * k + float(nrow) * lh + 26.0 * k) if has_q else 290.0 * k
	_cv.draw_rect(Rect2(0, band_top, size.x, band_h), Color(0.01, 0.015, 0.05, 0.84 * ca))
	_cv.draw_line(Vector2(0, band_top), Vector2(size.x, band_top), _a(gold, 0.45 * ca), 1.5)
	_cv.draw_line(Vector2(0, band_top + band_h), Vector2(size.x, band_top + band_h), _a(gold, 0.45 * ca), 1.5)
	var ptex = _card.get("tex")
	if ptex != null:
		var ph := maxf(band_h, 300.0 * k) * 1.14
		var pw: float = ph * float(ptex.get_width()) / float(maxi(ptex.get_height(), 1))
		var slide := (1.0 - clampf(_card_t * 2.5, 0.0, 1.0)) * 120.0 * k
		var px := maxf(300.0 * k, size.x * 0.5 - 430.0 * k - pw - slide)
		_cv.draw_texture_rect(ptex, Rect2(px, band_top + band_h * 0.5 - ph * 0.5, pw, ph), false, Color(1, 1, 1, ca))
	var parts := String(_card["title"]).split("  ·  ")
	var gf := UI.symbol_font()
	var title := tr(parts[0]) if parts.size() > 0 else ""
	var tfs := int(64 * k + 0.5)
	var tw := _font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, tfs).x
	var y0 := band_top + 76.0 * k
	_text(title, Vector2(size.x * 0.5 + 30.0 * k, y0), tfs, _a(gold, ca))
	if String(_card["glyph"]) == "":
		load("res://scripts/void_mark.gd").draw(_cv, Vector2(size.x * 0.5 + 30.0 * k - tw * 0.5 - 46.0 * k, y0 - 22.0 * k), 22.0 * k, ca)
	else:
		_text(String(_card["glyph"]) + "︎", Vector2(size.x * 0.5 + 30.0 * k - tw * 0.5 - 46.0 * k, y0 - 4.0 * k), int(56 * k + 0.5), _a(cc, ca), true, gf)
	if parts.size() > 1:
		_text(tr(parts[1]), Vector2(size.x * 0.5 + 30.0 * k, y0 + 42.0 * k), int(26 * k + 0.5), _a(UI.CREAM, ca))
	var lw := minf(_card_t * 1.6, 1.0) * size.x * 0.24
	var ly := y0 + 62.0 * k
	_cv.draw_line(Vector2(size.x * 0.5 - lw, ly), Vector2(size.x * 0.5 + lw, ly), _a(gold, ca), 2.0)
	if has_q:
		var y := ly + 12.0 * k + float(fs)
		for i in (wf[1] as Array).size():
			var la := clampf((_card_t - 0.35 - 0.8 * float(i)) * 3.0, 0.0, 1.0) * ca
			var rows: Array = wf[1][i]
			if la < 0.05:
				y += lh * float(rows.size())
				continue   # henüz gelmeyen satır: yeri ayrılır, çizilmez
			var xo := 0.0
			if _card["glyph"] == "♊":
				xo = -60.0 * k if i % 2 == 0 else 60.0 * k
			for r in rows.size():
				var q := ("“" if r == 0 else "") + String(rows[r]) + ("”" if r == rows.size() - 1 else "")
				var vc := UI.CREAM
				if _card["glyph"] == "♊":
					vc = VOICE_A if i % 2 == 0 else VOICE_B
				_text(q, Vector2(size.x * 0.5 + 30.0 * k + xo, y), fs, _a(vc, la), true, _sf())
				y += lh
		if _card_skip and _card_t > 0.6:
			var S = load("res://scripts/story.gd")
			_text(S.skip_line(), Vector2(size.x - 200.0 * k, band_top + band_h - 16.0 * k), int(20 * k + 0.5),
				_a(Color(0.75, 0.77, 0.9), 0.8 * ca), true, _sf())


func _draw_purify_card(gold: Color) -> void:
	var ca := clampf(_pcard_t * 2.5, 0.0, 1.0) * clampf((_pcard_dur - _pcard_t) * 1.5, 0.0, 1.0)
	var k := size.y / 1080.0
	var lines: Array = _pcard["lines"]
	var maxw := 860.0 * k
	var wf: Array = _wrap_fit(lines, int(32 * k + 0.5), maxw, 5, _sf())
	var fs: int = wf[0]
	var n := 0
	for o in wf[1]:
		n += (o as Array).size()
	var lh := float(fs) + 10.0 * k
	var band_h := maxf(250.0 * k, 120.0 * k + float(n) * lh + 24.0 * k)
	var band_top := size.y - band_h - 70.0 * k   # yetenek çubuğu bu sırada solar
	_cv.draw_rect(Rect2(0, band_top, size.x, band_h), Color(0.01, 0.015, 0.05, 0.86 * ca))
	_cv.draw_line(Vector2(0, band_top), Vector2(size.x, band_top), _a(gold, 0.5 * ca), 1.5)
	_cv.draw_line(Vector2(0, band_top + band_h), Vector2(size.x, band_top + band_h), _a(gold, 0.5 * ca), 1.5)
	var x := size.x * 0.5 - 380.0 * k
	var ptex = _pcard.get("tex")
	if ptex != null:
		var ph := band_h * 1.12
		var pw: float = ph * float(ptex.get_width()) / float(maxi(ptex.get_height(), 1))
		_cv.draw_texture_rect(ptex, Rect2(maxf(40.0 * k, x - 40.0 * k - pw), band_top + band_h * 0.5 - ph * 0.5, pw, ph), false, Color(1, 1, 1, ca))
	var cc: Color = _pcard["col"]
	var nfs := int(56 * k + 0.5)
	_text(String(_pcard["glyph"]) + "︎", Vector2(x + 24.0 * k, band_top + 70.0 * k), int(50 * k + 0.5), _a(cc, ca), true, UI.symbol_font())
	_text(String(_pcard["name"]), Vector2(x + 70.0 * k, band_top + 72.0 * k), nfs, _a(gold, ca), false)
	var y := band_top + 108.0 * k + float(fs)
	for i in (wf[1] as Array).size():
		var la := clampf((_pcard_t - 0.5 - 1.3 * float(i)) * 2.5, 0.0, 1.0) * ca
		var rows: Array = wf[1][i]
		if la < 0.05:
			y += lh * float(rows.size())
			continue
		var col := _voice_col(String(_pcard["zone"]), i)
		var xo := 0.0
		if String(_pcard["zone"]) == "gemini" and i % 2 == 1:
			xo = 60.0 * k
		for row in rows:
			_text(String(row), Vector2(x + xo, y), fs, _a(col, la), false, _sf())
			y += lh


func _draw_echo_words(gold: Color) -> void:
	var S = load("res://scripts/story.gd")
	var k := size.y / 1080.0
	var words: Array = []
	for i in mini(_echo_n, 10):
		words.append(S.t(S.ECHO_WORDS[i]))
	var txt := " ".join(PackedStringArray(words)).replace("- ", "").replace("-", "")
	var y := 150.0 * k
	var fs := int(32 * k + 0.5)
	var w := maxf(_sf().get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x, 420.0 * k) + 90.0 * k
	_cv.draw_rect(Rect2(size.x * 0.5 - w * 0.5, y - 50.0 * k, w, 86.0 * k), Color(0.01, 0.015, 0.05, 0.8))
	if _echo_sign != "":
		_text(tr(_echo_sign), Vector2(size.x * 0.5, y - 24.0 * k), int(18 * k + 0.5), _a(Color(0.85, 0.65, 1.0), clampf(1.6 - _echo_t * 0.5, 0.4, 1.0)))
	_text(txt, Vector2(size.x * 0.5, y + 18.0 * k), fs, UI.CREAM, true, _sf())


## Ad anı: HUD'un yerine yalnız bu çizilir
func _draw_name_scene() -> void:
	var S = load("res://scripts/story.gd")
	var VM = load("res://scripts/void_mark.gd")
	var k := size.y / 1080.0
	var T := _name_t
	var out := clampf((NS_DUR - T) * 2.0, 0.0, 1.0)
	var dark := clampf(T / 0.6, 0.0, 1.0) * out
	_cv.draw_rect(Rect2(Vector2.ZERO, size), Color(0.004, 0.006, 0.02, 0.9 * dark))
	var c := Vector2(size.x * 0.5, size.y * 0.5)
	# iki söz: üstte
	for i in 2:
		var tx: String = S.t(S.ECHO_LINES[i])
		var la := clampf((T - 0.4 - 0.9 * float(i)) * 2.0, 0.0, 1.0) * out
		if T > NS_NAME_AT:
			la *= lerpf(1.0, 0.55, clampf((T - NS_NAME_AT) * 1.5, 0.0, 1.0))
		_text(tx, Vector2(c.x, size.y * 0.072 + 46.0 * k * float(i)), int(34 * k + 0.5), _a(Color(0.9, 0.9, 1.0), la), true, _sf())
	# sessizlikten sonra: boşluk motifi, takımyıldızı ve ad
	var na := clampf((T - NS_NAME_AT) * 1.4, 0.0, 1.0) * out
	if na > 0.0:
		# Adım 20 eki: takımyıldızı ve halka büyük, ad halkanın altında (çizgilerle üst üste binmez)
		var grow := 1.0 + 0.04 * clampf(T - NS_NAME_AT, 0.0, 3.0)
		var rc := Vector2(c.x, 485.0 * k)
		VM.draw(_cv, rc, 260.0 * k * grow, na)
		VM.draw_stars13(_cv, rc - Vector2(0, 8.0 * k), 290.0 * k * grow, clampf((T - NS_NAME_AT - 0.2) * 1.2, 0.0, 1.0) * out)
		var nm: String = S.t(S.NAME)
		var nfs := int(112 * k + 0.5)
		nfs = _fit(nm, nfs, size.x * 0.86)
		_text(nm, Vector2(c.x, 485.0 * k + 260.0 * k * 1.12 + 72.0 * k + float(nfs) * 0.78), nfs, _a(UI.GOLD, na))
	if _ns_skip and T > 0.6:
		_text(S.skip_line(), Vector2(size.x - 200.0 * k, size.y - 50.0 * k), int(20 * k + 0.5), _a(Color(0.7, 0.72, 0.85), 0.6 * out), true, _sf())
