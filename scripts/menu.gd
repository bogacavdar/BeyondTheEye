extends Node3D
## ANA MENÜ: GÖZÜN ÖTESİ
## Lacivert kozmik gökyüzü ve dolunay; sağda yavaşça dönen altın burç çarkı,
## solda kanal amblemi, başlık ve butonlar.

const GameData = preload("res://scripts/game_data.gd")
const UI = preload("res://scripts/ui_style.gd")
const Loc = preload("res://scripts/loc.gd")
const FlagButton = preload("res://scripts/flag_button.gd")
const SettingsUI = preload("res://scripts/settings_ui.gd")
const HUB_SCENE := "res://scenes/hub.tscn"
const ROMAN := ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
## Burç sembolleri (♈ Koç ... ♓ Balık). \uFE0E renkli emoji yerine düz sembol olarak çizilmesini sağlar.
const SIGNS := ["\u2648", "\u2649", "\u264A", "\u264B", "\u264C", "\u264D", "\u264E", "\u264F", "\u2650", "\u2651", "\u2652", "\u2653"]

var cam: Camera3D
var wheel: Node3D
var inner: Node3D
var sky_mat: ShaderMaterial
var t := 0.0
var main_box: VBoxContainer
var settings_panel
var emblem: TextureRect
var flags: Array = []
var slots_box: VBoxContainer
const SLOT_W := 700.0
var _del_armed := 0
var _sign_lbls: Array = []      # çarktaki 12 burç sembolü
var _sun_sign := 0              # Güneş'in bugünkü burcu (tropikal takvim)
var _orbs: Array = []           # çarkın dış halkasında dolanan küçük gezegenler
var _title: Label
var _sun_ring: MeshInstance3D   # Güneş'in burcunun çevresinde nabız gibi atan altın halka


func _ready() -> void:
	get_window().title = "Beyond The Eye"
	get_tree().paused = false
	Engine.time_scale = 1.0
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	GameData.go_load()
	GameData.apply_settings()
	GameData.setup_input()
	Sfx.play_music("res://assets/music/awakening.mp3", -8.0)
	Fx.reset()
	Fx.world = self

	sky_mat = ShaderMaterial.new()
	sky_mat.shader = preload("res://shaders/cosmic_sky.gdshader")
	sky_mat.set_shader_parameter("moon_dir", Vector3(0.55, 0.32, -1.0))
	sky_mat.set_shader_parameter("moon_size", 0.16)
	var sky := Sky.new()
	sky.sky_material = sky_mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.4, 0.45, 0.75)
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.3
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var key := DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.92, 0.8)
	key.light_energy = 1.2
	key.rotation_degrees = Vector3(-30, 30, 0)
	add_child(key)

	cam = Camera3D.new()
	cam.fov = 45.0
	cam.position = Vector3(0, 0, 10)
	add_child(cam)
	cam.current = true

	_build_wheel()
	_build_ui()


# ---------------------------------------------------------------- burç çarkı

func _gold() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.95, 0.8, 0.42)
	m.metallic = 1.0
	m.roughness = 0.2
	m.emission_enabled = true
	m.emission = Color(0.95, 0.8, 0.42)
	m.emission_energy_multiplier = 0.25
	return m


func _torus(r: float, w: float, parent: Node3D, m: Material) -> void:
	var tm := TorusMesh.new()
	tm.inner_radius = r - w
	tm.outer_radius = r + w
	tm.rings = 96
	var mi := MeshInstance3D.new()
	mi.mesh = tm
	mi.material_override = m
	mi.rotation.x = PI * 0.5
	parent.add_child(mi)


