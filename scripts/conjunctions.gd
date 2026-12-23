extends RefCounted
## KAVUŞUM VE KARŞITLIK DAVRANIŞLARI (Adım 19, docs/ADIM_18_19.md §19.2)
## Var olan 12 birleşim lütfu (boons.gd DUOS) ekranda görünen birer davranış kazanır; güç aynı kalsın diye
## sayısal bonuslar düşürüldü (boons.gd). Kart koşulu ve %45 olasılık değişmedi.
## Efektler saldırı işaretlerinin altında kalır (saydam, derinlik yazmaz), beyaz patlama yok.
## Kancalar hero_base'den çağrılır; durum kahramanın "cj_st" metasında tutulur.

## Davranış sayıları (tek yerde)
const K := {
	"passion_t": 3.0,        # Tutku: yanan düşman ölünce can çalma ×2 süresi
	"eclipse_t": 2.0,        # Tutulma: kritikle kararan düşmanın karanlık süresi
	"eclipse_burst": 0.6,    # Tutulma: karanlıktaki düşmana ikinci kritik, vuruşun bu oranında ışık patlaması
	"thunder_t": 0.8,        # Yıldırım: atılma izinde kalan şimşeğin ömrü
	"thunder_dmg": 6.0,      # Yıldırım: şimşeğe değen düşmana bir kez
	"fortress_push": 9.0,    # Altın Kale: kalkan kırılınca itme gücü
	"fortress_r": 3.5,
	"nova_r": 2.4,           # Süpernova: bitiriciyle ölen düşmanın patlaması
	"nova_dmg": 0.5,         # ölen düşmanın azami canına değil, bitirici vuruşuna oranla
	"dream_t": 1.0,          # Derin Rüya: suretin oyalama süresi
	"crown_every": 10,       # Kraliyet Talihi: her 10. kritik
	"crown_dmg": 30.0,
	"riptide_t": 1.2,        # Ters Akıntı: akıntının ömrü
	"shadow_k": 0.12,        # Işık ve Gölge: gölge yinelemesi (tam canda); can azaldıkça +0,23'e kadar
	"shadow_k_low": 0.23,
	"calm_wait": 3.0,        # Savaş ve Sükûn: vurmadan beklenen süre
	"calm_mult": 2.2,        # ilk vuruş çarpanı
	"calm_haste": 30.0,      # ardından 2 sn saldırı hızı
	"hope_window": 5.0,      # Umut ve Sınır: üç yetenek bu sürede
	"hope_big": 1.4,         # üçüncü yeteneğin alan ve hasar çarpanı
	"dreamwake_max": 15.0,   # Düş ve Uyanış: hareketsizken dolan en çok kritik şansı
	"dreamwake_fill": 2.0,   # dolma süresi (sn)
}


static func _st(h) -> Dictionary:
	if not h.has_meta("cj_st"):
		h.set_meta("cj_st", {})
	return h.get_meta("cj_st")


static func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


static func _owned(h) -> Array:
	return h.get_meta("cj_owned", [])


## _compute_stats sonunda: hangi birleşimler var (her vuruşta lütuf listesini taramamak için)
static func refresh(h, owned: Array) -> void:
	var out: Array = []
	for id in owned:
		var s := String(id)
		if s.begins_with("cj_") or s.begins_with("op_"):
			out.append(s)
	h.set_meta("cj_owned", out)


static func any(h) -> bool:
	return not _owned(h).is_empty()


# ---------------------------------------------------------------- hesap kancaları

## calc_damage içinde hasar çarpanı (Savaş ve Sükûn açılışı, Umut ve Sınır üçüncü yetenek)
static func dmg_mult(h) -> float:
	var ow := _owned(h)
	var m := 1.0
	var s := _st(h)
	if ow.has("op_warcalm") and bool(s.get("calm_ready", false)):
		s["calm_ready"] = false
		s["calm_haste_until"] = _now() + 2.0
		m *= float(K["calm_mult"])
		_calm_fx(h)
	if ow.has("op_mindmight") and float(s.get("hope_big_until", 0.0)) > _now():
		m *= float(K["hope_big"])
	return m


## calc_damage içinde ek kritik şansı (Düş ve Uyanış)
static func crit_bonus(h) -> float:
	if not _owned(h).has("op_dreamwake"):
		return 0.0
	return float(_st(h).get("still", 0.0)) * float(K["dreamwake_max"])


## Saldırı hızı ekleri (Savaş ve Sükûn: açılıştan sonra 2 sn)
static func atk_speed_bonus(h) -> float:
	if _owned(h).has("op_warcalm") and float(_st(h).get("calm_haste_until", 0.0)) > _now():
		return float(K["calm_haste"])
	return 0.0


## Can çalma çarpanı (Tutku)
static func ls_mult(h) -> float:
	if _owned(h).has("cj_passion") and float(_st(h).get("passion_until", 0.0)) > _now():
		return 2.0
	return 1.0


# ---------------------------------------------------------------- olay kancaları

