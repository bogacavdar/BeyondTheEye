extends Control
## ALMANAK ekranı: solda on iki burç, sağda seçili burcun sayfası (mit, boss, yaratıklar).

const UI = preload("res://scripts/ui_style.gd")
const Almanac = preload("res://scripts/almanac.gd")
const Story = preload("res://scripts/story.gd")


## Adım 17: Anılar çarkı. On iki burç bir halkada; anısı açık olanlar kendi renginde yanar. Ortada boş on üçüncü yer.
class MemWheel extends Control:
	var font: Font
	var sym: Font
	func _ready() -> void:
		custom_minimum_size = Vector2(960, 430)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		var c := Vector2(size.x * 0.5, 215.0)
		var R := 165.0
		draw_arc(c, R, 0.0, TAU, 96, Color(0.95, 0.82, 0.45, 0.22), 1.5)
		draw_arc(c, R + 46.0, 0.0, TAU, 96, Color(0.95, 0.82, 0.45, 0.12), 1.0)
		for i in 12:
			var sg: String = Story.SIGNS[i]
			var a := -PI * 0.5 + TAU * float(i) / 12.0
			var p := c + Vector2(cos(a), sin(a)) * R
			var on := Story.memory(sg)
			var col: Color = Almanac.PAGES[sg]["col"] if on else Color(0.4, 0.4, 0.48)
			draw_circle(p, 34.0, Color(0.02, 0.03, 0.1, 0.95))
			draw_arc(p, 34.0, 0.0, TAU, 40, Color(col.r, col.g, col.b, 0.9 if on else 0.5), 2.0)
			if on:
				draw_circle(p, 40.0, Color(col.r, col.g, col.b, 0.1))
			var g := String(Story.GLYPH[sg]) + "︎"
			var gw := sym.get_string_size(g, HORIZONTAL_ALIGNMENT_LEFT, -1, 34).x
			draw_string(sym, p + Vector2(-gw * 0.5, 12.0), g, HORIZONTAL_ALIGNMENT_LEFT, -1, 34, col)
		# ortadaki boş yer: ortak motif (açılış, zafer kadranı, ad anı, gizli kapı ile aynı)
		load("res://scripts/void_mark.gd").draw(self, c, 62.0, 1.0)

signal closed

const INK := Color(0.95, 0.88, 0.7)
var _list: VBoxContainer
var _page: VBoxContainer
var _scroll: ScrollContainer
var _head: Label
var _sel := "aries"


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(0.01, 0.015, 0.05, 0.85)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var p := UI.panel()
	center.add_child(p)
	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 10)
	p.add_child(outer)
	_head = UI.label("", 34, UI.GOLD, 5)
	_head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	outer.add_child(_head)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 18)
	outer.add_child(row)
	# burç listesi
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", 4)
	row.add_child(_list)
	# sayfa
	_scroll = ScrollContainer.new()
	_scroll.custom_minimum_size = Vector2(1000, 760)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	row.add_child(_scroll)
	_page = VBoxContainer.new()
	_page.add_theme_constant_override("separation", 8)
	_page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(_page)
	var back := UI.body_button(tr("BACK"), 22)
	back.pressed.connect(func(): visible = false; closed.emit())
	outer.add_child(back)
	visible = false


func open() -> void:
	var pr: Vector2i = Almanac.progress()
	_head.text = tr("ALMANAC") + "   %d / %d" % [pr.x, pr.y]
	_refresh_list()
	_show(_sel)
	visible = true