func _build_wheel() -> void:
	var gold := _gold()
	wheel = Node3D.new()
	wheel.position = Vector3(3.6, 0.1, 0)
	wheel.rotation = Vector3(-0.25, -0.35, 0)
	add_child(wheel)
	inner = Node3D.new()
	wheel.add_child(inner)
	_torus(3.3, 0.04, inner, gold)
	_torus(3.15, 0.015, inner, gold)
	_torus(2.45, 0.03, inner, gold)
	_torus(1.0, 0.03, inner, gold)
	_torus(0.85, 0.012, inner, gold)
	for i in 12:
		var a := TAU * float(i) / 12.0
		var spoke := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.025, 1.45, 0.025)
		spoke.mesh = bm
		spoke.material_override = gold
		spoke.position = Vector3(cos(a) * 1.72, sin(a) * 1.72, 0)
		spoke.rotation.z = a - PI * 0.5
		inner.add_child(spoke)
		var mid := a + TAU / 24.0
		var num := UI.label3d(ROMAN[i], 48, UI.GOLD, 1.6)
		num.position = Vector3(cos(mid) * 2.8, sin(mid) * 2.8, 0.02)
		num.rotation.z = mid - PI * 0.5
		inner.add_child(num)
		var sg := UI.label3d(SIGNS[i] + "\uFE0E", 64, UI.GOLD, 1.3)
		sg.font = UI.symbol_font()
		sg.position = Vector3(cos(mid) * 1.75, sin(mid) * 1.75, 0.02)
		sg.rotation.z = mid - PI * 0.5
		inner.add_child(sg)
		_sign_lbls.append(sg)
		var star := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.04
		sm.height = 0.08
		star.mesh = sm
		star.material_override = Fx.emissive(Color(1.0, 0.9, 0.6), 6.0)
		star.position = Vector3(cos(a) * 3.3, sin(a) * 3.3, 0)
		inner.add_child(star)
	# Güneş'in bugünkü burcunu çevreleyen halka
	_sun_sign = _sun_sign_today()
	var sl: Label3D = _sign_lbls[_sun_sign]
	_sun_ring = MeshInstance3D.new()
	var rtm := TorusMesh.new()
	rtm.inner_radius = 0.36
	rtm.outer_radius = 0.4
	rtm.rings = 48
	_sun_ring.mesh = rtm
	_sun_ring.material_override = Fx.emissive(Color(1.0, 0.68, 0.22), 1.2)
	_sun_ring.rotation.x = PI * 0.5
	_sun_ring.position = sl.position + Vector3(0, 0, 0.01)
	inner.add_child(_sun_ring)
	# dış halkada yavaşça dolanan üç küçük gezegen (her biri kendi hızında)
	for k in 3:
		var o := MeshInstance3D.new()
		var om := SphereMesh.new()
		om.radius = 0.06 - 0.012 * float(k)
		om.height = om.radius * 2.0
		o.mesh = om
		o.material_override = Fx.emissive([Color(0.75, 0.85, 1.0), Color(1.0, 0.6, 0.45), Color(0.85, 1.0, 0.8)][k], 2.5)
		wheel.add_child(o)
		_orbs.append([o, randf() * TAU, [0.21, -0.13, 0.33][k], [3.55, 3.75, 3.42][k]])
	# merkezde parlayan güneş
	var sun := MeshInstance3D.new()
	var s2 := SphereMesh.new()
	s2.radius = 0.35
	s2.height = 0.7
	sun.mesh = s2
	sun.material_override = Fx.emissive(Color(1.0, 0.82, 0.4), 2.0)
	wheel.add_child(sun)
	var l := OmniLight3D.new()
	l.light_color = Color(1.0, 0.85, 0.5)
	l.light_energy = 1.0
	l.omni_range = 8.0
	l.position = Vector3(0, 0, 1.5)
	wheel.add_child(l)


func _process(delta: float) -> void:
	t += delta
	inner.rotation.z += delta * 0.06
	# Güneş'in bugünkü burcu çarkta nefes alır gibi parlar
	for i in _sign_lbls.size():
		var lb: Label3D = _sign_lbls[i]
		if i == _sun_sign:
			var k := 0.5 + 0.5 * sin(t * 2.2)
			lb.scale = Vector3.ONE * (1.06 + 0.06 * k)
			if _sun_ring != null:
				(_sun_ring.material_override as StandardMaterial3D).emission_energy_multiplier = 0.7 + 1.1 * k
				_sun_ring.scale = Vector3.ONE * (1.0 + 0.08 * k)
	for o in _orbs:
		o[1] = float(o[1]) + float(o[2]) * delta
		(o[0] as Node3D).position = Vector3(cos(float(o[1])) * float(o[3]), sin(float(o[1])) * float(o[3]), 0.05)
	if _title != null and _title.material != null:
		(_title.material as ShaderMaterial).set_shader_parameter("t", t)
	wheel.rotation.y = -0.35 + sin(t * 0.25) * 0.08
	if emblem != null:
		emblem.modulate.a = 0.9 + 0.1 * sin(t * 1.5)
	if Input.is_action_just_pressed("ui_cancel") and (settings_panel.visible or slots_box.visible):
		_show_main()


# ---------------------------------------------------------------- arayüz

