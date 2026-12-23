extends Node
## Boss testi: bir boss'u gerçek odasında, ekransız açar; bütün saldırılarını, savuşturmayı, evre
## geçişlerini ve ölümü gezer. Oyun koduna dokunmaz. Çalıştırma: tests/bosses.ps1 (tek boss: -Zones aquarius)
## Saldırıyı oyunun kendi _pick() işlevi seçer; test yalnız bekleme sürelerini ve kahramanın yerini ayarlar.
const ZS := ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]
const NODES := ["vis", "body_root", "head", "arm_l", "arm_r", "tele", "m_body", "m_eye"]
const EXTRA := {"libra": ["_beam", "_pans"], "aquarius": ["urn", "mane"], "scorpio": ["_tail", "mane"], "cancer": ["_pearl", "mane"], "virgo": ["_wings", "mane"], "taurus": ["_pleiades", "mane"], "pisces": ["pivot", "mane"], "leo": ["m_mane", "mane"], "aries": ["mane"], "sagittarius": ["mane"], "capricorn": ["mane"], "void": ["_snake", "_staff", "mane"]}
const DIRS := 64
## Altın uyarılı, savuşturulabilen saldırılar
const GOLD := {"aries": ["swipe"], "taurus": ["gore"], "gemini": ["slash", "jab"], "cancer": ["snap"], "leo": ["maul"], "virgo": ["reap"], "libra": ["blade"], "scorpio": ["pincer"], "sagittarius": ["kick"], "capricorn": ["horns"], "aquarius": ["slam"], "pisces": ["tail"], "void": ["staff"]}
var zone := "aquarius"
var room
var bs
var hull := {}          # ağ -> uç noktalar (en alt noktayı ucuz ve doğru bulmak için)
var dirs: Array = []
var fails: Array = []
var notes: Array = []
var out := {}
var frame := 0
var low := {}           # durum -> en alt nokta
var top := 0.0
var wide := 0.0
var hurt := 0.0
var killed := 0
var summons: Array = []
var phases: Array = []
var phase_hp: Array = []

func _ready() -> void:
	_run.call_deferred()

func _fail(s: String) -> void:
	if not s in fails:
		fails.append(s)

func _bodies() -> Array:
	if not is_instance_valid(bs):
		return []
	var a: Array = [bs.castor, bs.pollux] if zone == "gemini" else [bs]
	return a.filter(func(x): return is_instance_valid(x))

func _pts(mesh: Mesh) -> PackedVector3Array:
	if hull.has(mesh):
		return hull[mesh]
	var keep := {}
	for i in mesh.get_surface_count():
		var vs: PackedVector3Array = mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
		for d in dirs:
			var best := -1e9
			var bv := Vector3.ZERO
			for v in vs:
				var q: float = v.dot(d)
				if q > best:
					best = q
					bv = v
			keep[bv] = true
	hull[mesh] = PackedVector3Array(keep.keys())
	return hull[mesh]

func _measure() -> void:
	for b in _bodies():
		if b.state == "intro" or b.state == "dead" or b.get("_hidden") or b.get("gone"):
			continue
		if not b.global_position.is_finite() or not b.vis.global_transform.is_finite():
			_fail("konum bozuk (sayı değil): " + b.state)
			continue
		var fl := Vector2(b.global_position.x, b.global_position.z).length()
		if fl > b._bounds + 0.05:
			_fail("arena dışına çıktı: %.2f" % fl)
		var lo := 1e9
		var hi := -1e9
		var r := 0.0
		for m in b.vis.find_children("*", "MeshInstance3D", true, false):
			if m.mesh == null or m.mesh is QuadMesh or not m.is_visible_in_tree():
				continue
			var t: Transform3D = m.global_transform
			for v in _pts(m.mesh):
				var p := t * v
				lo = minf(lo, p.y)
				hi = maxf(hi, p.y)
				r = maxf(r, Vector2(p.x - b.global_position.x, p.z - b.global_position.z).length())
		if lo > 1e8:
			_fail("görünen model yok: " + b.state)
			continue
		var k: String = b.state + (":" + b.atk if b.state in ["windup", "act", "recover"] else "")
		if b.atk == "burrow" and b.state in ["act", "recover"]:
			continue   # Akrep bilerek toprağa girip çıkar
		low[k] = minf(low.get(k, 9.0), lo)
		top = maxf(top, hi)
		wide = maxf(wide, r)

