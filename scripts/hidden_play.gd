extends Node
## hidden_play.gd (Adım 18): odanın gizli işleri. room_base her odada bir tane kurar.
##  Dövüş odası: sönük yıldız (üç vuruşta yanar) ve rastgele olay (kart, kurallar).
##  Gizli oda: beş odanın oyunu ve ödülü; bitince önceki odanın kapıları (room._spawn_doors).
## Kararlar ve ödüller kuranda (tek oyunculu ya da host); client görüntüyü kendi kurar, sonuçları net_story "hid" ile alır.

const Hidden := preload("res://scripts/hidden.gd")
const AH := preload("res://scripts/arena/arena_hidden.gd")
const H := preload("res://scripts/hazards.gd")
const Mirror := preload("res://scripts/mirror_shade.gd")
const GameData := preload("res://scripts/game_data.gd")
const Boons := preload("res://scripts/boons.gd")
const WBoons := preload("res://scripts/weapon_boons.gd")
const Retro := preload("res://scripts/retro.gd")
const Ach := preload("res://scripts/achievements.gd")
const Skills := preload("res://scripts/star_skills.gd")

var room = null
var kind := ""            # gizli oda türü ("" = dövüş odası)
var event := ""
var info := {}
var star: Node3D = null
var star_hits := 0
var lit := false
var done := false
var rec := {}             # testler için: ne oldu
var _star_m: StandardMaterial3D
var _star_t := 0.0
var _chime_t := 0.0
var _t := 0.0
var _moon := {}
var _fall_t := 2.5
var _falls := 0
var _runner: RunawayStar = null
var _strange_said := false
var _shades: Array = []
var _trial_i := 0
var _trial_met := 0
var _trial_next := 2.4
var _trial_busy := false
var _flower_f: Array = []
var _flower_tgt: Array = []
var _still := {}
var _bloomed := false
var _paid := false
var _healed := false
var _eclipse_lights: Array = []


func _ready() -> void:
	Net._hz_classes["FallingStar"] = FallingStar
	Net._hz_classes["TrialStrike"] = TrialStrike


func host() -> bool:
	return not Net.is_client()


func heroes() -> Array:
	var out: Array = []
	for h in [room.hero, room.hero2]:
		if h != null and is_instance_valid(h):
			out.append(h)
	return out


func _local(h) -> bool:
	return h != null and is_instance_valid(h) and not bool(h.get("remote"))


# ---------------------------------------------------------------- dövüş odası

func start_combat(has_star: bool, ev: String) -> void:
	event = ev
	var s := Hidden.st()
	if s.has("shield_next"):
		# Sessiz Bahçe: çiçeklerin hepsi açtıysa sonraki dövüş odasında kalkan (her taraf kendi kahramanına)
		for h in heroes():
			if _local(h):
				h.shield += float(s["shield_next"])
		s.erase("shield_next")
		rec["shield"] = true
	if has_star:
		_make_star()
	if ev != "":
		_start_event()


func _make_star() -> void:
	star = AH.faint_star(room, AH.star_pos(int(room.room_i)))
	_star_m = (star.get_node("Star") as MeshInstance3D).material_override
	for h in heroes():
		if _local(h):
			h.swung.connect(_on_swing.bind(h))
	rec["star"] = true


func _on_swing(aim: Vector3, rng: float, half_arc: float, h) -> void:
	if lit or star == null or not host():
		return
	var to: Vector3 = star.global_position - h.global_position
	to.y = 0.0
	var d := to.length()
	if d > rng + 0.6 or (d > 0.9 and aim.angle_to(to / d) > half_arc + 0.15):
		return
	hit_star()


func hit_star() -> void:
	if lit or star == null:
		return
	star_hits += 1
	Fx.sparks(star.global_position + Vector3(0, 0.8, 0), Vector3.UP, false)
	Sfx.play("hd_star_hum", -14.0, 0.0, 0, 1.6 + 0.2 * float(star_hits))
	if star_hits >= 3:
		_light_star()
		Net.send_story("hid", "lit", 0)


func _light_star() -> void:
	lit = true
	Hidden.light_star(int(room.room_i))
	rec["lit"] = true
	_star_m.emission_energy_multiplier = 4.0
	_star_m.albedo_color = Color(1.0, 0.97, 0.85)
	Sfx.play("hd_star_light", -6.0, 0.0, 0)
	Fx.flash_light(star.global_position + Vector3(0, 1.0, 0), Color(0.9, 0.95, 1.0), 5.0, 6.0, 0.8)
	var l := OmniLight3D.new()
	l.light_color = Color(0.9, 0.94, 1.0)
	l.light_energy = 1.2
	l.omni_range = 4.0
	l.position = Vector3(0, 1.2, 0)
	star.add_child(l)


## Sönük yıldız: yaklaşınca hafifçe titrer ve kısık çınlar (yazı, ok, işaret yok)
func _tick_star(delta: float) -> void:
	if star == null or lit:
		return
	_star_t += delta
	var near := 99.0
	for h in heroes():
		near = minf(near, (h.global_position - star.global_position).length())
	var k := clampf((5.0 - near) / 3.0, 0.0, 1.0)
	_star_m.emission_energy_multiplier = 0.25 + float(star_hits) * 0.35 + k * (0.25 + 0.2 * sin(_star_t * 17.0) * sin(_star_t * 5.3))
	_chime_t -= delta
	if k > 0.3 and _chime_t <= 0.0:
		_chime_t = 2.6
		Sfx.play("hd_star_hum", -22.0, 0.05, 0, 1.3)


# ---------------------------------------------------------------- olaylar

