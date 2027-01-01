extends "res://scripts/hub_player.gd"
## KAHRAMAN (dövüş): Yolcu'nun bedeni + seçilen kozmik silah.
## Sol tık: 3 vuruşluk kombo · Sağ tık: ağır saldırı · Shift: parry · Boşluk: atılma (basılı tut: koş)
## 1 / 2 / 3: silahın yetenekleri (weapon_kits.gd). Fare: nişan yönü.
## Parry: sadece ALTIN uyarılı saldırılar karşılanabilir. KIZIL uyarılı saldırılardan atılarak kaçılır.
## Ek hamleler (GDD §7.1): atılırken/hemen sonra sol tık = atılma saldırısı, sağ tık = atılma+ağır;
## kombonun 2. vuruşundan sonra sağ tık = kombo ağırı; başarılı parry'den sonra sol tık = karşı vuruş (kritik).
## Değerler Doğum Haritası'ndan gelir (hero_stats.gd).

signal hp_changed(hp: float, max_hp: float)
signal hurt
signal died
signal parried
signal charged              # dolu ağır bırakıldı (charged.gd)
signal finished(foe)        # bitirici indi (finisher.gd)
signal dodged(parryable: bool)
signal perfect_dodge   # kızıl saldırıdan son anda kaçıldı (perfect_dodge.gd)
signal swung(aim: Vector3, rng: float, half_arc: float)   # Adım 18: sönük yıldız vuruşu duyar (düşman listesine girmez)   # atılma dokunulmazlığı sırasında gelen saldırı boşa çıktı (öğretici)

const Weapons = preload("res://scripts/celestial_weapons.gd")
const SlashFx = preload("res://scripts/slash_fx.gd")
const Evo = preload("res://scripts/evolutions.gd")
const Conj = preload("res://scripts/conjunctions.gd")
const Skills = preload("res://scripts/star_skills.gd")
const Kits = preload("res://scripts/weapon_kits.gd")
const Stats = preload("res://scripts/hero_stats.gd")
const GameData = preload("res://scripts/game_data.gd")
const Retro = preload("res://scripts/retro.gd")
const WBoons = preload("res://scripts/weapon_boons.gd")
const Poise = preload("res://scripts/poise.gd")
const Finisher = preload("res://scripts/finisher.gd")
const Charged = preload("res://scripts/charged.gd")
const Perfect = preload("res://scripts/perfect_dodge.gd")

const BASE_HP := 100.0
const SPRINT_MULT := 1.6
const PARRY_WINDOW := 0.17
const PARRY_RECOVER := 0.3
const PARRY_COOLDOWN := 0.5
const DASH_COOLDOWN := 3.0   # atılma değerli: geliştirmeler (Doğum Haritası, lütuflar) kısaltır

var weapon_id := "STAR SWORD"
var kit: Dictionary = {}
var st: Dictionary = {}              # Doğum Haritası'ndan gelen değerler
var SKILL_CD := [9.0, 6.0, 11.0]     # HUD için (kit'ten doldurulur)
var max_hp := 100.0
var hp := 100.0
var shield := 0.0
var dead := false
var revives := 0
var _unbroken_used := false
var aim := Vector3.FORWARD
var aim_point := Vector3.ZERO
var skill_cd := [0.0, 0.0, 0.0]
var state := "free"                  # free, attack, parry, cast, dead
var sprinting := false
var interact_near := false          # durak/kapı etkileşim menzilinde: klavye E'si 2. yeteneği atmaz (GDD §8)
var parry_mult := 1.0                # öğretici: parry penceresi 2 kat (GDD §14.4)
var last_atk_kind := ""
var last_combo_idx := -1             # son başlatılan kombo vuruşunun sırası (ağırda -1) (öğretici §14.4)
var last_dash_t := -100.0            # son atılmanın başlangıcı (gerçek saat, sn) (öğretici §14.4)              # son başlatılan saldırı: combo / heavy / skill (öğretici)
var last_hit_parryable := false      # son isabet alan saldırı altın mıydı (öğretici geri bildirimi)
var _dash_if := 0.0                  # atılmanın dokunulmazlık süresi
var _cast_t := 0.0
var _atk: Dictionary = {}
var _atk_t := 0.0
var _atk_hit := false
var _combo_i := 0
var _combo_reset := 0.0
var _queued := ""
var _parry_t := 0.0
var ev_speed := 1.0   # Adım 18, Merkür Rüzgârı: hareket çarpanı (saldırı hazırlık süreleri değişmez)
var _parry_cd := 0.0
var _invuln := 0.0
var _slow_t := 0.0      # Diken Çalısı: yavaşlatma süresi
var _slow_mult := 1.0
var _pull_vel := Vector3.ZERO   # Denizanası çekimi / dalga itişi
var _pull_t := 0.0
var _asp_dash_t := 0.0    # Koç Mührü: atılmadan sonra güçlü vuruş süresi
var _asp_hits := 0        # İkizler Mührü: vuruş sayacı
var _asp_leo := 0         # Aslan Mührü: yığın
var _asp_leo_t := 0.0
var _poison_t := 0.0     # Akrep zehri: canı yavaşça eritir (öldürmez)
var _poison_dps := 0.0
var _poison_acc := 0.0
var _ls_budget := 0.0     # can çalma bütçesi (saniyede dolar)
var _regen_acc := 0.0
var _first_strike := true
var _kills := 0
var _col := Color(0.95, 0.85, 0.5)
var _leap_from := Vector3.ZERO
var _leap_to := Vector3.ZERO
var _leap_h := 0.0
var _empowered := false
var _cj := false          # Adım 19: kavuşum/karşıtlık davranışı var mı (conjunctions.gd)
var _cj_crit := false     # son hasar hesabı kritik miydi (Tutulma, Kraliyet Talihi)
var _cj_fin := false      # çözülen vuruş bitirici mi (Süpernova)
var _dash_hits: Array = []
var _crit_buff_t := 0.0     # Tutulma: her vuruş kritik
var _charge_t := 0.0        # Günberi Hücumu: mızrakla ileri atılış
var _charge_dmg := 0.0
var _charge_hits: Array = []
# ---- ek hamleler, animasyon iptali, otomatik nişan, kombo sayacı (GDD §7.1, §8)
const HEAVY_KINDS := ["heavy", "dash_heavy", "combo_heavy"]
const DASH_ATK_WINDOW := 0.25    # atılma bittikten sonra atılma saldırısı için süre (sn)
const COUNTER_WINDOW := 0.6      # başarılı parry'den sonra karşı vuruş süresi (gerçek sn)
const AUTO_AIM_RANGE := 4.5      # otomatik nişan menzili (m)
const AUTO_AIM_CONE := 40.0      # bakış yönünün iki yanına (derece)
const COMBO_WINDOW := 1.5        # kombo sayacı: yeni isabet için süre (sn)
var _atk_kind := "combo"         # şu anki saldırı: combo, heavy, dash_atk, dash_heavy, combo_heavy, counter
var last_move := ""              # son başlatılan hamle (testler / öğretici)
var _dash_win := 0.0             # >0 iken sol/sağ tık atılma hamlesi başlatır
var _counter_until := -1.0       # karşı vuruş penceresinin bitişi (Fx.unscaled_t)
var _crit_force := false
var _hop_on := false
var chg_t := -1.0            # ağır yükleme süresi; -1: beklemiyor (charged.gd)
var chg_done := false
var chg_pow := 1.0
var chg_w := 0.0
var heavies := 0             # bu odada yapılan ağır saldırı
var fin: Dictionary = {}         # süren bitirici (finisher.gd)
var combo_count := 0             # HUD kombo sayacı
var combo_t := 0.0
var combo_pop := 0.0
var _hb_t := 0.0                 # düşük can kalp atışı

var blade_pivot: Node3D
var sword: Node3D
var evo := ""   # Adım 19: bu yolculuğun silah evrimi (evolutions.gd; run_boons'taki "evo_*")
var _hit_this_swing: Array = []
# ---- silah ustalıkları (weapon_boons.gd)
var wb: Dictionary = {}
var heavy_cd := 0.0          # ağır saldırı bekleme süresi (yay)
var heavy_cd_max := 0.0
var _frenzy := 0
var _frenzy_t := 0.0
var _emp_hits := 0
var _echoing := false
var dash_charges := 1          # elde kalan atılma hakkı (GDD §7.2)
var dash_max := 1              # en çok atılma hakkı: 1 + İkiz Atılma (harita) + atılma lütfu, tavan 3
var dash_cd_full := 3.0        # son hesaplanan tam bekleme süresi (HUD)
var _dash_refill := 0.0
var _dash_from := Vector3.ZERO
# ---- kusursuz kaçış
var soft_hit := false          # şu an gelen hasar yerde kalan alandan ya da yansımadan: kusursuz kaçış saymaz
var _dodge_marks: Array = []   # atılma başlarken içinde durulan kızıl işaretler
var _since_dash := 9.0
var _perfect_done := true      # bu atılmanın ödülü verildi mi
var _perfect_t := 0.0          # >0 iken sonraki saldırı güçlü
var _perfect_swing := false    # şu an çözülen saldırı güçlü mü


func _ready() -> void:
	super._ready()
	add_to_group("hero")
	blade_pivot = Node3D.new()
	blade_pivot.position = Vector3(0.16, 1.12, 0)
	pivot.add_child(blade_pivot)
	equip(GameData.chosen_weapon)
	hp = max_hp
	shield = float(st["shield"]) + float(st["room_shield"])


## Silahı eline al (Gözlemevinde sunaktan değiştirince de çağrılır)
func equip(id: String) -> void:
	if not GameData.is_weapon_id(id):
		id = "STAR SWORD"   # T-09: kit ile kimlik hep aynı
	weapon_id = id
	kit = Kits.get_kit(weapon_id)
	_col = kit["color"]
	_compute_stats()
	hp = minf(hp, max_hp) if hp > 0.0 else max_hp
	for i in 3:
		skill_cd[i] = 0.0
	if sword != null and is_instance_valid(sword):
		sword.queue_free()
	sword = Weapons.build(weapon_id, _col if evo == "" else Evo.get_evo(evo)["col"])
	sword.position = Vector3(0, 0, -0.18)
	blade_pivot.add_child(sword)
	Evo.decorate(sword, evo)
	state = "free"
	_combo_i = 0
	_idle_pose(1.0)


func _compute_stats() -> void:
	st = Stats.compute(GameData.chart, GameData.run_boons)
	# AY SUNAĞI – Yeniay (GDD §9.1): her biri bu run için -10 en yüksek can, +%15 hasar
	var nm := GameData.run_boons.count("altar_new")
	st["max_hp"] = float(st["max_hp"]) - 10.0 * float(nm)
	st["damage"] = float(st["damage"]) + 15.0 * float(nm)
	if GameData.run_rising != "":
		load("res://scripts/risings.gd").apply(st, GameData.run_rising)
	if GameData.aspect_eq != "":
		var Asp = load("res://scripts/aspects.gd")
		var av: float = Asp.value(GameData.aspect_eq, int(GameData.aspect_lv.get(GameData.aspect_eq, 0)))
		if GameData.aspect_eq == "virgo":
			st["crit_chance"] = float(st["crit_chance"]) + av
		elif GameData.aspect_eq == "taurus" and av > 0.0:
			st["heavy_dmg"] = float(st["heavy_dmg"]) + 20.0
	if GameData.companion == "owl":
		var Cp = load("res://scripts/companion.gd")
		st["dodge"] = float(st["dodge"]) + [0.0, 5.0, 10.0][Cp.lvl(int(GameData.comp_runs.get("owl", 0))) - 1]
	if GameData.charm_eq != "":
		var Ch = load("res://scripts/charms.gd")
		Ch.apply(st, GameData.charm_eq, Ch.level(int(GameData.charm_runs.get(GameData.charm_eq, 0))))
	var el: Array = load("res://scripts/elements.gd").of_boons(GameData.run_boons)
	GameData.hero_el = String(el[0])
	GameData.hero_el_n = int(el[1])
	wb = WBoons.effects(GameData.run_boons, weapon_id)
	Conj.refresh(self, GameData.run_boons)
	_cj = Conj.any(self)
	var ne: String = Evo.current_for(GameData.run_boons, weapon_id)
	if ne != evo:
		evo = ne
		if sword != null and is_instance_valid(sword):
			Evo.rebuild.call_deferred(self)
	if wb.has("atk_rapid"):
		st["atk_speed"] = float(st["atk_speed"]) + 40.0
		st["combo_dmg"] = float(st["combo_dmg"]) - 15.0
	if wb.has("ds_strike"):
		st["dash_strike"] = true
	# ATILMA HAKKI (GDD §7.2): başta 1; Doğum Haritası "İkiz Atılma" +1, run lütfu +1; en çok 3
	dash_max = clampi(1 + int(st.get("dash_extra", 0.0)) + (1 if wb.has("ds_double") else 0), 1, 3)
	dash_charges = mini(maxi(dash_charges, 0), dash_max) if _dash_refill > 0.0 else dash_max
	heavy_cd_max = float(kit.get("heavy_cd", 0.0)) * (1.6 if wb.has("hv_star") else 1.0)
	for i in 3:
		SKILL_CD[i] = float(kit["skills"][i]["cd"]) * maxf(1.0 - float(st["haste"]) / 100.0, 0.35) * (0.6 if wb.has("sk_haste") else 1.0)
	var rt: Dictionary = GameData.retro
	st["dust_gain"] = float(st["dust_gain"]) + 10.0 * float(Retro.heat(rt))
	st["heal_mult"] = maxf(1.0 - 0.3 * float(Retro.rank(rt, "saturn")), 0.1)
	st["dash_mult"] = 1.0 + 0.4 * float(Retro.rank(rt, "mercury"))
	max_hp = (BASE_HP + float(st["max_hp"])) * (1.0 - 0.2 * float(Retro.rank(rt, "sun")))
	revives = maxi(int(st["revives"]) - GameData.run_revives_used, 0)


