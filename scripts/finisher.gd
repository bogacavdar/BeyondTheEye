extends RefCounted
## BİTİRİCİ (docs/DOVUS_PLANI.md, 3. adım): diz çökmüş düşmanın yanında ağır saldırı tuşu, silaha özel son darbeyi başlatır.
## Kahraman bu sırada dokunulmazdır; darbe diz çöküşü bitirir. Önce kombo mu, hemen bitirici mi: karar oyuncunun.
## Hasarın tamamı son darbede iner (ara vuruşlar yalnız görüntü): boss evre değiştirirse darbe boşa gitmez.

const GameData = preload("res://scripts/game_data.gd")
const Poise = preload("res://scripts/poise.gd")
const SlashFx = preload("res://scripts/slash_fx.gd")
const HitFx = preload("res://scripts/hit_fx.gd")

## dur: süre, hit: darbenin anı, gap: düşmanın kenarına uzaklık, k: ağır saldırının kaç katı, far: başlama uzaklığı
const MOVES := {
	"STAR SWORD": {"dur": 0.95, "hit": 0.58, "gap": 0.9, "k": 3.0, "far": 3.2},
	"MOON SCYTHE": {"dur": 1.0, "hit": 0.48, "gap": 1.2, "k": 3.0, "far": 3.6},
	"SUN MACE": {"dur": 1.1, "hit": 0.60, "gap": 0.8, "k": 3.0, "far": 3.4},
	"COMET SPEAR": {"dur": 1.05, "hit": 0.70, "gap": 1.8, "k": 2.8, "far": 4.2},
	"METEOR CHAIN": {"dur": 1.15, "hit": 0.76, "gap": 1.5, "k": 4.2, "far": 3.8},
	"CENTAUR BOW": {"dur": 1.0, "hit": 0.60, "gap": 3.0, "k": 2.2, "far": 9.0},
}
## Duruş anahtarları: [an, dönüş, sıçrama, gövde eğimi, silah yönü, silah açısı, sağ kol, dirsek, sol kol, sol dirsek, çökme, adım]
const ARM := Vector3(0.12, 0.0, 0.18)
const OFF := Vector3(0.03, 0.0, -0.14)
const KEYS := {
	# içinden geçen tek kesik; kılıç durur, darbe arkada patlar
	"STAR SWORD": [
		[0.20, -0.45, 0.0, -0.22, -1.9, -1.5, Vector3(0.5, -0.5, 0.5), 1.25, Vector3(0.9, 0.3, -0.3), 0.9, 0.22, 0.30],
		[0.26, -0.45, 0.0, -0.30, -1.9, -1.5, Vector3(0.5, -0.5, 0.5), 1.25, Vector3(0.9, 0.3, -0.3), 0.9, 0.24, 0.34],
		[0.35, 0.35, 0.0, -0.40, 1.5, -1.57, Vector3(1.5, 0.6, 0.35), 0.08, Vector3(-0.6, 0.0, -0.6), 0.3, 0.24, 0.40],
		[0.66, 0.30, 0.0, -0.34, 1.6, -1.65, Vector3(1.4, 0.7, 0.45), 0.08, Vector3(-0.5, 0.0, -0.6), 0.3, 0.22, 0.40]],
	# alttan biçip kendi çevresinde yükselen dönüş
	"MOON SCYTHE": [
		[0.24, -0.75, 0.0, -0.28, -2.1, -2.0, Vector3(0.4, -0.5, 0.6), 0.5, Vector3(0.7, 0.4, -0.2), 0.8, 0.26, 0.34],
		[0.36, 2.4, 0.35, -0.10, 1.9, -1.7, Vector3(1.4, 0.0, 0.4), 0.15, Vector3(0.2, 0.0, -0.9), 0.4, 0.05, 0.20],
		[0.48, 6.6, 0.55, -0.05, 7.0, -1.2, Vector3(1.9, 0.3, 0.3), 0.1, Vector3(-0.3, 0.0, -0.9), 0.3, 0.05, 0.15],
		[0.64, 6.9, 0.0, -0.30, 7.6, -1.0, Vector3(1.9, 0.5, 0.4), 0.2, Vector3(-0.5, 0.0, -0.8), 0.3, 0.26, 0.38]],
	# yükselip tepeden çakılma
	"SUN MACE": [
		[0.24, 0.0, 0.0, 0.06, -0.1, 0.5, Vector3(2.2, 0.0, 0.25), 0.9, Vector3(1.6, 0.3, -0.1), 0.8, 0.28, 0.20],
		[0.46, 0.0, 1.75, 0.20, 0.0, 0.9, Vector3(2.95, 0.0, 0.15), 0.5, Vector3(2.6, 0.3, 0.1), 0.5, 0.0, 0.16],
		[0.60, 0.0, 0.0, -0.58, 0.0, -2.05, Vector3(1.15, 0.0, 0.1), 0.06, Vector3(1.0, 0.3, 0.0), 0.2, 0.32, 0.38],
		[0.84, 0.0, 0.0, -0.54, 0.0, -2.05, Vector3(1.1, 0.0, 0.1), 0.08, Vector3(0.9, 0.3, 0.0), 0.3, 0.30, 0.38]],
	# sapla, tut, yukarı sök
	"COMET SPEAR": [
		[0.20, -0.25, 0.0, 0.02, 0.0, -1.57, Vector3(-0.55, 0.0, 0.12), 1.67, Vector3(1.1, 0.3, 0.0), 0.5, 0.16, 0.26],
		[0.29, 0.15, 0.0, -0.36, 0.0, -1.62, Vector3(1.6, 0.0, 0.12), 0.05, Vector3(-0.5, 0.0, -0.5), 0.3, 0.22, 0.42],
		[0.54, 0.15, 0.0, -0.40, 0.0, -1.70, Vector3(1.5, 0.0, 0.12), 0.15, Vector3(0.9, 0.5, 0.0), 0.6, 0.26, 0.42],
		[0.70, -0.55, 0.25, 0.22, -0.3, 0.15, Vector3(2.7, -0.2, 0.3), 0.15, Vector3(1.5, 0.3, -0.5), 0.4, 0.0, 0.22],
		[0.84, -0.50, 0.0, 0.12, -0.35, 0.25, Vector3(2.6, -0.3, 0.4), 0.25, Vector3(0.6, 0.0, -0.6), 0.4, 0.14, 0.30]],
	# başın üstünde hızlanan iki tur, sonra meteor iner
	"METEOR CHAIN": [
		[0.16, 0.0, 0.0, 0.05, -0.5, -1.45, Vector3(2.5, 0.0, 0.3), 0.3, Vector3(0.5, 0.0, -0.7), 0.5, 0.12, 0.26],
		[0.62, 0.0, 0.0, 0.10, 12.3, -1.45, Vector3(2.8, 0.0, 0.25), 0.2, Vector3(0.7, 0.0, -0.8), 0.5, 0.16, 0.30],
		[0.68, 0.0, 0.3, 0.16, 12.57, 0.3, Vector3(2.9, 0.0, 0.15), 0.3, Vector3(1.4, 0.0, -0.4), 0.5, 0.0, 0.24],
		[0.76, 0.0, 0.0, -0.50, 12.57, -1.95, Vector3(1.2, 0.0, 0.1), 0.06, Vector3(-0.5, 0.0, -0.6), 0.3, 0.30, 0.40],
		[0.94, 0.0, 0.0, -0.46, 12.57, -1.95, Vector3(1.2, 0.0, 0.1), 0.08, Vector3(-0.4, 0.0, -0.6), 0.3, 0.28, 0.40]],
	# uzun geriliş, tek ok
	"CENTAUR BOW": [
		[0.16, 0.0, 0.0, 0.0, 0.0, 0.0, Vector3(1.58, -0.14, 0.12), 0.04, Vector3(1.41, -0.58, -0.29), 0.3, 0.10, 0.28],
		[0.52, 0.0, 0.0, 0.10, 0.0, 0.0, Vector3(1.58, -0.14, 0.12), 0.04, Vector3(-0.30, -0.58, -0.29), 2.25, 0.26, 0.40],
		[0.60, 0.0, 0.0, 0.10, 0.0, 0.0, Vector3(1.58, -0.14, 0.12), 0.04, Vector3(-0.35, -0.58, -0.29), 2.3, 0.26, 0.40],
		[0.66, 0.0, 0.0, 0.16, 0.0, 0.1, Vector3(1.75, -0.14, 0.2), 0.04, Vector3(-0.2, -0.4, -1.0), 0.4, 0.22, 0.40],
		[0.80, 0.0, 0.0, 0.12, 0.0, 0.1, Vector3(1.7, -0.14, 0.2), 0.04, Vector3(-0.2, -0.3, -0.9), 0.4, 0.20, 0.38]],
}