func _nodes() -> void:
	for b in _bodies():
		for n in NODES + EXTRA.get(zone, []):
			var v = b.get(n)
			if v == null or (v is Object and not is_instance_valid(v)):
				_fail("eksik düğüm: " + n)
			elif v is Node and not v.is_inside_tree():
				_fail("ağaçta olmayan düğüm: " + n)

## Bir malzemeyi taşıyan görünür parça sayısı (0: uyarı ya da vurulma parlaması ekranda görünmez)
func _users(b, mat: Material) -> int:
	var c := 0
	for m in b.vis.find_children("*", "MeshInstance3D", true, false):
		if m.mesh == null or not m.is_visible_in_tree():
			continue
		var hit: bool = m.material_override == mat
		for i in m.mesh.get_surface_count():
			hit = hit or m.get_active_material(i) == mat
		c += int(hit)
	return c

func _shown(n) -> bool:
	if n == null or not is_instance_valid(n) or not n.is_visible_in_tree():
		return false
	return n.find_children("*", "MeshInstance3D", true, false).any(func(m): return m.is_visible_in_tree())

func _step(hold := false) -> void:
	frame += 1
	get_tree().root.get_node("Fx").reset()   # vuruş yavaşlatması gerçek saatle ölçülür, test beklemesin
	if is_instance_valid(room) and is_instance_valid(room.hero):
		var h = room.hero
		if h.hp < 5000.0:
			hurt += maxf(h_last - h.hp, 0.0)
		h.max_hp = 9999.0
		h.hp = 9999.0
		h_last = 9999.0
		h._invuln = maxf(h._invuln - 1.0 / 60.0, 0.0)
	if hold:
		for b in _bodies():
			b._global_cd = 9.0
	if zone == "void" and is_instance_valid(bs):
		# Adım 20 gizli boss: diriliş bu testte beklenmeden biter (ışık düzeneği work/s20/chk/adsiz.gd'de),
		# son düşüşte bırakılır (vuruşla ölmez)
		if bs.state == "fallen":
			bs._st = 99.0
		elif bs.state == "final":
			bs.release()
	if zone == "gemini" and is_instance_valid(bs):
		bs._swap_t = 99.0 if hold or not free_swap else bs._swap_t
		bs._pincer_t = maxf(bs._pincer_t, 99.0) if not free_swap else bs._pincer_t
	await get_tree().physics_frame
	if is_instance_valid(room) and is_instance_valid(room.hero):
		hurt += maxf(h_last - room.hero.hp, 0.0)
		h_last = room.hero.hp
	if frame % 3 == 0 and is_instance_valid(bs) and not bs.dead:
		_measure()

var h_last := 9999.0
var free_swap := false
var kept := {}

func _clear() -> void:
	for s in room.get_children():
		if not kept.has(s) and not s is Timer and not s in _bodies():
			s.queue_free()

func _put(b, d: float) -> void:
	var p: Vector3 = b.global_position
	var dir := Vector3(-p.x, 0, -p.z)
	dir = dir.normalized() if dir.length() > 0.5 else Vector3(1, 0, 0)
	room.hero.global_position = p + dir * d

func _idle(b, n := 240) -> bool:
	for i in n:
		if not is_instance_valid(b):
			return false
		if b.state == "chase":
			return true
		await _step(true)
	return false