func _start_event() -> void:
	var inf: Dictionary = Hidden.EV_INFO[event]
	room.hud.event_card(String(inf["glyph"]), Hidden.t(inf["name"]), Hidden.t(inf["line"]), inf["col"])
	Sfx.play("hd_ev_" + String(event), -6.0, 0.0, 0)   # Adım 21: her olayın kendi duyuru sesi
	rec["event"] = event
	if host():
		room._next_wave_t = maxf(room._next_wave_t, 2.6)   # düşmanlar duyurudan sonra doğar
	match event:
		"wind":
			for h in heroes():
				h.ev_speed = Hidden.WIND
			# Adım 18 düzeltme: olay görünür (turkuaz akış çizgileri, savrulan parçacıklar, koşanların arkasında hız izi)
			var wf := WindFx.new()
			wf.play = self
			wf.name = "WindFx"
			room.add_child(wf)
		"eclipse":
			_eclipse()
		"fullmoon":
			# Adım 18 düzeltme: zeminde büyük gümüş ay (saydam; saldırı işaretleri üstte kalır)
			var mq := QuadMesh.new()
			mq.size = Vector2(13.0, 13.0)
			mq.orientation = PlaneMesh.FACE_Y
			var mmat := ShaderMaterial.new()
			mmat.shader = load("res://shaders/arena/moon_floor.gdshader")
			var moon := MeshInstance3D.new()
			moon.mesh = mq
			moon.material_override = mmat
			moon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			moon.position = Vector3(0, 0.035, 0)
			moon.name = "MoonFloor"
			room.add_child(moon)
			rec["moon_floor"] = true
			for h in heroes():
				h.parry_style = "moon"
				if _local(h):
					_moon[h] = 0.0
					h.parried.connect(_on_moon.bind(h))
		"runaway":
			_runner = RunawayStar.new()
			_runner.play = self
			room.add_child(_runner)
			_runner.global_position = Vector3(0, 0, -5.5)


func _on_moon(h) -> void:
	if float(_moon.get(h, 0.0)) >= Hidden.MOON_CAP or h.dead:
		return
	_moon[h] = float(_moon[h]) + Hidden.MOON_HEAL
	h.heal(Hidden.MOON_HEAL)
	rec["moon"] = float(_moon[h])
	# Adım 18 düzeltme: beyaz patlama yerine savuşturulan yöne açılan hilal biçimli gümüş dalga
	var fw: Vector3 = -(h._parry_from as Vector3)
	fw.y = 0.0
	if fw.length() < 0.1:
		fw = -(h.global_transform.basis.z as Vector3)
	fw = fw.normalized()
	var best := 99.0 if fw.length() < 0.5 else -1.0
	for e in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(e) and not e.dead:
			var dd: Vector3 = e.global_position - h.global_position
			dd.y = 0.0
			if best > 0.0 and dd.length() < best and dd.length() > 0.1:
				best = dd.length()
				fw = dd.normalized()
	var cw := CrescentWave.new()
	room.add_child(cw)
	cw.global_position = h.global_position + Vector3(0, 1.0, 0)
	cw.rotation.y = atan2(-fw.z, fw.x)
	rec["crescent"] = int(rec.get("crescent", 0)) + 1


## Kısa Tutulma: ışıklar kısılır, kahramanların çevresi aydınlık; saldırı işaretleri kendi ışığıyla (gölgesiz, ekli) tam parlak
func _eclipse() -> void:
	for n in room.get_children():
		if n is DirectionalLight3D:
			(n as DirectionalLight3D).light_energy *= 0.2
		elif n is WorldEnvironment:
			var env: Environment = (n as WorldEnvironment).environment
			env.ambient_light_energy *= 0.28
			env.fog_light_energy *= 0.4
			if env.background_mode == Environment.BG_SKY:
				env.background_energy_multiplier = 0.35
		elif n is OmniLight3D:
			(n as OmniLight3D).light_energy *= 0.3
	for h in heroes():
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.95, 0.85)
		l.light_energy = 2.4
		l.omni_range = 7.5
		l.omni_attenuation = 1.4
		l.position = Vector3(0, 2.4, 0)
		l.shadow_enabled = false
		h.add_child(l)
		_eclipse_lights.append(l)


func _tick_events(delta: float) -> void:
	if event == "falling" and host() and not room.cleared and room.alive > 0 and _falls < 9:
		_fall_t -= delta
		if _fall_t <= 0.0:
			_fall_t = randf_range(3.0, 4.2)
			_falls += 1
			var fs := FallingStar.new()
			fs.dust = maxi(int(round(Hidden.unit(int(room.room_i)) * 0.04)), 1)
			room.add_child(fs)
			var a := randf() * TAU
			fs.global_position = Vector3(cos(a), 0, sin(a)) * randf_range(1.5, Hidden.ARENA_R - 2.0)
	if event == "stranger" and host() and not _strange_said and room.wave >= room.waves.size() - 1 and room.wave >= 0:
		_strange_said = true
		_stranger_card()
		Net.send_story("hid", "stranger", 0)


func _stranger_card() -> void:
	var inf: Dictionary = Hidden.EV_INFO["stranger"]
	room.hud.event_card(String(inf["glyph"]), Hidden.t(inf["name"]), Hidden.t(Hidden.UI["stranger_in"]), inf["col"])


## Yabancı: başka bölgeden, odanın gücüne ayarlı tek seçkin (room._spawn_wave son dalgaya ekler)
func stranger_kind() -> String:
	var zs: Array = Hidden.ZONES
	var zi := zs.find(String(room.zone))
	var pool: Array = []
	for i in zs.size():
		if i != zi and absi(i - zi) <= 3:
			pool.append(zs[i])
	return "@%s:brute" % String(pool[int(room.room_i) % pool.size()])


func stranger_killed(_e) -> void:
	Hidden.st()["extra"] = true
	rec["stranger_killed"] = true
	var inf: Dictionary = Hidden.EV_INFO["stranger"]
	room.hud.show_hint(Hidden.t(inf["name"]), Hidden.t(Hidden.UI["fourth"]), inf["col"], 3.0)