func _refresh_list() -> void:
	for c in _list.get_children():
		c.queue_free()
	for s in Almanac.SIGNS:
		var pg: Dictionary = Almanac.PAGES[s]
		var open_ := Almanac.visited(s)
		var col: Color = pg["col"] if open_ else UI.LOCKED
		var txt := String(pg["glyph"]) + "︎  " + (Almanac.t(pg["name"]) if open_ else "? ? ?")
		if Almanac.defeated(s):
			txt += "  ✦"
		var b := UI.body_button(("▸ " if s == _sel else "") + txt, 22, col)
		b.custom_minimum_size = Vector2(250, 54)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var sid: String = s
		b.pressed.connect(func():
			_sel = sid
			_refresh_list()
			_show(sid))
		_list.add_child(b)
	var mb := UI.body_button(("▸ " if _sel == "mem" else "") + "✧  " + Story.t(Story.UI_TEXT["memories"]) + "  %d/12" % Story.memory_count(), 22, Color(0.8, 0.85, 1.0))
	mb.custom_minimum_size = Vector2(250, 54)
	mb.alignment = HORIZONTAL_ALIGNMENT_LEFT
	mb.name = "MemoriesButton"
	mb.pressed.connect(func():
		_sel = "mem"
		_refresh_list()
		_show("mem"))
	_list.add_child(mb)
	var Ach = load("res://scripts/achievements.gd")
	var ab := UI.body_button(("▸ " if _sel == "ach" else "") + "✦  " + tr("ACHIEVEMENTS") + "  %d/%d" % [GameData_ach_count(), Ach.LIST.size()], 22, UI.GOLD)
	ab.custom_minimum_size = Vector2(250, 54)
	ab.alignment = HORIZONTAL_ALIGNMENT_LEFT
	ab.pressed.connect(func():
		_sel = "ach"
		_refresh_list()
		_show("ach"))
	_list.add_child(ab)
	# Adım 19: Gök Birleşimleri (silah evrimleri, kavuşumlar ve karşıtlıklar)
	var Evo = load("res://scripts/evolutions.gd")
	var ub := UI.body_button(("▸ " if _sel == "union" else "") + "☌  " + tr("CELESTIAL UNIONS") + "  %d/%d" % [load("res://scripts/game_data.gd").evo_got.size(), Evo.EVOS.size()], 22, Color(1.0, 0.8, 0.55))
	ub.custom_minimum_size = Vector2(250, 54)
	ub.alignment = HORIZONTAL_ALIGNMENT_LEFT
	ub.name = "UnionsButton"
	ub.pressed.connect(func():
		_sel = "union"
		_refresh_list()
		_show("union"))
	_list.add_child(ub)


func GameData_ach_count() -> int:
	return int(load("res://scripts/game_data.gd").achievements.size())


func _para(text: String, size: int, col: Color) -> Label:
	var l := UI.label(text, size, col, 3) if size >= 30 else UI.body_label(text, size, col, 3)   # Adım 20 eki: küçük yazı en az 22 px, gövde yazısı
	if text.contains("\uFE0E"):
		l.add_theme_font_override("font", UI.sign_font())   # burç işareti renkli emoji olmasın
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(960, 0)
	_page.add_child(l)
	return l


func _sep() -> void:
	var r := ColorRect.new()
	r.color = Color(UI.GOLD.r, UI.GOLD.g, UI.GOLD.b, 0.35)
	r.custom_minimum_size = Vector2(960, 2)
	_page.add_child(r)