func _build_ui() -> void:
	# arka plan efektleri: göz kırpan yıldız tozu ve arada bir kayan yıldız (arayüzün altında)
	var fxl := CanvasLayer.new()
	fxl.layer = 0
	add_child(fxl)
	var mfx := MenuFx.new()
	mfx.set_anchors_preset(Control.PRESET_FULL_RECT)
	mfx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fxl.add_child(mfx)
	var layer := CanvasLayer.new()
	layer.layer = 1
	add_child(layer)
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.theme = UI.theme()
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(root)

	var col := VBoxContainer.new()
	col.position = Vector2(150, 70)
	col.custom_minimum_size = Vector2(SLOT_W, 0)
	col.add_theme_constant_override("separation", 14)
	root.add_child(col)

	emblem = TextureRect.new()
	emblem.texture = load("res://assets/ui/amblem.png")
	emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	emblem.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	emblem.custom_minimum_size = Vector2(300, 300)
	emblem.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	col.add_child(emblem)

	var title := UI.label("BEYOND THE EYE", 70, UI.GOLD, 0)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	# başlıkta arada bir soldan sağa geçen ince altın parıltı (bulanıklık yok)
	var sh := Shader.new()
	sh.code = "shader_type canvas_item;\nuniform float t = 0.0;\nvoid fragment() {\n\tvec4 c = texture(TEXTURE, UV) * COLOR;\n\tfloat cyc = mod(t, 7.0) / 1.4 - 0.3;\n\tfloat x = SCREEN_UV.x * 1.0 - SCREEN_UV.y * 0.25;\n\tfloat band = smoothstep(0.035, 0.0, abs(x - cyc * 0.55));\n\tc.rgb += vec3(1.0, 0.95, 0.8) * band * 0.75 * c.a;\n\tCOLOR = c;\n}"
	var shm := ShaderMaterial.new()
	shm.shader = sh
	title.material = shm
	_title = title
	col.add_child(title)
	col.add_child(UI.divider(320))
	var sub := UI.label("LOOK BEYOND THE VISIBLE", 22, UI.GOLD, 0)
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(sub)

	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 26)
	col.add_child(gap)

	main_box = VBoxContainer.new()
	main_box.add_theme_constant_override("separation", 14)
	main_box.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	col.add_child(main_box)
	if GameData.has_saved_run():
		var b_cont := UI.button("CONTINUE THE JOURNEY", 26)
		b_cont.pressed.connect(_continue_run)
		main_box.add_child(b_cont)
	var b_go := UI.button("BEGIN THE JOURNEY", 26)
	b_go.pressed.connect(_show_slots)
	main_box.add_child(b_go)
	var b_set := UI.button("SETTINGS")
	b_set.pressed.connect(_show_settings)
	main_box.add_child(b_set)
	var b_quit := UI.button("QUIT")
	b_quit.pressed.connect(func(): get_tree().quit())
	main_box.add_child(b_quit)

	# GÖKYÜZÜ BUGÜN: Güneş'in burcu ve Ay'ın evresi (bilgisayarın tarihine göre)
	_sun_sign = _sun_sign_today()
	var names := ["ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO", "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN", "AQUARIUS", "PISCES"]
	var sky_txt := tr("THE SUN IS IN %s") % (SIGNS[_sun_sign] + "\uFE0E " + tr(names[_sun_sign])) + "   ·   " + tr("MOON: %s") % tr(_moon_phase_today())
	var skl := UI.label(sky_txt, 18, UI.GOLD, 0)
	skl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	skl.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	skl.offset_left = 150.0
	skl.offset_right = 150.0 + SLOT_W
	skl.offset_top = -70.0
	skl.offset_bottom = -44.0
	root.add_child(skl)

	var ver := UI.label("v0.5 · early prototype", 15, UI.GOLD_DIM)
	ver.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	ver.offset_left = -230.0
	ver.offset_top = -44.0
	root.add_child(ver)

	# dil seçimi: sağ üstte iki bayrak
	var fl := HBoxContainer.new()
	fl.add_theme_constant_override("separation", 22)
	fl.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	fl.offset_left = -220.0
	fl.offset_top = 36.0
	root.add_child(fl)
	for code in ["tr", "en"]:
		var f = FlagButton.new(code)
		f.selected = GameData.lang == code
		f.picked.connect(_set_lang)
		fl.add_child(f)
		flags.append(f)

	slots_box = VBoxContainer.new()
	slots_box.add_theme_constant_override("separation", 12)
	slots_box.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	col.add_child(slots_box)

	settings_panel = _build_settings()
	root.add_child(settings_panel)
	_show_main()


func _build_settings() -> Control:
	var st := SettingsUI.new()
	st.closed.connect(_show_main)
	return st