func caught_runner() -> void:
	if host():
		var n := int(round(Hidden.unit(int(room.room_i)) * 0.6))
		rec["caught"] = Hidden.add_dust(n)
		Net.send_story("hid", "caught", 0)
	room.hud.banner(Hidden.t(Hidden.UI["caught"]), tr("+%d stardust") % int(round(Hidden.unit(int(room.room_i)) * 0.6)))
	Sfx.play("hd_catch", -5.0, 0.0, 0)


func net(z: String, n: int) -> void:
	match z:
		"lit":
			if star != null and not lit:
				_light_star()
		"leaf":
			_show_leaf(n, true)
		"score":
			_trial_met = n
			room.hud.hid_line = Hidden.t(Hidden.UI["trial_score"]) % n
		"stranger":
			_stranger_card()
		"caught":
			if _runner != null and is_instance_valid(_runner):
				_runner.caught = true
		"shield":
			room.hero.shield += float(n)


# ---------------------------------------------------------------- gizli oda

func start_hidden(k: String) -> void:
	kind = k
	room.hud.hid_title = Hidden.t(Hidden.NAMES[k])
	room.hud.event_card(String(Hidden.GLYPH[k]), Hidden.t(Hidden.NAMES[k]), Hidden.t(Hidden.LINES[k]), Hidden.COL)
	Hidden.st().erase("lit")
	Ach.unlock("HIDDEN_FIRST")
	rec["kind"] = k
	match k:
		"archive":
			_act("act:read", info["lectern"], Hidden.t(Hidden.UI["read"]), "✎", Color(1.0, 0.9, 0.7), info.get("leaf"))
		"wish":
			_act("act:pay_hp", info["bowls"][0], Hidden.t(Hidden.UI["pay_hp"]), "♥", Color(1.0, 0.35, 0.3), null)
			_act("act:pay_dust", info["bowls"][1], Hidden.t(Hidden.UI["pay_dust"]), "✦", Color(1.0, 0.85, 0.4), null)
		"garden":
			for i in (info["flower_pos"] as Array).size():
				_flower_f.append(0.0)
				_flower_tgt.append(0.0)


func _act(type: String, pos: Vector3, title: String, glyph: String, col: Color, node) -> void:
	room._hid_acts.append({"node": node, "type": type, "pos": pos, "title": title, "glyph": glyph, "color": col})


func _drop_acts(prefix: String) -> void:
	var keep: Array = []
	for a in room._hid_acts:
		if not String(a["type"]).begins_with(prefix):
			keep.append(a)
	room._hid_acts = keep


## Etkileşim (kuranda): room._enter_door "act:" türlerini buraya yollar
func act(type: String) -> void:
	rec["act_" + type] = true
	if type == "act:read":
		_drop_acts("act:read")
		var i := Hidden.next_leaf()
		var fresh := i >= 0
		if not fresh:
			i = randi() % Hidden.LEAVES.size()
		_show_leaf(i, fresh)
		Net.send_story("hid", "leaf", i)
		var dn := Hidden.archive_dust(int(room.room_i))
		Hidden.add_dust(dn)
		rec["leaf"] = i
		rec["dust"] = int(rec.get("dust", 0)) + dn
		get_tree().create_timer(4.5).timeout.connect(finish)
	elif type == "act:pay_hp" or type == "act:pay_dust":
		_pay(type == "act:pay_hp")
	elif type.begins_with("act:planet:"):
		_drop_acts("act:planet")
		_wish_boon(type.substr(11), false)


func _show_leaf(i: int, fresh: bool) -> void:
	Hidden.take_leaf(i)
	GameData.go_save()
	if Hidden.leaves().size() >= Hidden.LEAVES.size():
		Ach.unlock("LEAVES_ALL")
	if info.get("leaf") != null and is_instance_valid(info["leaf"]):
		(info["leaf"] as Node3D).visible = false
	room.hud.purify_card("", "✎", Hidden.t(Hidden.LEAVES_UI["leaf"]) % (i + 1), Color(1.0, 0.9, 0.7), [Hidden.t(Hidden.LEAVES[i])])
	room.hud.show_hint(Hidden.t(Hidden.NAMES["archive"]), Hidden.t(Hidden.UI["leaf_got" if fresh else "leaf_again"]), Color(1.0, 0.9, 0.7), 3.0)
	Sfx.play("hd_leaf", -10.0, 0.05, 0)


func finish() -> void:
	if done:
		return
	done = true
	room.cleared = true
	room.hud.cleared = true
	rec["done"] = true
	GameData.go_save()
	if host() and not room.ended:
		room._spawn_doors()


## Lütuf ödülü (sınır dolduysa toz); seçilince room._on_boon_picked kapıları açar
func _boon_or_dust(planet := "") -> void:
	if Hidden.boon_ok():
		Hidden.count_boon()
		rec["boon"] = int(rec.get("boon", 0)) + 1
		room.boon_ui.open(planet if planet != "" else Boons.random_planet())
	else:
		var n := Hidden.fallback_dust(int(room.room_i))
		rec["dust"] = int(rec.get("dust", 0)) + Hidden.add_dust(n)
		finish()


# --- Ayna Kuyusu