static func move_of(h) -> Dictionary:
	return MOVES.get(h.weapon_id, MOVES["STAR SWORD"])


## Bitiricinin ulaşacağı, diz çökmüş en uygun düşman (yoksa null)
static func target(h):
	var best = null
	var bs := 99.0
	var far := float(move_of(h)["far"])
	for e in h.get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or e.dead:
			continue
		var p = e.get_node_or_null("Poise")
		if p == null or not p.kneeling or p.taken or p.left < 0.12:
			continue
		var to: Vector3 = e.global_position - h.global_position
		to.y = 0.0
		var gap := to.length() - float(e.radius)
		if gap > far:
			continue
		var ang: float = h.aim.angle_to(to.normalized()) if to.length() > 0.1 else 0.0
		if ang > 1.9 and gap > 1.6 and GameData.input_mode == "mouse":
			continue   # fareyle başka yöne nişan alan oyuncu arkadaki uzak düşmana dönmez
		var sc := gap + ang
		if sc < bs:
			bs = sc
			best = e
	return best


## Başlat; bitirici yoksa false
static func start(h) -> bool:
	if h.remote or h.dead or h.frozen:
		return false
	var e = target(h)
	if e == null:
		return false
	var m := move_of(h)
	var p = e.get_node("Poise")
	p.hold(float(m["hit"]) + 0.5)
	var dir: Vector3 = e.global_position - h.global_position
	dir.y = 0.0
	dir = dir.normalized() if dir.length() > 0.1 else h.aim
	dir = _seen(h, e, dir, float(e.radius) + float(m["gap"]))
	h.fin = {"e": e, "t": 0.0, "m": m, "dir": dir, "from": h.global_position, "hit": false, "beat": 0, "id": String(h.weapon_id) if KEYS.has(h.weapon_id) else "STAR SWORD"}
	h._hop_on = false
	h._leap_h = 0.0
	h.dash_t = 0.0
	h._dash_win = 0.0
	h._queued = ""
	h._pull_t = 0.0
	h.state = "finish"
	h.last_move = "finisher"
	h.last_atk_kind = "heavy"
	h._invuln = maxf(h._invuln, float(m["dur"]) + 0.3)
	Sfx.play("swing", -6.0, 0.03, 0, h._swing_pitch() * 0.6)
	load("res://scripts/juice.gd").zoom_punch(5.0, float(m["hit"]) * 1.6)
	return true