## Yarım kalan run'a kaldığı odadan devam et
func _continue_run() -> void:
	GameData.resume_run()
	Curtain.go("res://scenes/room.tscn")


func _set_lang(code: String) -> void:
	GameData.lang = code
	Loc.set_lang(code)
	GameData.go_save()
	for f in flags:
		f.selected = f.code == code
	Sfx.play("switch", -12.0, 0.0, 0, 1.2)


func _show_main() -> void:
	emblem.visible = true
	main_box.visible = true
	settings_panel.visible = false
	slots_box.visible = false
	for f in flags:
		f.selected = f.code == GameData.lang
	GameData.go_save()


func _show_settings() -> void:
	main_box.visible = false
	slots_box.visible = false
	settings_panel.refresh()
	settings_panel.visible = true


# ---------------------------------------------------------------- kayıt yuvaları

func _show_slots() -> void:
	main_box.visible = false
	settings_panel.visible = false
	slots_box.visible = true
	emblem.visible = false   # üç yuva ekrana sığsın
	_del_armed = 0
	_build_slots()


func _build_slots() -> void:
	for c in slots_box.get_children():
		c.queue_free()
	var head := UI.label("CHOOSE A JOURNEY", 26, UI.GOLD, 2)
	head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	slots_box.add_child(head)
	for n in range(1, GameData.SLOT_COUNT + 1):
		slots_box.add_child(_slot_row(n))
	var back := UI.button("BACK", 20)
	back.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	back.pressed.connect(_show_main)
	slots_box.add_child(back)


func _slot_row(n: int) -> Control:
	# üç yuva hep aynı boyda: sabit genişlik, üç metin satırı ayrılmış, düğmeler altta yan yana
	var info: Dictionary = GameData.slot_summary(n)
	var p := UI.panel()
	p.custom_minimum_size = Vector2(SLOT_W, 0)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	p.add_child(vb)
	var lines: Array = [tr("JOURNEY") + " " + ROMAN[n - 1], "", ""]
	if info.is_empty():
		lines[1] = tr("EMPTY")
	else:
		lines[1] = "%s %d  ·  %s %d  ·  %s %d" % [tr("DUST"), int(info["dust"]), tr("STARS"), int(info["stars"]),
			tr("WEAPONS"), int(info["weapons"])]
		var extra := tr("ARIES DEFEATED") if bool(info["aries"]) else ""
		var prog := [["taurus", "ARIES & TAURUS DEFEATED"], ["gemini", "ARIES, TAURUS & GEMINI DEFEATED"],
			["cancer", "FOUR CONSTELLATIONS RESTORED"], ["leo", "FIVE CONSTELLATIONS RESTORED"], ["virgo", "SIX CONSTELLATIONS RESTORED"],
			["libra", "SEVEN CONSTELLATIONS RESTORED"], ["scorpio", "EIGHT CONSTELLATIONS RESTORED"],
			["sagittarius", "NINE CONSTELLATIONS RESTORED"], ["capricorn", "TEN CONSTELLATIONS RESTORED"],
			["aquarius", "ELEVEN CONSTELLATIONS RESTORED"], ["pisces", "ALL TWELVE CONSTELLATIONS RESTORED"]]
		for pr in prog:
			if bool(info.get(String(pr[0]), false)):
				extra = tr(String(pr[1]))
		if int(info["run_room"]) >= 0:
			extra += ("  ·  " if extra != "" else "") + tr("RUN IN PROGRESS") + " (%d)" % (int(info["run_room"]) + 1)
		lines[2] = extra
	var sizes := [22, 15, 14]
	var cols := [UI.GOLD, UI.GOLD_DIM if info.is_empty() else UI.CREAM, UI.GOLD_DIM]
	for k in 3:
		var lb := UI.label(String(lines[k]) if String(lines[k]) != "" else " ", sizes[k], cols[k], 2 if k == 0 else 0)
		lb.clip_text = true
		lb.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		vb.add_child(lb)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 6)
	vb.add_child(gap)
	var btns := HBoxContainer.new()
	btns.add_theme_constant_override("separation", 10)
	vb.add_child(btns)
	var add_btn := func(b: Button) -> void:
		b.custom_minimum_size = Vector2(0, 52)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.clip_text = true
		btns.add_child(b)
	if not info.is_empty() and int(info["run_room"]) >= 0:
		var bc := UI.button("CONTINUE", 18)
		bc.pressed.connect(func():
			GameData.select_slot(n)
			_continue_run())
		add_btn.call(bc)
	var bp := UI.button("NEW JOURNEY" if info.is_empty() else "OBSERVATORY", 18)
	bp.pressed.connect(func():
		GameData.select_slot(n)
		get_tree().change_scene_to_file(HUB_SCENE))
	add_btn.call(bp)
	if not info.is_empty():
		var bd := UI.button("DELETE" if _del_armed != n else "SURE? DELETE", 18, Color(1.0, 0.45, 0.4))
		bd.pressed.connect(func():
			if _del_armed == n:
				GameData.delete_slot(n)
				_del_armed = 0
			else:
				_del_armed = n
			Sfx.play("switch", -12.0, 0.0, 0, 0.9)
			_build_slots())
		add_btn.call(bd)
	return p