## Yeni lütuf alınınca değerleri yeniden hesapla (artan en yüksek can kadar iyileş)
func refresh_stats() -> void:
	var old_max := max_hp
	_compute_stats()
	if max_hp > old_max:
		hp += max_hp - old_max
	hp = minf(hp, max_hp)
	hp_changed.emit(hp, max_hp)


## Odalar arası taşınan can (run boyunca)
func set_run_hp(v: float) -> void:
	hp = clampf(v, 1.0, max_hp)
	hp_changed.emit(hp, max_hp)


func room_cleared() -> void:
	_first_strike = true
	heal(float(st["room_heal"]))


func heal(v: float) -> void:
	if v <= 0.0 or dead:
		return
	if remote:
		Net.send_hurt("heal", [v])
		return
	hp = minf(hp + v * (1.0 + float(st["heal_power"]) / 100.0) * float(st.get("heal_mult", 1.0)), max_hp)
	hp_changed.emit(hp, max_hp)


# ---------------------------------------------------------------- nişan

func _update_aim() -> void:
	if camera == null:
		return
	if _aim_lock_t > 0.0:
		_apply_lock()
		return
	if GameData.input_mode != "mouse" or pad_dev >= 0:
		_pad_aim()
		return
	var mp := get_viewport().get_mouse_position()
	var from: Vector3 = camera.project_ray_origin(mp)
	var dir: Vector3 = camera.project_ray_normal(mp)
	if absf(dir.y) < 0.001:
		return
	var t := (1.0 - from.y) / dir.y
	var hit := from + dir * t
	aim_point = Vector3(hit.x, 0.0, hit.z)
	var d := hit - global_position
	d.y = 0.0
	if d.length() > 0.2:
		aim = d.normalized()


## Kontrolcü / dokunmatik nişanı: sağ çubuk varsa ona; yoksa en yakın düşmana (yumuşak otomatik nişan),
## o da yoksa yürüdüğün yöne
func _pad_aim() -> void:
	var b: Basis = camera.global_transform.basis
	var fwd := -b.z
	fwd.y = 0.0
	fwd = fwd.normalized()
	var right := b.x
	right.y = 0.0
	right = right.normalized()
	var adev := pad_dev if pad_dev >= 0 else GameData.p1_pad
	var rs := Vector2(Input.get_joy_axis(adev, JOY_AXIS_RIGHT_X), Input.get_joy_axis(adev, JOY_AXIS_RIGHT_Y))
	if rs.length() > 0.35:
		aim = (right * rs.x - fwd * rs.y).normalized()
		aim_point = global_position + aim * 5.0
		# NİŞAN YARDIMI: çubuğun gösterdiği yöne 25° içindeki en uygun düşmana yapışır
		var pick = null
		var score := 99.0
		for e in get_tree().get_nodes_in_group("enemies"):
			if e.dead:
				continue
			var to: Vector3 = e.global_position - global_position
			to.y = 0.0
			var dist := to.length()
			if dist < 0.3 or dist > 13.0:
				continue
			var ang := aim.angle_to(to / dist)
			if ang > deg_to_rad(25.0):
				continue
			var sc := ang * 3.0 + dist * 0.08
			if sc < score:
				score = sc
				pick = e
		if pick != null:
			var tp: Vector3 = pick.global_position - global_position
			tp.y = 0.0
			aim = tp.normalized()
			aim_point = Vector3(pick.global_position.x, 0.0, pick.global_position.z)
		return
	var best = null
	var bd := 9.0
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var d: float = e.global_position.distance_to(global_position)
		# önündeki düşmanları biraz öne al
		var to: Vector3 = e.global_position - global_position
		to.y = 0.0
		if to.length() > 0.1 and velocity.length() > 0.5:
			d -= 1.5 * maxf(to.normalized().dot(velocity.normalized()), 0.0)
		if d < bd:
			bd = d
			best = e
	if best != null:
		var to2: Vector3 = best.global_position - global_position
		to2.y = 0.0
		if to2.length() > 0.2:
			aim = to2.normalized()
		aim_point = Vector3(best.global_position.x, 0.0, best.global_position.z)
		return
	var mv := Vector3(velocity.x, 0, velocity.z)
	if mv.length() > 0.5:
		aim = mv.normalized()
	aim_point = global_position + aim * 5.0


func _face(dir: Vector3, delta: float, spd := 30.0) -> void:
	pivot.rotation.y = lerp_angle(pivot.rotation.y, atan2(-dir.x, -dir.z), minf(spd * delta, 1.0))


# ---------------------------------------------------------------- ana döngü

## İKİZLER (yerel co-op): pid 0 = 1. oyuncu (klavye/fare ve kendi kontrolcüsü), pid 1 = 2. oyuncu.
## 2. oyuncu yalnızca kendi kontrolcüsünü (pad_dev) doğrudan okur; eylem tablosu (InputMap) 1. oyuncuya kalır.
var pid := 0
var pad_dev := -1
var _pad_now := {}
var _pad_prev := {}
const PAD_BTN := {"fire": JOY_BUTTON_X, "heavy": JOY_BUTTON_Y, "dash": JOY_BUTTON_A, "parry": JOY_BUTTON_B,
	"skill_1": JOY_BUTTON_LEFT_SHOULDER, "skill_2": JOY_BUTTON_RIGHT_SHOULDER, "interact": JOY_BUTTON_X}


func _poll_pad() -> void:
	if pad_dev < 0:
		return
	_pad_prev = _pad_now.duplicate()
	for a in PAD_BTN:
		_pad_now[a] = Input.is_joy_button_pressed(pad_dev, PAD_BTN[a])
	_pad_now["skill_3"] = Input.get_joy_axis(pad_dev, JOY_AXIS_TRIGGER_RIGHT) > 0.5
	_pad_now["sprint"] = Input.get_joy_axis(pad_dev, JOY_AXIS_TRIGGER_LEFT) > 0.5 or Input.is_joy_button_pressed(pad_dev, JOY_BUTTON_LEFT_STICK)


func _mv() -> Vector2:
	if pad_dev < 0:
		return Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var v := Vector2(Input.get_joy_axis(pad_dev, JOY_AXIS_LEFT_X), Input.get_joy_axis(pad_dev, JOY_AXIS_LEFT_Y))
	if Input.is_joy_button_pressed(pad_dev, JOY_BUTTON_DPAD_LEFT): v.x = -1.0
	if Input.is_joy_button_pressed(pad_dev, JOY_BUTTON_DPAD_RIGHT): v.x = 1.0
	if Input.is_joy_button_pressed(pad_dev, JOY_BUTTON_DPAD_UP): v.y = -1.0
	if Input.is_joy_button_pressed(pad_dev, JOY_BUTTON_DPAD_DOWN): v.y = 1.0
	if v.length() < 0.2:
		return Vector2.ZERO
	return v.limit_length(1.0)


func _held(a: String) -> bool:
	if pad_dev < 0:
		return Input.is_action_pressed(a)
	return bool(_pad_now.get(a, false))


## Oda değişiminde kapıdan geçerken basılı olan tuşlar (ör. E) yeni odada yetenek atmasın:
## kahraman doğduğunda basılı olan eylemler bırakılana kadar yok sayılır.
var _spawn_held := {}
var _spawn_checked := false

func _jp(a: String) -> bool:
	if not _spawn_checked:
		_spawn_checked = true
		for act in ["fire", "heavy", "skill_1", "skill_2", "skill_3", "dash", "parry", "interact"]:
			if InputMap.has_action(act) and Input.is_action_pressed(act):
				_spawn_held[act] = true
	if _spawn_held.has(a):
		if Input.is_action_pressed(a) or Input.is_action_just_pressed(a):
			return false
		_spawn_held.erase(a)
	if pad_dev < 0:
		return Input.is_action_just_pressed(a)
	return bool(_pad_now.get(a, false)) and not bool(_pad_prev.get(a, false))


## Yerde yatan oyuncuyu kaldır (co-op): canın bir kısmıyla geri gelir
func revive(frac: float) -> void:
	if not dead:
		return
	if remote:
		Net.send_hurt("revive", [frac])
		return
	dead = false
	state = "free"
	hp = max_hp * frac
	_invuln = 2.0
	_rise()
	Fx.flash_light(global_position + Vector3(0, 1.2, 0), Color(1.0, 0.9, 0.6), 8.0, 8.0, 0.5)
	Sfx.play("coin", -4.0, 0.0, 0, 0.6)


## 2. oyuncunun pelerini mor-turkuaz: iki kahraman ekranda ayırt edilsin
func tint_p2() -> void:
	if m_navy != null:
		m_navy.albedo_color = Color(0.35, 0.12, 0.45)
	if m_navy2 != null:
		m_navy2.albedo_color = Color(0.12, 0.4, 0.45)


# ---------------------------------------------------------------- ÇEVRİM İÇİ: uzaktaki oyuncunun kopyası
## remote: bu kahraman karşı bilgisayardaki oyuncudur; konumu ağdan gelir. Host'taki kopya hasar alırsa
## hasar karşı tarafa iletilir (orada asıl kahramana uygulanır).
var remote := false
var _net_pos := Vector3.ZERO
var _net_speed := 0.0


func net_apply(p: Array) -> void:
	_net_pos = Vector3(float(p[0]), 0, float(p[1]))
	if pivot != null:
		pivot.rotation.y = lerp_angle(pivot.rotation.y, float(p[2]), 0.6)
	max_hp = float(p[5])
	hp = float(p[4])
	_net_speed = float(p[7])
	var d := bool(p[3])
	if d and not dead:
		_die()
	elif not d and dead:
		dead = false
		state = "free"
		_rise()


func _remote_tick(delta: float) -> void:
	if _net_pos != Vector3.ZERO or global_position.length() < 0.01:
		global_position = global_position.lerp(_net_pos, minf(14.0 * delta, 1.0))
	if not dead:
		_animate(delta, _net_speed)
		_pose_weapon(delta)