func _spawn_shades() -> void:
	var rt: Dictionary = GameData.retro
	var zi := Hidden.zone_i(int(room.room_i))
	for h in heroes():
		var s = Mirror.new()
		s.setup(zi, String(h.weapon_id))
		s.p2 = h == room.hero2
		s.hero = h
		s.set_meta("owner", h)
		s.dmg_mult = (1.0 + 0.2 * float(Retro.rank(rt, "mars"))) * (1.0 + 0.2 * float(GameData.run_cycle))
		s.windup_mult = 1.0 - 0.12 * float(Retro.rank(rt, "pluto"))
		s.max_hp *= 1.0 + 0.25 * float(Retro.rank(rt, "jupiter"))
		s.hp = s.max_hp
		s._bounds = Hidden.ARENA_R - 0.6
		room.add_child(s)
		var side := -1.6 if h == room.hero2 else (1.6 if room.hero2 != null else 0.0)
		s.global_position = Vector3(side, 0, -1.0)
		s._face = Vector3(0, 0, 1)
		s.killed.connect(_on_shade_killed)
		_shades.append(s)
	if not _shades.is_empty():
		room.hud.boss = _shades[0]
	rec["shades"] = _shades.size()


## Her yansıma kendi oyuncusuna bakar (ortak hedef seçimi onu en yakına çevirmez); oyuncusu yerdeyse ötekine döner
func _keep_owners() -> void:
	for s in _shades:
		if not is_instance_valid(s) or s.dead:
			continue
		var own = s.get_meta("owner") if s.has_meta("owner") else null
		if own == null or not is_instance_valid(own):
			continue
		if not own.dead:
			s.hero = own
		else:
			for h in heroes():
				if not h.dead:
					s.hero = h


func _on_shade_killed(_e) -> void:
	for s in _shades:
		if is_instance_valid(s) and not bool(s.dead):
			return
	room.hud.boss = null
	room.hud.banner(Hidden.t(Hidden.UI["mirror_won"]), "")
	rec["mirror_won"] = true
	await get_tree().create_timer(2.0).timeout
	if room.ended:
		return
	var w := String(GameData.chosen_weapon)
	if Hidden.boon_ok() and WBoons.can_offer(w, GameData.run_boons):
		Hidden.count_boon()
		rec["boon"] = int(rec.get("boon", 0)) + 1
		room.boon_ui.open_weapon(w)
	else:
		_boon_or_dust()


# --- Savuşturma Sınavı

func _tick_trial(delta: float) -> void:
	if _trial_i >= Hidden.TRIAL_N or _trial_busy:
		return
	_trial_next -= delta
	if _trial_next > 0.0:
		return
	var k := float(_trial_i) / float(Hidden.TRIAL_N - 1)
	_trial_next = lerpf(2.3, 1.2, k)     # ritim hızlanır
	var alive: Array = []
	for h in heroes():
		if not h.dead:
			alive.append(h)
	if alive.is_empty():
		return
	var tgt = alive[_trial_i % alive.size()]
	var posts: Array = info["posts"]
	if _trial_i == 0:
		Sfx.play("hd_trial_hello", -6.0, 0.0, 0)   # Adım 21: sınavın karşılaması
	var ts := TrialStrike.new()
	ts.target = tgt
	ts.who = 1 if tgt == room.hero2 else 0
	ts.from = (posts[_trial_i % posts.size()] as Vector3) + Vector3(0, 1.05, 0)
	ts.delay = lerpf(1.05, 0.75, k)
	ts.index = _trial_i
	ts.resolved.connect(_trial_result)
	room.add_child(ts)
	ts.global_position = Vector3(tgt.global_position.x, 0, tgt.global_position.z)
	_trial_i += 1


func _trial_result(i: int, ok: bool) -> void:
	if ok:
		_trial_met += 1
		Sfx.play("hd_trial_ok", -9.0, 0.0, 0, 1.0 + 0.04 * float(_trial_met))
	var caps: Array = info["caps"]
	if i < caps.size():
		var m: StandardMaterial3D = (caps[i] as MeshInstance3D).material_override
		m.emission_energy_multiplier = 3.0 if ok else 0.0
		m.albedo_color = Color(0.95, 0.8, 0.4) if ok else Color(0.18, 0.16, 0.14)
	room.hud.hid_line = Hidden.t(Hidden.UI["trial_score"]) % _trial_met
	Net.send_story("hid", "score", _trial_met)
	rec["trial"] = _trial_met
	if i >= Hidden.TRIAL_N - 1:
		_trial_busy = true
		_trial_end()


func _trial_end() -> void:
	await get_tree().create_timer(1.2).timeout
	if room.ended:
		return
	var r := Hidden.trial_reward(_trial_met)
	room.hud.banner(Hidden.t(Hidden.UI["trial_end"]), Hidden.t(Hidden.UI["trial_score"]) % _trial_met)
	if bool(r.get("moonstone", false)):
		GameData.moonstones += 1
		rec["moonstone"] = true
	if r.has("dust"):
		var n := int(round(Hidden.unit(int(room.room_i)) * float(r["dust"])))
		rec["dust"] = int(rec.get("dust", 0)) + Hidden.add_dust(n)
	await get_tree().create_timer(1.4).timeout
	if room.ended:
		return
	if bool(r.get("boon", false)):
		_boon_or_dust()
	else:
		finish()


# --- Dilek Kuyusu