## İri düşman kahramanı kameradan saklamasın: arkadan başlayan bitirici, kameranın gördüğü yana kayar
static func _seen(h, e, dir: Vector3, d: float) -> Vector3:
	if h.camera == null or not is_instance_valid(h.camera):
		return dir
	var c: Vector3 = h.camera.global_position - e.global_position
	c.y = 0.0
	if c.length() < 0.1:
		return dir
	c = c.normalized()
	var off := -dir
	var ang := off.signed_angle_to(c, Vector3.UP)
	var over := absf(ang) - 1.25
	if over <= 0.0:
		return dir
	for s in [1.0, -1.0]:
		var turn: float = over * signf(ang) if s > 0.0 else -(TAU - absf(ang) - 1.25) * signf(ang)
		var q: Vector3 = e.global_position + off.rotated(Vector3.UP, turn) * d
		if Vector2(q.x, q.z).length() <= h.bound_radius:
			return dir.rotated(Vector3.UP, turn)
	return dir


static func tick(h, delta: float) -> void:
	var f: Dictionary = h.fin
	var m: Dictionary = f["m"]
	var was := float(f["t"])
	var t := was + delta
	f["t"] = t
	h._invuln = maxf(h._invuln, 0.3)
	h._pull_t = 0.0
	h.velocity = Vector3.ZERO
	var dir: Vector3 = f["dir"]
	h.aim = dir
	h.pivot.rotation.y = lerp_angle(h.pivot.rotation.y, atan2(-dir.x, -dir.z), minf(22.0 * delta, 1.0))
	var e = f["e"]
	var ok: bool = is_instance_valid(e) and not e.dead
	if ok:
		f["at"] = e.global_position
		f["r"] = float(e.radius)
	_place(h, f, t)
	_beats(h, f, was, t)
	if not f["hit"] and t >= float(m["hit"]):
		f["hit"] = true
		if ok:
			_land(h, e, f)
	if t >= float(m["dur"]):
		h._leap_h = 0.0
		h.state = "free"
		h._combo_i = 0
		h.fin = {}