func _physics_process(delta: float) -> void:
	if remote:
		_remote_tick(delta)
		return
	_poll_pad()
	if evo != "":
		Evo.tick(self, delta)
	if _cj:
		Conj.tick(self, delta)
	_ls_budget = minf(_ls_budget + max_hp * 0.03 * delta, max_hp * 0.03)
	_t += delta
	dash_cd -= delta
	_parry_cd -= delta
	_invuln -= delta
	_dash_if -= delta
	_combo_reset -= delta
	_crit_buff_t -= delta
	_dash_win -= delta
	_perfect_t -= delta
	_tick_perfect(delta)
	combo_pop = maxf(combo_pop - delta * 4.0, 0.0)
	if combo_t > 0.0:
		combo_t -= delta
		if combo_t <= 0.0:
			combo_count = 0
	heavy_cd = maxf(heavy_cd - delta, 0.0)
	_frenzy_t -= delta
	if _frenzy_t <= 0.0:
		_frenzy = 0
	if dash_charges < dash_max:
		_dash_refill -= delta
		if _dash_refill <= 0.0:
			dash_charges = dash_max   # son atılmadan tam süre sonra bütün haklar dolar
	for i in 3:
		skill_cd[i] = maxf(float(skill_cd[i]) - delta, 0.0)
	if _combo_reset <= 0.0 and state == "free":
		_combo_i = 0
	if dead:
		velocity = velocity.move_toward(Vector3.ZERO, 30.0 * delta)
		move_and_slide()
		return
	_heartbeat(delta)
	if chg_w > 0.0 and state != "attack":
		Charged.reset(self)      # darbe yedi ya da atıldı: yük boşa gitti
	if _hop_on and state != "attack":
		_hop_on = false
		_leap_h = 0.0
	# can yenileme: sadece savaş sırasında (odada düşman varken)
	if float(st["regen"]) > 0.0 and hp < max_hp and get_tree().get_node_count_in_group("enemies") > 0:
		_regen_acc += float(st["regen"]) * delta
		if _regen_acc >= 1.0:
			heal(floorf(_regen_acc))
			_regen_acc -= floorf(_regen_acc)

	_aim_lock_t -= delta
	_asp_dash_t -= delta
	_asp_leo_t -= delta
	if _asp_leo_t <= 0.0:
		_asp_leo = 0
	_update_aim()
	var move := Vector3.ZERO
	if not frozen and camera != null:
		var input := _mv()
		var b: Basis = camera.global_transform.basis
		var fwd := -b.z
		fwd.y = 0.0
		fwd = fwd.normalized()
		var right := b.x
		right.y = 0.0
		right = right.normalized()
		move = right * input.x - fwd * input.y
		if move.length() > 1.0:
			move = move.normalized()
		# Hades II gibi: atılma tuşunu basılı tutmaya devam edersen atılmadan sonra koşarsın
		sprinting = (_held("sprint") or _held("dash")) and move.length() > 0.1 and state == "free"
		_pad_skill_tick(delta)
		_read_actions(move)

	var spd_now := SPEED * ev_speed * (1.0 + float(st["move_speed"]) / 100.0) * (SPRINT_MULT if sprinting else 1.0)
	if _poison_t > 0.0 and not dead:
		_poison_t -= delta
		_poison_acc += _poison_dps * delta
		if _poison_acc >= 1.0:
			var pd := floorf(_poison_acc)
			_poison_acc -= pd
			hp = maxf(hp - pd, 1.0)
	if _slow_t > 0.0:
		_slow_t -= delta
		spd_now *= _slow_mult
	else:
		_slow_mult = 1.0
	match state:
		"attack":
			_tick_attack(delta, move)
		"finish":
			Finisher.tick(self, delta)
		"parry":
			_parry_t -= delta
			velocity = velocity.move_toward(Vector3.ZERO, 40.0 * delta)
			if _parry_t <= -PARRY_RECOVER:
				state = "free"
		"cast":
			_cast_t -= delta
			if _charge_t > 0.0:
				_charge_t -= delta
				velocity = aim * 26.0
				_charge_strike()
			else:
				velocity = velocity.move_toward(Vector3.ZERO, 40.0 * delta)
			if _cast_t <= 0.0:
				state = "free"
		_:
			if dash_t > 0.0:
				dash_t -= delta
				velocity = dash_dir * DASH_SPEED * (1.0 + float(st["dash_dist"]) / 100.0)
				if bool(st["dash_strike"]):
					_dash_strike()
			else:
				velocity = _steer(velocity, move * spd_now, delta)

	velocity.y = 0.0
	trail.emitting = dash_t > 0.0 or sprinting or _perfect_t > 0.0
	var _pv := Vector3.ZERO
	if _pull_t > 0.0 and dash_t <= 0.0:
		_pull_t -= delta
		_pv = _pull_vel
		velocity += _pv
	move_and_slide()
	velocity -= _pv
	var flat := Vector2(global_position.x, global_position.z)
	if flat.length() > bound_radius:
		flat = flat.normalized() * bound_radius
		global_position = Vector3(flat.x, 0.0, flat.y)
	global_position.y = 0.0

	var hv := Vector3(velocity.x, 0, velocity.z)
	var spd := hv.length()
	if state == "free" and dash_t <= 0.0 and spd > 0.3:
		_face(move if move.length() > 0.1 else hv, delta, 24.0)
	elif state != "free":
		_face(aim, delta)
	_animate(delta, spd if state == "free" and dash_t <= 0.0 else 0.0)
	pivot.position.y += _leap_h
	_pose_weapon(delta)
	if camera != null:
		camera.look_ahead = camera.look_ahead.lerp(aim * 1.2, 4.0 * delta)


## Merkür lütfu: atılırken içinden geçtiğin düşmanlara hasar
func _dash_strike() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead or _dash_hits.has(e):
			continue
		var d: Vector3 = e.global_position - global_position
		d.y = 0.0
		if d.length() < 1.2 + float(e.radius):
			_dash_hits.append(e)
			var res: Array = calc_damage(15.0)
			e.take_hit(float(res[0]), dash_dir, 3.0, false)
			Sfx.play("hit", -8.0, 0.1, 30)


## Günberi Hücumu: atılış yolundaki düşmanlara bir kez vurur ve onları savurur
func _charge_strike() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead or _charge_hits.has(e):
			continue
		var d: Vector3 = e.global_position - global_position
		d.y = 0.0
		if d.length() < 1.4 + float(e.radius):
			_charge_hits.append(e)
			var side := Vector3(-aim.z, 0, aim.x)
			var push := (aim + side * (1.0 if side.dot(d) > 0.0 else -1.0)).normalized()
			e.take_hit(_charge_dmg, push, 10.0, true)
			Sfx.play("heavyhit", -6.0, 0.08, 30)
			Fx.hitstop(0.05)


func _recovering() -> bool:
	return state == "attack" and _atk_t > (float(_atk["wind"]) + float(_atk["act"])) * _speed_k()


func _read_actions(move: Vector3) -> void:
	if _jp("dash") and dash_cd <= 0.0:
		# ANİMASYON İPTALİ: saldırının her anında (hazırlık, vuruş, toparlanma) atılma hakkı varsa atılınır
		if state == "free" or state == "attack" or (state == "parry" and _parry_t <= 0.0):
			_start_dash(move.normalized() if move.length() > 0.1 else aim)
			return
	if _jp("parry") and _parry_cd <= 0.0 and (state == "free" or _recovering()) and dash_t <= 0.0:
		state = "parry"
		_parry_t = PARRY_WINDOW * (1.0 + float(st["parry_window"]) / 100.0) * parry_mult
		_parry_cd = PARRY_COOLDOWN
		Sfx.play("switch", -14.0, 0.05, 0, 0.7)
		return
	for i in 3:
		if _pad_mode():
			break   # kontrolcü: yetenekler _pad_skill_tick'te (bas-bırak / basılı tut-hedefle)
		if i == 1 and interact_near and pad_dev < 0 and Input.is_physical_key_pressed(KEY_E):
			continue
		if _jp("skill_%d" % (i + 1)) and float(skill_cd[i]) <= 0.0 and dash_t <= 0.0:
			if state == "free" or _recovering():
				_use_skill(i)
				return
	if _jp("fire"):
		if state == "free" and counter_ready():
			_start_move("counter")
			return
		if state == "free" and _dash_win > 0.0:
			_start_move("dash_atk")
			return
		if state == "free" and dash_t <= 0.0:
			_start_attack(kit["combo"][_combo_i], "combo")
		elif state == "attack":
			_queued = "fire"
	# F kuralı (GDD §8): durak/kapı menzilinde klavye F'si yalnızca etkileşimdir (sağ/orta tık her zaman ağır)
	var f_blocked := interact_near and pad_dev < 0 and Input.is_physical_key_pressed(KEY_F)
	if _jp("heavy") and not f_blocked and (state == "free" or _recovering()) and Finisher.start(self):
		return
	if _jp("heavy") and not f_blocked and state == "attack" and heavy_cd > 0.0 and Finisher.target(self) != null:
		_queued = "heavy"   # bitirici bekleme süresini beklemez
		return
	if _jp("heavy") and heavy_cd <= 0.0 and not f_blocked:
		if state == "free" and _dash_win > 0.0:
			_start_move("dash_heavy")
		elif state == "free" and dash_t <= 0.0:
			if _combo_reset > 0.0 and _combo_i == 2:
				_start_move("combo_heavy")   # kombonun 2. vuruşu yeni bitti
			else:
				_start_attack(kit["heavy"], "heavy")
		elif state == "attack":
			_queued = "heavy"


func _cj_dash_end() -> void:
	Conj.on_dash_end(self)


## Karşı vuruş penceresi açık mı (başarılı parry'den sonra)
func counter_ready() -> bool:
	return _counter_until > 0.0 and Fx.unscaled_t <= _counter_until


## Ek hamleyi başlat (kit'te tanımlı: dash_atk, dash_heavy, combo_heavy, counter)
func _start_move(kind: String) -> void:
	if not kit.has(kind):
		return
	_start_attack(kit[kind], kind)


func _start_dash(dir: Vector3) -> void:
	if _cj:
		Conj.on_dash_start(self)
		get_tree().create_timer(DASH_TIME + 0.02).timeout.connect(_cj_dash_end)
	_asp_dash_t = DASH_TIME + 1.5
	state = "free"
	_queued = ""
	_dash_win = DASH_TIME + DASH_ATK_WINDOW
	if _hop_on:
		_hop_on = false
		_leap_h = 0.0
	dash_dir = dir
	dash_t = DASH_TIME
	dash_cd_full = DASH_COOLDOWN * maxf(1.0 - float(st["dash_cdr"]) / 100.0, 0.3) * float(st.get("dash_mult", 1.0))
	# hak kaldıysa sonraki atılma 0,3 sn sonra hazır; hepsi bitince tam süre beklenir
	dash_charges = maxi(dash_charges - 1, 0)
	_dash_refill = dash_cd_full
	dash_cd = 0.3 if dash_charges > 0 else dash_cd_full
	_dash_from = global_position
	if wb.has("ds_trail"):
		get_tree().create_timer(DASH_TIME + 0.02).timeout.connect(_dash_trail)
	if evo != "":
		Evo.on_dash(self)
	_invuln = maxf(_invuln, DASH_TIME + 0.08)
	_dash_if = DASH_TIME + 0.08
	last_dash_t = Time.get_ticks_msec() / 1000.0
	_dash_hits.clear()
	_dodge_marks = Perfect.threats(get_tree(), global_position)
	_since_dash = 0.0
	_perfect_done = false
	Sfx.play("dash", -10.0)


## Atıldığın yerdeki kızıl işaret pencere içinde vurduysa, alandan çıkmış olman da kusursuz kaçıştır
func _tick_perfect(delta: float) -> void:
	if _perfect_done:
		return
	_since_dash += delta
	if dead or _since_dash > Perfect.WINDOW + 0.02:
		_perfect_done = true
		_dodge_marks = []
	elif Perfect.fired(_dodge_marks, _since_dash):
		_on_perfect()


## KUSURSUZ KAÇIŞ: kısa ağır çekim, atılma hakkı geri gelir, sonraki saldırı güçlü
func _on_perfect() -> void:
	_perfect_done = true
	_dodge_marks = []
	_perfect_t = Perfect.PRIMED
	dash_charges = mini(dash_charges + 1, dash_max)
	if dash_charges >= dash_max:
		_dash_refill = 0.0
	dash_cd = minf(dash_cd, 0.2)
	_invuln = maxf(_invuln, 0.3)
	Fx.slowmo(0.3, 0.24, 0.18)
	load("res://scripts/juice.gd").zoom_punch(2.6, 0.3)
	Perfect.echo(self, _dash_from)
	Fx.flash_light(_dash_from + Vector3(0, 1.1, 0), Perfect.MOON, 3.5, 5.0, 0.3)
	Sfx.play("dash", -5.0, 0.0, 0, 0.55)
	Sfx.play("parry", -13.0, 0.03, 0, 1.9)
	perfect_dodge.emit()