func _pay(with_hp: bool) -> void:
	if _paid:
		return
	if not with_hp and GameData.run_dust <= 0:
		room.hud.show_hint(Hidden.t(Hidden.NAMES["wish"]), Hidden.t(Hidden.UI["no_dust"]), Color(1.0, 0.85, 0.4), 2.5)
		return
	_paid = true
	_drop_acts("act:pay")
	if with_hp:
		# bedel: kuyuya en yakın kahramanın canının dörtte biri (aynı ekranda kuyu ortak: bir kez ödenir)
		var h = room.hero
		var best := 99.0
		for c in heroes():
			var d: float = (c.global_position - (info["bowls"][0] as Vector3)).length()
			if d < best and not c.dead:
				best = d
				h = c
		var amt: float = h.max_hp * 0.25
		if h.remote:
			Net.send_hurt("dmg", [minf(amt, h.hp - 1.0), Vector3.FORWARD, false])
		else:
			h.hp = maxf(h.hp - amt, 1.0)
			h.hp_changed.emit(h.hp, h.max_hp)
		rec["paid"] = "hp"
		Fx.flash_light((info["bowls"][0] as Vector3) + Vector3(0, 1.2, 0), Color(1.0, 0.3, 0.25), 5.0, 5.0, 0.6)
	else:
		var n := int(GameData.run_dust / 2)
		GameData.run_dust -= n
		GameData.stardust = maxi(GameData.stardust - n, 0)
		Hidden.st()["dust"] = int(Hidden.st().get("dust", 0)) - n
		rec["paid"] = "dust"
		rec["dust"] = int(rec.get("dust", 0)) - n
		Fx.flash_light((info["bowls"][1] as Vector3) + Vector3(0, 1.2, 0), Color(1.0, 0.85, 0.4), 5.0, 5.0, 0.6)
	Sfx.play("hd_wish_pay", -6.0, 0.0, 0)
	# kavuşum koşulu varsa kavuşum; yoksa istenen gezegen (yedi taş)
	var duo_pl := ""
	for pl in info["planets"]:
		if not Boons.duos_for(String(pl), GameData.run_boons).is_empty():
			duo_pl = String(pl)
			break
	if duo_pl != "":
		rec["duo"] = duo_pl
		await get_tree().create_timer(1.0).timeout
		_wish_boon(duo_pl, true)
		return
	var pp: Array = info["planet_pos"]
	for i in pp.size():
		var pl := String(info["planets"][i])
		var pinfo: Dictionary = Boons.PLANETS[pl]
		_act("act:planet:" + pl, pp[i], Hidden.t(Hidden.UI["wish_for"]) % tr(String(pinfo["name"])), String(pinfo["glyph"]), pinfo["color"], null)
		var lb: Label3D = info["labels"][i]
		lb.modulate = pinfo["color"]


func _wish_boon(planet: String, duo: bool) -> void:
	if room.ended:
		return
	Sfx.play("hd_wish", -6.0, 0.0, 0)   # Adım 21: dilek tutuldu
	room.boon_ui.force_duo = duo
	_boon_or_dust(planet)


# --- Sessiz Bahçe

func _tick_garden(delta: float) -> void:
	var pos: Array = info["flower_pos"]
	var mm: MultiMesh = (info["flowers"] as MultiMeshInstance3D).multimesh
	var all_still := false
	for h in heroes():
		if h.dead:
			continue
		var p: Vector3 = h.global_position
		var v := Vector2(h.velocity.x, h.velocity.z).length()
		_still[h] = (float(_still.get(h, 0.0)) + delta) if v < 0.25 else 0.0
		if float(_still[h]) >= 5.0:
			all_still = true
		for i in pos.size():
			if _flower_tgt[i] < 1.0 and Vector2(p.x - pos[i].x, p.z - pos[i].z).length() < 1.7:
				_flower_tgt[i] = 1.0
	if all_still and not _bloomed:
		for i in pos.size():
			_flower_tgt[i] = 1.0
		rec["still"] = true
	var all_open := true
	for i in pos.size():
		var f: float = _flower_f[i]
		var g: float = _flower_tgt[i]
		if g < 1.0:
			all_open = false
		if f != g:
			f = move_toward(f, g, delta * 1.6)
			_flower_f[i] = f
			var s := lerpf(AH.FLOWER_BUD, 1.0, f)
			mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, f * 0.6).scaled(Vector3(s, 1.0 + 0.4 * f, s)), (pos[i] as Vector3) + Vector3(0, 0.12, 0)))
	if all_open and not _bloomed:
		_bloomed = true
		rec["bloom"] = true
		if host():
			Hidden.st()["shield_next"] = Hidden.GARDEN_SHIELD
			room.hud.banner(Hidden.t(Hidden.UI["bloom"]), Hidden.t(Hidden.UI["shield"]))
			Sfx.play("hd_bloom", -7.0, 0.04, 0)
			get_tree().create_timer(2.0).timeout.connect(finish)


func _garden_heal() -> void:
	_healed = true
	var venus := Retro.rank(GameData.retro, "venus") > 0
	for h in heroes():
		if h.dead:
			continue
		var v: float = h.max_hp * Hidden.GARDEN_HEAL
		if venus:
			# Venüs retrosu: can yerine kalkan
			if h.remote:
				Net.send_story("hid", "shield", int(v))
			else:
				h.shield += v
		else:
			h.heal(v)
	rec["garden"] = "shield" if venus else "heal"
	room.hud.show_hint(Hidden.t(Hidden.NAMES["garden"]), Hidden.t(Hidden.UI["venus_shield" if venus else "heal"]), Color(0.8, 1.0, 0.8), 2.5)


func _physics_process(delta: float) -> void:
	if room == null or not is_instance_valid(room) or room.ended:
		return
	_t += delta
	if kind == "":
		_tick_star(delta)
		_tick_events(delta)
		return
	match kind:
		"mirror":
			if host() and _shades.is_empty() and _t > 2.2:
				_spawn_shades()
			if host():
				_keep_owners()
		"trial":
			if host() and _t > 1.0:
				_tick_trial(delta)
		"garden":
			_tick_garden(delta)
			if host() and not _healed and _t > 1.5:
				_garden_heal()
			if host() and not done and _t > 16.0:
				finish()   # hepsi açmasa da kapılar açılır; sonradan açarsa kalkan yine verilir


# ================================================================ parçalar