# ---------------------------------------------------------------- gökyüzü bugün

## Güneş'in tropikal burcu (yaklaşık sınır tarihleri; sınır günlerinde yıla göre ±1 gün kayabilir)
static func _sun_sign_today() -> int:
	var d := Time.get_date_dict_from_system()
	var md := int(d["month"]) * 100 + int(d["day"])
	var starts := [321, 420, 521, 621, 723, 823, 923, 1023, 1122, 1222]   # Koç ... Oğlak başlangıçları
	if md >= 1222 or md < 120:
		return 9    # Oğlak
	if md < 219:
		return 10   # Kova
	if md < 321:
		return 11   # Balık
	var idx := 0
	for i in starts.size():
		if md >= int(starts[i]):
			idx = i
	return idx


## Ay'ın evresi: 6 Ocak 2000 18:14 UTC yeniayından bu yana geçen süre / 29,53 günlük ay döngüsü
static func _moon_phase_today() -> String:
	var now := Time.get_unix_time_from_system()
	var ref := 947182440.0
	var age := fmod((now - ref) / 86400.0, 29.530588853)
	if age < 0.0:
		age += 29.530588853
	var names := ["NEW MOON", "WAXING CRESCENT", "FIRST QUARTER", "WAXING GIBBOUS", "FULL MOON", "WANING GIBBOUS", "LAST QUARTER", "WANING CRESCENT"]
	return names[int(floor((age / 29.530588853) * 8.0 + 0.5)) % 8]


## Arka plan: göz kırpan altın tozlar + arada bir çapraz kayan yıldız (keskin çizgi, bulanıklık yok)
class MenuFx extends Control:
	var _t := 0.0
	var _dust: Array = []
	var _shoot: Array = []   # [başlangıç, yön, yaş, ömür, uzunluk]
	var _next := 2.5

	func _ready() -> void:
		for i in 70:
			_dust.append([Vector2(randf(), randf()), randf_range(0.8, 2.2), randf() * TAU, randf_range(0.5, 1.6)])

	func _process(delta: float) -> void:
		_t += delta
		_next -= delta
		if _next <= 0.0 and _shoot.is_empty():   # aynı anda en çok bir kayan yıldız
			_next = randf_range(5.0, 10.0)
			var start := Vector2(randf_range(0.15, 0.95) * size.x, randf_range(0.02, 0.35) * size.y)
			var dir := Vector2(-1.0, 0.45).normalized().rotated(randf_range(-0.2, 0.2))
			_shoot.append([start, dir, 0.0, randf_range(0.7, 1.1), randf_range(160.0, 260.0)])
		for s in _shoot:
			s[2] = float(s[2]) + delta
		_shoot = _shoot.filter(func(s): return float(s[2]) < float(s[3]))
		queue_redraw()

	func _draw() -> void:
		for d in _dust:
			var p: Vector2 = d[0]
			var tw := 0.5 + 0.5 * sin(_t * float(d[3]) + float(d[2]))
			draw_circle(Vector2(p.x * size.x, p.y * size.y), float(d[1]) * (0.6 + 0.4 * tw), Color(1.0, 0.9, 0.65, 0.12 + 0.4 * tw))
		for s in _shoot:
			var k: float = float(s[2]) / float(s[3])
			var head: Vector2 = s[0] + s[1] * (900.0 * float(s[2]))
			var a := sin(k * PI)
			var n := 10
			for i in n:
				var f0 := float(i) / float(n)
				var f1 := float(i + 1) / float(n)
				var p0: Vector2 = head - s[1] * float(s[4]) * f0
				var p1: Vector2 = head - s[1] * float(s[4]) * f1
				draw_line(p0, p1, Color(1.0, 0.93, 0.75, a * (1.0 - f0) * 0.9), 2.2 * (1.0 - f0) + 0.4, true)
			draw_circle(head, 2.4, Color(1.0, 0.97, 0.88, a))
