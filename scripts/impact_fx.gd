extends RefCounted
## MALZEMEYE GÖRE VURUŞ VE ÖLÜM TEPKİLERİ (Adım 16, 1. aşama)
## Her düşman ve boss bir malzeme ailesine bağlıdır: vuruşta o ailenin parçacığı saçılır (kan yok; altın kırık küçük ortak imza olarak kalır).
## Ölüm dört türdür: parçalanma (taş, buz, metal), dağılma (su, kum, zehir), savrulma (hafif ve kanatlı), çöküş (devler).
## Parçacıklar havuzdan gelir (yeni düğüm açılmaz); kalabalık odada son 0,6 sn'deki parçacık sayısı bütçeyle sınırlanır.
## Hasar, can, süre, duraklama, geri itme ve çarpışmaya dokunmaz; yalnız görüntü ve ses.

const GameData = preload("res://scripts/game_data.gd")

## aile: renkler, parça biçimi, hız, yerçekimi, ömür, ışıma, ses katmanı (yalnız klasördeki lisanslı kayıtlar)
const FAM := {
	"stone":    {"c": [Color(0.3, 0.27, 0.24), Color(0.46, 0.41, 0.35)], "shape": "chunk", "v": [3.0, 6.5], "g": -20.0, "life": 0.7, "glow": 0.0, "snd": "crush", "sdb": -15.0, "sp": 1.15},
	"ice":      {"c": [Color(0.45, 0.78, 1.0), Color(0.75, 0.92, 1.0)], "shape": "shard", "v": [3.5, 7.5], "g": -16.0, "life": 0.65, "glow": 0.5, "snd": "parry", "sdb": -20.0, "sp": 1.9},
	"water":    {"c": [Color(0.12, 0.45, 0.95), Color(0.35, 0.7, 1.0)], "shape": "drop", "v": [2.5, 6.0], "g": -14.0, "life": 0.6, "glow": 0.0, "snd": "", "sdb": 0.0, "sp": 1.0},
	"feather":  {"c": [Color(0.95, 0.95, 0.98), Color(0.85, 0.82, 0.95)], "shape": "flat", "v": [1.5, 3.5], "g": -1.6, "life": 1.1, "glow": 0.0, "snd": "", "sdb": 0.0, "sp": 1.0},
	"straw":    {"c": [Color(0.82, 0.62, 0.2), Color(0.62, 0.45, 0.15)], "shape": "stalk", "v": [2.0, 5.0], "g": -9.0, "life": 0.8, "glow": 0.0, "snd": "cut", "sdb": -18.0, "sp": 1.3},
	"ember":    {"c": [Color(1.0, 0.38, 0.05), Color(1.0, 0.62, 0.15)], "shape": "spark", "v": [2.0, 5.5], "g": 2.5, "life": 0.7, "glow": 1.6, "snd": "", "sdb": 0.0, "sp": 1.0},
	"petal":    {"c": [Color(0.95, 0.35, 0.55), Color(0.4, 0.72, 0.28)], "shape": "flat", "v": [1.8, 4.0], "g": -2.2, "life": 1.0, "glow": 0.0, "snd": "", "sdb": 0.0, "sp": 1.0},
	"metal":    {"c": [Color(1.0, 0.75, 0.35), Color(1.0, 0.9, 0.7)], "shape": "streak", "v": [5.0, 10.0], "g": -18.0, "life": 0.35, "glow": 2.5, "snd": "parry", "sdb": -17.0, "sp": 1.45},
	"venom":    {"c": [Color(0.3, 0.9, 0.12), Color(0.15, 0.6, 0.1)], "shape": "drop", "v": [2.0, 5.0], "g": -12.0, "life": 0.6, "glow": 0.8, "snd": "", "sdb": 0.0, "sp": 1.0},
	"stardust": {"c": [Color(0.7, 0.5, 1.0), Color(1.0, 0.85, 0.5)], "shape": "dot", "v": [1.5, 4.0], "g": 1.0, "life": 0.9, "glow": 1.8, "snd": "", "sdb": 0.0, "sp": 1.0},
	"sand":     {"c": [Color(0.88, 0.76, 0.5), Color(0.75, 0.62, 0.38)], "shape": "grain", "v": [2.0, 4.5], "g": -7.0, "life": 0.8, "glow": 0.0, "snd": "", "sdb": 0.0, "sp": 1.0},
}