## Kayan yıldız: beyaz halka uyarısı, sonra yıldız düşer; kahramana hasar yok, düşmanı sersemletir, toz bırakır
class FallingStar extends Node3D:
	var delay := 1.3
	var radius := 2.2
	var dust := 1
	var hero = null
	var _t := 0.0
	var _streak: MeshInstance3D
	var _ring: Node3D

	func _ready() -> void:
		top_level = true
		_ring = load("res://scripts/star_skills.gd").ring(radius, Color(1, 1, 1, 0.85))
		_ring.position.y = 0.06
		add_child(_ring)
		_streak = MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.22
		sm.height = 0.44
		_streak.mesh = sm
		_streak.material_override = Fx.emissive(Color(1, 1, 1), 6.0)
		_streak.position = Vector3(-4, 16, -4)
		add_child(_streak)

	func _physics_process(delta: float) -> void:
		_t += delta
		var k := clampf(_t / delay, 0.0, 1.0)
		_streak.position = Vector3(-4, 16, -4).lerp(Vector3(0, 0.3, 0), k * k)
		_ring.scale = Vector3.ONE * (1.0 - 0.15 * k)
		if _t < delay:
			return
		Fx.flash_light(global_position + Vector3(0, 1, 0), Color(0.95, 0.97, 1.0), 4.0, radius * 2.5, 0.3)
		Sfx.play("hd_fallstar", -14.0, 0.15, 60)
		var ex = load("res://scripts/slash_fx.gd").make(0.0, TAU, radius * 0.2, radius, Color(1, 1, 1), 0.3)
		get_parent().add_child(ex)
		ex.global_transform = Transform3D(Basis.IDENTITY, global_position + Vector3(0, 0.3, 0))
		if not has_meta("net_copy"):
			for e in get_tree().get_nodes_in_group("enemies"):
				if not is_instance_valid(e) or bool(e.get("dead")) or not e.has_method("stun"):
					continue
				var d := Vector2(e.global_position.x - global_position.x, e.global_position.z - global_position.z).length()
				if d <= radius + float(e.get("radius") if e.get("radius") != null else 0.5):
					e.stun(1.6)
		var m := DustMote.new()
		m.amount = 0 if has_meta("net_copy") else dust
		get_parent().add_child(m)
		m.global_position = global_position
		queue_free()


class DustMote extends Node3D:
	var amount := 1
	var life := 14.0
	var _t := 0.0
	var _b: MeshInstance3D

	func _ready() -> void:
		top_level = true
		_b = MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.14
		sm.height = 0.28
		_b.mesh = sm
		_b.material_override = Fx.emissive(Color(1.0, 0.88, 0.5), 3.0)
		add_child(_b)

	func _physics_process(delta: float) -> void:
		_t += delta
		_b.position.y = 0.5 + 0.12 * sin(_t * 4.0)
		if _t > life:
			queue_free()
			return
		for h in get_tree().get_nodes_in_group("heroes"):
			if not is_instance_valid(h) or h.dead:
				continue
			if Vector2(h.global_position.x - global_position.x, h.global_position.z - global_position.z).length() < 1.1:
				if amount > 0:
					load("res://scripts/hidden.gd").add_dust(amount)
				Sfx.play("hd_dust", -15.0, 0.1, 40)
				queue_free()
				return


## Savuşturma Sınavı vuruşu: direkten altın bir ışık hedefe uçar; altın halka hedefin ayağında dolar.
## Varışta hedef savuşturuyorsa karşılandı sayılır; savuşturmuyorsa can gitmez, kaçırıldı sayılır.
class TrialStrike extends Node3D:
	signal resolved(i: int, ok: bool)
	var from := Vector3.ZERO
	var delay := 1.0
	var radius := 1.6
	var index := 0
	var who := 0              # 0 kuranın kahramanı, 1 ikinci oyuncu (çevrim içi kopya hedefini bundan bulur)
	var target = null
	var hero = null           # Net kopyası bu alanı sıfırlar (kullanılmaz)
	var _t := 0.0
	var _orb: MeshInstance3D
	var _ring: Node3D

	func _ready() -> void:
		top_level = true
		if has_meta("net_copy") and target == null:
			# client: kendi kahramanı room.hero, kuranınki room.hero2
			var rm = get_parent()
			target = rm.get("hero") if who == 1 else rm.get("hero2")
		_ring = load("res://scripts/star_skills.gd").ring(radius, Color(1.0, 0.72, 0.2, 0.95))
		_ring.position.y = 0.07
		add_child(_ring)
		_orb = MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.2
		sm.height = 0.4
		_orb.mesh = sm
		_orb.material_override = Fx.emissive(Color(1.0, 0.75, 0.25), 5.0)
		add_child(_orb)
		_orb.global_position = from
		Sfx.play("hd_runaway", -13.0, 0.05, 0)

	func _physics_process(delta: float) -> void:
		_t += delta
		var k := clampf(_t / delay, 0.0, 1.0)
		if target != null and is_instance_valid(target) and k < 0.75:
			global_position = Vector3(target.global_position.x, 0, target.global_position.z)
		_ring.scale = Vector3.ONE * lerpf(1.0, 0.45, k)
		var dest := global_position + Vector3(0, 1.1, 0)
		_orb.global_position = from.lerp(dest, k) + Vector3(0, sin(k * PI) * 1.6, 0)
		if _t < delay:
			return
		var ok := false
		if not has_meta("net_copy") and target != null and is_instance_valid(target) and not target.dead:
			var d := Vector2(target.global_position.x - global_position.x, target.global_position.z - global_position.z).length()
			if d <= radius:
				if bool(target.get("remote")):
					ok = String(target.state) == "parry"
				elif String(target.state) == "parry" and float(target._parry_t) > 0.0:
					var dir: Vector3 = (target.global_position - from)
					dir.y = 0.0
					ok = target.take_damage(1.0, dir.normalized() if dir.length() > 0.05 else Vector3.FORWARD, true) == "parried"
		var col := Color(1.0, 0.8, 0.35) if ok else Color(0.55, 0.55, 0.6)
		var ex = load("res://scripts/slash_fx.gd").make(0.0, TAU, 0.3, radius, col, 0.25)
		get_parent().add_child(ex)
		ex.global_transform = Transform3D(Basis.IDENTITY, global_position + Vector3(0, 0.4, 0))
		if not ok:
			Sfx.play("hd_trial_hit", -13.0, 0.08, 0)
		if not has_meta("net_copy"):
			resolved.emit(index, ok)
		queue_free()