## Her kare
static func tick(h, delta: float) -> void:
	var ow := _owned(h)
	var s := _st(h)
	if ow.has("op_warcalm"):
		if not bool(s.get("calm_ready", false)) and _now() - float(s.get("last_hit", 0.0)) > float(K["calm_wait"]):
			s["calm_ready"] = true
			_mark(h, "CalmMark", Color(0.85, 0.35, 0.3, 0.55), 0.9)
			_calm_glow(h, true)
		elif not bool(s.get("calm_ready", false)):
			_unmark(h, "CalmMark")
			_calm_glow(h, false)
		if bool(s.get("calm_ready", false)):
			var cg = h.sword.get_node_or_null("CalmGlow") if h.sword != null and is_instance_valid(h.sword) else null
			if cg == null:
				_calm_glow(h, true)
			else:
				var pulse := 0.5 + 0.5 * sin(_now() * 6.0)
				cg.scale = Vector3.ONE * (1.0 + 0.06 * pulse)
				(cg.get_meta("mat") as StandardMaterial3D).albedo_color.a = 0.28 + 0.2 * pulse
	if ow.has("op_dreamwake"):
		var v: Vector3 = h.velocity
		v.y = 0.0
		var still: float = float(s.get("still", 0.0))
		if v.length() < 0.4 and String(h.state) != "dash":
			still = minf(still + delta / float(K["dreamwake_fill"]), 1.0)
		else:
			still = maxf(still - delta * 2.0, 0.0)
		if still >= 1.0 and not bool(s.get("wake_full", false)):
			Sfx.play("cj_wake", -12.0, 0.0, 200)   # dolum tamam
		s["wake_full"] = still >= 1.0
		s["still"] = still
		var mk = h.get_node_or_null("DreamWake")
		if still > 0.05:
			if mk == null:
				mk = WakeDial.new()
				mk.name = "DreamWake"
				h.add_child(mk)
			mk.fill = still
		elif mk != null:
			mk.queue_free()
	if ow.has("cj_passion"):
		var pet = h.get_node_or_null("PassionPetals")
		var on := float(s.get("passion_until", 0.0)) > _now()
		if on and pet == null:
			pet = Petals.new()
			Sfx.play("cj_petals", -13.0, 0.05, 150)
			pet.name = "PassionPetals"
			h.add_child(pet)
		elif not on and pet != null:
			pet.queue_free()


## Verilen her hasar (_on_dealt): kritik, ölüm, gölge yinelemesi
static func on_dealt(h, dmg: float, e, crit: bool, finisher: bool) -> void:
	var ow := _owned(h)
	var s := _st(h)
	s["last_hit"] = _now()
	if dmg <= 0.0 or e == null or not is_instance_valid(e):
		return
	if crit:
		s["crits"] = int(s.get("crits", 0)) + 1
		if ow.has("cj_eclipse"):
			if e.has_meta("eclipse_until") and float(e.get_meta("eclipse_until")) > _now():
				e.remove_meta("eclipse_until")
				var dk = e.get_node_or_null("EclipseDark")
				if dk != null:
					dk.queue_free()
				_burst(h, e.global_position, Color(1.0, 0.82, 0.4), 1.8, dmg * float(K["eclipse_burst"]), e)
			elif not e.dead:
				e.set_meta("eclipse_until", _now() + float(K["eclipse_t"]))
				if e.get_node_or_null("EclipseDark") == null:
					var dk := Dark.new()
					Sfx.play("cj_eclipse_dark", -14.0, 0.05, 80)
					dk.name = "EclipseDark"
					dk.life = float(K["eclipse_t"])
					e.add_child(dk)
		if ow.has("cj_crown") and int(s["crits"]) % int(K["crown_every"]) == 0:
			var st := FallingStar.new()
			Sfx.play("cj_star_fall", -10.0, 0.04, 100)
			st.hero = h
			st.dmg = float(K["crown_dmg"]) * (1.0 + float(h.st["damage"]) / 100.0)
			h.get_parent().add_child(st)
			st.global_position = Vector3(e.global_position.x, 0.0, e.global_position.z)
	if e.dead and not e.has_meta("cj_dead"):
		e.set_meta("cj_dead", true)
		if ow.has("cj_passion") and float(e.get("_burn_t")) > 0.0:
			s["passion_until"] = _now() + float(K["passion_t"])
			passion_fx(h, e.global_position)
		if ow.has("cj_nova") and finisher and not e.has_meta("nova_src"):
			_burst(h, e.global_position, Color(1.0, 0.55, 0.25), float(K["nova_r"]), dmg * float(K["nova_dmg"]), e, true)
	if ow.has("op_lightshadow") and not bool(s.get("echoing", false)) and not e.dead:
		var last: float = float(e.get_meta("shadow_t", 0.0))
		if _now() - last > 0.3:
			e.set_meta("shadow_t", _now())
			var low: float = 1.0 - clampf(float(h.hp) / maxf(float(h.max_hp), 1.0), 0.0, 1.0)
			var sh := ShadowEcho.new()
			sh.hero = h
			sh.target = e
			sh.dmg = dmg * lerpf(float(K["shadow_k"]), float(K["shadow_k_low"]), low)
			h.get_parent().add_child(sh)
			sh.global_position = h.global_position


## Tutku başladı: ölen düşmandan kahramana kıvrılarak uçan 10 pembe-kırmızı yaprak
static func passion_fx(h, from: Vector3) -> void:
	var st := PetalStream.new()
	st.hero = h
	st.from = from + Vector3(0, 1.0, 0)
	h.get_parent().add_child(st)


