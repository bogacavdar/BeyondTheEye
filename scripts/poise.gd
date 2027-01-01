extends Node
## DENGE KIRMA (docs/DOVUS_PLANI.md, 2. adım). Büyük düşmanın (iri, seçkin, ikizler, boss) altına takılan düğüm.
## Ağır saldırı, karşı vuruş ve savuşturma dengeyi kırar; hafif vuruş az işler. Biterse düşman diz çöker:
## KNEEL saniye saldıramaz ve iki kat hasar alır (oyunun savuşturma sersemliğiyle aynı kural, aynı durum: "stun").
## Boss betiklerine dokunmaz: yalnız dışarıdan stun() çağırır ve gövdeyi eğer.

const HEAVY_PER_S := 36.0      # ağır ailesi: hamlenin süresiyle çarpılır (yavaş silah daha çok kırar)
const LIGHT_PER_S := 12.0      # hafif vuruş; kombo bitiricisi iki katı
const COUNTER := 45.0
const PARRY := 45.0
const PERFECT := 1.5           # kusursuz kaçıştan sonraki güçlü vuruş
const MAXV := {"brute": 90.0, "elite": 70.0, "elite_brute": 120.0, "twin": 110.0, "boss": 150.0}
const KNEEL := {"brute": 2.6, "elite": 2.0, "elite_brute": 2.6, "twin": 2.8, "boss": 3.0}
const GROW := 1.25             # her diz çöküşten sonra denge artar (en çok iki katı)
const REST := 4.0              # bu kadar süre denge hasarı almazsa toparlanmaya başlar
const REFILL := 0.10           # saniyede toparlanan pay
const BOSS_REST := 7.0         # boss uzakta kalabilir: daha geç ve daha yavaş toparlanır
const BOSS_REFILL := 0.04
const OPEN := ["chase", "recover", "windup", "stun"]   # yalnız bu durumlarda diz çöker; hamlenin ortasında bekler
const LINE := Color(0.80, 0.88, 1.0)

var foe
var tier := "brute"
var maxv := 90.0
var value := 90.0
var kneeling := false
var left := 0.0                # kalan diz çökme süresi
var breaks := 0
var taken := false             # bir kahraman bitiriciye başladı
var _jolt := 0.0
var _idle := 0.0
var _was := ""
var _k := 0.0                  # diz çökme duruşu 0..1
var _bar: ShaderMaterial
static var _sh: Shader


static func tier_of(e, boss) -> String:
	if e == boss and "_parried" in e:
		return "boss"
	if e.get("who") != null and e.get("ctrl") != null:
		return "twin"
	if not "affixes" in e or not "_parried" in e or e.get("pebble") == true or e.get("mini") == true:
		return ""
	if String(e.kind) == "brute":
		return "elite_brute" if bool(e.elite) else "brute"
	return "elite" if bool(e.elite) else ""


static func attach(e, boss) -> void:
	if e.has_meta("poise_seen"):
		return
	e.set_meta("poise_seen", true)
	var t := tier_of(e, boss)
	if t == "":
		return
	var p = load("res://scripts/poise.gd").new()
	p.name = "Poise"
	p.foe = e
	p.tier = t
	p.maxv = float(MAXV[t])
	p.value = p.maxv
	e.add_child(p)


## Hamlenin denge hasarı
static func power(kind: String, a: Dictionary, heavy: bool, finisher: bool, perfect: bool) -> float:
	var dur := float(a.get("wind", 0.2)) + float(a.get("act", 0.1)) + float(a.get("rec", 0.2))
	var v := LIGHT_PER_S * dur
	if kind == "counter":
		v = COUNTER
	elif heavy:
		v = HEAVY_PER_S * dur * (1.25 if kind == "combo_heavy" else 1.0)
	elif finisher:
		v *= 2.0
	return v * (PERFECT if perfect else 1.0)


## Kahramanın vuruşu değdi (yalnız silah vuruşları; yetenek, yanma ve yoldaş dengeye işlemez)
static func hit(e, v: float) -> void:
	if not is_instance_valid(e) or v <= 0.0:
		return
	var p = e.get_node_or_null("Poise")
	if p == null:
		return
	if e.get("puppet") == true:
		Net.send_poise(e, v)
		return
	if e.dead or float(e.last_dealt) <= 0.0:
		return   # dokunulmaz an (kabuk, kükreme, gömülü)
	p.wear(v)


func wear(v: float) -> void:
	if kneeling:
		return
	_idle = 0.0
	value = maxf(value - v, 0.0)


func _physics_process(delta: float) -> void:
	if not is_instance_valid(foe):
		return
	if foe.get("puppet") != true:
		_rule(delta)
	_pose(delta)
	_draw_line()


func _rule(delta: float) -> void:
	var st := String(foe.state)
	if foe.dead:
		kneeling = false
		return
	if kneeling:
		left -= delta
		if st != "stun" or left <= 0.0:
			_rise()
		else:
			# araya giren kısa bir sersemletme diz çöküşü kısaltmasın
			foe._parried = true
			foe._stun_len = maxf(float(foe._stun_len), float(foe._st) + left)
		_was = st
		return
	if st == "stun" and _was != "stun" and foe._parried:
		wear(PARRY)
	_was = st
	if value <= 0.0:
		if st in OPEN:
			_break()
		return
	_idle += delta
	var big := tier == "boss" or tier == "twin"
	if _idle > (BOSS_REST if big else REST) and value < maxv and st != "stun":
		value = minf(value + maxv * (BOSS_REFILL if big else REFILL) * delta, maxv)