func _show(s: String) -> void:
	for c in _page.get_children():
		c.queue_free()
	_scroll.scroll_vertical = 0
	if s == "ach":
		_show_achievements()
		return
	if s == "union":
		_show_unions()
		return
	if s == "mem":
		_show_memories()
		return
	var pg: Dictionary = Almanac.PAGES[s]
	var col: Color = pg["col"]
	if not Almanac.visited(s):
		_para(String(pg["glyph"]) + "\uFE0E", 64, UI.LOCKED)
		_para(tr("This page is still dark. Reach this sign's lands to read it."), 20, UI.LOCKED)
		return
	_para(String(pg["glyph"]) + "\uFE0E  " + Almanac.t(pg["name"]), 40, col)
	_para(Almanac.t(pg["zone"]), 20, INK)
	_sep()
	_para(tr("THE MYTH"), 20, UI.GOLD)
	_para(Almanac.t(pg["myth"]), 18, UI.CREAM)
	_sep()
	_para(tr("THE GUARDIAN"), 20, UI.GOLD)
	if Almanac.defeated(s):
		var pt = load("res://scripts/portraits.gd").tex(s)
		if pt != null:
			var trc := TextureRect.new()
			trc.texture = pt
			trc.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			trc.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT
			trc.custom_minimum_size = Vector2(300.0 * float(pt.get_width()) / float(maxi(pt.get_height(), 1)), 300)
			_page.add_child(trc)
		_para(Almanac.t(pg["boss"]), 24, col)
		_para(Almanac.t(pg["boss_d"]), 17, UI.CREAM)
	else:
		_para("? ? ?", 24, Color(0.45, 0.45, 0.52))
		_para(tr("Defeat this sign's boss to fill in this entry."), 17, UI.LOCKED)
	_sep()
	_para(tr("CREATURES"), 20, UI.GOLD)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 12)
	_page.add_child(grid)
	for k in Almanac.KINDS:
		var cr: Array = pg["creatures"][k]
		var n := Almanac.kills(s, k)
		var box := VBoxContainer.new()
		box.custom_minimum_size = Vector2(470, 0)
		grid.add_child(box)
		var nm := UI.body_label(Almanac.t(cr[0]) if n > 0 else "? ? ?", 24, col if n > 0 else UI.LOCKED, 3)
		box.add_child(nm)
		var d := UI.body_label(Almanac.t(cr[1]) if n > 0 else tr("Defeat one to learn its secrets."), 22, UI.CREAM if n > 0 else UI.LOCKED, 3)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size = Vector2(470, 0)
		box.add_child(d)
		if n > 0:
			box.add_child(UI.body_label(tr("Defeated: %d") % n, 22, INK, 3))