## Kahramanın yeri: önce doğru uzaklığa süzülür; kılıç düşmanın içinden öbür yana geçer
static func _place(h, f: Dictionary, t: float) -> void:
	if not f.has("at"):
		return
	var at: Vector3 = f["at"]
	at.y = 0.0
	var dir: Vector3 = f["dir"]
	var m: Dictionary = f["m"]
	var reach := float(f["r"]) + float(m["gap"])
	var from: Vector3 = f["from"]
	var spot := at - dir * reach
	if f["id"] == "CENTAUR BOW":
		spot = at - dir * maxf(reach, minf(from.distance_to(at), reach + 4.0))
	# yay çizerek süzülür: yana kayarken düşmanın içinden geçmez
	var k := smoothstep(0.0, 0.18, t)
	var o0 := from - at
	var o1 := spot - at
	var p := spot
	if o0.length() > 0.1 and k < 1.0:
		p = at + o0.normalized().rotated(Vector3.UP, o0.signed_angle_to(o1, Vector3.UP) * k) * lerpf(o0.length(), o1.length(), k)
	if f["id"] == "STAR SWORD" and t > 0.26:
		if not f.has("end"):
			f["end"] = _clear_side(h, at, dir, reach + 0.5)
		p = spot.lerp(f["end"], smoothstep(0.26, 0.35, t))
	elif f["id"] == "CENTAUR BOW" and t > float(m["hit"]):
		p = spot - dir * 0.7 * smoothstep(0.0, 0.2, t - float(m["hit"]))
	var fl := Vector2(p.x, p.z).limit_length(h.bound_radius)
	h.global_position = Vector3(fl.x, 0.0, fl.y)


## Öbür yan arenanın dışındaysa en yakın boş yana çıkar
static func _clear_side(h, at: Vector3, dir: Vector3, d: float) -> Vector3:
	for a in [0.0, 0.7, -0.7, 1.3, -1.3, 2.0, -2.0]:
		var q: Vector3 = at + dir.rotated(Vector3.UP, a) * d
		if Vector2(q.x, q.z).length() <= h.bound_radius:
			return q
	return at - dir * d


static func _col(h) -> Color:
	return h._slash_col().lerp(Poise.LINE, 0.6)


## Dik ya da eğik hilal: tilt = vuruş düzleminin yatıklığı
static func _arc(h, at: Vector3, dir: Vector3, tilt: float, a0: float, a1: float, r: float, life := 0.3) -> void:
	var fx := SlashFx.make(a0, a1, r * 0.25, r, _col(h), life)
	h.get_parent().add_child(fx)
	fx.global_transform = Transform3D(Basis.looking_at(dir, Vector3.UP) * Basis(Vector3(0, 0, 1), tilt), at)


## Ara vuruşlar: ses ve iz, hasar yok
static func _beats(h, f: Dictionary, was: float, t: float) -> void:
	var dir: Vector3 = f["dir"]
	var up := Vector3(0, 1.1, 0)
	var at: Vector3 = f.get("at", h.global_position)
	match f["id"]:
		"STAR SWORD":
			if was < 0.27 and t >= 0.27:
				_arc(h, at + up, dir, 0.35, -1.9, 1.9, float(f["r"]) + 2.3, 0.36)
				Sfx.play("dash", -6.0, 0.03, 0, 1.5)
				Sfx.play("cut", -2.0, 0.04, 0, 1.25)
		"MOON SCYTHE":
			for b in [[0.27, -0.35, 0.9], [0.38, 0.55, 1.1]]:
				if was < b[0] and t >= b[0]:
					_arc(h, h.global_position + up, dir, b[1], -2.6, 2.6, 3.4, 0.34)
					Sfx.play("swing", -5.0, 0.04, 0, b[2])
		"SUN MACE":
			if was < 0.26 and t >= 0.26:
				Sfx.play("dash", -8.0, 0.03, 0, 0.7)
		"COMET SPEAR":
			if was < 0.27 and t >= 0.27 and f.has("r"):
				HitFx.impact(h.get_parent(), at + up - dir * float(f["r"]) * 0.6, dir, _col(h), false)
				Sfx.play("stab", 0.0, 0.04, 0, 0.85)
				Fx.hitstop(0.07)
				Fx.shake_dir(0.35, dir)
		"METEOR CHAIN":
			for b in [[0.20, 1.0], [0.36, 1.2], [0.50, 1.45], [0.62, 1.7]]:
				if was < b[0] and t >= b[0]:
					_arc(h, h.global_position + Vector3(0, 2.1, 0), dir, 0.0, -2.9, 2.9, 2.2, 0.2)
					Sfx.play("swing", -7.0, 0.03, 0, b[1])
		"CENTAUR BOW":
			if was < 0.18 and t >= 0.18:
				Sfx.play("w_bow", -6.0, 0.03, 0, 0.55)