## Tek saldırı. Dönüş: kayıt ya da boş (bu evrede seçilmiyor).
func _attack(b, nm: String, parry := false) -> Dictionary:
	for d in [2.4, 6.0, 8.5]:
		if not await _idle(b):
			_fail("beklemeye dönmedi: " + b.state + " " + b.atk)
			return {}
		b.global_position = Vector3(-3.0, 0, 0) if b.global_position.length() > 6.0 else b.global_position
		_put(b, d)
		for i in 25:
			await _step(true)
		_put(b, d)   # beklerken yürümüş olabilir
		for k in b._cd:
			b._cd[k] = 99.0
		if nm == "tip":
			b.balance = b.max_hp * 0.1
		else:
			b._cd[nm] = 0.0
		b._global_cd = 0.0
		hurt = 0.0
		var r := {"d": d, "windup": 0.0, "act": 0.0, "recover": 0.0, "tele": false, "eye": 0.0, "seri": 0}
		var began := false
		var last := ""
		for i in 900:
			if b.state == "windup" and b.atk != nm and not began:
				_fail("istenmeyen saldırı: " + b.atk + " (istenen " + nm + ")")
				break
			if b.state in ["windup", "act", "recover"]:
				began = true
				r[b.state] = float(r[b.state]) + 1.0 / 60.0
				if b.state == "windup":
					r["tele"] = r["tele"] or b.tele.visible
					r["eye"] = maxf(r["eye"], b.m_eye.emission_energy_multiplier)
					if last != "windup":
						r["seri"] += 1
				if parry and b.state != "recover":
					room.hero.state = "parry"
					room.hero._parry_t = 0.2
			elif b.state == "stun":
				r["stun"] = true
				room.hero.state = "free"
				for j in 400:
					if b.state != "stun":
						break
					await _step(true)
				break
			elif began or i > 40:
				break
			last = b.state
			if is_instance_valid(b) and began:
				b._global_cd = 9.0
			await _step()
		if began:
			room.hero.state = "free"
			room.hero._parry_t = 0.0
			for i in 100:
				await _step(true)   # yer tehlikeleri de çalışsın (dalga, halka, patlama)
			r["hasar"] = snappedf(hurt, 0.1)
			for k in ["windup", "act", "recover", "eye"]:
				r[k] = snappedf(r[k], 0.01)
			_clear()
			return r
	return {}

func _hit(amount: float) -> void:
	for b in _bodies():
		# ikizlerden biri tek başına düşmesin: düşme ayrıca, son evrede denenir
		b.take_hit(amount if zone != "gemini" or bs.phase >= 3 and amount > 9e5 else maxf(b.hp - 5.0, 0.0), Vector3(-1, 0, 0), 0.0, true)

func _sweep(ph: String, done: Dictionary) -> void:
	for b in _bodies():
		for nm in b._cd.keys():
			for o in _bodies():
				if o != b:
					o._global_cd = 9.0
			var r: Dictionary = await _attack(b, nm)
			if r.is_empty():
				continue
			if not done.has(nm):
				done[nm] = {}
			done[nm][ph] = r
			_nodes()