## 49 düşman: bölge -> rol -> [aile, ölüm türü]. Taşçık (Taş Golemi parçası) ayrı.
const ENEMY := {
	"aries":       {"shade": ["ember", "disperse"], "caster": ["ember", "blow"], "leaper": ["stone", "shatter"], "brute": ["metal", "collapse"]},
	"taurus":      {"shade": ["petal", "blow"], "caster": ["petal", "blow"], "leaper": ["sand", "disperse"], "brute": ["stone", "shatter"]},
	"gemini":      {"shade": ["stardust", "disperse"], "caster": ["feather", "blow"], "leaper": ["feather", "blow"], "brute": ["metal", "shatter"]},
	"cancer":      {"shade": ["stone", "shatter"], "caster": ["water", "disperse"], "leaper": ["water", "disperse"], "brute": ["stone", "collapse"]},
	"leo":         {"shade": ["ember", "blow"], "caster": ["ember", "blow"], "leaper": ["sand", "disperse"], "brute": ["ember", "collapse"]},
	"virgo":       {"shade": ["straw", "blow"], "caster": ["straw", "blow"], "leaper": ["petal", "blow"], "brute": ["straw", "collapse"]},
	"libra":       {"shade": ["metal", "shatter"], "caster": ["metal", "shatter"], "leaper": ["feather", "blow"], "brute": ["metal", "shatter"]},
	"scorpio":     {"shade": ["venom", "disperse"], "caster": ["venom", "disperse"], "leaper": ["venom", "disperse"], "brute": ["venom", "collapse"]},
	"sagittarius": {"shade": ["metal", "collapse"], "caster": ["feather", "blow"], "leaper": ["feather", "blow"], "brute": ["metal", "collapse"]},
	"capricorn":   {"shade": ["ice", "shatter"], "caster": ["ice", "shatter"], "leaper": ["ice", "shatter"], "brute": ["ice", "collapse"]},
	"aquarius":    {"shade": ["stardust", "blow"], "caster": ["stardust", "disperse"], "leaper": ["water", "disperse"], "brute": ["metal", "shatter"]},
	"pisces":      {"shade": ["water", "disperse"], "caster": ["water", "disperse"], "leaper": ["water", "blow"], "brute": ["water", "collapse"]},
}
const PEBBLE := ["stone", "shatter"]
## 12 boss (vuruş parçacığı; ölüm töreni değişmez)
const BOSS := {"aries": "ember", "taurus": "stone", "gemini": "metal", "castor": "metal", "pollux": "metal", "cancer": "stone",
	"leo": "ember", "virgo": "straw", "libra": "metal", "scorpio": "venom", "sagittarius": "metal", "capricorn": "ice",
	"aquarius": "water", "pisces": "water"}

const POOL_N := 40          # havuzdaki yayıcı sayısı (en eskisi yeniden kullanılır)
const BUDGET := 260         # son 0,6 sn'de en çok parçacık (kalabalık oda üst sınırı)
const WINDOW_MS := 600

static var _pool: Array = []
static var _pool_world: Node3D
static var _next := 0
static var _meshes := {}
static var _mats := {}
static var _recent: Array = []   # [zaman ms, parçacık]
static var spawned := 0          # testler için: toplam istenen / verilen
static var granted := 0


static func on() -> bool:
	return not GameData.legacy_hitfx


## Düğümün ailesi ve ölüm türü: [aile, ölüm]
static func family_of(n) -> Array:
	if n == null or not is_instance_valid(n):
		return ["stardust", "disperse"]
	var k := String(n.get("kind")) if n.get("kind") != null else ""
	var z := String(n.get("zone")) if n.get("zone") != null else ""
	if bool(n.get("pebble")) if n.get("pebble") != null else false:
		return PEBBLE
	if ENEMY.has(z) and ENEMY[z].has(k):
		return ENEMY[z][k]
	if BOSS.has(k):
		return [BOSS[k], "collapse"]
	return ["stardust", "disperse"]


static func _mesh(shape: String) -> Mesh:
	if _meshes.has(shape):
		return _meshes[shape]
	var m: Mesh
	match shape:
		"chunk", "rock":
			m = _rock_mesh(0.06)
		"shard":
			var p := PrismMesh.new()
			p.size = Vector3(0.07, 0.18, 0.04)
			m = p
		"drop", "dot":
			var s := SphereMesh.new()
			s.radius = 0.04 if shape == "drop" else 0.03
			s.height = s.radius * 2.0
			s.radial_segments = 6
			s.rings = 3
			m = s
		"flat":
			var q := BoxMesh.new()
			q.size = Vector3(0.1, 0.01, 0.06)
			m = q
		"stalk":
			var st := BoxMesh.new()
			st.size = Vector3(0.025, 0.025, 0.2)
			m = st
		"spark", "streak":
			var sk := BoxMesh.new()
			sk.size = Vector3(0.03, 0.03, 0.16 if shape == "streak" else 0.07)
			m = sk
		_:
			var g := BoxMesh.new()
			g.size = Vector3(0.035, 0.035, 0.035)
			m = g
	_meshes[shape] = m
	return m