static func on_dash_start(h) -> void:
	_st(h)["dash_from"] = h.global_position


static func on_dash_end(h) -> void:
	var ow := _owned(h)
	var s := _st(h)
	if not s.has("dash_from"):
		return
	var a: Vector3 = s["dash_from"]
	var b: Vector3 = h.global_position
	s.erase("dash_from")
	if a.distance_to(b) < 0.8:
		return
	if ow.has("cj_thunder"):
		var l := Lane.new()
		l.hero = h
		l.a = a
		l.b = b
		l.kind = "thunder"
		Sfx.play("cj_spark", -10.0, 0.06, 80)
		l.life = float(K["thunder_t"])
		h.get_parent().add_child(l)
	if ow.has("cj_riptide"):
		var l := Lane.new()
		l.hero = h
		l.a = a
		l.b = b
		l.kind = "riptide"
		Sfx.play("cj_tide", -12.0, 0.06, 80)
		l.life = float(K["riptide_t"])
		h.get_parent().add_child(l)


## Kaçınılan saldırı (atılma ya da kaçınma şansı). Derin Rüya: yerinde oyalayan bir suret
static func on_dodge(h) -> void:
	if not _owned(h).has("cj_deepdream"):
		return
	var s := _st(h)
	if float(s.get("dream_cd", 0.0)) > _now():
		return
	s["dream_cd"] = _now() + 1.5
	var d := Decoy.new()
	Sfx.play("cj_dream", -11.0, 0.04, 100)
	d.life = float(K["dream_t"])
	h.get_parent().add_child(d)
	d.global_position = Vector3(h.global_position.x, 0.0, h.global_position.z)


## Kalkan kırıldı. Altın Kale: çevredekileri iten altın halka
static func on_shield_break(h) -> void:
	if not _owned(h).has("cj_fortress"):
		return
	var J = load("res://scripts/juice.gd")
	J.ring_wave(h.get_parent(), h.global_position + Vector3(0, 0.15, 0), Color(1.0, 0.8, 0.35), float(K["fortress_r"]), 0.45)
	for e in h.get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead:
			continue
		var to: Vector3 = e.global_position - h.global_position
		to.y = 0.0
		if to.length() < float(K["fortress_r"]) + float(e.radius):
			e.take_hit(1.0, to.normalized() if to.length() > 0.1 else Vector3.FORWARD, float(K["fortress_push"]), false)
	Sfx.play("cj_fortress", -8.0, 0.03, 100)


## Yetenek kullanıldı. Umut ve Sınır: 5 sn içinde üçüncü yetenek büyür. Dönüş: bu yetenek büyük mü
static func on_skill(h) -> bool:
	if not _owned(h).has("op_mindmight"):
		return false
	var s := _st(h)
	var arr: Array = s.get("skills", [])
	var now := _now()
	arr = arr.filter(func(t): return now - float(t) < float(K["hope_window"]))
	arr.append(now)
	if arr.size() >= 3:
		s["skills"] = []
		s["hope_big_until"] = now + 1.2
		var hr := HopeRing.new()
		h.get_parent().add_child(hr)
		hr.global_position = Vector3(h.global_position.x, 0.12, h.global_position.z)
		Sfx.play("cj_hope", -8.0, 0.0, 100)
		return true
	s["skills"] = arr
	return false


# ---------------------------------------------------------------- yardımcılar ve düğümler

static func _burst(h, at: Vector3, c: Color, r: float, dmg: float, src, nova := false) -> void:
	for e in h.get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead or e == src:
			continue
		var to: Vector3 = e.global_position - at
		to.y = 0.0
		if to.length() < r + float(e.radius):
			if nova:
				e.set_meta("nova_src", true)   # patlamayla ölen düşman yeniden patlamaz (zincir yok)
			e.take_hit(dmg, to.normalized() if to.length() > 0.1 else Vector3.FORWARD, 1.2, false)
			h._on_dealt(dmg, e)
	if nova:
		var sh := NovaShock.new()
		sh.radius = r
		h.get_parent().add_child(sh)
		sh.global_position = Vector3(at.x, 0.12, at.z)
	else:
		var J = load("res://scripts/juice.gd")
		J.ring_wave(h.get_parent(), Vector3(at.x, 0.15, at.z), c, r, 0.35)
	Fx.sparks(at + Vector3(0, 1.0, 0), Vector3.UP, true)
	Sfx.play("cj_nova" if nova else "cj_eclipse_burst", -9.0, 0.05, 70)


static func _ring(c: Color, r: float) -> MeshInstance3D:
	var tm := TorusMesh.new()
	tm.inner_radius = r - 0.06
	tm.outer_radius = r
	tm.rings = 36
	tm.ring_segments = 4
	var mi := MeshInstance3D.new()
	mi.mesh = tm
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.albedo_color = c
	mi.material_override = m
	mi.position.y = 0.05
	mi.scale = Vector3(1, 0.15, 1)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


static func _mark(h, nm: String, c: Color, r: float) -> void:
	if h.get_node_or_null(nm) == null:
		var mk := _ring(c, r)
		mk.name = nm
		h.add_child(mk)