func _break() -> void:
	var sec := float(KNEEL[tier])
	foe.stun(sec, true)
	if String(foe.state) != "stun":
		return   # düşman şu an sersemletilemez (gizli, havada): denge boş kalır, ilk fırsatta çöker
	if "tele" in foe and foe.tele != null:
		foe.tele.visible = false
	foe._parried = true
	foe._stun_len = sec
	left = sec
	kneeling = true
	breaks += 1
	_was = "stun"
	fx()


## Bitirici başladı: düşman darbe inene dek dizde kalır
func hold(sec: float) -> void:
	taken = true
	left = maxf(left, sec)
	if foe.get("puppet") == true:
		Net.send_poise(foe, -sec)


## Bitirici indi: gövde sarsılır, düşman toparlanıp kalkar
func finish() -> void:
	_jolt = 1.0
	left = minf(left, 0.55)
	if foe.get("puppet") == true:
		Net.send_poise(foe, -100.0)


func _rise() -> void:
	kneeling = false
	taken = false
	left = 0.0
	maxv = minf(maxv * GROW, float(MAXV[tier]) * 2.0)
	value = maxv
	_idle = 0.0


## Çöküş: yere inen ağırlık. Renkli halka ya da ok yok; toz, ses ve kısa duraklama
func fx() -> void:
	var at: Vector3 = foe.global_position
	var big := tier == "boss" or tier == "twin"
	Fx.hitstop(0.16 if big else 0.12)
	Fx.shake(0.5 if big else 0.35)
	Sfx.play_at(at, "crush", 0.0, 0.03, 0, 0.6 if big else 0.75)
	Sfx.play_at(at, "boom", -12.0, 0.05, 0, 0.8)
	if DisplayServer.get_name() == "headless":
		return
	# yerden kendi malzemesi kopar (taş, metal, buz…), ayak dibinden dışarı
	var I = load("res://scripts/impact_fx.gd")
	var fam := String(I.family_of(foe)[0])
	var cols: Array = I.model_cols(foe)
	for i in 5:
		var a := TAU * float(i) / 5.0 + 0.4
		var d := Vector3(cos(a), 0.45, sin(a)).normalized()
		I.burst(foe.get_parent(), fam, at + Vector3(d.x, 0.2, d.z) * float(foe.radius), d, 7 if big else 5, 1.2, 30.0, cols)


## Diz çökme duruşu: gövde öne eğilir ve alçalır (body_root'u başka hiçbir kod bu eksenlerde oynatmaz)
func _pose(delta: float) -> void:
	var to := 1.0 if kneeling and not foe.dead else 0.0
	if _k == to and to == 0.0 and _jolt <= 0.0:
		return
	_jolt = maxf(_jolt - delta * 3.0, 0.0)
	_k = move_toward(_k, to, delta * (6.5 if to > 0.0 else 3.5))
	var e := _k * _k * (3.0 - 2.0 * _k)
	var b: Node3D = foe.body_root
	var h := 0.95 if tier == "boss" else 0.62 * float(foe.get("size_k") if foe.get("size_k") != null else 1.0)
	b.position.y = -h * e
	b.rotation.x = -0.55 * e + 0.5 * _jolt * _jolt   # darbe gövdeyi geri savurur
	b.rotation.z = 0.05 * e * sin(Time.get_ticks_msec() * 0.004)   # güçsüz sallanma


## Çizgide gösterilen pay: diz çökerken kalkana dek dolar
func shown() -> float:
	if kneeling:
		return clampf(1.0 - left / float(KNEEL[tier]), 0.0, 1.0)
	return clampf(value / maxv, 0.0, 1.0)


## Can çubuğunun hemen altında ince, soluk çizgi; ilk denge hasarına kadar görünmez (boss'unki HUD'da)
func _draw_line() -> void:
	var bar = foe.get("hp_bar")
	if bar == null or not is_instance_valid(bar):
		return
	if _bar == null:
		if value >= maxv:
			return
		_make_line(bar)
	_bar.set_shader_parameter("fill", shown())
	_bar.set_shader_parameter("on", 1.0 if (kneeling or value < maxv) and not foe.dead else 0.0)


func _make_line(bar: MeshInstance3D) -> void:
	if _sh == null:
		_sh = Shader.new()
		_sh.code = """
shader_type spatial;
render_mode unshaded, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled;
uniform float fill = 1.0;
uniform float on = 1.0;
uniform float drop = 0.12;
uniform vec4 col : source_color = vec4(0.80, 0.88, 1.0, 1.0);
void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	VERTEX.y -= drop;
}
void fragment() {
	ALBEDO = UV.x < fill ? col.rgb : vec3(0.03, 0.04, 0.09);
	ALPHA = on * (UV.x < fill ? 0.95 : 0.7);
}
"""
	var size: Vector2 = (bar.mesh as QuadMesh).size
	var q := QuadMesh.new()
	q.size = Vector2(size.x * 0.97, 0.05)
	var mi := MeshInstance3D.new()
	mi.mesh = q
	_bar = ShaderMaterial.new()
	_bar.shader = _sh
	_bar.set_shader_parameter("col", LINE)
	_bar.set_shader_parameter("drop", size.y * 0.5 + 0.045)
	mi.material_override = _bar
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 0.3
	bar.add_child(mi)


# ---- iki oyunculu: ev sahibi hesaplar, kopya yalnız gösterir
func pack() -> float:
	return -1.0 - left if kneeling else clampf(value / maxv, 0.0, 1.0)


func unpack(f: float) -> void:
	var was := kneeling
	kneeling = f < 0.0
	if not kneeling:
		taken = false
	if kneeling:
		left = -1.0 - f
		if not was:
			fx()
	else:
		value = f * maxv