## Kaçak yıldız: saldırmaz; en yakın kahramandan kaçar, kenarda yana kayar. 15 sn içinde dokunulursa toz.
## İki tarafta da aynı kurala göre koşar (konumlar yaklaşık örtüşür); yakalamayı kuran sayar.
class RunawayStar extends Node3D:
	var play = null
	var life := 15.0
	var speed := 5.0
	var caught := false
	var _t := 0.0
	var _b: MeshInstance3D
	var _l: OmniLight3D
	var _gone := false

	func _ready() -> void:
		_b = MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.24
		sm.height = 0.48
		_b.mesh = sm
		_b.material_override = Fx.emissive(Color(1.0, 0.92, 0.6), 5.0)
		_b.position.y = 0.9
		add_child(_b)
		_l = OmniLight3D.new()
		_l.light_color = Color(1.0, 0.9, 0.6)
		_l.light_energy = 1.2
		_l.omni_range = 3.5
		_l.position.y = 1.0
		add_child(_l)
		var tr_ := CPUParticles3D.new()
		tr_.amount = 20
		tr_.lifetime = 0.8
		var pm := SphereMesh.new()
		pm.radius = 0.05
		pm.height = 0.1
		tr_.mesh = pm
		tr_.material_override = Fx.emissive(Color(1.0, 0.9, 0.6), 2.5)
		tr_.position.y = 0.9
		tr_.gravity = Vector3(0, -0.5, 0)
		tr_.initial_velocity_max = 0.3
		add_child(tr_)

	func _physics_process(delta: float) -> void:
		if _gone:
			return
		_t += delta
		_b.position.y = 0.9 + 0.15 * sin(_t * 6.0)
		if caught:
			_vanish(true)
			return
		if _t >= life:
			_vanish(false)
			return
		var p := global_position
		var near = null
		var nd := 99.0
		for h in get_tree().get_nodes_in_group("heroes"):
			if is_instance_valid(h) and not h.dead:
				var d := Vector2(h.global_position.x - p.x, h.global_position.z - p.z).length()
				if d < nd:
					nd = d
					near = h
		if near == null:
			return
		if nd < 1.0 and play != null and play.host():
			caught = true
			play.caught_runner()
			_vanish(true)
			return
		var away: Vector3 = p - near.global_position
		away.y = 0.0
		away = away.normalized() if away.length() > 0.05 else Vector3.FORWARD
		var vel := away * (speed if nd < 6.5 else 1.2)
		var R: float = 9.6
		var fl := Vector2(p.x, p.z)
		if fl.length() > R - 0.6:
			var tang := Vector3(-p.z, 0, p.x).normalized()
			if tang.dot(away) < 0.0:
				tang = -tang
			vel = tang * speed - Vector3(p.x, 0, p.z).normalized() * 1.5
		p += vel * delta
		var f2 := Vector2(p.x, p.z)
		if f2.length() > R:
			f2 = f2.normalized() * R
		global_position = Vector3(f2.x, 0, f2.y)

	func _vanish(got: bool) -> void:
		_gone = true
		if not got and play != null:
			play.room.hud.show_hint(load("res://scripts/hidden.gd").t(load("res://scripts/hidden.gd").EV_INFO["runaway"]["name"]),
				load("res://scripts/hidden.gd").t(load("res://scripts/hidden.gd").UI["fled"]), Color(1.0, 0.9, 0.6), 2.0)
			if play.rec != null:
				play.rec["fled"] = true
		var tw := create_tween()
		tw.tween_property(self, "scale", Vector3.ONE * 0.01, 0.5)
		tw.tween_callback(queue_free)