static func _unmark(h, nm: String) -> void:
	var mk = h.get_node_or_null(nm)
	if mk != null:
		mk.queue_free()


## Savaş ve Sükûn hazır: silahın parçalarının 1,5 kat kalın, beyaz-altın, yarı saydam kopyası (kontur gibi okunur)
static func _calm_glow(h, on: bool) -> void:
	if h.sword == null or not is_instance_valid(h.sword):
		return
	var cg = h.sword.get_node_or_null("CalmGlow")
	if not on:
		if cg != null:
			cg.queue_free()
		return
	if cg != null:
		return
	cg = Node3D.new()
	cg.name = "CalmGlow"
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_FRONT
	m.albedo_color = Color(1.0, 0.9, 0.62, 0.4)
	cg.set_meta("mat", m)
	for ch in h.sword.find_children("*", "MeshInstance3D", true, false):
		var src := ch as MeshInstance3D
		var c := MeshInstance3D.new()
		c.mesh = src.mesh
		c.material_override = m
		c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		cg.add_child(c)
		c.transform = h.sword.global_transform.affine_inverse() * src.global_transform
		# kalınlık: parçayı kendi merkezinde 1,5 kat şişir (ince bıçak/sap görünür bir kontur alır)
		c.transform = c.transform.scaled_local(Vector3.ONE * 1.5)
	h.sword.add_child(cg)


static func _calm_fx(h) -> void:
	_unmark(h, "CalmMark")
	_calm_glow(h, false)
	var J = load("res://scripts/juice.gd")
	J.ring_wave(h.get_parent(), h.global_position + Vector3(0, 0.15, 0), Color(0.9, 0.4, 0.3), 2.0, 0.3)
	Sfx.play("cj_warcalm", -8.0, 0.04, 100)


class CjNode extends Node3D:
	static func _unlit(c: Color, add := true) -> StandardMaterial3D:
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		if add:
			m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		m.albedo_color = c
		return m

	static func _suret(body: Color, rim: Color, pw := 2.2) -> ShaderMaterial:
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/suret.gdshader")
		m.set_shader_parameter("body", body)
		m.set_shader_parameter("rim", rim)
		m.set_shader_parameter("rim_pow", pw)
		return m


## Tutku başlangıcı: düşmandan kahramana kıvrılarak uçan 10 yaprak (0,7 sn), sonra yerini dönen yapraklara bırakır
class PetalStream extends CjNode:
	var hero = null
	var from := Vector3.ZERO
	var _t := 0.0
	var _p: Array = []
	var _bend: Array = []

	func _ready() -> void:
		var m := _unlit(Color(1.0, 0.32, 0.45, 0.95), false)
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		for i in 10:
			var mi := MeshInstance3D.new()
			var q := QuadMesh.new()
			q.size = Vector2(0.44, 0.26)
			mi.mesh = q
			mi.material_override = m
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			_p.append(mi)
			_bend.append(Vector3(randf_range(-1.6, 1.6), randf_range(0.6, 1.6), randf_range(-1.6, 1.6)))

	func _process(delta: float) -> void:
		_t += delta
		if hero == null or not is_instance_valid(hero):
			queue_free()
			return
		var to: Vector3 = hero.global_position + Vector3(0, 1.1, 0)
		for i in _p.size():
			var k := clampf((_t - float(i) * 0.03) / 0.55, 0.0, 1.0)
			var e := k * k * (3.0 - 2.0 * k)
			var mid: Vector3 = from.lerp(to, 0.5) + _bend[i]
			var p := from.lerp(mid, e).lerp(mid.lerp(to, e), e)   # ikinci derece eğri: kıvrılarak gelir
			var mi: MeshInstance3D = _p[i]
			mi.global_position = p
			mi.rotation = Vector3(_t * 9.0 + float(i), _t * 5.0, float(i))
			mi.visible = k < 1.0
		if _t > 0.9:
			queue_free()


## Düş ve Uyanış: ayakların çevresinde 1,2 m yarıçaplı, hareketsiz kaldıkça saat yönünde dolan turkuaz halka
class WakeDial extends CjNode:
	const N := 36
	const R := 1.2
	var fill := 0.0
	var _segs: Array = []
	var _on: StandardMaterial3D
	var _off: StandardMaterial3D

	func _ready() -> void:
		_on = _unlit(Color(0.3, 0.95, 0.9, 0.85), false)
		_off = _unlit(Color(0.3, 0.95, 0.9, 0.16), false)
		for i in N:
			var a := -PI * 0.5 + TAU * (float(i) + 0.5) / float(N)
			var mi := MeshInstance3D.new()
			var b := BoxMesh.new()
			b.size = Vector3(0.12, 0.02, TAU * R / float(N) * 0.8)
			mi.mesh = b
			mi.position = Vector3(cos(a) * R, 0.05, sin(a) * R)
			mi.rotation.y = -a
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			_segs.append(mi)

	func _process(_d: float) -> void:
		var n := int(round(fill * float(N)))
		for i in N:
			(_segs[i] as MeshInstance3D).material_override = _on if i < n else _off
		_on.albedo_color.a = 0.85 if fill < 1.0 else 0.7 + 0.3 * sin(Time.get_ticks_msec() / 120.0)