# ---------------------------------------------------------------- dokunmatik nişan / atılma

var _aim_lock_t := 0.0
var _aim_lock_p := Vector3.ZERO


## Ekrandaki bir noktanın zemindeki karşılığı
func ground_point(screen_pos: Vector2) -> Vector3:
	if camera == null:
		return global_position
	var from: Vector3 = camera.project_ray_origin(screen_pos)
	var dir: Vector3 = camera.project_ray_normal(screen_pos)
	if absf(dir.y) < 0.001:
		return global_position
	var t := (1.0 - from.y) / dir.y
	var hit := from + dir * t
	return Vector3(hit.x, 0.0, hit.z)


## Bir noktaya kısa süre nişan kilitler; yakınında düşman varsa ona yapışır (nişan yardımı)
func touch_aim(p: Vector3, hold := 0.4) -> void:
	var best = null
	var bd := 2.0
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var d := Vector2(e.global_position.x - p.x, e.global_position.z - p.z).length()
		if d < bd:
			bd = d
			best = e
	if best != null:
		p = Vector3(best.global_position.x, 0.0, best.global_position.z)
	_aim_lock_p = p
	_aim_lock_t = hold
	_apply_lock()


func _apply_lock() -> void:
	aim_point = _aim_lock_p
	var d := _aim_lock_p - global_position
	d.y = 0.0
	if d.length() > 0.2:
		aim = d.normalized()


## Ekrana çift dokunma: o yöne atıl (saldırıyı yarıda keser)
func touch_dash(p: Vector3) -> void:
	if dead or frozen or dash_cd > 0.0 or dash_t > 0.0:
		return
	var d := p - global_position
	d.y = 0.0
	_start_dash(d.normalized() if d.length() > 0.2 else aim)


# ---------------------------------------------------------------- saldırı

func _speed_k() -> float:
	return 1.0 / (1.0 + (float(st["atk_speed"]) + (Conj.atk_speed_bonus(self) if _cj else 0.0)) / 100.0)


## Şu anki saldırı ağır ailesinden mi (ağır, atılma+ağır, kombo ağırı)
func _heavyish() -> bool:
	return _atk_kind in HEAVY_KINDS


func _start_attack(a: Dictionary, kind := "") -> void:
	if kind == "":
		kind = "heavy" if a == kit["heavy"] else "combo"
	var hv: bool = kind in HEAVY_KINDS
	if hv and heavy_cd_max > 0.0:
		heavy_cd = heavy_cd_max
	if kind == "dash_atk" or kind == "dash_heavy":
		dash_t = 0.0        # atılmayı hamleye çevir
		_dash_win = 0.0
	if kind == "counter":
		_counter_until = -1.0
	if _hop_on:
		_hop_on = false
		_leap_h = 0.0
	state = "attack"
	_atk = a
	_atk_kind = kind
	last_move = kind
	last_atk_kind = "heavy" if hv else "combo"
	last_combo_idx = _combo_i if kind == "combo" else -1
	_atk_t = 0.0
	_atk_hit = false
	_queued = ""
	Charged.reset(self)
	if hv:
		heavies += 1
	_hit_this_swing.clear()
	_soft_aim(float(a["wind"]) * _speed_k() + float(a["act"]) * _speed_k() + 0.05)
	pivot.rotation.y = atan2(-aim.x, -aim.z)
	# savurma sesi (boşa savurmada duyulan tek ses budur)
	if not bool(kit.get("ranged", false)):
		Sfx.play("swing", -9.0 if not hv else -6.0, 0.08, 0, _swing_pitch() * (0.85 if hv else 1.0))
	match kind:
		"dash_atk":
			Sfx.play("dash", -7.0, 0.05, 0, 1.6)
		"counter":
			Sfx.play("parry", -12.0, 0.05, 0, 1.5)
		"combo_heavy", "dash_heavy":
			Sfx.play("swing", -5.0, 0.05, 0, _swing_pitch() * 0.7)


## YUMUŞAK OTOMATİK NİŞAN (Ayarlar'dan kapatılabilir): bakış yönünün ±40° konisi ve ~4,5 m içinde düşman varsa
## saldırı/yetenek o düşmana döner (açı ve mesafeye göre en uygunu). Fare, kontrolcü ve dokunmatikte aynı.
func _soft_aim(hold: float) -> void:
	if not GameData.auto_aim:
		return
	var base := aim
	base.y = 0.0
	if base.length() < 0.1:
		return
	base = base.normalized()
	var best = null
	var bs := 99.0
	var cone := deg_to_rad(AUTO_AIM_CONE)
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead:
			continue
		var to: Vector3 = e.global_position - global_position
		to.y = 0.0
		var dist := to.length()
		if dist < 0.05 or dist > AUTO_AIM_RANGE + float(e.radius):
			continue
		var ang := base.angle_to(to / dist)
		if ang > cone:
			continue
		var sc := ang * 2.0 + dist * 0.25
		if sc < bs:
			bs = sc
			best = e
	if best == null:
		return
	_aim_lock_p = Vector3(best.global_position.x, 0.0, best.global_position.z)
	_aim_lock_t = maxf(_aim_lock_t, hold)
	_apply_lock()


## HEDEFE UZANMA: yakın dövüşte önündeki düşman menzilin az dışındaysa adım ona yetişecek kadar uzar,
## dibindeyse kısalır (içinden geçmez). Otomatik nişan kapalıysa eski sabit adım.
func _lunge(step: float, left: float) -> float:
	if step <= 0.0 or not GameData.auto_aim or bool(kit.get("ranged", false)) or _atk.has("hop"):
		return step
	var best := 99.0
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead:
			continue
		var to: Vector3 = e.global_position - global_position
		to.y = 0.0
		var dist := to.length()
		if dist > 0.05 and aim.angle_to(to / dist) < 0.45:
			best = minf(best, dist - float(e.radius))
	var gap := best - float(_atk["range"]) * 0.6
	if gap > 2.2:
		return step
	return clampf(gap / maxf(left - _atk_t, 0.05), step * 0.35, step + 7.0)


func _tick_attack(delta: float, move: Vector3) -> void:
	_atk_t += delta
	var k := _speed_k()
	var wind := float(_atk["wind"]) * k
	var act := float(_atk["act"]) * k
	var rec := float(_atk["rec"]) * k
	if Charged.tick(self, delta, move, wind):
		return
	if _atk.has("hop"):
		# sıçrayıp yere vuruş: hazırlık + vuruş boyunca havada, vuruş anında yere iner
		var tot := maxf(wind + act * 0.5, 0.01)
		_hop_on = true
		_leap_h = sin(clampf(_atk_t / tot, 0.0, 1.0) * PI) * float(_atk["hop"]) if _atk_t < tot else 0.0
	if _atk_t < wind + act:
		velocity = aim * _lunge(float(_atk["step"]), wind + act)
	else:
		# yay: ok atarken ayaklar yere basar (koşarken ateş edilemez); yakın dövüş silahları %25 hızla kayabilir
		var mv := 0.0 if bool(kit.get("ranged", false)) else 0.25
		velocity = velocity.move_toward(move * SPEED * mv, 40.0 * delta)
	if not _atk_hit and _atk_t >= wind:
		_atk_hit = true
		_do_hit()
	if _atk_t >= wind + act + rec * 0.45 and _queued != "":
		var q := _queued
		_queued = ""
		if q == "heavy" and Finisher.start(self):
			return
		if q == "heavy" and heavy_cd > 0.0:
			return   # bitirici için sıraya girmişti, düşman kalktı
		if q == "heavy" and _atk_kind == "combo" and last_combo_idx == 1:
			_start_move("combo_heavy")   # 2. vuruştan sonra sağ tık: kombo ağırı
			return
		_advance_combo()
		if q == "heavy":
			_start_attack(kit["heavy"], "heavy")
		else:
			_start_attack(kit["combo"][_combo_i], "combo")
		return
	if _atk_t >= wind + act + rec:
		state = "free"
		_advance_combo()
		_combo_reset = 0.45


func _advance_combo() -> void:
	if _atk_kind != "combo":
		_combo_i = 0
	else:
		_combo_i = (_combo_i + 1) % 3


## Hasar hesabı: temel × hasar bonusları × kritik. Dönüş: [hasar, kritik mi]
func calc_damage(base: float, kind_bonus := 0.0, extra_mult := 1.0) -> Array:
	var m := (1.0 + (float(st["damage"]) + kind_bonus) / 100.0) * extra_mult
	if _cj:
		m *= Conj.dmg_mult(self)
	if bool(st["death_door"]) and hp < max_hp * 0.3:
		m += 0.3
	if bool(st["warrior"]) and hp > max_hp * 0.8:
		m += 0.1
	if bool(st["rage"]) and hp < max_hp * 0.5:
		m += 0.4
	if _empowered:
		m *= 2.0
		_empowered = false
	var crit: bool = _crit_force or _crit_buff_t > 0.0 or randf() * 100.0 < 5.0 + float(st["crit_chance"]) + (Conj.crit_bonus(self) if _cj else 0.0)
	_cj_crit = crit
	if crit:
		m *= 1.5 + float(st["crit_dmg"]) / 100.0
	if _first_strike and bool(st["first_strike"]):
		m *= 3.0
		_first_strike = false
	return [base * m, crit]


func _do_hit() -> void:
	var rng := float(_atk["range"]) * (1.0 + float(st["reach"]) / 100.0)
	var half_arc := deg_to_rad(float(_atk["arc"])) * 0.5
	var finisher: bool = bool(_atk.get("finisher", false))
	var heavy: bool = _heavyish()
	var kind := _atk_kind
	var bonus := 0.0
	if heavy:
		bonus = float(st["heavy_dmg"])
	elif finisher:
		bonus = float(st["finisher_dmg"])
	else:
		bonus = float(st["combo_dmg"])
	var xm := _attack_mult(heavy) * chg_pow
	if chg_pow > 1.0:
		rng *= 1.15
	_crit_force = kind == "counter"   # karşı vuruş her zaman kritik
	if heavy and wb.has("hv_pull"):
		_heavy_pull()
	if heavy and wb.has("hv_shock"):
		_heavy_shock(bonus)
	swung.emit(aim, 14.0 if bool(kit.get("ranged", false)) else rng, 0.2 if bool(kit.get("ranged", false)) else half_arc)
	if bool(kit.get("ranged", false)):
		_fire_arrows(bonus, finisher, heavy, xm)
		Charged.land(self, 0, rng)
		_crit_force = false
		_move_fx(kind, rng)
		return
	var fx_node := SlashFx.make(float(_atk["a0"]), float(_atk["a1"]), 0.45, rng, _slash_col())
	get_parent().add_child(fx_node)
	fx_node.global_transform = Transform3D(pivot.global_transform.basis, global_position + Vector3(0, 1.05, 0))
	Net.send_slash(float(_atk["a0"]), float(_atk["a1"]), rng, _slash_col(), fx_node.global_transform)
	_move_fx(kind, rng)
	# element izi: kılıç yayının ucunda elementin parçacıkları
	if GameData.hero_el != "":
		var fwd: Vector3 = -pivot.global_transform.basis.z
		load("res://scripts/juice.gd").element_burst(get_parent(), global_position + Vector3(0, 1.0, 0) + fwd * rng * 0.7, fwd, GameData.hero_el, 6 + 3 * mini(GameData.hero_el_n, 3) + (6 if heavy else 0))
	# geri itme (GDD §7.3): bitirici ve ağır ailesi biraz daha çok iter; mesafe tavanı enemy.gd KNOCK_MAX
	var kbm := 1.0
	if heavy:
		kbm = 1.2
	elif finisher:
		kbm = 1.15
	var hits := 0
	var any_crit := false
	_cj_fin = finisher
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead or _hit_this_swing.has(e):
			continue
		var to: Vector3 = e.global_position - global_position
		to.y = 0.0
		var dist := to.length()
		if dist > rng + float(e.radius):
			continue
		if dist > 0.3 and aim.angle_to(to / dist) > half_arc:
			continue
		_hit_this_swing.append(e)
		var dir := to.normalized() if dist > 0.1 else aim
		var res: Array = calc_damage(float(_atk["dmg"]), bonus, xm * _exec_mult(e, heavy) * (Evo.reach_mult(self, dist, rng) if evo != "" else 1.0))
		var dmg: float = res[0]
		if bool(res[1]):
			any_crit = true
		e.take_hit(dmg, dir, float(_atk["kb"]) * kbm, finisher, bool(res[1]))
		if finisher:
			# bitirici kıvılcımı: büyük kıvılcım demeti vuruş noktasında
			Fx.sparks(e.global_position + Vector3(0, 1.1, 0) - dir * 0.3, -dir, true)
		if bool(st["burn"]) and not e.dead and e.has_method("apply_burn"):
			e.apply_burn(5.0 * (1.0 + float(st["damage"]) / 100.0), 3.0)
		Poise.hit(e, Poise.power(kind, _atk, heavy, finisher, _perfect_swing) * chg_pow)
		_on_dealt(dmg, e)
		_after_hit(dmg, e, heavy)
		hits += 1
	_crit_force = false
	_cj_fin = false
	if evo != "":
		Evo.on_strike(self, finisher, heavy, kind, bonus, xm, rng, half_arc)
	if finisher and not heavy and kind == "combo" and wb.has("atk_wave"):
		_finisher_wave(bonus)
	if hits > 0:
		_hit_weight(kind, heavy, finisher, any_crit)
		if _perfect_swing:
			Fx.hitstop(0.16)
			Fx.shake_dir(0.45, aim)
			Sfx.play("finisher", -6.0, 0.04, 0, _swing_pitch() * 1.2)
		_impact_sound(finisher or any_crit)
	Charged.land(self, hits, rng)
	if hits > 0:
		if any_crit:
			Sfx.play("crit", -9.0, 0.05, 40)