func _show_memories() -> void:
	_para(Story.t(Story.UI_TEXT["memories"]), 56, Color(0.8, 0.85, 1.0))
	_para(Story.t(Story.UI_TEXT["memories_sub"]), 30, INK).add_theme_font_override("font", UI.story_font())
	var w := MemWheel.new()
	w.font = UI.font()
	w.sym = UI.symbol_font()
	w.name = "MemWheel"
	_page.add_child(w)
	_sep()
	var grid := GridContainer.new()
	grid.columns = 1
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 18)
	_page.add_child(grid)
	for sg in Story.SIGNS:
		var on := Story.memory(sg)
		var col: Color = Almanac.PAGES[sg]["col"] if on else Color(0.45, 0.45, 0.52)
		var box := VBoxContainer.new()
		box.custom_minimum_size = Vector2(960, 0)
		grid.add_child(box)
		var hd := UI.label(String(Story.GLYPH[sg]) + "︎  " + Story.t(Story.SIGN_NAME[sg]), 32, col, 4)
		hd.add_theme_font_override("font", UI.story_font())
		box.add_child(hd)
		var body := ("\n" if sg == "gemini" else " ").join(PackedStringArray(Story.ts(Story.PURIFY[sg]))) if on else Story.t(Story.UI_TEXT["locked"])
		var d := UI.label(("“" + body + "”") if on else body, 30, UI.CREAM if on else UI.LOCKED, 4)
		d.add_theme_font_override("font", UI.story_font())
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size = Vector2(960, 0)
		box.add_child(d)
	_sep()
	_para("✧   " + Story.t(Story.UI_TEXT["empty"]), 30, Color(0.6, 0.6, 0.7)).add_theme_font_override("font", UI.story_font())
	# Adım 18: arşiv yaprakları boş yerin altında okunur (yalnız bulunanlar; sıra belgedeki gibi)
	var HiddenS = load("res://scripts/hidden.gd")
	var lv: Array = HiddenS.leaves()
	if not lv.is_empty():
		_sep()
		_para("✎   " + HiddenS.t(HiddenS.LEAVES_UI["title"]) + "  %d/%d" % [lv.size(), HiddenS.LEAVES.size()], 30, Color(1.0, 0.9, 0.7)).add_theme_font_override("font", UI.story_font())
		# Adım 18 düzeltme: her yaprak ayrı parşömen kartı (Roma rakamlı başlık, geniş satır arası); bulunmayan yaprak soluk ve yırtık kenarlı
		var roman := ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
		for i in HiddenS.LEAVES.size():
			var got := lv.has(i)
			var card := PanelContainer.new()
			var sb := StyleBoxFlat.new()
			sb.bg_color = Color(0.86, 0.78, 0.6) if got else Color(0.2, 0.19, 0.22)
			sb.border_color = Color(0.55, 0.4, 0.22) if got else Color(0.34, 0.32, 0.36)
			sb.set_border_width_all(2)
			sb.border_width_bottom = 4
			sb.set_corner_radius_all(3)
			sb.corner_radius_top_right = 14 if got else 3
			sb.content_margin_left = 30
			sb.content_margin_right = 30
			sb.content_margin_top = 16
			sb.content_margin_bottom = 20
			sb.shadow_color = Color(0, 0, 0, 0.45)
			sb.shadow_size = 6
			sb.shadow_offset = Vector2(3, 4)
			card.add_theme_stylebox_override("panel", sb)
			card.custom_minimum_size = Vector2(940, 0)
			card.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
			var cv := VBoxContainer.new()
			cv.add_theme_constant_override("separation", 8)
			card.add_child(cv)
			var hd := UI.label("✎  " + roman[i % roman.size()], 26, Color(0.42, 0.24, 0.1) if got else Color(0.45, 0.44, 0.5), 0)
			hd.add_theme_font_override("font", UI.story_font())
			cv.add_child(hd)
			var d := UI.label(("“" + HiddenS.t(HiddenS.LEAVES[i]) + "”") if got else HiddenS.t(HiddenS.LEAVES_UI["locked"]), 30, Color(0.17, 0.11, 0.06) if got else UI.LOCKED, 0)
			d.name = "Leaf%d" % i
			d.add_theme_font_override("font", UI.story_font())
			d.add_theme_constant_override("line_spacing", 12)
			d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			d.custom_minimum_size = Vector2(880, 0)
			cv.add_child(d)
			_page.add_child(card)
			var gap := Control.new()
			gap.custom_minimum_size = Vector2(0, 10)
			_page.add_child(gap)


func _show_achievements() -> void:
	var Ach = load("res://scripts/achievements.gd")
	_para(tr("ACHIEVEMENTS"), 34, UI.GOLD)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 10)
	_page.add_child(grid)
	for a in Ach.LIST:
		var got: bool = Ach.has(String(a["id"]))
		var col: Color = a["col"] if got else UI.LOCKED
		var row := HBoxContainer.new()
		row.custom_minimum_size = Vector2(470, 0)
		row.add_theme_constant_override("separation", 12)
		grid.add_child(row)
		var g := UI.label(String(a["glyph"]) + "︎", 32, col, 3)
		g.add_theme_font_override("font", UI.symbol_font())
		g.custom_minimum_size = Vector2(44, 0)
		row.add_child(g)
		var vb := VBoxContainer.new()
		row.add_child(vb)
		var veil: bool = bool(a.get("hidden", false)) and not got   # Adım 20: gizli başarım kazanılana dek görünmez
		if veil:
			g.text = "?"
		vb.add_child(UI.body_label("? ? ?" if veil else Ach.t(a["name"]), 24, col, 3))
		var d := UI.body_label(tr("Hidden achievement") if veil else Ach.t(a["desc"]), 22, UI.CREAM if got else UI.LOCKED, 3)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size = Vector2(410, 0)
		vb.add_child(d)