## Umut ve Sınır: üçüncü yetenekte genişleyen, üç eşit parçalı mor-altın çember (Altın Kale'nin tek altın halkasından ayrışır)
class HopeRing extends CjNode:
	var _t := 0.0

	func _ready() -> void:
		var SlashFx = load("res://scripts/slash_fx.gd")
		for k in 3:
			var a0 := TAU * float(k) / 3.0 + 0.12
			var a1 := a0 + TAU / 3.0 - 0.24
			var outer = SlashFx.band(a0, a1, 0.86, 1.0, Color(0.68, 0.45, 1.0, 0.85), 0.0)
			var inner = SlashFx.band(a0 + 0.05, a1 - 0.05, 0.8, 0.86, Color(1.0, 0.82, 0.4, 0.9), 0.0)
			add_child(outer)
			add_child(inner)
		scale = Vector3.ONE * 0.6

	func _process(delta: float) -> void:
		_t += delta
		var k := clampf(_t / 0.45, 0.0, 1.0)
		var e := 1.0 - (1.0 - k) * (1.0 - k)
		scale = Vector3.ONE * lerpf(0.6, 2.6, e)
		rotation.y += delta * 2.0
		var a := clampf((0.7 - _t) / 0.25, 0.0, 1.0)
		for c in get_children():
			((c as MeshInstance3D).material_override as StandardMaterial3D).albedo_color.a = a
		if _t > 0.7:
			queue_free()


## Süpernova: 0,4 sn'de dışarı genişleyen turuncu, dişli şok halkası (beyaza dönmez)
class NovaShock extends CjNode:
	var radius := 2.4
	var _t := 0.0
	var _m: StandardMaterial3D

	func _ready() -> void:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var teeth := 14
		var n := teeth * 2
		for i in n:
			var a0 := TAU * float(i) / float(n)
			var a1 := TAU * float(i + 1) / float(n)
			var ro0 := 1.0 if i % 2 == 0 else 0.86
			var ro1 := 1.0 if (i + 1) % 2 == 0 else 0.86
			var p_i0 := Vector3(cos(a0), 0, sin(a0)) * 0.74
			var p_i1 := Vector3(cos(a1), 0, sin(a1)) * 0.74
			var p_o0 := Vector3(cos(a0), 0, sin(a0)) * ro0
			var p_o1 := Vector3(cos(a1), 0, sin(a1)) * ro1
			for v in [p_i0, p_o0, p_o1, p_i0, p_o1, p_i1]:
				st.add_vertex(v)
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		_m = _unlit(Color(1.0, 0.5, 0.15, 0.9), false)
		_m.cull_mode = BaseMaterial3D.CULL_DISABLED
		mi.material_override = _m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		scale = Vector3.ONE * 0.3

	func _process(delta: float) -> void:
		_t += delta
		var k := clampf(_t / 0.4, 0.0, 1.0)
		scale = Vector3.ONE * lerpf(0.3, radius, 1.0 - (1.0 - k) * (1.0 - k))
		rotation.y += delta * 1.5
		_m.albedo_color.a = 0.9 * (1.0 - k * k)
		if _t > 0.42:
			queue_free()


## Tutku: kahramanın çevresinde dönen kızıl yapraklar
class Petals extends CjNode:
	var _t := 0.0
	var _p: Array = []

	func _ready() -> void:
		var m := _unlit(Color(0.95, 0.25, 0.35, 0.8), false)
		for i in 8:
			var mi := MeshInstance3D.new()
			var q := QuadMesh.new()
			q.size = Vector2(0.16, 0.09)
			mi.mesh = q
			mi.material_override = m
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			_p.append(mi)

	func _process(delta: float) -> void:
		_t += delta
		for i in _p.size():
			var a := _t * 2.4 + TAU * float(i) / float(_p.size())
			var mi: MeshInstance3D = _p[i]
			mi.position = Vector3(cos(a) * 0.9, 0.5 + 0.35 * sin(a * 1.7 + float(i)), sin(a) * 0.9)
			mi.rotation = Vector3(a, a * 0.5, 0)