## VURUŞ AĞIRLIĞI: hitstop, sarsıntı, kamera yakınlaşması ve vurgu sesi hamleye göre artar
func _hit_weight(kind: String, heavy: bool, finisher: bool, crit: bool) -> void:
	var J = load("res://scripts/juice.gd")
	if kind == "combo_heavy":
		Fx.hitstop(0.17)
		Fx.shake_dir(0.55, aim)
		J.zoom_punch(3.6, 0.32)
		Sfx.play("finisher", -4.0, 0.04, 0, _swing_pitch() * 0.85)
	elif heavy:
		Fx.hitstop(0.15)
		Fx.shake_dir(0.5, aim)
		J.zoom_punch(3.0, 0.3)
		Sfx.play("finisher", -5.0, 0.04, 0, _swing_pitch() * 0.95)
	elif finisher:
		Fx.hitstop(0.13)
		Fx.shake_dir(0.42, aim)
		J.zoom_punch(2.4, 0.24)
		Sfx.play("finisher", -7.0, 0.05, 0, _swing_pitch() * 1.1)
	elif crit:
		Fx.hitstop(0.11)
		Fx.shake_dir(0.34, aim)
	elif last_combo_idx == 1:
		Fx.hitstop(0.08)       # kombo tırmanır: 1. < 2. < bitirici
		Fx.shake_dir(0.28, aim)
	else:
		Fx.hitstop(0.06)
		Fx.shake_dir(0.22, aim)


## Ek hamlelerin kendi görsel izleri
func _move_fx(kind: String, rng: float) -> void:
	var J = load("res://scripts/juice.gd")
	var base := global_position + Vector3(0, 1.05, 0)
	match kind:
		"dash_atk":
			# ileri hamle izi: parlak, beyaza çalan ikinci yay
			if not bool(kit.get("ranged", false)):
				var tr2 := SlashFx.make(float(_atk["a0"]), float(_atk["a1"]), 0.2, rng * 1.08, _slash_col().lerp(Color.WHITE, 0.55), 0.3)
				get_parent().add_child(tr2)
				tr2.global_transform = Transform3D(pivot.global_transform.basis, base + Vector3(0, 0.08, 0))
			Fx.flash_light(base + aim * 1.2, _slash_col().lerp(Color.WHITE, 0.4), 5.0, 5.0, 0.15)
		"dash_heavy":
			J.ring_wave(get_parent(), global_position + Vector3(0, 0.3, 0), _col.lerp(Color.WHITE, 0.35), maxf(rng, 3.0), 0.35)
			Fx.flash_light(base, _col, 6.0, 7.0, 0.2)
			Fx.shake(0.3)
		"combo_heavy":
			J.ring_wave(get_parent(), global_position + Vector3(0, 0.3, 0), _slash_col(), maxf(rng * 1.2, 3.5), 0.45)
			J.ring_wave(get_parent(), global_position + Vector3(0, 0.6, 0), _col.lerp(Color.WHITE, 0.5), maxf(rng * 0.8, 2.5), 0.3)
			Fx.flash_light(base, _slash_col(), 6.0, 9.0, 0.25)
		"counter":
			if not bool(kit.get("ranged", false)):
				var tr3 := SlashFx.make(float(_atk["a0"]), float(_atk["a1"]), 0.3, rng * 1.1, Color(1.0, 0.9, 0.5), 0.32)
				get_parent().add_child(tr3)
				tr3.global_transform = Transform3D(pivot.global_transform.basis, base + Vector3(0, 0.05, 0))
			Fx.flash_light(base + aim * 0.8, Color(1.0, 0.9, 0.55), 7.0, 6.0, 0.2)
	if _atk.has("hop"):
		# yere çakılma: iniş halkası
		J.ring_wave(get_parent(), global_position + Vector3(0, 0.15, 0), _col.lerp(Color.WHITE, 0.25), rng, 0.3)
		Fx.shake(0.35)


## Silaha göre savurma sesi perdesi
func _swing_pitch() -> float:
	match weapon_id:
		"MOON SCYTHE":
			return 0.8
		"SUN MACE":
			return 0.62
		"COMET SPEAR":
			return 1.2
		"METEOR CHAIN":
			return 1.3
	return 1.0


## Silaha göre isabet sesi: gerçek darbe + gövdeye oturan tok ses
func _impact_sound(big: bool) -> void:
	match weapon_id:
		"MOON SCYTHE":
			Sfx.play("cut", -3.0, 0.08, 0, 0.78)
			Sfx.play("hit", -6.0, 0.1, 0, 0.9)
		"SUN MACE":
			Sfx.play("crush", -2.0, 0.08, 0, 0.9)
			Sfx.play("heavyhit", -3.0, 0.08, 0, 0.85)
		"COMET SPEAR":
			Sfx.play("stab", -1.0, 0.1, 0, 1.0)
			Sfx.play("cut", -9.0, 0.1, 0, 1.35)
			Sfx.play("hit", -7.0, 0.1, 0, 1.15)
		"METEOR CHAIN":
			Sfx.play("crush", -5.0, 0.1, 0, 1.3)
			Sfx.play("hit", -4.0, 0.1, 0, 1.1)
		_:
			Sfx.play("cut", -3.0, 0.08, 0)
			Sfx.play("hit", -6.0, 0.1, 0)
	# silahın kendi tınısı (prosedürel katman): kılıç metalik, tırpan hışırtı, gürz tok, mızrak delici, zincir şıngırtı
	var wkey: String = {"MOON SCYTHE": "w_scythe", "SUN MACE": "w_mace", "COMET SPEAR": "w_spear", "METEOR CHAIN": "w_chain"}.get(weapon_id, "w_sword")
	Sfx.play(wkey, -8.0 if not big else -5.0, 0.07, 0)
	if big:
		Sfx.play("heavyhit", -4.0, 0.06, 0, 0.8)


## Yay: okları fırlat (yelpaze halinde birden fazla olabilir)
func _fire_arrows(bonus: float, finisher: bool, heavy: bool, xm := 1.0) -> void:
	if heavy and wb.has("hv_rain"):
		# GÖK AVI: ağır atış nişan noktasına ok yağdırır
		var sf = Skills.Starfall.new()
		sf.radius = 2.6
		sf.count = 9
		sf.dmg = float(calc_damage(float(_atk["dmg"]) * 0.55, bonus, xm)[0])
		sf.delay = 0.45
		sf.star_r = 0.08
		sf.col = _col
		var off := aim_point - global_position
		off.y = 0.0
		if off.length() > 11.0:
			off = off.normalized() * 11.0
		sf.position = global_position + off
		get_parent().add_child(sf)
		Sfx.play("bowshot", -2.0, 0.1, 0, 0.6)
		return
	var n := int(_atk.get("arrows", 1))
	var spread := float(_atk.get("spread", 0.0))
	var dmg_k := 1.0
	if not heavy and wb.has("atk_multishot"):
		n *= 3
		spread = maxf(spread, 9.0)
		dmg_k = 0.45
	for i in n:
		var ang := deg_to_rad(spread * (float(i) - float(n - 1) * 0.5))
		var d := aim.rotated(Vector3.UP, ang)
		var res: Array = calc_damage(float(_atk["dmg"]) * dmg_k * (2.5 if heavy and wb.has("hv_star") else 1.0), bonus, xm)
		var ar = Skills.Arrow.new()
		ar.dir = d
		ar.dmg = float(res[0])
		ar.crit = bool(res[1])
		ar.speed = float(_atk.get("speed", 34.0))
		ar.range_m = float(_atk.get("range", 15.0)) * (1.0 + float(st["reach"]) / 100.0)
		ar.pierce = int(_atk.get("pierce", 0))
		ar.kb = float(_atk["kb"])
		ar.heavy = heavy
		ar.poise = Poise.power(_atk_kind, _atk, heavy, finisher, _perfect_swing) * chg_pow / float(n)
		ar.col = _col
		if heavy and wb.has("hv_star"):
			ar.pierce = 99
			ar.explode_r = 2.4
			ar.big = true
		if bool(_atk.get("big", false)) or chg_pow > 1.0:
			ar.big = true
		if not heavy and wb.has("atk_ricochet"):
			ar.bounces = 1
		ar.owner_node = self
		ar.position = global_position + Vector3(0, 1.15, 0) + d * 0.7
		get_parent().add_child(ar)
	Sfx.play("bowshot", -6.0 if not heavy else -2.0, 0.1, 0, 1.0 if not heavy else 0.75)
	Sfx.play("w_bow", -10.0 if not heavy else -6.0, 0.08, 0, 1.0 if not heavy else 0.8)
	Fx.shake(0.12 if not (finisher or heavy) else 0.25)


## Okların düşmana değmesi (can çalma, yanma vb. lütuf/yıldız etkileri)
func arrow_mult(e) -> float:
	return Evo.arrow_mult(self, e) if evo != "" else 1.0


func on_ranged_hit(dmg: float, e) -> void:
	if bool(st["burn"]) and not e.dead and e.has_method("apply_burn"):
		e.apply_burn(5.0 * (1.0 + float(st["damage"]) / 100.0), 3.0)
	_on_dealt(dmg, e)
	_after_hit(dmg, e, false)


## Verilen hasarın yan etkileri: can çalma, şifacı eller, hasat
func _on_dealt(dmg: float, e) -> void:
	# dokunulmaz hedeflerden (gömülü köstebek, kalkan, kükreyen boss) can çalınmaz: gerçekten verilen hasar kullanılır
	if e.get("last_dealt") != null:
		dmg = float(e.last_dealt)
	if dmg > 0.0:
		_bump_combo()
	if _cj:
		var c := _cj_crit
		_cj_crit = false
		Conj.on_dealt(self, dmg, e, c, _cj_fin)
	if float(st["lifesteal"]) > 0.0 and dmg > 0.0:
		# can çalma tavanı: saniyede en fazla canın %3'ü (çok vuruşlu saldırılarla ölümsüz olmayı önler)
		var gain := minf(dmg * float(st["lifesteal"]) / 100.0 * (Conj.ls_mult(self) if _cj else 1.0), _ls_budget)
		if gain > 0.0:
			_ls_budget -= gain
			heal(gain)
	if e.dead:
		_kills += 1
		if _asp("leo") > 0.0:
			_asp_leo = mini(_asp_leo + 1, 3)
			_asp_leo_t = 4.0
		if bool(st["healer"]):
			heal(3.0)
		if bool(st["harvest"]) and _kills % 10 == 0:
			heal(max_hp * 0.1)