## Adım 19: GÖK BİRLEŞİMLERİ. Evrimler silah silah (görülmeyen "? ? ?"), sonra 12 kavuşum/karşıtlık
func _show_unions() -> void:
	var Evo = load("res://scripts/evolutions.gd")
	var Bn = load("res://scripts/boons.gd")
	var GD = load("res://scripts/game_data.gd")
	_para(tr("CELESTIAL UNIONS"), 34, UI.GOLD)
	_para(tr("Weapon Evolutions") + "   %d / %d" % [GD.evo_got.size(), Evo.EVOS.size()], 28, Color(1.0, 0.8, 0.55))
	# Adım 19 düzeltmesi: tek sütun, açıklamalar 24 px; içerik dikey kaydırmaya kalır (iki sıkışık sütun okumayı yoruyordu)
	var grid := GridContainer.new()
	grid.columns = 1
	grid.name = "EvoGrid"
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 12)
	_page.add_child(grid)
	for e in Evo.EVOS:
		var id := String(e["id"])
		var seen: bool = GD.evo_seen.has(id)
		var got: bool = GD.evo_got.has(id)
		var col: Color = e["col"] if seen else UI.LOCKED
		var pl: Dictionary = Bn.PLANETS[String(e["planet"])]
		var row := HBoxContainer.new()
		row.custom_minimum_size = Vector2(940, 0)
		row.add_theme_constant_override("separation", 12)
		grid.add_child(row)
		var g := UI.label(String(pl["glyph"]) + "︎", 32, col, 3)
		g.add_theme_font_override("font", UI.symbol_font())
		g.custom_minimum_size = Vector2(44, 0)
		row.add_child(g)
		var vb := VBoxContainer.new()
		row.add_child(vb)
		vb.add_child(UI.body_label(tr(String(e["weapon"])) + "  ·  " + (Evo.t(e["name"]) if seen else "? ? ?") + ("  ✦" if got else ""), 26, col, 3))
		var d := UI.body_label((Evo.t(e["desc"]) + "\n" if seen else "") + tr("Needs: 3 masteries + 2 %s blessings") % tr(String(pl["name"])).capitalize(), 24, UI.CREAM if seen else UI.LOCKED, 3)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size = Vector2(860, 0)
		vb.add_child(d)
	_sep()
	_para(tr("Conjunctions and Oppositions"), 28, Color(0.8, 0.85, 1.0))
	var g2 := GridContainer.new()
	g2.columns = 1
	g2.name = "DuoGrid"
	g2.add_theme_constant_override("h_separation", 20)
	g2.add_theme_constant_override("v_separation", 12)
	_page.add_child(g2)
	for b in Bn.DUOS:
		var p1: Dictionary = Bn.PLANETS[String(b["planet"])]
		var p2: Dictionary = Bn.PLANETS[String(b["planet2"])]
		var col: Color = Color(1.0, 0.82, 0.5) if String(b["type"]) == "conj" else Color(0.7, 0.75, 1.0)
		var row := HBoxContainer.new()
		row.custom_minimum_size = Vector2(940, 0)
		row.add_theme_constant_override("separation", 12)
		g2.add_child(row)
		var g := UI.label(String(p1["glyph"]) + ("☌" if String(b["type"]) == "conj" else "☍") + String(p2["glyph"]) + "︎", 26, col, 3)
		g.add_theme_font_override("font", UI.symbol_font())
		g.custom_minimum_size = Vector2(80, 0)
		row.add_child(g)
		var vb := VBoxContainer.new()
		row.add_child(vb)
		vb.add_child(UI.body_label(tr(String(b["name"])), 26, col, 3))
		var d := UI.body_label(tr(String(b["desc"])) + "\n" + tr("Needs: a blessing from %s and %s") % [tr(String(p1["name"])).capitalize(), tr(String(p2["name"])).capitalize()], 24, UI.CREAM, 3)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size = Vector2(820, 0)
		vb.add_child(d)


func _process(_d: float) -> void:
	if visible and Input.is_action_just_pressed("ui_cancel"):
		visible = false
		closed.emit()
