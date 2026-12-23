extends "res://scripts/void_boss.gd"
## AYNA KUYUSU YANSIMASI (Adım 18): oyuncunun aynadaki kopyası, bire bir dövüş.
## Adsız'dan açıkça ayrı ve onu ele vermeyecek biçimde: oyuncu boyunda (dev değil), soğuk cam-gümüş, parlak yüzey;
## hale yok, yılan yok, yüz boş halka değil düz bir ayna oval. Silah ayna gibi öbür elde; silah oyuncunun silahı.
## Saldırılar: altın yay (savuşturulur, iki vuruşluk seri olabilir) · kızıl atılış (kaçılır) · ağır silahlarda kızıl çember.

const GLASS := Color(0.10, 0.14, 0.22)
const SILVER := Color(0.78, 0.86, 0.98)
const WPN := {
	"STAR SWORD": {"reach": 2.9, "arc": 120.0, "combo": 2, "spin": false},
	"MOON SCYTHE": {"reach": 3.3, "arc": 170.0, "combo": 2, "spin": true},
	"SUN MACE": {"reach": 2.7, "arc": 110.0, "combo": 1, "spin": true},
	"COMET SPEAR": {"reach": 4.0, "arc": 50.0, "combo": 1, "spin": false},
	"METEOR CHAIN": {"reach": 4.2, "arc": 140.0, "combo": 3, "spin": false},
	"CENTAUR BOW": {"reach": 9.0, "arc": 14.0, "combo": 1, "spin": false},
}

var who := ""        # silah kimliği (çevrim içi kopyaya da gider: Net "who" alanını taşır)
var p2 := false
var zi := 0          # bölge sırası (güç)
var _combo := 0
var _w := {}
var _face_mi: MeshInstance3D


func _init() -> void:
	kind = "mirror"
	phase_th = []
	title = load("res://scripts/hidden.gd").t(["REFLECTION", "YANSIMA"])
	max_hp = 260.0
	hp = 260.0
	radius = 0.8
	_cd = {"staff": 0.5, "lunge": 1.6, "pool": 3.0}
	_global_cd = 0.8


func setup(z: int, weapon: String) -> void:
	zi = z
	who = weapon
	max_hp = 240.0 + 115.0 * float(z)
	hp = max_hp


func _build() -> void:
	if who == "":
		who = String(GameData.chosen_weapon)
	_w = WPN.get(who, WPN["STAR SWORD"])
	m_body = _m(GLASS, 0.1, 0.85)
	m_body.rim_enabled = true
	m_body.rim = 1.0
	m_body.rim_tint = 0.6
	m_body.emission_enabled = true
	m_body.emission = SILVER
	m_body.emission_energy_multiplier = 0.0
	m_body.next_pass = _rim_pass()
	m_snake = _m(GLASS)
	m_horn = _m(SILVER, 0.2, 0.9)
	m_ring = _m(SILVER, 0.2, 0.9)
	m_eye = StandardMaterial3D.new()
	m_eye.albedo_color = Color(0.7, 0.78, 0.9)
	m_eye.metallic = 1.0
	m_eye.roughness = 0.05
	m_eye.emission_enabled = true
	m_eye.emission = Color(0.6, 0.75, 1.0)
	m_eye.emission_energy_multiplier = 0.8
	body_root = Node3D.new()
	add_child(body_root)
	vis = Node3D.new()
	body_root.add_child(vis)
	motion = Node3D.new()
	motion.scale = Vector3.ONE * 1.08
	vis.add_child(motion)
	KEEP_EYE = true   # oyuncunun yansıması: Yolcu'nun bütün gözü (Adsız'ın kırık gözü değil)
	_build_figure()
	# yüz: düz ayna oval (halka değil)
	var fo := SphereMesh.new()
	fo.radius = 0.1
	fo.height = 0.2
	_face_mi = MeshInstance3D.new()
	_face_mi.mesh = fo
	_face_mi.material_override = m_eye
	_face_mi.scale = Vector3(1.0, 1.25, 0.35)
	_face_mi.position = Vector3(0, 0.1, -0.11)
	head.add_child(_face_mi)
	_build_weapon()
	_snake = Node3D.new()   # void_boss._animate bunu soldururken arar
	add_child(_snake)
	_build_fx()
	mane.material_override = Fx.emissive(SILVER, 1.4)
	mane.amount = 14
	mane.position = Vector3(0, 1.2, 0)
	if dust != null:
		dust.queue_free()
		dust = null
	for mi in find_children("*", "MeshInstance3D", true, false):
		var g := mi as GeometryInstance3D
		if g.find_parent("Figure") == null:
			g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Yansıma malzemesi: rengin yalnız tonu kalır, cam gibi koyu ve parlak; kenarda gümüş ışık