## KOMBO SAYACI: 1,5 sn içinde gelen her isabet sayacı artırır; 3'ten sonra her isabette perdesi
## hafifçe yükselen bir tık sesi (tavanlı). Hasar alınca sıfırlanır.
func _bump_combo() -> void:
	combo_count = combo_count + 1 if combo_t > 0.0 else 1
	combo_t = COMBO_WINDOW
	combo_pop = 1.0
	if combo_count >= 3:
		Sfx.play("combo_tick", -17.0, 0.0, 30, 1.0 + 0.05 * float(mini(combo_count - 3, 16)))


## Düşük can (%25 ve altı): hafif kalp atışı sesi (görsel kenar/bulanıklık yok)
func _heartbeat(delta: float) -> void:
	if hp > 0.0 and hp <= max_hp * 0.25:
		_hb_t -= delta
		if _hb_t <= 0.0:
			_hb_t = 0.95
			Sfx.play("heartbeat", -13.0, 0.0, 300)
	else:
		_hb_t = 0.0


# ---------------------------------------------------------------- yetenekler

# ---------------------------------------------------------------- kontrolcüde yetenek hedefleme (GDD §8.1)
## Kısa bas-bırak: en yakın düşmana atılır. Basılı tut: yerde halka çıkar, sağ çubukla istenen yere
## götürülür (çubuğu ne kadar yatırırsan o kadar uzak, en çok SK_AIM_MAX m), bırakınca oraya atılır.
const SK_TAP := 0.18
const SK_AIM_MAX := 10.0
var _sk_hold := -1
var _sk_hold_t := 0.0
var _sk_point := Vector3.ZERO
var _sk_ring: MeshInstance3D = null
var _sk_manual := false


func _pad_mode() -> bool:
	return pad_dev >= 0 or GameData.input_mode == "pad"


func _pad_skill_tick(delta: float) -> void:
	if not _pad_mode():
		_sk_cancel()
		return
	if _sk_hold < 0:
		for i in 3:
			if _jp("skill_%d" % (i + 1)):
				_sk_hold = i
				_sk_hold_t = 0.0
				_sk_point = _nearest_point()
				break
		return
	var act := "skill_%d" % (_sk_hold + 1)
	if _held(act):
		_sk_hold_t += delta
		if _sk_hold_t >= SK_TAP:
			var adev := pad_dev if pad_dev >= 0 else GameData.p1_pad
			var rs := Vector2(Input.get_joy_axis(adev, JOY_AXIS_RIGHT_X), Input.get_joy_axis(adev, JOY_AXIS_RIGHT_Y))
			if rs.length() > 0.25 and camera != null:
				var b: Basis = camera.global_transform.basis
				var fwd := -b.z
				fwd.y = 0.0
				var right := b.x
				right.y = 0.0
				var dir := (right.normalized() * rs.x - fwd.normalized() * rs.y).normalized()
				_sk_point = global_position + dir * SK_AIM_MAX * minf(rs.length(), 1.0)
				_sk_point.y = 0.0
			_show_ring(_sk_point)
		return
	# bırakıldı: kısa basışta en yakın düşman, uzun basışta halkanın yeri
	var i := _sk_hold
	var manual := _sk_hold_t >= SK_TAP
	var p := _sk_point if manual else _nearest_point()
	_sk_cancel()
	if dead or frozen or float(skill_cd[i]) > 0.0 or dash_t > 0.0:
		return
	if state == "free" or _recovering():
		_aim_lock_p = p
		_aim_lock_t = 0.3
		_apply_lock()
		_sk_manual = manual
		_use_skill(i)
		_sk_manual = false


func _nearest_point() -> Vector3:
	var best = null
	var bd := 14.0
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var d: float = e.global_position.distance_to(global_position)
		if d < bd:
			bd = d
			best = e
	if best != null:
		return Vector3(best.global_position.x, 0.0, best.global_position.z)
	var p := global_position + aim * 5.0
	p.y = 0.0
	return p


func _show_ring(p: Vector3) -> void:
	if _sk_ring == null or not is_instance_valid(_sk_ring):
		_sk_ring = MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 1.25
		tm.outer_radius = 1.45
		tm.rings = 48
		tm.ring_segments = 6
		_sk_ring.mesh = tm
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.albedo_color = Color(1.0, 0.85, 0.45, 0.85)
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.no_depth_test = true
		_sk_ring.material_override = m
		_sk_ring.scale = Vector3(1.0, 0.15, 1.0)
		_sk_ring.top_level = true
		add_child(_sk_ring)
	_sk_ring.visible = true
	_sk_ring.global_position = p + Vector3(0, 0.12, 0)
	aim_point = p
	var d := p - global_position
	d.y = 0.0
	if d.length() > 0.2:
		aim = d.normalized()


func _sk_cancel() -> void:
	_sk_hold = -1
	_sk_hold_t = 0.0
	if _sk_ring != null and is_instance_valid(_sk_ring):
		_sk_ring.visible = false


func _use_skill(i: int) -> void:
	var sk: Dictionary = kit["skills"][i]
	if wb.has("sk_big"):
		sk = sk.duplicate()
		for key in ["radius", "width"]:
			if sk.has(key):
				sk[key] = float(sk[key]) * 1.4
		if sk.has("count"):
			sk["count"] = int(sk["count"]) + 3
	if _cj and not _echoing and Conj.on_skill(self):
		# Umut ve Sınır: art arda üçüncü yetenek büyür
		sk = sk.duplicate()
		for key in ["radius", "width"]:
			if sk.has(key):
				sk[key] = float(sk[key]) * float(Conj.K["hope_big"])
	if not _echoing:
		last_atk_kind = "skill"
		skill_cd[i] = SKILL_CD[i] * (1.0 - clampf(float(st.get("sk_cdr", 0.0)), 0.0, 60.0) / 100.0)
		if wb.has("sk_empower"):
			_emp_hits = 3
		if wb.has("sk_echo") and String(sk["type"]) in ECHO_TYPES:
			get_tree().create_timer(0.45).timeout.connect(_echo_skill.bind(i))
	_queued = ""
	if not _echoing and not _sk_manual:
		_soft_aim(0.05)   # kontrolcüde elle seçilen nokta otomatik nişanla değişmez
	pivot.rotation.y = atan2(-aim.x, -aim.z)
	var thrown := float(st["thrown_dmg"]) if String(sk["type"]) == "wave" else 0.0
	var sk_mult := (0.5 if _echoing else 1.0) * (1.25 if wb.has("sk_big") else 1.0)
	var dres: Array = calc_damage(float(sk.get("dmg", 0.0)), thrown + float(st["skill_dmg"]), sk_mult)
	var dmg: float = dres[0]
	var off := aim_point - global_position
	off.y = 0.0
	var max_r := float(sk.get("max_range", 8.0))
	if off.length() > max_r:
		off = off.normalized() * max_r
	var target := global_position + off
	state = "cast"
	_cast_t = 0.25
	match String(sk["type"]):
		"starfall":
			var sf = Skills.Starfall.new()
			sf.radius = float(sk["radius"])
			sf.count = int(sk["count"])
			sf.dmg = dmg
			sf.delay = float(sk["delay"])
			sf.star_r = float(sk["star_r"])
			sf.col = _col
			sf.position = target
			get_parent().add_child(sf)
		"wave":
			var w = Skills.LightWave.new()
			w.dir = aim
			w.dmg = dmg
			w.speed = float(sk["speed"])
			w.max_dist = float(sk["range"])
			w.width = float(sk["width"])
			w.col = _col
			w.position = global_position + Vector3(0, 1.0, 0) + aim * 0.8
			get_parent().add_child(w)
			_cast_t = 0.2
		"path":
			var start := global_position
			var dest := start + aim * float(sk["dist"])
			var fl := Vector2(dest.x, dest.z)
			if fl.length() > bound_radius:
				fl = fl.normalized() * bound_radius
				dest = Vector3(fl.x, 0.0, fl.y)
			var pts: Array = []
			for k in 5:
				pts.append(start.lerp(dest, float(k) / 4.0))
			var cp = Skills.ConstellationPath.new()
			cp.points = pts
			cp.dmg = dmg
			cp.delay = float(sk["delay"])
			get_parent().add_child(cp)
			Fx.flash_light(start + Vector3(0, 1, 0), _col, 4.0, 5.0, 0.2)
			global_position = dest
			velocity = Vector3.ZERO
			_invuln = maxf(_invuln, 0.35)
			_cast_t = 0.15
			Sfx.play("dash", -6.0, 0.0, 0, 2.2)
		"burst_self":
			var b = Skills.Burst.new()
			b.radius = float(sk["radius"])
			b.dmg = dmg
			b.kb = float(sk["kb"])
			b.stun = float(sk["stun"])
			b.col = _col
			b.position = global_position
			get_parent().add_child(b)
		"burst_aim":
			var b2 = Skills.Burst.new()
			b2.radius = float(sk["radius"])
			b2.dmg = dmg
			b2.kb = 0.0
			b2.stun = float(sk["stun"])
			b2.pull = bool(sk["pull"])
			b2.delay = float(sk["delay"])
			b2.col = _col
			b2.position = target
			get_parent().add_child(b2)
		"leap":
			# hedefe zıpla, yere çakıl
			_invuln = maxf(_invuln, 0.5)
			_cast_t = 0.45
			_leap_from = global_position
			_leap_to = target
			var tw := create_tween()
			tw.tween_method(_leap_step, 0.0, 1.0, 0.4)
			var bl = Skills.Burst.new()
			bl.radius = float(sk["radius"])
			bl.dmg = dmg
			bl.kb = 12.0
			bl.stun = 0.4
			bl.delay = 0.4
			bl.col = _col
			bl.position = target
			get_parent().add_child(bl)
		"aura":
			var au = Skills.Aura.new()
			au.target = self
			au.radius = float(sk["radius"])
			au.dmg = dmg
			au.tick = float(sk["tick"])
			au.duration = float(sk["duration"])
			au.col = _col
			get_parent().add_child(au)
			_cast_t = 0.15
		"boomerang":
			var bm = Skills.Boomerang.new()
			bm.dir = aim
			bm.owner_node = self
			bm.dmg = dmg
			bm.range_m = float(sk["range"])
			bm.col = _col
			bm.position = global_position + Vector3(0, 1.0, 0) + aim * 0.8
			get_parent().add_child(bm)
			_cast_t = 0.2
		"vortex":
			var vx = Skills.Vortex.new()
			vx.radius = float(sk["radius"])
			vx.dmg = dmg
			vx.duration = float(sk["duration"])
			vx.col = _col
			vx.position = target
			get_parent().add_child(vx)
		"eclipse":
			# çevredekiler sersemler, birkaç saniye boyunca her vuruş kritik
			var be = Skills.Burst.new()
			be.radius = float(sk["radius"])
			be.dmg = dmg
			be.kb = 0.0
			be.stun = float(sk["stun"])
			be.col = Color(0.55, 0.4, 0.95)
			be.position = global_position
			get_parent().add_child(be)
			_crit_buff_t = float(sk["buff"])
			var halo = Skills.Aura.new()
			halo.target = self
			halo.radius = 1.3
			halo.dmg = 0.0
			halo.duration = float(sk["buff"])
			halo.col = Color(0.55, 0.4, 0.95)
			get_parent().add_child(halo)
		"cone":
			var fc = Skills.FlameCone.new()
			fc.dir = aim
			fc.dmg = dmg
			fc.reach = float(sk["reach"])
			fc.position = global_position + Vector3(0, 0.9, 0) + aim * 0.5
			get_parent().add_child(fc)
			_cast_t = 0.3
		"charge":
			_charge_t = float(sk["dist"]) / 26.0
			_charge_dmg = dmg
			_charge_hits.clear()
			_cast_t = _charge_t + 0.1
			_invuln = maxf(_invuln, _cast_t + 0.1)
			trail.emitting = true
			Sfx.play("dash", -4.0, 0.0, 0, 0.8)
		"line":
			var ls = Skills.LineStrike.new()
			ls.dir = aim
			ls.dmg = dmg
			ls.count = int(sk["count"])
			ls.bounds = bound_radius
			ls.col = _col
			ls.position = global_position
			get_parent().add_child(ls)
		"hook":
			var hk = Skills.Hook.new()
			hk.dir = aim
			hk.owner_node = self
			hk.dmg = dmg
			hk.range_m = float(sk["range"])
			hk.col = _col
			hk.position = global_position + Vector3(0, 1.0, 0) + aim * 0.6
			get_parent().add_child(hk)
			_cast_t = 0.2
		"disengage":
			# Kentaur Sıçrayışı: nişanın tersine sıçra, bıraktığın yerde patlama
			var start2 := global_position
			var back := start2 - aim * float(sk["dist"])
			var fl2 := Vector2(back.x, back.z)
			if fl2.length() > bound_radius:
				fl2 = fl2.normalized() * bound_radius
				back = Vector3(fl2.x, 0.0, fl2.y)
			var bd = Skills.Burst.new()
			bd.radius = float(sk["radius"])
			bd.dmg = dmg
			bd.kb = 8.0
			bd.stun = float(sk["stun"])
			bd.delay = 0.05
			bd.col = _col
			bd.position = start2
			get_parent().add_child(bd)
			_invuln = maxf(_invuln, 0.45)
			_cast_t = 0.35
			_leap_from = start2
			_leap_to = back
			var tw2 := create_tween()
			tw2.tween_method(_leap_step, 0.0, 1.0, 0.32)
			Sfx.play("dash", -4.0, 0.0, 0, 1.3)
		"orbit":
			var ob = Skills.Orbit.new()
			ob.target = self
			ob.radius = float(sk["radius"])
			ob.dmg = dmg
			ob.duration = float(sk["duration"])
			ob.count = int(sk["count"])
			ob.col = _col
			get_parent().add_child(ob)
			_cast_t = 0.15