func _finish() -> void:
	out["fails"] = fails
	out["notes"] = notes
	var lk := {}
	for k in low:
		lk[k] = snappedf(low[k], 0.01)
	out["low"] = lk
	out["low_min"] = lk.values().min() if not lk.is_empty() else 0.0
	out["top"] = snappedf(top, 0.01)
	out["wide"] = snappedf(wide, 0.01)
	out["frames"] = frame
	var dir := OS.get_environment("BOSS_OUT")
	if dir == "":
		dir = "user://"
	var f := FileAccess.open(dir.path_join(zone + ".json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(out, "  "))
	f.close()
	print("BOSS ", "OK" if fails.is_empty() else "HATA", " ", zone, " saldiri=", out.get("attacks", {}).size(), " en_alt=", out["low_min"], " ", fails)
	get_tree().root.get_node("Fx").reset()
	if is_instance_valid(get_tree().current_scene):
		get_tree().current_scene.queue_free()
	for i in 3:
		await get_tree().process_frame
	for kind in ["AudioStreamPlayer", "AudioStreamPlayer2D", "AudioStreamPlayer3D"]:
		for player in get_tree().root.find_children("*", kind, true, false):
			player.stop()
	await get_tree().create_timer(0.5).timeout
	get_tree().quit(0 if fails.is_empty() else 1)

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		zone = args[0]
	seed(7)
	for i in DIRS:   # küre üstüne eşit dağılmış yönler
		var y := 1.0 - 2.0 * (i + 0.5) / DIRS
		var a := i * 2.399963
		dirs.append(Vector3(cos(a) * sqrt(1 - y * y), y, sin(a) * sqrt(1 - y * y)))
	var gd = load("res://scripts/game_data.gd")
	gd.go_load()
	gd.start_run()
	gd.run_room = ZS.find(zone) * 5 + 4
	if zone == "void":
		gd.run_room = ZS.find("scorpio") * 5 + 4
		gd.run_reward = "secret"
	get_tree().current_scene = null
	get_tree().change_scene_to_file("res://scenes/room.tscn")
	await get_tree().scene_changed
	room = get_tree().current_scene
	out["zone"] = zone
	for i in 400:
		if room.boss != null:
			break
		await _step()
	bs = room.boss
	if bs == null:
		_fail("boss doğmadı")
		await _finish()
		return
	for c in room.get_children():
		if c.get_script() != null and String(c.get_script().resource_path).ends_with("companion.gd"):
			c.queue_free()
	room.hero.set_physics_process(false)
	for q in bs.summon.get_connections():
		bs.summon.disconnect(q["callable"])   # yardımcılar ayrı testte; burada yalnız çağrı kaydedilir
	bs.summon.connect(func(k): summons.append(k))
	bs.phase_changed.connect(func(p): phases.append(p))
	bs.killed.connect(func(_b): killed += 1)
	for i in 240:
		await _step(true)
	var a: Array = _bodies()
	for b in a:
		if b.state != "chase":
			_fail("girişten çıkmadı: " + b.state)
	_nodes()
	for c in room.get_children():
		kept[c] = true
	var b0 = a[0]
	out["max_hp"] = bs.max_hp
	out["dmg_mult"] = bs.dmg_mult
	out["radius"] = b0.radius
	out["phase_th"] = bs.phase_th
	out["meshes"] = b0.vis.find_children("*", "MeshInstance3D", true, false).size()
	# ekranda görünen bağlar
	var link := {"goz": _users(b0, b0.m_eye), "govde_parlama": _users(b0, b0.m_body), "bas": _shown(b0.head), "kol_sol": _shown(b0.arm_l), "kol_sag": _shown(b0.arm_r)}
	if zone == "pisces":
		link["govde_parlama"] = _users(b0, b0.m_fish_a)
	elif zone == "sagittarius":
		link["govde_parlama"] = _users(b0, b0.m_coat)
	out["links"] = link
	if link["goz"] == 0:
		notes.append("göz uyarısı ekranda görünmüyor")
	if link["govde_parlama"] == 0:
		notes.append("vurulma parlaması ekranda görünmüyor")
	# önden ve arkadan hasar oranı
	var fr := {}
	for s in [["on", -1.0], ["arka", 1.0]]:
		await _idle(b0)
		var keep_hp: float = b0.hp
		b0.take_hit(10.0, b0._face * float(s[1]), 0.0, false)
		fr[s[0]] = snappedf(b0.last_dealt, 0.01)
		b0.hp = keep_hp
		if b0._flash < 0.9:
			_fail("vurulma parlaması başlamadı")
		await _step(true)
	out["hit"] = fr
	if bs.get("balance") != null:
		bs.balance = 0.0
	var done := {}
	var ph := 1
	var seen := []
	var guard := 0
	while guard < 6:
		guard += 1
		var tag := str(ph) if not bs.get("_reborn") else "anka"
		seen.append(tag)
		print("EVRE ", zone, " ", tag, " can=", snappedf(bs.hp / bs.max_hp, 0.01))
		await _sweep(tag, done)
		if zone == "gemini" and ph == 3:
			free_swap = true
			bs._swap_t = 0.0
			var c0: Vector3 = bs.castor.global_position
			for i in 5:
				await _step()
			out["yer_degistirme"] = bs.castor.global_position.distance_to(c0) > 1.0
			bs._swap_t = 99.0
			for t in _bodies():
				await _idle(t)
			bs._pincer_t = 0.0
			var both := false
			for i in 200:
				await _step(true)
				bs._pincer_t = 99.0 if i > 2 else bs._pincer_t
				both = both or (bs.castor.atk == "pincer" and bs.pollux.atk == "pincer")
			out["capraz_isin"] = both
			if not both:
				_fail("çapraz ışın başlamadı")
			free_swap = false
		# altın saldırı savuşturulunca sersemlesin (yalnız ilk evrede)
		if ph == 1:
			for b in _bodies():
				var gold: String = GOLD[zone].filter(func(g): return b._cd.has(g))[0]
				var r: Dictionary = await _attack(b, gold, true)
				out["parry:" + gold] = bool(r.get("stun", false))
				if not r.get("stun", false):
					_fail("savuşturma sersemletmedi: " + gold)
		# evre sonu: taban süresi dolduğu için ilk büyük vuruş yeni evreyi açar, ikincisi atlatamaz
		for b in _bodies():
			await _idle(b)
		var before: int = bs.phase
		var reborn = bs.get("_reborn")
		var steps := 0
		while is_instance_valid(bs) and not bs.dead and bs.phase == before and bs.get("_reborn") == reborn and steps < 400:
			steps += 1
			if zone == "gemini":
				var t = bs.castor if bs.castor.hp > bs.pollux.hp else bs.pollux
				t.take_hit(minf(bs.max_hp * 0.05, t.hp - 5.0 if before < 3 else 1e6), Vector3(-1, 0, 0), 0.0, true)
			else:
				bs.take_hit(bs.max_hp * 0.2, Vector3(-1, 0, 0), 0.0, true)
			await _step(true)
			if not is_instance_valid(bs) or bs.dead or (zone == "gemini" and (bs.castor.down or bs.pollux.down)):
				break
		if zone == "gemini" and ph == 3 and is_instance_valid(bs) and not bs.dead:
			var t = bs.castor if bs.castor.down else bs.pollux
			out["kardes_ofkeli"] = t.partner._enraged
			for i in 460:
				await _step(true)
			out["kardes_kalkti"] = not t.down
			if t.down:
				_fail("düşen ikiz kalkmadı")
			for i in 900:
				if bs.dead:
					break
				_hit(1e6)
				await _step(true)
		if not is_instance_valid(bs) or bs.dead:
			break
		if bs.phase == before and bs.get("_reborn") == reborn:
			_fail("evre %d bitmedi (can %.2f)" % [before, bs.hp / bs.max_hp])
			break
		ph = bs.phase
		var hp1: float = bs.hp / bs.max_hp
		phase_hp.append(snappedf(hp1, 0.001))
		for i in 100:
			await _step(true)
		if bs.phase != ph:
			_fail("evre kendiliğinden atladı")
		_hit(bs.max_hp * 5.0)
		await _step(true)
		if bs.dead or bs.phase != ph:
			_fail("6 saniyelik evre tabanı delindi (evre %d)" % ph)
	out["attacks"] = done
	out["phases"] = seen
	out["phase_hp"] = phase_hp
	out["summons"] = summons
	for b in a:
		if is_instance_valid(b):
			for nm in b._cd.keys():
				if not done.has(nm):
					_fail("hiçbir evrede çalışmadı: " + nm)
	if not (is_instance_valid(bs) and bs.dead or killed > 0):
		_fail("ölmedi")
	for i in 420:
		await _step()
	if killed != 1:
		_fail("ölüm sinyali %d kez geldi" % killed)
	if is_instance_valid(bs) or a.any(func(x): return is_instance_valid(x)):
		_fail("ölünce sahneden silinmedi")
	if is_instance_valid(room) and not room.victory:
		_fail("oda zaferi almadı")
	await _finish()