## Merkür Rüzgârı (Adım 18 düzeltme): arena boyunca akan turkuaz çizgiler (tek MultiMesh), savrulan parçacıklar ve
## hızlı koşanların arkasında kısa hız izi. Hepsi ekli/saydam, derinlik yazmaz; saldırı işaretleri üstte kalır.
class WindFx extends Node3D:
	const N := 46
	const COL := Color(0.35, 1.0, 0.9)
	var play = null
	var dir := Vector3(1.0, 0, 0.42).normalized()
	var _mm: MultiMesh
	var _seed: Array = []
	var _t := 0.0
	var _scan := 0.0
	var _trails := {}
	var _trail_mat: StandardMaterial3D
	var _dot: QuadMesh

	func _ready() -> void:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 0))
		g.add_point(0.35, Color(1, 1, 1, 1))
		g.add_point(0.8, Color(1, 1, 1, 0.8))
		g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0))
		var gt := GradientTexture2D.new()
		gt.gradient = g
		gt.width = 64
		gt.height = 4
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		m.albedo_texture = gt
		m.albedo_color = Color(COL.r, COL.g, COL.b, 0.7)
		var q := QuadMesh.new()
		q.size = Vector2(3.8, 0.11)
		q.orientation = PlaneMesh.FACE_Y
		_mm = MultiMesh.new()
		_mm.transform_format = MultiMesh.TRANSFORM_3D
		_mm.mesh = q
		_mm.instance_count = N
		var rng := RandomNumberGenerator.new()
		rng.seed = 4242
		for i in N:
			_seed.append([rng.randf_range(-11.0, 11.0), rng.randf_range(0.25, 2.2), rng.randf_range(10.0, 16.0), rng.randf() * 40.0, rng.randf_range(0.7, 1.3)])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = _mm
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		# savrulan parçacıklar (yaprak/toz), rüzgâr yönünde
		_dot = QuadMesh.new()
		_dot.size = Vector2(0.16, 0.08)
		var pm := StandardMaterial3D.new()
		pm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		pm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		pm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		pm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		pm.vertex_color_use_as_albedo = true
		_dot.material = pm
		var p := CPUParticles3D.new()
		p.amount = 90
		p.lifetime = 2.4
		p.preprocess = 2.4
		p.local_coords = false
		p.mesh = _dot
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		p.emission_box_extents = Vector3(11.0, 1.0, 11.0)
		p.position = Vector3(0, 1.1, 0) - dir * 6.0
		p.direction = dir
		p.spread = 14.0
		p.gravity = Vector3(0, -0.4, 0)
		p.initial_velocity_min = 7.0
		p.initial_velocity_max = 12.0
		p.angle_min = -180.0
		p.angle_max = 180.0
		p.angular_velocity_min = -360.0
		p.angular_velocity_max = 360.0
		p.scale_amount_min = 0.7
		p.scale_amount_max = 1.6
		var cr := Gradient.new()
		cr.set_color(0, Color(COL.r, COL.g, COL.b, 0.0))
		cr.add_point(0.15, Color(0.75, 1.0, 0.95, 0.85))
		cr.add_point(0.75, Color(COL.r, COL.g, COL.b, 0.6))
		cr.set_color(cr.get_point_count() - 1, Color(COL.r, COL.g, COL.b, 0.0))
		p.color_ramp = cr
		p.name = "Gust"
		add_child(p)
		_trail_mat = pm

	func _trail_for(n: Node3D) -> CPUParticles3D:
		var p := CPUParticles3D.new()
		p.amount = 16
		p.lifetime = 0.4
		p.local_coords = false
		p.mesh = _dot
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
		p.emission_sphere_radius = 0.3
		p.position = Vector3(0, 0.9, 0)
		p.gravity = Vector3.ZERO
		p.initial_velocity_min = 0.0
		p.initial_velocity_max = 0.3
		p.scale_amount_min = 1.6
		p.scale_amount_max = 2.6
		var cr := Gradient.new()
		cr.set_color(0, Color(0.7, 1.0, 0.95, 0.7))
		cr.set_color(1, Color(COL.r, COL.g, COL.b, 0.0))
		p.color_ramp = cr
		p.emitting = false
		p.name = "WindTrail"
		n.add_child(p)
		return p

	func _process(delta: float) -> void:
		_t += delta
		var side := Vector3(-dir.z, 0, dir.x)
		var yaw := Basis(Vector3.UP, -atan2(dir.z, dir.x))
		for i in N:
			var sd: Array = _seed[i]
			var x := fmod(float(sd[3]) + _t * float(sd[2]), 30.0) - 15.0
			var pos := dir * x + side * float(sd[0]) + Vector3(0, float(sd[1]), 0)
			var r := Vector2(pos.x, pos.z).length()
			var k := clampf((12.0 - r) / 2.5, 0.0, 1.0) * float(sd[4])
			_mm.set_instance_transform(i, Transform3D(yaw.scaled(Vector3(maxf(k, 0.001), 1, 1)), pos))
		_scan -= delta
		if _scan <= 0.0:
			_scan = 0.4
			var runners: Array = []
			if play != null:
				runners.append_array(play.heroes())
			for e in get_tree().get_nodes_in_group("enemies"):
				if runners.size() >= 14:
					break
				runners.append(e)
			for n in runners:
				if is_instance_valid(n) and not _trails.has(n):
					_trails[n] = _trail_for(n)
		for n in _trails.keys():
			if not is_instance_valid(n) or not is_instance_valid(_trails[n]):
				_trails.erase(n)
				continue
			var v: Vector3 = n.get("velocity") if n.get("velocity") != null else Vector3.ZERO
			var dead = n.get("dead")
			(_trails[n] as CPUParticles3D).emitting = Vector2(v.x, v.z).length() > 2.6 and not (dead == true)


## Dolunay savuşturması (Adım 18 düzeltme): savuşturulan yöne açılan hilal biçimli gümüş dalga (0,45 sn)
class CrescentWave extends Node3D:
	var _t := 0.0
	var _m: StandardMaterial3D

	func _ready() -> void:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var n := 24
		var prev_o := Vector3.ZERO
		var prev_i := Vector3.ZERO
		for k in n + 1:
			var a := lerpf(-1.35, 1.35, float(k) / float(n))
			var w := 0.42 * cos(a / 1.35 * PI * 0.5)   # 18 düzeltme 2: daha kalın hilal
			var o := Vector3(cos(a), 0, -sin(a))
			var ii := o * (1.0 - w)
			if k > 0:
				for v in [prev_o, o, ii, prev_o, ii, prev_i]:
					st.add_vertex(v)
			prev_o = o
			prev_i = ii
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		_m = StandardMaterial3D.new()
		_m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		_m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		_m.cull_mode = BaseMaterial3D.CULL_DISABLED
		_m.albedo_color = Color(0.8, 0.88, 1.0, 1.0)
		mi.material_override = _m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.name = "Crescent"
		add_child(mi)
		scale = Vector3.ONE * 0.7

	func _process(delta: float) -> void:
		_t += delta
		var k := clampf(_t / 0.6, 0.0, 1.0)
		scale = Vector3.ONE * lerpf(1.0, 3.6, 1.0 - (1.0 - k) * (1.0 - k))
		_m.albedo_color.a = 1.0 if k < 0.4 else (1.0 - (k - 0.4) / 0.6)   # önce tam parlak durur, sonra söner
		if k >= 1.0:
			queue_free()