func _leap_step(k: float) -> void:
	global_position = _leap_from.lerp(_leap_to, k)
	_leap_h = sin(k * PI) * 2.2
	if k >= 1.0:
		_leap_h = 0.0


# ---------------------------------------------------------------- silah duruşu

var lowered := false   # Adım 20 düzeltme: gizli finalde bırakma anı; silah indirilir (ucu yere)
var _low_k := 0.0


func _idle_pose(w: float) -> void:
	_low_k = move_toward(_low_k, 1.0 if lowered else 0.0, 0.03)
	blade_pivot.rotation.y = lerp_angle(blade_pivot.rotation.y, lerpf(-0.5, -0.15, _low_k), w)
	sword.rotation.x = lerpf(sword.rotation.x, lerpf(-PI * 0.5 + 1.15, 2.35, _low_k), w)


var _deflect := 0.0
var parry_style := ""
var _parry_from := Vector3.ZERO   # son savuşturulan vuruşun geldiği yön   # Adım 18 düzeltme: "moon" = Dolunay olayı; beyaz halka ve ışık yerine hilal dalgası (hidden_play)
var _fall_tween: Tween
var _rise_time := 0.0
var _saved_pose: Dictionary = {}


func _remember_pose() -> void:
	_saved_pose.clear()
	for joint in [motion,blade_pivot,sword] + _drivers:
		_saved_pose[joint] = joint.transform


func _mix_pose(weight: float) -> void:
	for joint in _saved_pose:
		if is_instance_valid(joint):
			var start: Transform3D = _saved_pose[joint]
			joint.transform = start.interpolate_with(joint.transform,weight)


func _stance(drop: float, reach: float, shift: float) -> void:
	motion.position = Vector3(0,-drop,-shift)
	_plant(true,reach-shift,0,0,0.145)
	_plant(false,-reach-shift,0,0,0.145)


func _strike_pose() -> void:
	var time := _atk_t/_speed_k()
	var wind := maxf(0.001,float(_atk.wind))
	var active := maxf(0.001,float(_atk.act))
	var push := maxf(smoothstep(0.0,wind,time),chg_w if not _atk_hit else 0.0)
	var sweep := smoothstep(wind,wind+active,time)
	var release := smoothstep(wind+active,wind+active+maxf(0.001,float(_atk.rec)),time)
	var weight := push*(1.0-release)
	var force := 1.0 if _heavyish() else 0.55
	var angle := lerpf(float(_atk.a0),float(_atk.a1),sweep)
	var turn := angle-float(_atk.a0) if absf(float(_atk.a1)-float(_atk.a0))>=6.2 else 0.0
	var twist := clampf((angle-turn)*0.36,-0.57,0.57)
	var drive := smoothstep(wind*0.65,wind+active*0.55,time)
	_stance(0.018+weight*(0.082+force*0.062),0.084+weight*0.215,weight*lerpf(-0.07,0.115,drive))
	motion.rotation.y = turn
	body.rotation.x = lerpf(body.rotation.x,0.08-drive*(0.24+0.11*force),weight)
	chest.rotation.y = lerpf(chest.rotation.y,twist,weight)
	head.rotation.y = -chest.rotation.y*0.8
	head.rotation.x = -body.rotation.x*0.75
	cape.rotation.y -= twist*weight
	hem.rotation.z += weight*force*0.37*sin(sweep*PI)
	var pitch := -1.57+(1.0-drive)*force*0.86
	var arm := Vector3(0.52+drive*1.03,twist,0.32)
	var elbow := lerpf(1.05,0.12,drive)
	var off := Vector3(0.61-drive*0.98,-0.3,-0.38)
	var bend := 0.78
	if bool(kit.get("ranged",false)):
		pitch = 0.0
		angle = 0.0
		arm = Vector3(1.58,-0.14,0.12)
		elbow = 0.04
		off = Vector3(1.41-1.62*push*(1.0-sweep),-0.58,-0.29)
		bend = 0.24+1.93*push*(1.0-sweep)
	elif weapon_id=="COMET SPEAR" and absf(float(_atk.a1)-float(_atk.a0))<1.5:
		pitch = -1.57
		arm = Vector3(-0.52+drive*2.12,0,0.12)
		elbow = 1.67-drive*1.61
	blade_pivot.rotation.y = lerp_angle(-0.5,angle,weight)
	sword.rotation.x = lerpf(-0.42,pitch,weight)
	sh_r.rotation = sh_r.rotation.lerp(arm,weight)
	el_r.rotation.x = lerpf(el_r.rotation.x,elbow,weight)
	sh_l.rotation = sh_l.rotation.lerp(off,weight)
	el_l.rotation.x = lerpf(el_l.rotation.x,bend,weight)


func _pose_weapon(delta: float) -> void:
	_idle_pose(1.0)
	_deflect = maxf(0,_deflect-delta*6.0)
	if state=="attack":
		_strike_pose()
		Charged.pose(self)
	elif state=="finish":
		Finisher.pose(self)
	elif state=="cast":
		var w := smoothstep(0,0.12,_cast_t)
		sh_r.rotation.x = lerpf(sh_r.rotation.x,2.55,w)
		sh_l.rotation.z -= w*0.93
		head.rotation.x += w*0.33
		sword.rotation.x += w*0.62
	elif _dash_blend>0.0:
		var w := _dash_blend
		motion.rotation.y = lerp_angle(0.0,atan2(-dash_dir.x,-dash_dir.z)-pivot.rotation.y,w)
		motion.position.y -= 0.23*w
		_plant(true,0.09+w*0.39,0.09*w,0.12*w,0.08)
		_plant(false,-0.09-0.47*w,0.04*w,-0.8*w,0.08)
		body.rotation.x -= 0.81*w
		head.rotation.x += 0.56*w
		sh_r.rotation.x -= w*0.76
		sh_l.rotation.x += w*1.18
		blade_pivot.rotation.y = motion.rotation.y-0.5-2.12*w
		sword.rotation.x -= w*0.91
	elif state=="parry" or _deflect>0:
		var w := smoothstep(-PARRY_RECOVER,0.0,_parry_t) if state=="parry" else smoothstep(0,0.85,_deflect)
		_stance(0.018+w*0.155,0.084+w*0.175,-0.055*w)
		body.rotation.x += w*(-0.16+0.32*_deflect)
		sh_r.rotation = sh_r.rotation.lerp(Vector3(0.84,0.48,0.19),w)
		el_r.rotation.x += 0.64*w
		sh_l.rotation.x += w*0.82
		el_l.rotation.x += w*1.21
		blade_pivot.rotation.y += 1.78*w
		sword.rotation.x -= 0.34*w
	if _rise_time>0.0:
		_rise_time = maxf(0,_rise_time-delta)
		_mix_pose(1.0-smoothstep(0,0.4,_rise_time))


func _fall_pose(t: float) -> void:
	var drop := smoothstep(0.19,0.96,t)
	var bend := sin(PI*t)
	motion.rotation = Vector3(PI*0.5*drop,0,0)
	motion.position = Vector3(0,0.235*drop-0.21*bend*(1.0-drop),0)
	body.rotation = Vector3(-0.28*bend,0,0)
	chest.rotation = Vector3.ZERO
	head.rotation = Vector3(-0.38*bend,0.31*drop,0)
	hip_l.rotation = Vector3(1.1*bend,0,-0.22)
	hip_r.rotation = Vector3(0.68*bend,0,0.16)
	knee_l.rotation = Vector3(-1.42*bend,0,0)
	knee_r.rotation = Vector3(-0.86*bend,0,0)
	ankle_l.rotation = Vector3(0.32*bend,0,0)
	ankle_r.rotation = Vector3(0.18*bend,0,0)
	sh_l.rotation = Vector3(0.42*bend,0,-0.87)
	sh_r.rotation = Vector3(0.6*bend,0,0.53)
	el_l.rotation = Vector3(0.14,0,0)
	el_r.rotation = Vector3(0.04,0,0)
	cape.rotation = Vector3(-0.09*(1.0-drop),0,0)
	hem.rotation = Vector3.ZERO
	blade_pivot.rotation.y = -1.75
	sword.rotation.x = -1.57
	_mix_pose(smoothstep(0,0.3,t))


func _rise() -> void:
	if _fall_tween: _fall_tween.kill()
	_remember_pose()
	_rise_time = 0.4


# ---------------------------------------------------------------- hasar alma

## Düşman vuruşu. parryable=false ise parry işe yaramaz (sadece atılma kurtarır).
## Dönüş: "parried", "hit" ya da "miss"
func take_damage(amount: float, from_dir: Vector3, parryable := true) -> String:
	if remote:
		if dead:
			return "miss"
		Net.send_hurt("dmg", [amount, from_dir, parryable])
		return "hit"
	if dead:
		return "miss"
	if parryable and state == "parry" and _parry_t > 0.0:
		_on_parry(from_dir)
		return "parried"
	if _invuln > 0.0 or dash_t > 0.0:
		if _dash_if > 0.0 or dash_t > 0.0:
			dodged.emit(parryable)
			if not parryable and not soft_hit and not _perfect_done:
				_on_perfect()
			if _cj:
				Conj.on_dodge(self)
		return "miss"
	if randf() * 100.0 < float(st["dodge"]):
		if _cj:
			Conj.on_dodge(self)
		Sfx.play("dash", -12.0, 0.0, 0, 1.8)
		_invuln = 0.2
		return "miss"
	var dmg := amount
	if GameData.charm_eq == "tide" and hp < max_hp * 0.3:
		var Ch = load("res://scripts/charms.gd")
		dmg *= 1.0 - float(Ch.value("tide", Ch.level(int(GameData.charm_runs.get("tide", 0))))) / 100.0
	var armor := float(st["armor"])
	dmg *= 50.0 / (50.0 + armor)
	dmg *= 1.0 - float(st["dmg_reduction"]) / 100.0
	if shield > 0.0:
		var absorbed := minf(shield, dmg)
		shield -= absorbed
		dmg -= absorbed
		if _cj and shield <= 0.0 and absorbed > 0.0:
			Conj.on_shield_break(self)
	hp = maxf(hp - dmg, 0.0)
	combo_count = 0      # hasar alınca kombo sayacı sıfırlanır
	combo_t = 0.0
	_invuln = 1.2 if bool(st["extra_iframes"]) else 0.6
	velocity = from_dir.normalized() * 9.0
	state = "free"
	_queued = ""
	Fx.shake(0.55)
	Fx.hitstop(0.07)
	Sfx.play("hurt", -6.0)
	if hp <= 0.0 and bool(st["unbroken"]) and not GameData.run_unbroken_used:
		GameData.run_unbroken_used = true
		hp = 1.0
		_invuln = 1.2
	elif hp <= 0.0 and revives > 0:
		revives -= 1
		GameData.run_revives_used += 1
		hp = max_hp * 0.5
		_invuln = 2.0
		Fx.flash_light(global_position + Vector3(0, 1.5, 0), Color(1.0, 0.85, 0.5), 10.0, 10.0, 0.8)
		Sfx.play("coin", -4.0, 0.0, 0, 0.5)
	hp_changed.emit(hp, max_hp)
	last_hit_parryable = parryable
	hurt.emit()
	if hp <= 0.0:
		_die()
	_frenzy = 0   # Yıldız Dansı: hasar alınca sıfırlanır
	return "hit"