## Tutulma: kritikle kararan düşman. Adım 19 düzeltmesi: gövdeye geçici siyah + mor Fresnel kenarlı örtü
## (material_overlay). Yalnız boş yuvaya ya da arenanın ince kenar ışığının (foe_rim) yerine geçer; saldırı habercisi
## örtüsüne, habercisine ve can çubuğuna dokunmaz. Düğüm silinince eski örtü geri konur. Başın üstünde ince altın halka.
class Dark extends CjNode:
	var life := 2.0
	var _t := 0.0
	var _ov: ShaderMaterial
	var _done: Array = []

	func _ready() -> void:
		_ov = _suret(Color(0.02, 0.0, 0.05, 0.62), Color(0.62, 0.3, 1.0, 1.0), 1.8)
		var e = get_parent()
		var root: Node = e.get("vis") if e != null and e.get("vis") != null else e
		var skip := []
		for f in ["tele", "hp_bar"]:
			if e != null and e.get(f) is Node:
				skip.append(e.get(f))
		if root != null:
			for g in root.find_children("*", "MeshInstance3D", true, false):
				var gi := g as MeshInstance3D
				if gi in skip or not gi.is_visible_in_tree():
					continue
				var old: Material = gi.material_overlay
				var rim := old is ShaderMaterial and (old as ShaderMaterial).shader != null and String((old as ShaderMaterial).shader.resource_path).ends_with("foe_rim.gdshader")
				if old != null and not rim:
					continue
				var mat: Material = gi.material_override
				if mat == null and gi.mesh != null and gi.mesh.get_surface_count() > 0:
					mat = gi.get_active_material(0)
				if mat is BaseMaterial3D and ((mat as BaseMaterial3D).shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED or (mat as BaseMaterial3D).transparency != BaseMaterial3D.TRANSPARENCY_DISABLED):
					continue   # efekt parçası (göz ışığı, peçe): kararmaz
				gi.material_overlay = _ov
				_done.append([gi, old])
		var r := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 0.38
		tm.outer_radius = 0.44
		r.mesh = tm
		r.material_override = _unlit(Color(1.0, 0.8, 0.4, 0.8))
		r.position.y = 2.25
		r.rotation.x = PI * 0.5
		r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(r)

	func _process(delta: float) -> void:
		_t += delta
		_ov.set_shader_parameter("fade", clampf((life - _t) / 0.3, 0.0, 1.0))
		if _t > life:
			queue_free()

	func _exit_tree() -> void:
		for d in _done:
			var gi = d[0]
			if is_instance_valid(gi) and gi.material_overlay == _ov:
				gi.material_overlay = d[1]
		_done.clear()


## Kraliyet Talihi: gökten inen altın yıldız
class FallingStar extends CjNode:
	var hero = null
	var dmg := 30.0
	var radius := 2.0
	var _t := 0.0
	var _s: MeshInstance3D
	var _done := false

	func _ready() -> void:
		# Adım 19 düzeltmesi: ışık küresi yerine kameraya dönük, kalın, beş köşeli altın yıldız
		_s = MeshInstance3D.new()
		_s.mesh = _star_mesh(0.75, 0.32, 0.16)
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(1.0, 0.8, 0.3)
		m.metallic = 0.6
		m.roughness = 0.3
		m.emission_enabled = true
		m.emission = Color(1.0, 0.68, 0.2)
		m.emission_energy_multiplier = 2.2
		m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		_s.material_override = m
		_s.position.y = 9.0
		_s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_s)
		var g := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = radius - 0.06
		tm.outer_radius = radius
		tm.rings = 40
		tm.ring_segments = 4
		g.mesh = tm
		g.material_override = _unlit(Color(1.0, 0.8, 0.35, 0.4), false)
		g.scale = Vector3(1, 0.15, 1)
		g.position.y = 0.05
		add_child(g)

	static func _star_mesh(ro: float, ri: float, depth: float) -> ArrayMesh:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var pts: Array = []
		for i in 10:
			var a := PI * 0.5 + TAU * float(i) / 10.0
			var r := ro if i % 2 == 0 else ri
			pts.append(Vector3(cos(a) * r, sin(a) * r, 0))
		var f := Vector3(0, 0, depth * 0.5)
		var b := Vector3(0, 0, -depth * 0.5)
		for i in 10:
			var p0: Vector3 = pts[i]
			var p1: Vector3 = pts[(i + 1) % 10]
			for v in [f, p0 + f * 0.2, p1 + f * 0.2, b, p1 + b * 0.2, p0 + b * 0.2]:
				st.add_vertex(v)
			for v in [p0 + f * 0.2, p0 + b * 0.2, p1 + b * 0.2, p0 + f * 0.2, p1 + b * 0.2, p1 + f * 0.2]:
				st.add_vertex(v)
		st.generate_normals()
		return st.commit()

	func _physics_process(delta: float) -> void:
		_t += delta
		if _done:
			if _t > 0.2:
				queue_free()
			return
		_s.position.y = maxf(9.0 - _t * 18.0, 0.3)
		_s.rotation.z += delta * 4.0
		if _s.position.y <= 0.3:
			_done = true
			_t = 0.0
			for e in get_tree().get_nodes_in_group("enemies"):
				if not is_instance_valid(e) or e.dead:
					continue
				var to: Vector3 = e.global_position - global_position
				to.y = 0.0
				if to.length() < radius + float(e.radius):
					e.take_hit(dmg, to.normalized() if to.length() > 0.1 else Vector3.FORWARD, 1.5, false)
					if hero != null and is_instance_valid(hero):
						hero._on_dealt(dmg, e)
			load("res://scripts/juice.gd").ring_wave(get_parent(), global_position + Vector3(0, 0.15, 0), Color(1.0, 0.8, 0.35), radius, 0.3)
			_s.visible = false