## Son darbe
static func _land(h, e, f: Dictionary) -> void:
	var dir: Vector3 = f["dir"]
	var m: Dictionary = f["m"]
	var at: Vector3 = e.global_position
	var mid := at + Vector3(0, 1.1, 0)
	var id: String = f["id"]
	var res: Array = h.calc_damage(float(h.kit["heavy"]["dmg"]) * float(m["k"]), float(h.st["heavy_dmg"]), h._attack_mult(true))
	var p = e.get_node_or_null("Poise")
	if "hit_src" in e:
		e.hit_src = "arrow"   # ağır sayılır (ayna, kalkan)
	e.take_hit(float(res[0]), dir, 9.0, true, true)
	h._on_dealt(float(res[0]), e)
	h._after_hit(float(res[0]), e, true)
	if p != null and is_instance_valid(p):
		p.finish()
	h.finished.emit(e)
	var par = h.get_parent()
	match id:
		"SUN MACE", "METEOR CHAIN":
			_crack(par, at - dir * float(e.radius) * 0.5, 3.6 if id == "SUN MACE" else 2.8, _col(h))
			Sfx.play("crush", 1.0, 0.03, 0, 0.6 if id == "SUN MACE" else 0.8)
			Sfx.play("boom", -7.0, 0.03, 0, 0.75)
			_debris(par, e, at, 14 if id == "SUN MACE" else 10)
		"COMET SPEAR":
			_arc(h, h.global_position + Vector3(0, 1.0, 0) + dir * 0.6, dir, PI * 0.5, -0.9, 1.5, 3.4, 0.34)
			Sfx.play("stab", 0.0, 0.03, 0, 1.15)
			Sfx.play("cut", -2.0, 0.03, 0, 0.8)
		"CENTAUR BOW":
			_streak(h, h.global_position + Vector3(0, 1.2, 0), dir, h.global_position.distance_to(at) + 5.0)
			Sfx.play("bowshot", 0.0, 0.03, 0, 0.6)
			Sfx.play("stab", 0.0, 0.03, 0, 0.8)
		_:
			# kılıç ve orak: gövdede çaprazlanan iki kesik
			for s in [0.75, -0.75]:
				_arc(h, mid, dir, s, -1.3, 1.3, 2.4, 0.32)
			Sfx.play("cut", 0.0, 0.03, 0, 0.75)
	HitFx.impact(par, mid - dir * 0.3, dir, _col(h), true)
	Sfx.play("finisher", -2.0, 0.03, 0, h._swing_pitch() * 0.8)
	Sfx.play("heavyhit", -2.0, 0.03, 0, 0.7)
	Fx.hitstop(0.2)
	Fx.slowmo(0.35, 0.28, 0.2)
	Fx.shake_dir(0.85, dir)