func _on_parry(from_dir: Vector3) -> void:
	var J = load("res://scripts/juice.gd")
	J.ring_wave(get_parent(), global_position + Vector3(0, 1.0, 0), Color(1.0, 0.85, 0.45), 3.2, 0.3)
	J.zoom_punch(4.0, 0.3)
	load("res://scripts/achievements.gd").bump("parries")
	_parry_t = 0.0
	_deflect = 1.0
	_parry_cd = 0.0
	_invuln = 0.35
	state = "free"
	Fx.hitstop(0.6 if bool(st["libra"]) else 0.14)
	# PARRY ZAMAN YAVAŞLAMASI: ~0,3 sn dörtte bir hız, sonra yumuşakça normale (yazı yok)
	Fx.slowmo(0.25, 0.3, 0.2)
	_counter_until = Fx.unscaled_t + COUNTER_WINDOW
	Fx.shake(0.4)
	Sfx.play("parry", -8.0, 0.04, 0)
	Sfx.play("heavyhit", -8.0, 0.05, 0, 1.2)
	if bool(st["accord"]):
		heal(2.0)
	if _asp("cancer") > 0.0:
		shield = minf(shield + _asp("cancer"), max_hp * 0.5)
	if bool(st["parry_empower"]):
		_empowered = true
	var p := global_position + Vector3(0, 1.1, 0) - from_dir.normalized() * 0.6
	if parry_style != "moon":
		Fx.flash_light(p, Color(1.0, 0.9, 0.6), 6.0, 6.0, 0.25)
		var ring := SlashFx.make(0.0, TAU, 0.2, 1.6, Color(1.0, 0.95, 0.75))
		get_parent().add_child(ring)
		ring.global_transform = Transform3D(Basis.IDENTITY, p)
	_parry_from = from_dir
	parried.emit()


func _die() -> void:
	dead = true
	state = "dead"
	trail.emitting = false
	Fx.shake(0.8)
	Sfx.play("boom", -10.0, 0.0, 0, 1.6)
	_rise_time = 0.0
	_remember_pose()
	_fall_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_fall_tween.tween_method(_fall_pose,0.0,1.0,0.6)
	died.emit()


## Dikenli alan gibi etkiler kahramanı kısa süre yavaşlatır
## Zehir: saniyede dps kadar can eritir; üst üste binerse süre uzar, güç en yükseği alır
func apply_poison(dps: float, dur: float) -> void:
	if remote:
		Net.send_hurt("poison", [dps, dur])
		return
	_poison_dps = maxf(_poison_dps, dps) if _poison_t > 0.0 else dps
	_poison_t = minf(_poison_t + dur, 8.0)


## Denizanası çeker, gelgit dalgası iter: hedefe doğru dış hız (atılma bunu yok sayar)
func apply_pull(target: Vector3, strength: float, dur: float) -> void:
	if remote:
		Net.send_hurt("pull", [target, strength, dur])
		return
	var v := target - global_position
	v.y = 0.0
	if v.length() < 0.3:
		return
	_pull_vel = v.normalized() * strength
	_pull_t = maxf(_pull_t, dur)


## Kılıç izinin rengi: silahın rengi, element lütfu aldıkça elementin rengine döner
func _slash_col() -> Color:
	var el := String(GameData.hero_el)
	var E = load("res://scripts/elements.gd")
	if el == "" or not E.INFO.has(el):
		return _swing_tint(_col)
	var k := 0.35 + 0.15 * float(mini(GameData.hero_el_n, 3))
	return _swing_tint(_col.lerp(Color(E.INFO[el]["col"]), k))


## Kusursuz kaçıştan sonraki saldırı ay ışığına çalar
func _swing_tint(c: Color) -> Color:
	return c.lerp(Perfect.MOON.lerp(Color.WHITE, 0.4), 0.7) if _perfect_swing or chg_pow > 1.0 else c


func apply_slow(mult: float, dur: float) -> void:
	if remote:
		Net.send_hurt("slow", [mult, dur])
		return
	_slow_mult = minf(_slow_mult, mult) if _slow_t > 0.0 else mult
	_slow_t = maxf(_slow_t, dur)



# ================================================================ silah ustalıkları (dönüşüm etkileri)

## Yankı yalnızca kahramanı yerinden oynatmayan yeteneklerde çalışır
const ECHO_TYPES := ["starfall", "wave", "burst_self", "burst_aim", "aura", "boomerang", "vortex", "eclipse", "cone", "line", "orbit"]


## Saldırı çarpanı: Yıldız Dansı (peş peşe vuruş) ve Güçlenmiş saldırılar
## Takılı burç mührünün değeri (0 = yok)
func _asp(id: String) -> float:
	if GameData.aspect_eq != id:
		return 0.0
	return load("res://scripts/aspects.gd").value(id, int(GameData.aspect_lv.get(id, 0)))


func _attack_mult(heavy: bool) -> float:
	var m := 1.0
	_perfect_swing = _perfect_t > 0.0
	if _perfect_swing:
		_perfect_t = 0.0
		m *= Perfect.POWER
	if _asp_dash_t > 0.0 and _asp("aries") > 0.0:
		m *= 1.0 + _asp("aries") / 100.0
		_asp_dash_t = 0.0
	if _asp_leo > 0 and _asp_leo_t > 0.0:
		m *= 1.0 + _asp("leo") * float(_asp_leo) / 100.0
	if wb.has("atk_frenzy"):
		m *= 1.0 + 0.06 * float(_frenzy)
	if _emp_hits > 0 and not heavy:
		_emp_hits -= 1
		m *= 1.6
	return m


## Son Hüküm: ağır saldırı canı %40'ın altındaki düşmana üç kat
func _exec_mult(e, heavy: bool) -> float:
	if heavy and wb.has("hv_execute") and e.get("max_hp") != null and float(e.max_hp) > 0.0:
		if float(e.hp) / float(e.max_hp) < 0.4:
			return 3.0
	return 1.0


## Her isabetten sonra: zincir sıçrama, yanma, peş peşe vuruş sayacı
func _after_hit(dmg: float, e, heavy: bool) -> void:
	if evo != "":
		Evo.on_hit(self, e, dmg, heavy)
	if heavy and _asp("taurus") > 0.0:
		shield = minf(shield + _asp("taurus"), max_hp * 0.5)
	if _asp("gemini") > 0.0:
		_asp_hits += 1
		if _asp_hits >= 4 and is_instance_valid(e) and not e.dead:
			_asp_hits = 0
			var ed: Vector3 = e.global_position - global_position
			ed.y = 0.0
			e.take_hit(dmg * _asp("gemini") / 100.0, ed.normalized() if ed.length() > 0.1 else aim, 0.5, false)
			Fx.flash_light(e.global_position + Vector3(0, 1.2, 0), Color(0.6, 0.8, 1.0), 3.0, 3.0, 0.2)
	if wb.has("atk_frenzy"):
		_frenzy = mini(_frenzy + 1, 10)
		_frenzy_t = 1.6
	if heavy:
		return
	if wb.has("atk_burn") and not e.dead and e.has_method("apply_burn"):
		e.apply_burn(7.0 * (1.0 + float(st["damage"]) / 100.0), 3.0)
	if wb.has("atk_chain"):
		var best = null
		var bd := 4.5
		for o in get_tree().get_nodes_in_group("enemies"):
			if o == e or not is_instance_valid(o) or o.dead:
				continue
			var d: float = o.global_position.distance_to(e.global_position)
			if d < bd:
				bd = d
				best = o
		if best != null:
			var from: Vector3 = e.global_position + Vector3(0, 1.2, 0)
			var to: Vector3 = best.global_position + Vector3(0, 1.2, 0)
			_zap(from, to)
			var dir: Vector3 = (to - from)
			dir.y = 0.0
			best.take_hit(dmg * 0.5, dir.normalized() if dir.length() > 0.05 else aim, 1.0, false)
			_on_dealt(dmg * 0.5, best)


## Kısa bir ışık şimşeği çizgisi
func _zap(a: Vector3, b: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var bx := BoxMesh.new()
	var ln := a.distance_to(b)
	bx.size = Vector3(0.07, 0.07, ln)
	mi.mesh = bx
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.albedo_color = Color(_col.r, _col.g, _col.b, 1.0)
	mi.material_override = m
	get_parent().add_child(mi)
	if ln > 0.05:
		mi.global_transform = Transform3D(Basis.looking_at(b - a, Vector3.UP), (a + b) * 0.5)
	var tw := mi.create_tween()
	tw.tween_property(m, "albedo_color:a", 0.0, 0.18)
	tw.tween_callback(mi.queue_free)
	Sfx.play("parry", -16.0, 0.1, 30, 2.2)


## Işık Kesiği: bitiriş vuruşu ileri bir ışık dalgası fırlatır
func _finisher_wave(bonus: float) -> void:
	var w = Skills.LightWave.new()
	w.dir = aim
	w.dmg = float(calc_damage(float(_atk["dmg"]) * 0.6, bonus)[0])
	w.speed = 20.0
	w.max_dist = 9.0
	w.width = 1.1
	w.col = _col
	w.position = global_position + Vector3(0, 1.0, 0) + aim * 0.8
	get_parent().add_child(w)


## Şok dalgası: ağır saldırıda etrafa yayılan halka
func _heavy_shock(bonus: float) -> void:
	var r := 3.4
	var ring := SlashFx.make(0.0, TAU, 0.4, r, _col.lerp(Color.WHITE, 0.3), 0.3)
	get_parent().add_child(ring)
	ring.global_transform = Transform3D(Basis.IDENTITY, global_position + Vector3(0, 0.4, 0))
	Fx.flash_light(global_position + Vector3(0, 1, 0), _col, 6.0, 8.0, 0.25)
	Fx.shake(0.35)
	var res: Array = calc_damage(float(_atk["dmg"]) * 0.7, bonus)
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead:
			continue
		var d: Vector3 = e.global_position - global_position
		d.y = 0.0
		if d.length() <= r + float(e.radius):
			e.take_hit(float(res[0]), d.normalized() if d.length() > 0.05 else aim, 6.0, true, bool(res[1]))
			_on_dealt(float(res[0]), e)


## Gelgit: ağır saldırıdan önce yakındaki düşmanları kendine çeker
func _heavy_pull() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead:
			continue
		if e.global_position.distance_to(global_position) < 6.0 and e.has_method("pull_to"):
			e.pull_to(global_position + aim * 1.2, 16.0)
	var ring := SlashFx.make(0.0, TAU, 5.5, 6.0, _col, 0.25)
	get_parent().add_child(ring)
	ring.global_transform = Transform3D(Basis.IDENTITY, global_position + Vector3(0, 0.3, 0))


## Yıldız İzi: atılmanın geçtiği yol patlar
func _dash_trail() -> void:
	var pts: Array = []
	for k in 4:
		pts.append(_dash_from.lerp(global_position, float(k) / 3.0))
	var cp = Skills.ConstellationPath.new()
	cp.points = pts
	cp.dmg = float(calc_damage(14.0, float(st["skill_dmg"]))[0])
	cp.delay = 0.35
	get_parent().add_child(cp)


## Yankı: yetenek yarım güçle bir kez daha (kahramanın o anki hâli bozulmaz)
func _echo_skill(i: int) -> void:
	if dead or not is_inside_tree():
		return
	var keep_state := state
	var keep_cast := _cast_t
	var keep_rot := pivot.rotation.y
	_echoing = true
	_use_skill(i)
	_echoing = false
	state = keep_state
	_cast_t = keep_cast
	pivot.rotation.y = keep_rot