## Yıldırım ve Ters Akıntı: atılmanın başı ile sonu arasında kalan iz
class Lane extends CjNode:
	var hero = null
	var a := Vector3.ZERO
	var b := Vector3.ZERO
	var kind := "thunder"
	var life := 0.8
	var _t := 0.0
	var _hit := {}
	var _mats: Array = []      # [malzeme, tam opaklık]
	var _water: ShaderMaterial = null

	func _ready() -> void:
		if kind == "thunder":
			_thunder()
		else:
			_tide()

	## Yıldırım: rastgele dallanan üç katmanlı elektrik çizgisi (ince sarı çekirdek, yarı saydam kılıf, geniş soluk ışıma)
	func _thunder() -> void:
		var layers := [[0.05, Color(1.0, 0.92, 0.55, 0.95), true], [0.14, Color(1.0, 0.8, 0.35, 0.45), true], [0.34, Color(0.95, 0.6, 0.2, 0.16), false]]
		var pts: Array = [a + Vector3(0, 0.6, 0)]
		var n := 8
		for i in range(1, n + 1):
			var p := a.lerp(b, float(i) / float(n)) + Vector3(0, 0.6, 0)
			if i < n:
				p += Vector3(randf_range(-0.35, 0.35), randf_range(-0.22, 0.22), randf_range(-0.35, 0.35))
			pts.append(p)
		var branches: Array = []
		for k in 3:
			var at := randi_range(1, n - 1)
			var o: Vector3 = pts[at]
			var dv: Vector3 = (pts[at + 1] - pts[at - 1]).normalized()
			var sd := dv.cross(Vector3.UP).normalized() * (1.0 if randf() < 0.5 else -1.0)
			var q1 := o + dv * 0.2 + sd * randf_range(0.35, 0.6) + Vector3(0, randf_range(-0.25, 0.05), 0)
			var q2 := q1 + dv * 0.15 + sd * randf_range(0.2, 0.4) + Vector3(0, -0.2, 0)
			branches.append([o, q1, q2])
		for L in layers:
			var m := _unlit(L[1], bool(L[2]))
			_mats.append([m, float((L[1] as Color).a)])
			for i in range(1, pts.size()):
				_seg(pts[i - 1], pts[i], float(L[0]), m)
			if float(L[0]) < 0.3:
				for br in branches:
					_seg(br[0], br[1], float(L[0]) * 0.7, m)
					_seg(br[1], br[2], float(L[0]) * 0.5, m)

	## Ters Akıntı: akış yönünde kayan, köpüklü kenarlı saydam su şeridi (shaders/akinti.gdshader)
	func _tide() -> void:
		var ab := b - a
		ab.y = 0.0
		var ln := maxf(ab.length(), 0.3)
		var mi := MeshInstance3D.new()
		var pm := PlaneMesh.new()
		pm.size = Vector2(1.6, ln)
		mi.mesh = pm
		_water = ShaderMaterial.new()
		_water.shader = preload("res://shaders/akinti.gdshader")
		_water.set_shader_parameter("water", Color(0.2, 0.5, 0.95))
		_water.set_shader_parameter("foam", Color(0.75, 0.95, 1.0))
		_water.set_shader_parameter("alpha", 0.45)
		_water.set_shader_parameter("stretch", ln / 1.0)
		_water.set_shader_parameter("speed", -2.6)
		mi.material_override = _water
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		var mid := (a + b) * 0.5
		mi.global_transform = Transform3D(Basis.looking_at(ab.normalized() if ab.length() > 0.05 else Vector3.FORWARD, Vector3.UP), Vector3(mid.x, a.y + 0.05, mid.z))

	func _seg(p0: Vector3, p1: Vector3, w: float, m: Material) -> void:
		var ln := p0.distance_to(p1)
		if ln < 0.03:
			return
		var mi := MeshInstance3D.new()
		var bx := BoxMesh.new()
		bx.size = Vector3(w, w * 0.8, ln + w * 0.5)
		mi.mesh = bx
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		mi.global_transform = Transform3D(Basis.looking_at(p1 - p0, Vector3.UP), (p0 + p1) * 0.5)

	func _physics_process(delta: float) -> void:
		_t += delta
		var ab := b - a
		ab.y = 0.0
		var side := Vector3(-ab.z, 0, ab.x).normalized() if ab.length() > 0.1 else Vector3.RIGHT
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e) or e.dead:
				continue
			var p: Vector3 = e.global_position
			p.y = a.y
			var tt := clampf((p - a).dot(ab) / maxf(ab.length_squared(), 0.01), 0.0, 1.0)
			var off: Vector3 = p - (a + ab * tt)
			off.y = 0.0
			if off.length() > 0.9 + float(e.radius):
				continue
			if kind == "thunder":
				if not _hit.has(e):
					_hit[e] = true
					var d := float(K["thunder_dmg"])
					e.take_hit(d, ab.normalized() if ab.length() > 0.1 else Vector3.FORWARD, 0.3, false)
					if hero != null and is_instance_valid(hero):
						hero._on_dealt(d, e)
			else:
				# akıntı: izin yanına doğru sürükler
				var sd := 1.0 if off.dot(side) >= 0.0 else -1.0
				e.global_position += side * sd * 3.0 * delta
		var fade := clampf((life - _t) / 0.3, 0.0, 1.0)
		for mm in _mats:
			(mm[0] as StandardMaterial3D).albedo_color.a = float(mm[1]) * fade
		if _water != null:
			_water.set_shader_parameter("fade", fade)
		if _t > life:
			queue_free()