## Zemin kırığı: darbe noktasından dağılan koyu çatlaklar; ilk anda içleri silah renginde parlar
static func _crack(par, at: Vector3, r: float, col: Color) -> void:
	var paths := []
	var n := 9
	for i in n:
		var a := TAU * (float(i) + randf_range(-0.3, 0.3)) / float(n)
		var ln := r * randf_range(0.55, 1.0)
		var p := Vector2.from_angle(a) * 0.2
		var line := [p]
		for k in 5:
			a += randf_range(-0.55, 0.55)
			p += Vector2.from_angle(a) * ln / 5.0
			line.append(p)
			if k == 2:
				var b := a + (0.8 if randf() < 0.5 else -0.8)
				paths.append([[p, p + Vector2.from_angle(b) * ln * 0.18, p + Vector2.from_angle(b * 1.05) * ln * 0.32], 0.05])
		paths.append([line, 0.1])
	for glow in [false, true]:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for q in paths:
			var l: Array = q[0]
			for k in l.size() - 1:
				var w0: float = q[1] * (1.0 - float(k) / (l.size() - 1)) * (0.45 if glow else 1.0)
				var w1: float = q[1] * (1.0 - float(k + 1) / (l.size() - 1)) * (0.45 if glow else 1.0)
				var d: Vector2 = (l[k + 1] - l[k]).normalized().orthogonal()
				var v := [l[k] - d * w0, l[k] + d * w0, l[k + 1] + d * w1, l[k + 1] - d * w1]
				for j in [0, 1, 2, 0, 2, 3]:
					st.add_vertex(Vector3(v[j].x, 0.0, v[j].y))
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		m.render_priority = 1 if glow else 0
		m.albedo_color = col if glow else Color(0.01, 0.01, 0.02, 0.92)
		mi.material_override = m
		par.add_child(mi)
		mi.global_position = Vector3(at.x, 0.05 if glow else 0.04, at.z)
		var tw := mi.create_tween()
		tw.tween_interval(0.12 if glow else 1.6)
		tw.tween_property(m, "albedo_color:a", 0.0, 0.45 if glow else 0.9)
		tw.tween_callback(mi.queue_free)


static func _debris(par, e, at: Vector3, n: int) -> void:
	var I = load("res://scripts/impact_fx.gd")
	var fam := String(I.family_of(e)[0])
	for i in 4:
		var d := Vector3(cos(TAU * i / 4.0 + 0.5), 0.5, sin(TAU * i / 4.0 + 0.5)).normalized()
		I.burst(par, fam, at + Vector3(d.x, 0.2, d.z), d, n, 1.5, 28.0, I.model_cols(e))


## Okun izi: ince, hızla sönen tek çizgi
static func _streak(h, from: Vector3, dir: Vector3, ln: float) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = HitFx.shard_mesh()
	var mat: StandardMaterial3D = HitFx._glow(_col(h).lerp(Color.WHITE, 0.5), true)
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	h.get_parent().add_child(mi)
	mi.global_transform = Transform3D(Basis.looking_at(dir, Vector3.UP), from + dir * ln * 0.5)
	mi.scale = Vector3(0.28, 0.28, ln)
	var tw := mi.create_tween().set_parallel(true)
	tw.tween_property(mi, "scale", Vector3(0.02, 0.02, ln), 0.3).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.3)
	tw.chain().tween_callback(mi.queue_free)


# ---------------------------------------------------------------- duruş

static func pose(h) -> void:
	var f: Dictionary = h.fin
	if f.is_empty():
		return
	var keys: Array = KEYS[f["id"]]
	var t := float(f["t"])
	var dur := float(f["m"]["dur"])
	var ranged: bool = f["id"] == "CENTAUR BOW"
	var full := roundf(float(keys[-1][1]) / TAU) * TAU
	var spin := roundf(float(keys[-1][4]) / TAU) * TAU
	var a: Array = [0.0, 0.0, 0.0, -0.045, -0.5, -0.42, ARM, 0.43, OFF, 0.24, 0.018, 0.084]
	var b: Array = [dur, full, 0.0, -0.045, spin - 0.5, -0.42, ARM, 0.43, OFF, 0.24, 0.018, 0.084]
	for k in keys:
		if t < float(k[0]):
			b = k
			break
		a = k
	var w := smoothstep(float(a[0]), float(b[0]), t)
	var v := []
	for i in range(1, 12):
		v.append(lerp(a[i], b[i], w))
	h._leap_h = v[1]
	h._stance(v[9], v[10], 0.0)
	h.motion.rotation.y = v[0]
	h.body.rotation.x = v[2]
	h.chest.rotation.y = 0.0
	h.head.rotation = Vector3(-v[2] * 0.7, 0.0, 0.0)
	h.blade_pivot.rotation.y = v[3]
	h.sword.rotation.x = v[4]
	h.sh_r.rotation = v[5]
	h.el_r.rotation.x = v[6]
	h.sh_l.rotation = v[7]
	h.el_l.rotation.x = v[8]
	h.cape.rotation.x -= 0.5 * clampf(float(v[1]) + absf(float(b[1]) - float(a[1])) * 0.2, 0.0, 1.0)