func _ghost(src: StandardMaterial3D) -> StandardMaterial3D:
	var c := Color(0.2, 0.22, 0.3) if src == null else src.albedo_color
	var g := (c.r + c.g + c.b) / 3.0
	var d := GLASS.lerp(Color(0.42, 0.5, 0.68), g).lerp(c, 0.12)
	if p2:
		d = d.lerp(Color(0.3, 0.2, 0.42), 0.35)
	d.a = 1.0
	var m := _m(d, 0.12, 0.8)
	m.emission_enabled = true
	m.emission = SILVER
	m.emission_energy_multiplier = 0.0
	m.next_pass = _rim_pass()
	_ghosts.append(m)
	return m


func _build_weapon() -> void:
	var hand: Node3D = null
	for i in rig.get_bone_count():
		if rig.get_bone_name(i) in ["HandL", "WristL", "Hand.L", "hand.L"]:
			hand = _drivers[i]
	var at: Node3D = hand if hand != null else el_l
	_sword = Node3D.new()
	_sword.position = Vector3(0, -0.05, 0) if hand != null else Vector3(0, -0.27, 0)
	_sword.rotation = Vector3(-PI * 0.5, 0, 0)
	at.add_child(_sword)
	var w := Weapons.build(who, SILVER)
	_sword.add_child(w)
	var blade := _m(Color(0.75, 0.82, 0.95), 0.08, 0.95)
	blade.emission_enabled = true
	blade.emission = SILVER
	blade.emission_energy_multiplier = 0.25
	_ghosts.append(blade)
	for mi in w.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).material_override = blade


func _update_snake(_delta: float) -> void:
	pass


func _speed_mult() -> float:
	return 1.0


func _chase_vel(dist: float, dir_to: Vector3, sm: float) -> Vector3:
	var keep := float(_w.get("reach", 3.0)) * (0.75 if who != "CENTAUR BOW" else 0.7)
	if dist > keep:
		return dir_to * 3.6 * sm
	if who == "CENTAUR BOW" and dist < 4.0:
		return -dir_to * 2.4 * sm
	return Vector3.ZERO


func _windup_len() -> float:
	var k := windup_mult
	match atk:
		"staff":
			return (0.75 if _combo == 0 else 0.5) * k
		"lunge":
			return 0.7 * k
		"pool":
			return 0.95 * k
	return 0.6


func _recover_len() -> float:
	match atk:
		"staff":
			return 0.55
		"lunge":
			return 0.7
	return 0.8


func _pick(dist: float, dir_to: Vector3) -> void:
	var reach := float(_w.get("reach", 3.0))
	var opts: Array = []
	if float(_cd["staff"]) <= 0.0 and dist < reach + 0.8:
		opts.append_array(["staff", "staff"])
	if float(_cd["lunge"]) <= 0.0 and dist > 2.6 and dist < 8.5:
		opts.append("lunge")
	if bool(_w.get("spin", false)) and float(_cd["pool"]) <= 0.0 and dist < 3.6:
		opts.append("pool")
	if opts.is_empty():
		return
	atk = String(opts[randi() % opts.size()])
	_aim_dir = dir_to
	_combo = 0
	_set_state("windup")


func _show_atk_tele() -> void:
	match atk:
		"staff":
			var reach := float(_w.get("reach", 3.0))
			if who == "CENTAUR BOW" or who == "COMET SPEAR":
				_show_tele(_line_mesh(reach, 1.1), PARRY_COL)
			else:
				_show_tele(_fan_mesh(deg_to_rad(float(_w.get("arc", 120.0))), reach), PARRY_COL)
		"lunge":
			_show_tele(_line_mesh(6.5, 1.3), DANGER_COL)
		"pool":
			_show_tele(_fan_mesh(TAU, 3.2), DANGER_COL)