## Derin Rüya: kaçınılan saldırının yerinde kalan düş sureti; yakındaki düşmanları kısa süre oyalar
class Decoy extends CjNode:
	var life := 1.0
	var _t := 0.0
	var _m: ShaderMaterial
	var _held := {}

	func _ready() -> void:
		# Adım 19 düzeltmesi: yüksek kontrastlı turkuaz Fresnel gövde (düşmanlar arasında silik kalmasın); baş ve gövde
		_m = _suret(Color(0.05, 0.35, 0.4, 0.5), Color(0.35, 1.0, 0.92, 1.0), 1.6)
		var mi := MeshInstance3D.new()
		var cp := CapsuleMesh.new()
		cp.radius = 0.32
		cp.height = 1.5
		mi.mesh = cp
		mi.material_override = _m
		mi.position.y = 0.8
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		var hd := MeshInstance3D.new()
		var hs := SphereMesh.new()
		hs.radius = 0.22
		hs.height = 0.44
		hd.mesh = hs
		hd.material_override = _m
		hd.position.y = 1.75
		hd.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(hd)

	func _physics_process(delta: float) -> void:
		_t += delta
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e) or e.dead or (not str(e.get("kind")) in ["shade", "caster", "leaper", "brute"]):   # boss: kind = burç adı
				continue
			var to: Vector3 = e.global_position - global_position
			to.y = 0.0
			if to.length() < 3.0:
				# oyalanma: düşman suretin başında bekler (konumu tutulur)
				if not _held.has(e):
					_held[e] = e.global_position
				var hp: Vector3 = _held[e]
				e.global_position = Vector3(hp.x, e.global_position.y, hp.z)
		_m.set_shader_parameter("fade", clampf((life - _t) / 0.3, 0.0, 1.0))
		if _t > life:
			queue_free()


## Işık ve Gölge: bir an sonra vuruşu zayıfça yineleyen gölge
## Adım 19 düzeltmesi: kahramanın arkasında mor kenarlı siyah bir kopya belirir, 0,25 sn'de hedefe atılıp keser, söner.
class ShadowEcho extends CjNode:
	var hero = null
	var target = null
	var dmg := 1.0
	var _t := 0.0
	var _body: Node3D
	var _sm: ShaderMaterial
	var _from := Vector3.ZERO
	var _struck := false

	func _ready() -> void:
		_sm = _suret(Color(0.01, 0.0, 0.03, 0.75), Color(0.66, 0.32, 1.0, 1.0), 1.7)
		_body = Node3D.new()
		add_child(_body)
		for spec in [[0.3, 1.45, 0.78], [0.2, 0.4, 1.72]]:
			var mi := MeshInstance3D.new()
			if float(spec[1]) > 1.0:
				var cp := CapsuleMesh.new()
				cp.radius = spec[0]
				cp.height = spec[1]
				mi.mesh = cp
			else:
				var hs := SphereMesh.new()
				hs.radius = spec[0]
				hs.height = spec[1]
				mi.mesh = hs
			mi.position.y = spec[2]
			mi.material_override = _sm
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_body.add_child(mi)
		var bl := MeshInstance3D.new()
		var bx := BoxMesh.new()
		bx.size = Vector3(0.08, 1.1, 0.04)
		bl.mesh = bx
		bl.material_override = _sm
		bl.position = Vector3(0.3, 1.3, -0.3)
		bl.rotation.x = -0.9
		bl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_body.add_child(bl)
		_sm.set_shader_parameter("fade", 0.0)

	func _process(_d: float) -> void:
		if target == null or not is_instance_valid(target) or _body == null:
			return
		var tp: Vector3 = target.global_position
		if _from == Vector3.ZERO:
			_from = global_position
		var to := tp - _from
		to.y = 0.0
		var k := clampf(_t / 0.25, 0.0, 1.0)
		# kahramanın yerinden hedefe doğru 0,25 sn'de atılır, hedefin 0,8 m önünde durur
		var stop := maxf(to.length() - 0.8, 0.0)
		_body.global_position = _from + (to.normalized() if to.length() > 0.05 else Vector3.FORWARD) * stop * k * k
		_body.rotation.y = atan2(-to.x, -to.z)
		var fade := clampf(_t / 0.1, 0.0, 1.0) if not _struck else maxf(1.0 - (_t - 0.25) / 0.25, 0.0)
		_sm.set_shader_parameter("fade", fade)

	func _physics_process(delta: float) -> void:
		_t += delta
		if _struck:
			if _t > 0.5:
				queue_free()
			return
		if _t < 0.25:
			return
		_struck = true
		if target != null and is_instance_valid(target) and not target.dead and hero != null and is_instance_valid(hero):
			var s: Dictionary = hero.get_meta("cj_st", {})
			s["echoing"] = true
			Sfx.play("cj_echo", -14.0, 0.06, 90)
			var to: Vector3 = target.global_position - hero.global_position
			to.y = 0.0
			target.take_hit(dmg, to.normalized() if to.length() > 0.1 else Vector3.FORWARD, 0.0, false)
			hero._on_dealt(dmg, target)
			s["echoing"] = false
			# görünür: hedefte kısa, koyu mor bir kesik
			var SlashFx = load("res://scripts/slash_fx.gd")
			var fx = SlashFx.make(-0.6, 0.6, 0.3, 1.1, Color(0.62, 0.35, 1.0))
			get_parent().add_child(fx)
			fx.global_position = target.global_position + Vector3(0, 1.0, 0)
		else:
			queue_free()