## Düzensiz kaya kırığı: köşeleri rastgele itilmiş, düz gölgeli alçak çokyüzlü (tek ağ; parçacık dönüşüyle her biri farklı görünür)
static func _rock_mesh(r: float) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1607
	var ico := [Vector3(-1, 1.618, 0), Vector3(1, 1.618, 0), Vector3(-1, -1.618, 0), Vector3(1, -1.618, 0),
		Vector3(0, -1, 1.618), Vector3(0, 1, 1.618), Vector3(0, -1, -1.618), Vector3(0, 1, -1.618),
		Vector3(1.618, 0, -1), Vector3(1.618, 0, 1), Vector3(-1.618, 0, -1), Vector3(-1.618, 0, 1)]
	var faces := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
		[3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
	var vs := []
	for v in ico:
		var k := rng.randf_range(0.6, 1.25)
		vs.append(Vector3(v.x * k * 1.15, v.y * k * 0.7, v.z * k).normalized() * r * rng.randf_range(0.75, 1.3))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f in faces:
		var a: Vector3 = vs[f[0]]
		var b: Vector3 = vs[f[1]]
		var c: Vector3 = vs[f[2]]
		var n := (b - a).cross(c - a).normalized()
		for p in [a, b, c]:
			st.set_normal(n)
			st.add_vertex(p)
	return st.commit()


static var _tex_avg := {}
## Modelin kendi renkleri: görünen yüzeylerin ortalaması (doku varsa dokunun ortalama rengi) ve biraz koyusu
static func model_cols(e) -> Array:
	var acc := Vector3.ZERO
	var w := 0.0
	var vis: Node3D = e.vis
	for mi in vis.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null or not mi.is_visible_in_tree():
			continue
		for i in mi.mesh.get_surface_count():
			var m = mi.get_active_material(i)
			if not (m is BaseMaterial3D):
				continue
			var c: Color = (m as BaseMaterial3D).albedo_color
			var tx: Texture2D = (m as BaseMaterial3D).albedo_texture
			if tx != null:
				if not _tex_avg.has(tx):
					var im := tx.get_image()
					if im != null:
						if im.is_compressed():
							im.decompress()
						im.resize(1, 1, Image.INTERPOLATE_BILINEAR)
						_tex_avg[tx] = im.get_pixel(0, 0)
					else:
						_tex_avg[tx] = Color.WHITE
				c *= Color(_tex_avg[tx])
			# büyük yüzey baskın: küçük süsler (gül, göz) kırık rengini boyamasın
			var sz: Vector3 = mi.mesh.get_aabb().size * mi.global_basis.get_scale()
			var ww := maxf(sz.x * sz.y + sz.y * sz.z + sz.x * sz.z, 0.0001) / float(mi.mesh.get_surface_count())
			acc += Vector3(c.r, c.g, c.b) * ww
			w += ww
	if w <= 0.0:
		return []
	var a := acc / w
	var base := Color(a.x, a.y, a.z)
	return [base.lightened(0.08), base.darkened(0.35)]


static func _mat(fam: String) -> StandardMaterial3D:
	if _mats.has(fam):
		return _mats[fam]
	var f: Dictionary = FAM[fam]
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color.WHITE
	m.roughness = 0.5 if fam != "ice" else 0.15
	m.metallic = 0.6 if fam == "metal" else 0.0
	if float(f["glow"]) > 0.0:
		m.emission_enabled = true
		m.emission = Color(f["c"][0]) * 0.8
		m.emission_energy_multiplier = float(f["glow"])
	if fam in ["ember", "stardust", "metal", "venom", "water"]:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED   # sahne ışığı renk okunuşunu silmesin
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mats[fam] = m
	return m


## Havuzdan bir yayıcı (dünya değişince havuz yeniden kurulur)
static func _emitter(world: Node3D) -> CPUParticles3D:
	if _pool_world != world or _pool.is_empty() or not is_instance_valid(_pool[0]):
		_pool.clear()
		_pool_world = world
		for i in POOL_N:
			var p := CPUParticles3D.new()
			p.name = "ImpactPool%d" % i
			p.one_shot = true
			p.emitting = false
			p.explosiveness = 1.0
			p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			p.local_coords = false
			world.add_child(p)
			_pool.append(p)
	var e: CPUParticles3D = _pool[_next % POOL_N]
	_next += 1
	return e


## Kalabalık sınırı: istenen parçacıktan bütçede kalan kadar ver
static func _budget(want: int) -> int:
	var now := Time.get_ticks_msec()
	var used := 0
	var keep: Array = []
	for r in _recent:
		if now - int(r[0]) < WINDOW_MS:
			keep.append(r)
			used += int(r[1])
	_recent = keep
	var mob: bool = OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios")
	if mob:
		want = int(ceil(want * 0.5))
	var got := clampi(BUDGET - used, 0, want)
	if got < 2 and want > 0:
		got = mini(2, want) if used < BUDGET + 40 else 0
	_recent.append([now, got])
	spawned += want
	granted += got
	return got


## Malzeme parçacığı: pos noktasında, dir yönüne (yukarıya biraz açık)
static func burst(world: Node3D, fam: String, pos: Vector3, dir: Vector3, n: int, power := 1.0, spread := 50.0, cols: Array = [], shape := "") -> void:
	if world == null or not is_instance_valid(world) or not FAM.has(fam):
		return
	n = _budget(n)
	if n <= 0:
		return
	var f: Dictionary = FAM[fam]
	var p := _emitter(world)
	p.emitting = false
	p.amount = n
	p.lifetime = float(f["life"])
	p.mesh = _mesh(shape if shape != "" else String(f["shape"]))
	p.material_override = _mat(fam)
	var d := dir
	d.y = 0.0
	d = (d.normalized() if d.length() > 0.01 else Vector3.FORWARD) + Vector3(0, 0.75, 0)
	p.direction = d.normalized()
	p.spread = spread
	p.initial_velocity_min = float(f["v"][0]) * power
	p.initial_velocity_max = float(f["v"][1]) * power
	p.gravity = Vector3(0, float(f["g"]), 0)
	p.angular_velocity_min = -400.0
	p.angular_velocity_max = 400.0
	p.damping_min = 1.0 if fam in ["feather", "petal"] else 0.0
	p.damping_max = 3.0 if fam in ["feather", "petal"] else 0.5
	p.scale_amount_min = 1.0 * clampf(power, 0.7, 1.8)
	p.scale_amount_max = 2.0 * clampf(power, 0.7, 1.8)
	p.set_particle_flag(CPUParticles3D.PARTICLE_FLAG_ALIGN_Y_TO_VELOCITY, String(f["shape"]) in ["streak", "spark", "stalk"])
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.15 * clampf(power, 0.6, 2.5)
	var g := Gradient.new()
	# model rengi ailenin rengine %45 karışır: tek dokudaki süs renkleri (gül, göz) kırığı boyamasın
	var c0: Color = Color(f["c"][0]) if cols.is_empty() else Color(f["c"][0]).lerp(cols[0], 0.45)
	var c1: Color = Color(f["c"][1]) if cols.size() < 2 else Color(f["c"][1]).lerp(cols[1], 0.45)
	g.set_color(0, c0)
	g.add_point(0.6, c1)
	g.set_color(g.get_point_count() - 1, Color(c1, 0.0))
	p.color_ramp = g
	p.global_position = pos
	p.restart()


## Vuruşta: hedefin ailesinin parçacığı ve (varsa) kısa malzeme sesi, ekrandaki yerine göre sağdan/soldan
static func hit(world: Node3D, target, pos: Vector3, dir: Vector3, heavy: bool) -> void:
	if not on():
		return
	var fd := family_of(target)
	var fam := String(fd[0])
	var boss: bool = target != null and is_instance_valid(target) and not ENEMY.has(String(target.get("zone")) if target.get("zone") != null else "")
	var n := (14 if heavy else 8) if not boss else (10 if heavy else 6)
	burst(world, fam, pos, dir, n, 1.15 if heavy else 0.9)
	var f: Dictionary = FAM[fam]
	if String(f["snd"]) != "":
		Sfx.play_at(pos, String(f["snd"]), float(f["sdb"]) + (3.0 if heavy else 0.0), 0.08, 60, float(f["sp"]))


## Ölüm: türüne göre model tepkisi + parçacık. Süre bugünkü (0,35 sn) çevresinde, en çok ~0,5 sn.
## Bittiğinde e.queue_free(). Son vuruşun yönü (dir) okunur.
static func death(e, dir: Vector3) -> void:
	var fd := family_of(e)
	var fam := String(fd[0])
	var kind := String(fd[1])
	var world: Node3D = e.get_parent()
	var sk: float = float(e.size_k)
	var vis: Node3D = e.vis
	var d := dir
	d.y = 0.0
	d = d.normalized() if d.length() > 0.01 else Vector3.FORWARD
	var mid: Vector3 = e.global_position + Vector3(0, 1.0 * sk, 0)
	# altın kırık: küçük ortak imza
	burst(world, "stardust", mid, Vector3.UP, 8, 0.8, 70.0)
	# vuruştaki ezilme tween'i ölüm ölçeğini geri büyütmesin (Taş Golem +0,23 sn hatası)
	var rt = e.get("_react_tw")
	if rt != null and rt is Tween and rt.is_valid():
		rt.kill()
	var tw: Tween = e.create_tween().set_parallel(true)
	var dur := 0.35
	var lv: Vector3 = vis.global_transform.basis.inverse() * d   # vuruş yönü modelin kendi ekseninde
	match kind:
		"shatter":
			# parçalanma: model bir anda kırılır, parçalar vuruş yönünde saçılır
			# düzensiz kaya/buz/metal kırığı, modelin kendi renginde
			var mc := model_cols(e)
			burst(world, fam, mid, d, int(18 * clampf(sk, 0.8, 2.0)), 1.35 * clampf(sk, 0.9, 1.6), 55.0, mc, "rock")
			burst(world, fam, e.global_position + Vector3(0, 0.3, 0), d, 8, 0.8, 80.0, mc, "rock")
			tw.tween_property(vis, "scale", Vector3.ONE * 0.05 * sk, 0.14).set_ease(Tween.EASE_IN)
			tw.tween_property(vis, "position", vis.position + lv * 0.4, 0.14)
			dur = 0.32
		"disperse":
			# dağılma: yayvanlaşıp yere akar, malzeme bulutu yana ve vuruş yönüne yayılır
			burst(world, fam, mid, d, int(16 * clampf(sk, 0.8, 2.0)), 0.9, 75.0)
			burst(world, fam, e.global_position + Vector3(0, 0.2, 0), d, 10, 0.7, 85.0)
			tw.tween_property(vis, "scale", Vector3(1.35, 0.05, 1.35) * sk, 0.34).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
			tw.tween_property(vis, "position", vis.position + lv * 0.5 + Vector3(0, -0.1, 0), 0.34)
			dur = 0.38
		"blow":
			# savrulma: hafif beden vuruş yönünde döne döne uçar, küçülür
			burst(world, fam, mid, d, 12, 1.0, 60.0)
			var to: Vector3 = e.global_position + d * 2.4 * sk + Vector3(0, 1.3 * sk, 0)
			tw.tween_property(e, "global_position", to, 0.4).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
			var sd := 1.0 if lv.x >= 0.0 else -1.0
			tw.tween_property(vis, "rotation", vis.rotation + Vector3(3.2, 2.0 * sd, -2.4 * sd), 0.4)
			tw.tween_property(vis, "scale", Vector3.ONE * 0.08 * sk, 0.4).set_ease(Tween.EASE_IN)
			dur = 0.42
		_:
			# çöküş: dev beden vuruş yönüne devrilir ve toza gömülür (oyuncunun önüne değil, arkaya düşer)
			var axis2 := Vector3(-d.z, 0, d.x)   # devrilme ekseni: tepe d yönüne gider
			var b0: Basis = vis.global_basis
			tw.tween_method(func(a: float): if is_instance_valid(vis): vis.global_basis = Basis(axis2, -a) * b0, 0.0, 1.25, 0.24).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
			tw.tween_property(vis, "position:y", vis.position.y - 0.9 * sk, 0.16).set_delay(0.24).set_ease(Tween.EASE_IN)
			tw.tween_property(vis, "scale", Vector3.ONE * 0.3 * sk, 0.16).set_delay(0.24)
			var tr: Tween = e.create_tween()
			tr.tween_interval(0.22)
			tr.tween_callback(func():
				if is_instance_valid(e):
					var fp: Vector3 = e.global_position + d * 1.2 * sk + Vector3(0, 0.2, 0)
					burst(world, "sand" if fam not in ["ice", "water", "venom"] else fam, fp, d, int(14 * clampf(sk, 1.0, 2.0)), 0.9, 85.0)
					burst(world, fam, fp + Vector3(0, 0.4, 0), d, 10, 1.0, 70.0)
					Fx.shake_dir(0.35 * clampf(sk, 0.8, 1.6), d))
			dur = 0.42
	tw.chain().tween_interval(0.02)
	var tf: Tween = e.create_tween()
	tf.tween_interval(dur)
	tf.tween_callback(e.queue_free)