func _set_state(s: String) -> void:
	state = s
	_st = 0.0
	tele.visible = false
	match s:
		"windup":
			_show_atk_tele()
			Sfx.play("dash", -12.0, 0.1, 0, 1.5)
		"act":
			_done = false   # her vuruş yeniden değer (yoksa ilk saldırıdan sonra hiçbiri isabet etmez)
		"recover":
			_global_cd = randf_range(0.45, 0.8)
			match atk:
				"staff":
					_cd["staff"] = 1.0
				"lunge":
					_cd["lunge"] = 3.4
				"pool":
					_cd["pool"] = 5.0


func _act(_delta: float, sm: float) -> Vector3:
	match atk:
		"staff":
			if not _done and _st >= 0.06:
				_done = true
				_slash()
			if _st >= 0.18 and state == "act":
				_combo += 1
				if _combo < int(_w.get("combo", 1)) and state == "act":
					_aim_again()
					state = "windup"
					_st = 0.0
					_done = false
					_show_atk_tele()
				else:
					_set_state("recover")
			return _aim_dir * 3.0
		"lunge":
			if not _done:
				_done = true
				var ln := H.Line.new()
				ln.hero = hero
				ln.dir = _aim_dir
				ln.length = 6.5
				ln.width = 1.3
				ln.delay = 0.25
				ln.dmg = _dmg() * 1.2
				ln.col = RED
				get_parent().add_child(ln)
				ln.global_position = Vector3(global_position.x, 0, global_position.z) + _aim_dir * 0.4
			if _st >= 0.4 and state == "act":
				_set_state("recover")
			return _aim_dir * 11.0 * sm if _st < 0.35 else Vector3.ZERO
		"pool":
			if not _done:
				_done = true
				var b := H.Blast.new()
				b.hero = hero
				b.radius = 3.2
				b.delay = 0.05
				b.dmg = _dmg() * 1.3
				b.col = RED
				get_parent().add_child(b)
				b.global_position = Vector3(global_position.x, 0, global_position.z)
			if _st >= 0.3:
				_set_state("recover")
	return Vector3.ZERO


func _dmg() -> float:
	return (10.0 + 2.2 * float(zi)) * dmg_mult


## Altın vuruş: yay (ya da mızrak/yay için hat) içindeki kahramana; savuşturulursa uzun sersemler
func _slash() -> void:
	var reach := float(_w.get("reach", 3.0))
	var line := who == "CENTAUR BOW" or who == "COMET SPEAR"
	var arc := deg_to_rad(float(_w.get("arc", 120.0)))
	var fx := SlashFx.make(-arc * 0.5, arc * 0.5, 0.5, reach, PARRY_COL, 0.2)
	get_parent().add_child(fx)
	fx.global_transform = Transform3D(Basis.looking_at(_aim_dir, Vector3.UP), global_position + Vector3(0, 1.1, 0))
	Sfx.play("w_sword" if not line else "w_spear", -6.0, 0.1, 0, 0.8)
	Sfx.play("hd_mirror", -11.0, 0.06, 60)   # Adım 21: yansıma saldırısının cam tınısı
	for hh in H.targets(hero):
		var to: Vector3 = hh.global_position - global_position
		to.y = 0.0
		var dist := to.length()
		var inside := false
		if line:
			var along := to.dot(_aim_dir)
			inside = along > -0.3 and along < reach + 0.4 and absf(to.dot(Vector3(-_aim_dir.z, 0, _aim_dir.x))) < 0.85
		else:
			inside = dist <= reach + 0.4 and (dist < 0.3 or _aim_dir.angle_to(to / dist) <= arc * 0.5)
		if not inside:
			continue
		var res: String = hh.take_damage(_dmg(), to.normalized() if dist > 0.05 else _aim_dir, true)
		if res == "parried":
			stun(1.8, true)
			_knock = -_aim_dir * 3.0
			return


func _net_state(st: String, an: String) -> void:
	atk = an
	state = st
	_st = 0.0
	tele.visible = false
	if st == "windup":
		_show_atk_tele()


## Ölünce dağılır (Adsız'ın dirilişi ve bırakılması yok)
func _damage(d: float) -> void:
	if state in ["dead", "intro"]:
		return
	hp -= d
	if hp <= 0.0:
		hp = 0.0
		_die()


func _animate(delta: float) -> void:
	super._animate(delta)
	if m_eye != null:
		m_eye.emission_energy_multiplier = 0.8 + _flash * 3.0 + (1.2 if state == "windup" else 0.0)
