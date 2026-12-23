extends "res://scripts/aries_boss.gd"
## GİZLİ FİNAL BOSS'U (Adım 20, HIKAYE.md §8): on üçüncünün kendi gölgesi. Adı ve sözleri story.gd NAMELESS'te.
## Görünüş: Yolcu'nun modeli (assets/models3d/yolcu.glb, aynı iskelet) iki kat büyük, koyu yeşil-siyah siluet, fildişi
## kenar ışığı. Yüzü boş bir halka (kesik altın halka, içi kara). Sağ omzuna ve koluna sarılı büyük bir yılan; sol elinde
## düz bir asa, ucunda kesik halka. Yılan asaya sarılmaz (gerçek bir tıp simgesi oluşmasın).
## Evreler (kurallar: kırmızı uyarı kaç, altın uyarı savuştur):
##  1 ŞİFACI (100-60%): ASA (altın yelpaze, savuşturulur) · YILAN ATILIŞI (kırmızı çizgi, iki kez) · ZEHİR (kırmızı daireler)
##  2 KİMSE ÖLMESİN: düştükçe kendini diriltir (60%, 45%, 30%): çevresinde üç şifa ışığı yanar. Oyuncu ışıkların
##    üstünde durarak onları söndürür. Hepsi sönerse diriliş kesilir (can dönmez, uzun sersemler); sönmezse yanan ışık
##    başına canın bir kısmı döner (15%, 10%, 5% x yanan/3). En çok üç diriliş; her biri 7 sn'de kendiliğinden biter.
##  3 BIRAK GİTSİN (30-0%): saldırılar seyrek ve ağır (+ SARMAL: üç kırmızı çizgi). Son düşüşte vurulmaz: oyuncu yanına
##    gidip etkileşim tuşunu basılı tutarak onu bırakır (room_base.gd _void_tick). Bırakılınca ışığa dağılır.

signal say(key: String)
signal hint(a: String, b: String)

const H = preload("res://scripts/hazards.gd")
const Story = preload("res://scripts/story.gd")
const VoidMark = preload("res://scripts/void_mark.gd")
const Weapons = preload("res://scripts/celestial_weapons.gd")
const TRAVELLER := "res://assets/models3d/yolcu.glb"
const SHADOW := Color(0.03, 0.06, 0.045)
const IVORY := Color(0.92, 0.88, 0.74)
const DIMGOLD := Color(0.8, 0.66, 0.34)
const HEAL := Color(0.72, 1.0, 0.7)
const RED := Color(1.0, 0.12, 0.16)
const S := 2.05   # model ölçeği (Yolcu ~1,9 m -> ~3,9 m)
const STAFF := {"windup": 0.7, "act": 0.18, "recover": 0.6, "dmg": 24.0, "reach": 4.2, "arc": 140.0}
const REVIVE_AT := [0.6, 0.45, 0.3]
const REVIVE_BACK := [0.15, 0.10, 0.05]
const REVIVE_T := 7.0
const NODE_R := 1.5          # ışığın söndürme yarıçapı
const NODE_HOLD := 0.5       # üstünde durma süresi
const RELEASE_KB := -50.0    # çevrim içi: client'ın bırakma isteği (vuruş iletisiyle taşınır)

var _left := 0
var _revives := 0
var _mask := 0               # yanan şifa ışıkları (bit)
var _node_hold := [0.0, 0.0, 0.0]
var _nodes: Array = []       # HealLight
var released := false
var revive_log: Array = []   # test için: [kesildi mi, dönen can]
var m_snake: StandardMaterial3D
var m_ring: StandardMaterial3D
var m_halo: StandardMaterial3D
var rig: Skeleton3D
var _drivers: Array = []
var _pre: Array = []
var _post: Array = []
var motion: Node3D
var chest: Node3D
var sh_l: Node3D
var sh_r: Node3D
var el_l: Node3D
var el_r: Node3D
var hip_l: Node3D
var hip_r: Node3D
var knee_l: Node3D
var knee_r: Node3D
var _snake: Node3D
var _tube: ImmediateMesh      # yılanın tek parça gövdesi
var _tube_mi: MeshInstance3D
var snake_pts: Array[Vector3] = []
var _halo: Node3D
var _sword: Node3D
var _ghosts: Array = []      # Yolcu'dan sönmüş malzemeler
var _rim: ShaderMaterial
var dust: CPUParticles3D
var dissolve := 0.0           # bırakma: 0..1 (hale ve yılan altın tozuna çözülür)
var _snake_head: Node3D
var _staff: Node3D
var _fade := 1.0
var _bite := 0.0             # yılan başının öne uzanması 0..1


func _init() -> void:
	phase_th = [0.6, 0.3]
	kind = "void"
	title = Story.t(Story.NAMELESS["title"]) + "  ·  " + Story.t(Story.NAMELESS["sub"])
	max_hp = 4000.0
	hp = 4000.0
	radius = 1.3
	_cd = {"staff": 0.4, "lunge": 1.0, "pool": 2.5, "coil": 1.0}
	_global_cd = 1.0


# ---------------------------------------------------------------- görünüş

func _build() -> void:
	m_body = _m(SHADOW, 0.55, 0.05)
	m_body.rim_enabled = true
	m_body.rim = 0.85
	m_body.rim_tint = 0.15
	m_body.emission_enabled = true
	m_body.emission = IVORY
	m_body.emission_energy_multiplier = 0.0
	m_body.next_pass = _rim_pass()
	m_snake = _m(Color(0.16, 0.34, 0.2), 0.3, 0.15)
	m_snake.next_pass = _rim_pass()
	m_snake.rim_enabled = true
	m_snake.rim = 0.7
	m_snake.rim_tint = 0.3
	m_snake.emission_enabled = true
	m_snake.emission = IVORY
	m_snake.emission_energy_multiplier = 0.0
	m_horn = _m(DIMGOLD, 0.35, 0.8)
	m_ring = _m(DIMGOLD, 0.3, 0.6)
	m_ring.emission_enabled = true
	m_ring.emission = DIMGOLD
	m_ring.emission_energy_multiplier = 0.9
	m_halo = _m(DIMGOLD, 0.3, 0.6)
	m_halo.emission_enabled = true
	m_halo.emission = DIMGOLD
	m_halo.emission_energy_multiplier = 0.9
	m_halo.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m_eye = StandardMaterial3D.new()
	m_eye.albedo_color = Color.BLACK
	m_eye.emission_enabled = true
	m_eye.emission = Color(1.0, 0.82, 0.45)
	m_eye.emission_energy_multiplier = 5.0
	body_root = Node3D.new()
	add_child(body_root)
	vis = Node3D.new()
	body_root.add_child(vis)
	motion = Node3D.new()
	motion.scale = Vector3.ONE * S
	vis.add_child(motion)
	_build_figure()
	_build_broken_eye()
	_build_face()
	_build_halo()
	_build_staff()
	_build_sword()
	_build_snake()
	_build_fx()
	# küçük parçalar gölge düşürmez (gölge geçişlerinde çizim sayısı katlanır); gövde, yılan ve kılıç düşürür
	for mi in find_children("*", "MeshInstance3D", true, false):
		var g := mi as GeometryInstance3D
		if g == _tube_mi or g.get_parent() == _sword or g.find_parent("Figure") != null:
			continue
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Yolcu'nun modeli ve iskeleti: hub_player.gd'deki gibi her kemiğe bir sürücü düğüm (kollar, baş, gövde döner).
## Malzemeler Yolcu'nunkilerin sönmüş kopyası (renk yerinde ama gri ve koyu), üstünde soğuk gümüş kenar ışığı.
func _build_figure() -> void:
	var fig := (load(TRAVELLER) as PackedScene).instantiate() as Node3D
	fig.name = "Figure"
	motion.add_child(fig)
	rig = fig.find_child("Skeleton3D", true, false) as Skeleton3D
	for mi in fig.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if KEEP_EYE == false:
			_strip_cape_eye(m)
		for i in m.mesh.get_surface_count():
			var src := m.mesh.surface_get_material(i) as StandardMaterial3D
			var nm := String(src.resource_name) if src != null else ""
			var mat: StandardMaterial3D = m_body if nm == "Shadow" else _ghost(src)
			if nm in ["Eyes", "Iris"]:
				mat = _ghost(null)   # yüz yok: göz yerine kara
			m.set_surface_override_material(i, mat)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var controls := {}
	for i in rig.get_bone_count():
		var parent := rig.get_bone_parent(i)
		var rest := rig.get_bone_global_rest(i)
		var base := rig.get_bone_global_rest(parent) if parent >= 0 else Transform3D.IDENTITY
		var j := Node3D.new()
		j.position = rest.origin - base.origin
		(_drivers[parent] if parent >= 0 else motion).add_child(j)
		controls[rig.get_bone_name(i)] = j
		_drivers.append(j)
		_pre.append(base.basis.orthonormalized().transposed())
		_post.append(rest.basis.orthonormalized())
	chest = controls["Chest"]
	head = controls["Head"]
	sh_l = controls["ShoulderL"]
	sh_r = controls["ShoulderR"]
	el_l = controls["ElbowL"]
	el_r = controls["ElbowR"]
	hip_l = controls["HipL"]
	hip_r = controls["HipR"]
	knee_l = controls["KneeL"]
	knee_r = controls["KneeR"]
	arm_l = sh_l
	arm_r = sh_r
	sh_l.rotation.z = -0.12
	sh_r.rotation.z = 0.12
	_sync_rig()


## Yolcu malzemesinin sönmüş hali: renk %75 griye, parlaklık %30; kenarda gümüş ışık (next_pass)
func _ghost(src: StandardMaterial3D) -> StandardMaterial3D:
	var c := Color(0.05, 0.06, 0.07) if src == null else src.albedo_color
	var g := (c.r + c.g + c.b) / 3.0
	var d := Color(g, g, g).lerp(c, 0.45) * 0.38
	d = d.lerp(SHADOW, 0.25)
	d.a = 1.0
	var m := _m(d, 0.7, 0.0)
	m.emission_enabled = true
	m.emission = IVORY
	m.emission_energy_multiplier = 0.0
	m.next_pass = _rim_pass()
	_ghosts.append(m)
	return m


func _rim_pass() -> ShaderMaterial:
	if _rim == null:
		_rim = ShaderMaterial.new()
		_rim.shader = load("res://shaders/void_rim.gdshader")
	return _rim


func _sync_rig() -> void:
	if rig == null:
		return
	for i in _drivers.size():
		var pose: Basis = _pre[i] * (_drivers[i] as Node3D).basis * _post[i]
		rig.set_bone_pose_rotation(i, pose.get_rotation_quaternion())


## Pelerin sırtında Yolcu'nun göz motifinin kırılmış, sönmüş hali (Yolcu'da aynı yerde altın-fildişi göz):
## üst kapak ortadan kırık ve sağ yarısı sarkmış, alt kapakta kopuk parça, göz bebeği yarılmış ve kararmış,
## motifi boydan boya bölen ince soğuk çatlak, altında düşen üç kıymık. Işıması kor kalıntısı kadar.
func _build_broken_eye() -> void:
	var ci := rig.find_bone("Chest")
	var co: Vector3 = rig.get_bone_global_rest(ci).origin if ci >= 0 else Vector3(0, 1.2, 0)
	var e := Node3D.new()
	e.name = "BrokenEye"
	e.position = _eye_c + Vector3(0, 0, 0.012) - co
	e.scale = Vector3.ONE * clampf(_eye_w / 0.2, 0.8, 1.3)
	chest.add_child(e)
	var gold := StandardMaterial3D.new()
	gold.albedo_color = Color(0.3, 0.24, 0.14)
	gold.roughness = 0.85
	gold.emission_enabled = true
	gold.emission = Color(0.62, 0.44, 0.2)
	gold.emission_energy_multiplier = 0.45
	var dark := StandardMaterial3D.new()
	dark.albedo_color = Color(0.02, 0.025, 0.035)
	dark.roughness = 1.0
	var crack := StandardMaterial3D.new()
	crack.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	crack.albedo_color = Color(0.62, 0.7, 0.8)
	var W := 0.17
	var Hh := 0.075
	var r := (W * W + Hh * Hh) / (2.0 * Hh)
	var a := atan2(r - Hh, W)
	# üst kapak: iki parça, sağ parça sarkık
	var up_l := _part(e, _arc_strip(Vector2(0, Hh - r), r, PI * 0.5 + 0.07, PI - a, 0.026), Vector3.ZERO, gold)
	up_l.name = "LidUpL"
	var up_r := _part(e, _arc_strip(Vector2(0, Hh - r), r, a, PI * 0.5 - 0.06, 0.026), Vector3(0.004, -0.016, 0.004), gold)
	up_r.rotation.z = -0.13
	# alt kapak: ortasında kopuk parça
	_part(e, _arc_strip(Vector2(0, r - Hh), r, PI + a, PI * 1.5 - 0.17, 0.022), Vector3.ZERO, gold)
	_part(e, _arc_strip(Vector2(0, r - Hh), r, PI * 1.5 + 0.09, TAU - a, 0.022), Vector3.ZERO, gold)
	# göz bebeği: yarılmış, sönmüş halka ve kara iç
	var pd := CylinderMesh.new()
	pd.top_radius = 0.05
	pd.bottom_radius = 0.05
	pd.height = 0.008
	var pin := _part(e, pd, Vector3(0, -0.004, 0.002), dark)
	pin.rotation.x = PI * 0.5
	for k in [-1.0, 1.0]:
		var half := _part(e, _arc_strip(Vector2.ZERO, 0.058, (PI * 0.5 + 0.2) if k < 0.0 else (-PI * 0.5 + 0.2), (PI * 1.5 - 0.2) if k < 0.0 else (PI * 0.5 - 0.2), 0.016), Vector3(0.012 * k, -0.006 * (1.0 - k), 0.006), gold)
		half.rotation.z = 0.08 * k
	# çatlak: motifi boydan boya bölen kırık çizgi
	var pts := [Vector2(-0.03, 0.16), Vector2(0.01, 0.08), Vector2(-0.015, 0.02), Vector2(0.02, -0.05), Vector2(-0.005, -0.12), Vector2(0.025, -0.19)]
	for i in pts.size() - 1:
		var p0: Vector2 = pts[i]
		var p1: Vector2 = pts[i + 1]
		var bx := BoxMesh.new()
		bx.size = Vector3(0.008, p0.distance_to(p1) + 0.006, 0.004)
		var seg := _part(e, bx, Vector3((p0.x + p1.x) * 0.5, (p0.y + p1.y) * 0.5, 0.009), crack)
		seg.rotation.z = -atan2(p1.x - p0.x, p1.y - p0.y)
	# düşen kıymıklar
	for q in [[Vector3(0.07, -0.13, 0.004), 0.5, 0.022], [Vector3(0.1, -0.21, 0.0), -0.4, 0.017], [Vector3(0.06, -0.29, -0.004), 1.1, 0.012]]:
		var sh := BoxMesh.new()
		sh.size = Vector3(float(q[2]) * 1.6, float(q[2]), 0.004)
		var m := _part(e, sh, q[0], gold)
		m.rotation.z = float(q[1])
	for mt in [gold, dark, crack]:
		mt.cull_mode = BaseMaterial3D.CULL_DISABLED
	for mi in e.find_children("*", "MeshInstance3D", true, false):
		(mi as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Adım 18 eki: Yolcu'nun pelerin sırtındaki bütün göz motifi Adsız'da yok (yerine kırık göz gelir). Pelerin sırtında
## (z > 0.24) göz bölgesindeki altın, fildişi ve iris üçgenleri ağın Adsız'a ait kopyasından çıkarılır; Yolcu'nun ağı değişmez.
var _eye_c := Vector3(0, 0.97, 0.3)
var KEEP_EYE := false   # Ayna Kuyusu yansıması (mirror_shade) bütün gözü korur
const EYE_BOX := [0.24, 0.84, 1.13]   # |x| üst sınır, y alt, y üst


func _strip_cape_eye(m: MeshInstance3D) -> void:
	var src := m.mesh as ArrayMesh
	if src == null:
		return
	var out := ArrayMesh.new()
	var lo := Vector3(1e9, 1e9, 1e9)
	var hi := -lo
	for i in src.get_surface_count():
		var mat := src.surface_get_material(i)
		var nm := String(mat.resource_name) if mat != null else ""
		var arr := src.surface_get_arrays(i)
		var flags := 0
		var vtx: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var bones = arr[Mesh.ARRAY_BONES]
		if bones != null and bones.size() == vtx.size() * 8:
			flags = Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS
		if nm in ["Sun", "Ivory", "Iris"] and arr[Mesh.ARRAY_INDEX] != null:
			var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
			var keep := PackedInt32Array()
			for t in range(0, idx.size(), 3):
				var inside := true
				for k in 3:
					var p := vtx[idx[t + k]]
					if not (p.z > 0.24 and absf(p.x) < EYE_BOX[0] and p.y > EYE_BOX[1] and p.y < EYE_BOX[2]):
						inside = false
						break
				if inside:
					for k in 3:
						var p := vtx[idx[t + k]]
						lo = Vector3(minf(lo.x, p.x), minf(lo.y, p.y), minf(lo.z, p.z))
						hi = Vector3(maxf(hi.x, p.x), maxf(hi.y, p.y), maxf(hi.z, p.z))
				else:
					keep.append(idx[t])
					keep.append(idx[t + 1])
					keep.append(idx[t + 2])
			arr[Mesh.ARRAY_INDEX] = keep
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, flags)
		out.surface_set_material(out.get_surface_count() - 1, mat)
	m.mesh = out
	if hi.x > lo.x:
		_eye_c = Vector3((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, hi.z)
		_eye_w = (hi.x - lo.x) * 0.5


var _eye_w := 0.2


## XY düzleminde (+Z'ye bakan) yay şeridi: merkez c, yarıçap r, a0..a1 açıları, genişlik w
func _arc_strip(c: Vector2, r: float, a0: float, a1: float, w: float, segs := 18) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal(Vector3(0, 0, 1))
	for i in segs:
		var u0 := lerpf(a0, a1, float(i) / segs)
		var u1 := lerpf(a0, a1, float(i + 1) / segs)
		var d0 := Vector2(cos(u0), sin(u0))
		var d1 := Vector2(cos(u1), sin(u1))
		var q := [c + d0 * (r - w * 0.5), c + d0 * (r + w * 0.5), c + d1 * (r + w * 0.5), c + d1 * (r - w * 0.5)]
		for idx in [0, 2, 1, 0, 3, 2]:
			var v: Vector2 = q[idx]
			st.add_vertex(Vector3(v.x, v.y, 0))
	return st.commit()


## Yüz: boş halka. Kukuletanın içinde kara disk, önünde büyük kesik altın halka; oyun açısından okunsun diye
## yukarı (kameraya) eğik ve parlak.
func _build_face() -> void:
	var f := Node3D.new()
	f.position = Vector3(0, 0.11, -0.12)
	f.rotation.x = 0.45
	head.add_child(f)
	var disc := CylinderMesh.new()
	disc.top_radius = 0.12
	disc.bottom_radius = 0.12
	disc.height = 0.01
	var dm := StandardMaterial3D.new()
	dm.albedo_color = Color(0, 0, 0)
	dm.roughness = 1.0
	var d := _part(f, disc, Vector3.ZERO, dm)
	d.rotation.x = PI * 0.5
	var r := MeshInstance3D.new()
	r.mesh = VoidMark.ring_mesh(0.15, 0.055, 0.04, -PI * 0.5)
	r.material_override = m_eye
	r.rotation.x = PI * 0.5
	r.position.z = -0.02
	f.add_child(r)


## Hale: başın arkasında büyük, dik, kesik halka (sönük altın); bırakılırken altın tozuna çözülür
func _build_halo() -> void:
	_halo = Node3D.new()
	_halo.position = Vector3(0, 0.12, 0.2)
	head.add_child(_halo)
	var r := MeshInstance3D.new()
	r.mesh = VoidMark.ring_mesh(0.5, 0.075, 0.05, -PI * 0.5)
	r.material_override = m_halo
	r.rotation.x = PI * 0.5
	_halo.add_child(r)
	var r2 := MeshInstance3D.new()
	r2.mesh = VoidMark.ring_mesh(0.42, 0.012, 0.02, -PI * 0.5)
	r2.material_override = m_halo
	r2.rotation.x = PI * 0.5
	_halo.add_child(r2)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _sph(0.022)
	mm.instance_count = 12
	var q := 0
	for j in 13:
		if j == 8:
			continue
		var a := -PI * 0.5 + TAU * float(j) / 13.0
		mm.set_instance_transform(q, Transform3D(Basis(), Vector3(cos(a) * 0.6, -sin(a) * 0.6, 0)))
		q += 1
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = m_halo
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_halo.add_child(mmi)


## Asa: düz, sol elde; ucunda dikey kesik halka (yılan asaya sarılmaz)
func _build_staff() -> void:
	_staff = Node3D.new()
	_staff.position = Vector3(0, -0.27, -0.04)
	el_l.add_child(_staff)
	_part(_staff, _cone(0.018, 0.022, 1.95), Vector3(0, 0.12, 0), m_horn)
	var top := MeshInstance3D.new()
	top.mesh = VoidMark.ring_mesh(0.14, 0.03, 0.03, PI * 0.5)
	top.material_override = m_ring
	top.rotation.x = PI * 0.5
	top.position = Vector3(0, 1.25, 0)
	_staff.add_child(top)
	_part(_staff, _sph(0.035), Vector3(0, 1.1, 0), m_ring)


## Yolcu'nun yıldız kılıcı sağ elde, indirilmiş: ucu yere, öne ve dışa (yukarısı yılana kalır); sönmüş (bıçak soluk
## gümüş). Gövdeye bağlı, kollar saldırırken yerinde kalır.
func _build_sword() -> void:
	var sx := signf(_rel(sh_r).x)
	_sword = Node3D.new()
	_sword.position = Vector3(sx * 0.3, 0.9, -0.2)
	_sword.rotation = Vector3(PI + 0.55, 0.0, sx * 0.75)
	_sword.scale = Vector3.ONE * 0.85
	motion.add_child(_sword)
	var w := Weapons.build("STAR SWORD", IVORY)
	_sword.add_child(w)
	var blade := _m(Color(0.55, 0.6, 0.66), 0.4, 0.3)
	blade.emission_enabled = true
	blade.emission = Color(0.7, 0.8, 0.9)
	blade.emission_energy_multiplier = 0.35
	blade.next_pass = _rim_pass()
	_ghosts.append(blade)
	var hilt := _ghost(null)
	for mi in w.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		m.material_override = blade if (m.position.y > 0.3) else hilt
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Sürücü düğümün motion içindeki yeri (ağaca girmeden, zincir boyunca)
func _rel(n: Node3D) -> Vector3:
	var p := Vector3.ZERO
	var c: Node = n
	while c != null and c != motion:
		p += (c as Node3D).position
		c = c.get_parent()
	return p


## Yılan: tek parça kalın gövde (her karede yeniden örülen boru). Sağ dirsekten omza sarılır, omzun üstünden
## yükselir; başı Adsız'ın başından ayrı, dışarıda ve yukarıda durur.
func _build_snake() -> void:
	_snake = Node3D.new()
	add_child(_snake)
	_tube = ImmediateMesh.new()
	var tm := MeshInstance3D.new()
	tm.mesh = _tube
	tm.material_override = m_snake
	tm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_snake.add_child(tm)
	_tube_mi = tm
	_snake_head = Node3D.new()
	_snake.add_child(_snake_head)
	# kama biçimli baş: geniş arka çene, sivri burun, altın gözler (Adsız'ın yüzsüz başından ayrı okunur)
	_part(_snake_head, _sph(0.13 * S), Vector3(0, 0, 0.02 * S), m_snake, Vector3(1.15, 0.6, 1.3))
	_part(_snake_head, _sph(0.09 * S), Vector3(0, -0.01 * S, -0.15 * S), m_snake, Vector3(0.9, 0.5, 1.5))
	for sd in [-1.0, 1.0]:
		_part(_snake_head, _sph(0.032 * S), Vector3(sd * 0.095 * S, 0.045 * S, -0.08 * S), m_eye)
	_update_snake(0.0)


func _build_fx() -> void:
	mane = CPUParticles3D.new()
	mane.amount = 24
	mane.lifetime = 2.4
	var em := SphereMesh.new()
	em.radius = 0.05
	em.height = 0.1
	mane.mesh = em
	mane.material_override = Fx.emissive(IVORY, 1.6)
	mane.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	mane.emission_sphere_radius = 0.9
	mane.direction = Vector3.UP
	mane.spread = 30.0
	mane.gravity = Vector3(0, 0.6, 0)
	mane.initial_velocity_min = 0.2
	mane.initial_velocity_max = 0.6
	mane.position = Vector3(0, 2.2, 0)
	vis.add_child(mane)
	# bırakılırken hale ve yılandan dökülen altın tozu
	dust = CPUParticles3D.new()
	dust.amount = 90
	dust.lifetime = 1.8
	var dm := SphereMesh.new()
	dm.radius = 0.035
	dm.height = 0.07
	dust.mesh = dm
	dust.material_override = Fx.emissive(Color(1.0, 0.8, 0.4), 3.0)
	dust.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	dust.emission_sphere_radius = 1.1
	dust.direction = Vector3.UP
	dust.spread = 60.0
	dust.gravity = Vector3(0, 0.9, 0)
	dust.initial_velocity_min = 0.3
	dust.initial_velocity_max = 1.2
	dust.emitting = false
	dust.top_level = true
	add_child(dust)
	var l := OmniLight3D.new()
	l.light_color = Color(0.75, 0.85, 1.0)
	l.light_energy = 1.1
	l.omni_range = 7.0
	l.position = Vector3(0, 3.6, 0.8)
	vis.add_child(l)
	tele = MeshInstance3D.new()
	tele_mat = StandardMaterial3D.new()
	tele_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tele_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	tele_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	tele_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	tele_mat.vertex_color_use_as_albedo = true
	tele.material_override = tele_mat
	tele.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	tele.visible = false
	add_child(tele)
	tele.top_level = true


## Yılanın yolu: dirsek -> omuz boyunca kola sarmal, sonra omzun üstünden dışarı ve yukarı (baş). _bite ile baş öne uzanır.
## dissolve (0..1) arttıkça kuyruktan başa doğru gövde altın tozuna çözülür.
func _update_snake(_delta: float) -> void:
	if _tube == null or sh_r == null:
		return
	var p_sh: Vector3 = sh_r.global_position
	var p_el: Vector3 = el_r.global_position
	var fwd: Vector3 = -body_root.global_transform.basis.z.normalized()
	var up := Vector3.UP
	var c0: Vector3 = chest.global_position if chest != null else global_position
	var out: Vector3 = p_sh - c0
	out.y = 0.0
	out = out.normalized() if out.length() > 0.01 else body_root.global_transform.basis.x.normalized()
	var neck0 := p_sh + up * 0.12 * S + out * 0.05 * S
	var rest_head := p_sh + up * 0.62 * S + out * 0.4 * S + fwd * 0.3 * S + Vector3(0, sin(_t * 1.7) * 0.05, 0)
	var aim := _aim_dir if _aim_dir.length() > 0.1 else fwd
	var bite_head := p_sh + up * 0.15 * S + aim * (0.6 + 2.6 * _bite) * S * 0.6
	var hd := rest_head.lerp(bite_head, clampf(_bite, 0.0, 1.0))
	var pts: Array[Vector3] = []
	var n := 40
	var coil_n := 14
	for i in n:
		var p := Vector3.ZERO
		if i < coil_n:
			var k := float(i) / float(coil_n - 1)
			var cc: Vector3 = p_el.lerp(p_sh, k)
			var axis: Vector3 = (p_sh - p_el).normalized()
			var u := axis.cross(fwd).normalized()
			var v := axis.cross(u).normalized()
			var ang := k * TAU * 1.6 + _t * 0.5
			var rr := 0.085 * S
			p = cc + (u * cos(ang) + v * sin(ang)) * rr
		else:
			var k2 := float(i - coil_n) / float(n - 1 - coil_n)
			# S kıvrımı: önce dışa, sonra içe dönüp başa
			var m1 := neck0.lerp(hd, 0.33) + out * 0.22 * S * (1.0 - _bite)
			var m2 := neck0.lerp(hd, 0.66) - out * 0.12 * S * (1.0 - _bite) - fwd * 0.08 * S
			var a1 := neck0.lerp(m1, k2)
			var b1 := m1.lerp(m2, k2)
			var c1 := m2.lerp(hd, k2)
			var ab := a1.lerp(b1, k2)
			var bc := b1.lerp(c1, k2)
			p = ab.lerp(bc, k2)
		pts.append(p)
	snake_pts = pts
	var cut := int(float(n) * clampf(dissolve, 0.0, 1.0))
	_tube.clear_surfaces()
	var ring := 10
	var inv: Transform3D = _tube_mi.global_transform.affine_inverse()
	_tube.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	var prev: Array = []
	for i in range(cut, n):
		var k := float(i) / float(n - 1)
		var r := lerpf(0.03, 0.068, sin(minf(k * 1.5, 1.0) * PI * 0.5)) * S
		if k > 0.85:
			r *= lerpf(1.0, 0.75, (k - 0.85) / 0.15)
		var t: Vector3 = (pts[mini(i + 1, n - 1)] - pts[maxi(i - 1, 0)]).normalized()
		var u2 := t.cross(Vector3.UP)
		if u2.length() < 0.01:
			u2 = t.cross(Vector3.RIGHT)
		u2 = u2.normalized()
		var v2 := t.cross(u2).normalized()
		var cur: Array = []
		for j in ring:
			var a := TAU * float(j) / float(ring)
			var nrm: Vector3 = u2 * cos(a) + v2 * sin(a)
			cur.append([inv * (pts[i] + nrm * r), (inv.basis * nrm).normalized()])
		if not prev.is_empty():
			for j in ring:
				var j2 := (j + 1) % ring
				for q in [prev[j], cur[j], cur[j2], prev[j], cur[j2], prev[j2]]:
					_tube.surface_set_normal(q[1])
					_tube.surface_add_vertex(q[0])
		prev = cur
	if prev.is_empty() or n - cut < 2:
		_tube.surface_set_normal(Vector3.UP)
		for q in 3:
			_tube.surface_add_vertex(inv * pts[n - 1])
	_tube.surface_end()
	_snake_head.global_position = hd
	_snake_head.visible = dissolve < 0.97
	var look := (hd - pts[n - 2])
	if look.length() > 0.01:
		_snake_head.global_basis = Basis.looking_at(look.normalized(), Vector3.UP)


# ---------------------------------------------------------------- ana döngü

func _physics_process(delta: float) -> void:
	if puppet:
		_puppet_tick(delta)
		_tick_lights(delta, false)
		return
	if state in ["fallen", "final", "release"]:
		_t += delta
		_st += delta
		_global_cd -= delta
		_flash = maxf(_flash - delta * 6.0, 0.0)
		match state:
			"fallen":
				_tick_lights(delta, true)
				if _mask == 0:
					_rise(true)
				elif _st >= REVIVE_T:
					_rise(false)
			"release":
				if _st >= 3.2 and not dead:
					_die()
		_animate(delta)
		return
	super._physics_process(delta)


func _speed_mult() -> float:
	return 0.9 if phase >= 3 else (1.1 if phase == 2 else 1.0)


func _chase_vel(dist: float, dir_to: Vector3, sm: float) -> Vector3:
	if dist > 3.0:
		return dir_to * 2.6 * sm
	return Vector3.ZERO


func _heavy() -> float:
	return 1.3 if phase >= 3 else 1.0


func _windup_len() -> float:
	var k := windup_mult / _speed_mult()
	match atk:
		"staff":
			return float(STAFF["windup"]) * k * (1.25 if phase >= 3 else 1.0)
		"lunge":
			return (0.65 if _left >= 1 or phase >= 3 else 0.45) * k
		"pool":
			return 0.7 * k
		"coil":
			return 0.9 * k
	return 0.6


func _recover_len() -> float:
	match atk:
		"staff":
			return float(STAFF["recover"])
		"lunge":
			return 0.8
	return 0.6


func _pick(dist: float, dir_to: Vector3) -> void:
	var opts: Array = []
	if float(_cd["staff"]) <= 0.0 and dist < 4.4:
		opts.append_array(["staff", "staff"])
	if float(_cd["lunge"]) <= 0.0 and dist > 2.2:
		opts.append_array(["lunge", "lunge"])
	if float(_cd["pool"]) <= 0.0:
		opts.append("pool")
	if phase >= 3 and float(_cd["coil"]) <= 0.0:
		opts.append("coil")
	if opts.is_empty():
		return
	atk = String(opts[randi() % opts.size()])
	_aim_dir = dir_to
	_left = 1 if (atk == "lunge" and phase < 3) else 0
	_set_state("windup")


func _set_state(s: String) -> void:
	state = s
	_st = 0.0
	match s:
		"windup":
			tele.visible = false
			match atk:
				"staff":
					_show_tele(_fan_mesh(deg_to_rad(float(STAFF["arc"])), float(STAFF["reach"])), PARRY_COL)
				"lunge":
					_show_tele(_line_mesh(7.5, 1.4 if phase < 3 else 2.0), DANGER_COL)
			Sfx.play("bossroar", -11.0, 0.08, 0, 0.75); Sfx.play("ad_roar", -12.0, 0.04, 0)
		"act":
			_done = false
			tele.visible = false
		"recover":
			tele.visible = false
			# 3. evre: saldırılar seyrek ve ağır
			_global_cd = (randf_range(1.3, 1.8) if phase >= 3 else randf_range(0.3, 0.6)) / _speed_mult()
			match atk:
				"staff":
					_cd["staff"] = 1.4
				"lunge":
					_cd["lunge"] = 3.8
				"pool":
					_cd["pool"] = 7.0
				"coil":
					_cd["coil"] = 6.0
		_:
			tele.visible = false


func _aim_again() -> void:
	if H.hero_ok(hero):
		var nd: Vector3 = hero.global_position - global_position
		nd.y = 0.0
		if nd.length() > 0.3:
			_aim_dir = nd.normalized()


func _act(_delta: float, _sm: float) -> Vector3:
	match atk:
		"staff":
			if not _done and _st >= 0.08:
				_done = true
				_staff_hit()
			if _st >= float(STAFF["act"]) and state == "act":
				_set_state("recover")
			return _aim_dir * 5.0
		"lunge":
			if not _done:
				_done = true
				var ln := H.Line.new()
				ln.hero = hero
				ln.dir = _aim_dir
				ln.length = 7.5
				ln.width = 1.4 if phase < 3 else 2.0
				ln.delay = 0.3
				ln.dmg = 22.0 * dmg_mult * _heavy()
				ln.col = RED
				ln.eff = "poison"
				get_parent().add_child(ln)
				ln.global_position = Vector3(global_position.x, 0, global_position.z) + _aim_dir * 0.6
			if _st >= 0.45 and state == "act":
				if _left > 0:
					_left -= 1
					_aim_again()
					_set_state("windup")
				else:
					_set_state("recover")
		"pool":
			if not _done:
				_done = true
				if H.hero_ok(hero):
					var n := 4 if phase >= 3 else 3
					for i in n:
						var b := H.Blast.new()
						b.hero = hero
						b.radius = 2.4 if phase >= 3 else 1.9
						b.delay = 1.0 + float(i) * 0.12
						b.dmg = 12.0 * dmg_mult * _heavy()
						b.col = RED
						b.eff = "poison"
						b.pool_life = 5.0
						get_parent().add_child(b)
						var p: Vector3 = hero.global_position if i == 0 else hero.global_position + Vector3(randf_range(-4, 4), 0, randf_range(-4, 4))
						b.global_position = H.clamp_arena(p, _bounds)
			if _st >= 0.3:
				_set_state("recover")
		"coil":
			if not _done:
				_done = true
				for i in 3:
					var ln2 := H.Line.new()
					ln2.hero = hero
					ln2.dir = _aim_dir.rotated(Vector3.UP, (float(i) - 1.0) * 0.45)
					ln2.length = 12.0
					ln2.width = 1.4
					ln2.delay = 0.6 + float(i) * 0.15
					ln2.dmg = 24.0 * dmg_mult
					ln2.col = RED
					get_parent().add_child(ln2)
					ln2.global_position = Vector3(global_position.x, 0, global_position.z)
			if _st >= 0.5:
				_set_state("recover")
	return Vector3.ZERO


func _staff_hit() -> void:
	var reach := float(STAFF["reach"])
	var arc := deg_to_rad(float(STAFF["arc"]))
	var fx := SlashFx.make(-arc * 0.5, arc * 0.5, 0.7, reach, PARRY_COL, 0.22)
	get_parent().add_child(fx)
	fx.global_transform = Transform3D(Basis.looking_at(_aim_dir, Vector3.UP), global_position + Vector3(0, 1.4, 0))
	Sfx.play("crush", -6.0, 0.1, 0, 0.85); Sfx.play("ad_staff", -9.0, 0.05, 0)
	if not H.hero_ok(hero):
		return
	var to: Vector3 = hero.global_position - global_position
	to.y = 0.0
	var dist := to.length()
	if dist > reach + 0.4 or (dist > 0.3 and _aim_dir.angle_to(to / dist) > arc * 0.5):
		return
	var res: String = hero.take_damage(float(STAFF["dmg"]) * dmg_mult * _heavy(), to.normalized() if dist > 0.05 else _aim_dir, true)
	if res == "parried":
		stun(2.2, true)
		_knock = -_aim_dir * 3.0


func stun(sec: float, parried := false) -> void:
	if state in ["fallen", "final", "release", "dead"]:
		return
	_left = 0
	super.stun(sec, parried)


# ---------------------------------------------------------------- hasar, diriliş, bırakma

func take_hit(dmg: float, dir: Vector3, kb: float, heavy: bool, crit := false) -> void:
	if puppet:
		Net.send_hit(self, dmg, dir, kb, heavy, crit)
		_flash = 1.0
		return
	if kb == RELEASE_KB:
		release()
		return
	if state in ["fallen", "final", "release"]:
		last_dealt = 0.0
		return
	super.take_hit(dmg, dir, kb, heavy, crit)


func _damage(d: float) -> void:
	if state in ["fallen", "final", "release", "dead", "intro"]:
		return
	hp -= d
	hp = maxf(hp, _phase_floor())
	if phase >= 3 and hp <= 0.5:   # son evrede de 6 sn taban: süre dolmadan düşmez
		_last_fall()
		return
	if _revives < 3 and hp < max_hp * float(REVIVE_AT[_revives]):
		_fall()


## Düşer ve kendini diriltmeye başlar: çevrede üç şifa ışığı yanar
func _fall() -> void:
	_left = 0
	tele.visible = false
	_mask = 7
	_node_hold = [0.0, 0.0, 0.0]
	atk = "m7"
	_knock = Vector3.ZERO
	_move = Vector3.ZERO
	var first := _revives == 0
	if first:
		phase = 2
		phase_changed.emit(2)
		hint.emit(Story.t(Story.NAMELESS["phase"][1]), Story.t(Story.NAMELESS["phase_hint"][1]))
	_set_state("fallen")
	say.emit("core" if first else "revive")
	Fx.shake(0.5)
	Sfx.play("ad_fall", -7.0, 0.0, 0)
	_spawn_lights()


func _spawn_lights() -> void:
	_clear_lights()
	for i in 3:
		var hl := HealLight.new()
		hl.idx = i
		hl.boss = self
		get_parent().add_child(hl)
		hl.global_position = light_pos(_revives, i)
		_nodes.append(hl)


## Işık yerleri yalnız diriliş sırasına bağlı (çevrim içinde iki tarafta aynı)
func light_pos(rv: int, i: int) -> Vector3:
	var a := 0.7 * float(rv) + 0.35 + TAU * float(i) / 3.0
	return Vector3(cos(a), 0, sin(a)) * minf(6.6, _bounds - 1.5)


func _clear_lights() -> void:
	for n in _nodes:
		if is_instance_valid(n):
			n.out(false)
	_nodes.clear()


func _heroes() -> Array:
	var out: Array = []
	if H.hero_ok(hero):
		out.append(hero)
	var room := get_parent()
	if room != null and room.get("hero2") != null and H.hero_ok(room.hero2):
		out.append(room.hero2)
	return out


## Işıkların üstünde durulan süre; söndürme yalnız host'ta (logic), görüntü iki tarafta
func _tick_lights(delta: float, logic: bool) -> void:
	if state != "fallen":
		if not _nodes.is_empty():
			_clear_lights()
		return
	if _nodes.is_empty():
		for i in 3:
			if _mask & (1 << i):
				var hl := HealLight.new()
				hl.idx = i
				hl.boss = self
				get_parent().add_child(hl)
				hl.global_position = light_pos(_revives, i)
				_nodes.append(hl)
	for n in _nodes:
		if not is_instance_valid(n):
			continue
		var on := bool(_mask & (1 << int(n.idx)))
		if not on and n.lit:
			n.out(true)
		n.progress = float(_node_hold[int(n.idx)]) / NODE_HOLD
	if not logic:
		return
	for i in 3:
		if not (_mask & (1 << i)):
			continue
		var p := light_pos(_revives, i)
		var near := false
		for h in _heroes():
			var d: Vector3 = h.global_position - p
			d.y = 0.0
			if d.length() < NODE_R:
				near = true
		_node_hold[i] = float(_node_hold[i]) + delta if near else maxf(float(_node_hold[i]) - delta * 0.5, 0.0)
		if float(_node_hold[i]) >= NODE_HOLD:
			_mask &= ~(1 << i)
			_node_hold[i] = 0.0
			atk = "m%d" % _mask
			Sfx.play("ad_light", -8.0, 0.05, 0)
			Fx.flash_light(p + Vector3(0, 1.0, 0), HEAL, 5.0, 6.0, 0.4)


## Diriliş biter: ışıklar söndüyse can dönmez ve uzun sersemler; yoksa yanan ışık başına can döner
func _rise(cut: bool) -> void:
	var lit := 0
	for i in 3:
		if _mask & (1 << i):
			lit += 1
	var back := float(REVIVE_BACK[_revives]) * max_hp * float(lit) / 3.0
	hp = minf(hp + back, max_hp)
	revive_log.append([cut, snappedf(back, 0.1)])
	_revives += 1
	_mask = 0
	atk = ""
	_clear_lights()
	if back > 0.0:
		Fx.flash_light(global_position + Vector3(0, 3, 0), HEAL, 10.0, 12.0, 0.6)
		hint.emit("", Story.t(Story.NAMELESS["healed"]))
	else:
		hint.emit("", Story.t(Story.NAMELESS["cut"]))
	if _revives >= 3:
		_enter_phase(3)
		return
	if cut:
		# kesilen diriliş: yerde kalır, savuşturma gibi iki kat hasar alır
		state = "chase"
		stun(3.0, true)
		return
	_set_state("roar")


func _enter_phase(p: int) -> void:
	phase = p
	_left = 0
	tele.visible = false
	_set_state("roar")
	Fx.shake(0.6)
	Fx.flash_light(global_position + Vector3(0, 3, 0), IVORY, 8.0, 14.0, 0.8)
	Sfx.play("bossroar", -4.0, 0.0, 0, 0.5); Sfx.play("ad_phase", -6.0, 0.0, 0)
	mane.amount = 24 if p < 3 else 40
	if p == 3:
		hint.emit(Story.t(Story.NAMELESS["phase"][2]), Story.t(Story.NAMELESS["phase_hint"][2]))
		say.emit("heavy")
	phase_changed.emit(p)


## Son düşüş: vurulmaz, bırakılmayı bekler
func _last_fall() -> void:
	hp = 1.0
	_left = 0
	tele.visible = false
	_knock = Vector3.ZERO
	_move = Vector3.ZERO
	atk = ""
	_set_state("final")
	say.emit("last")
	Fx.shake(0.4)


func can_release() -> bool:
	return state == "final" and not dead


func release() -> void:
	if not can_release():
		return
	released = true
	_set_state("release")
	say.emit("gone")
	Sfx.play("ad_release", -5.0, 0.0, 0)
	Fx.flash_light(global_position + Vector3(0, 3, 0), IVORY, 10.0, 16.0, 2.0)
	mane.amount = 80
	mane.initial_velocity_max = 2.0


## Ölüm değil, dağılma: patlama yok; ışığa döner, sonra silinir
func _die() -> void:
	if dead:
		return
	dead = true
	state = "dead"
	tele.visible = false
	_clear_lights()
	remove_from_group("enemies")
	killed.emit(self)
	m_body.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m_snake.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for g in _ghosts:
		(g as StandardMaterial3D).transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var tw := create_tween()
	tw.tween_property(self, "_fade", 0.0, 1.6)
	tw.tween_callback(func(): mane.emitting = false)
	tw.tween_interval(1.2)
	tw.tween_callback(queue_free)


func net_apply(e: Array) -> void:
	super.net_apply(e)
	if dead:
		return
	if state == "fallen":
		var a := String(e[6])
		if a.begins_with("m"):
			_mask = int(a.substr(1))


func _net_state(st: String, an: String) -> void:
	if state == "fallen" and st != "fallen":
		_revives += 1
		_clear_lights()
	if st == "fallen":
		_mask = int(an.substr(1)) if an.begins_with("m") else 7
	atk = an
	state = st
	_st = 0.0
	tele.visible = false
	if st == "windup":
		match an:
			"staff":
				_show_tele(_fan_mesh(deg_to_rad(float(STAFF["arc"])), float(STAFF["reach"])), PARRY_COL)
			"lunge":
				_show_tele(_line_mesh(7.5, 1.4 if phase < 3 else 2.0), DANGER_COL)


# ---------------------------------------------------------------- animasyon

func _animate(delta: float) -> void:
	if state in ["release", "dead"]:
		dissolve = move_toward(dissolve, 1.0, delta / 1.2)
	body_root.rotation.y = lerp_angle(body_root.rotation.y, atan2(-_face.x, -_face.z), minf(8.0 * delta, 1.0))
	var w := minf(10.0 * delta, 1.0)
	var lean := 0.0
	var sink := 0.0
	var al := 0.25     # sol kol (asa) öne
	var ar := 0.15
	var hd := 0.0
	var bite := 0.0
	var glow := 4.0
	var kneel := 0.0
	match state:
		"windup":
			var k := clampf(_st / maxf(_windup_len(), 0.01), 0.0, 1.0)
			match atk:
				"staff":
					al = 0.25 + 2.6 * k
					lean = -0.15 * k
				"lunge", "coil":
					bite = -0.25 * k
					lean = -0.1 * k
					ar = 0.5 * k
				"pool":
					al = 1.2 * k
					bite = -0.2 * k
			glow = 4.0 + 10.0 * k
		"act":
			match atk:
				"staff":
					al = -0.6
					lean = 0.3
				"lunge", "coil":
					bite = 1.0
					lean = 0.2
					ar = 0.9
				"pool":
					al = 0.2
					bite = 0.3
			glow = 14.0
		"recover":
			bite = 0.15
		"roar":
			al = 1.6
			ar = 1.2
			lean = -0.3
			hd = -0.4
			glow = 16.0
		"stun":
			lean = 0.35
			hd = 0.5
			glow = 1.5
			kneel = 0.4
		"fallen":
			kneel = 1.0
			lean = 0.55
			hd = 0.7
			al = -0.2
			ar = -0.2
			glow = 2.0 + 2.0 * sin(_t * 3.0)
		"final":
			kneel = 1.0
			lean = 0.4
			hd = 0.9
			al = -0.1
			ar = -0.1
			glow = 1.0
		"release", "dead":
			kneel = 1.0
			lean = 0.3
			hd = 0.75
			al = -0.15
			ar = -0.15
			glow = 1.5
	vis.rotation.x = lerpf(vis.rotation.x, lean * 0.35, w)
	vis.position.y = lerpf(vis.position.y, -0.75 * kneel + sink, w) if state != "intro" else vis.position.y
	if chest != null:
		chest.rotation.x = lerpf(chest.rotation.x, lean * 0.7, w)
		head.rotation.x = lerpf(head.rotation.x, hd * 0.6 + sin(_t * 0.9) * 0.03, w)
		sh_l.rotation.x = lerpf(sh_l.rotation.x, al, w)
		sh_r.rotation.x = lerpf(sh_r.rotation.x, ar, w)
		el_l.rotation.x = lerpf(el_l.rotation.x, 0.25 + 0.2 * kneel, w)
		el_r.rotation.x = lerpf(el_r.rotation.x, 0.5, w)
		hip_l.rotation.x = lerpf(hip_l.rotation.x, 1.1 * kneel, w)
		hip_r.rotation.x = lerpf(hip_r.rotation.x, 0.3 * kneel, w)
		knee_l.rotation.x = lerpf(knee_l.rotation.x, -1.6 * kneel, w)
		knee_r.rotation.x = lerpf(knee_r.rotation.x, -2.0 * kneel, w)
	_sync_rig()
	_bite = lerpf(_bite, bite, minf(14.0 * delta, 1.0))
	_update_snake(delta)
	m_eye.emission_energy_multiplier = glow
	m_ring.emission_energy_multiplier = 0.6 + glow * 0.08
	m_body.emission_energy_multiplier = _flash * 2.5
	m_snake.emission_energy_multiplier = _flash * 2.0
	for g in _ghosts:
		(g as StandardMaterial3D).emission_energy_multiplier = _flash * 2.5
	# bırakma: hale ve yılan altın tozuna çözülür
	var dz := clampf(dissolve, 0.0, 1.0)
	if _halo != null:
		_halo.scale = Vector3.ONE * (1.0 + 0.25 * dz)
		_halo.visible = dz < 0.98
		m_halo.albedo_color.a = 1.0 - dz
		m_halo.emission_energy_multiplier = (0.9 + glow * 0.08) * (1.0 + 2.0 * dz)
	if dust != null:
		dust.emitting = dz > 0.01 and dz < 0.995
		if _halo != null and dust.emitting:
			var hp_: Vector3 = _halo.global_position
			var sp_: Vector3 = snake_pts[int(float(snake_pts.size() - 1) * dz)] if not snake_pts.is_empty() else hp_
			dust.global_position = hp_.lerp(sp_, 0.5 + 0.5 * sin(_t * 7.0))
	if _fade < 1.0:
		m_body.albedo_color.a = _fade
		m_snake.albedo_color.a = _fade
		m_ring.albedo_color.a = _fade
		m_horn.albedo_color.a = _fade
		for g in _ghosts:
			(g as StandardMaterial3D).albedo_color.a = _fade
		_rim_pass().set_shader_parameter("fade", _fade)
		vis.visible = _fade > 0.02
		_snake.visible = _fade > 0.02


# ---------------------------------------------------------------- şifa ışığı

## Yerde yanan şifa ışığı: halka, ışık sütunu ve gölgeye uzanan ince ışın. Üstünde durulunca söner.
class HealLight extends Node3D:
	var boss = null
	var idx := 0
	var lit := true
	var progress := 0.0
	var _t := 0.0
	var _orb: MeshInstance3D
	var _beam: MeshInstance3D
	var _ring: MeshInstance3D
	var _fill: MeshInstance3D
	var _m: StandardMaterial3D
	var _lt: OmniLight3D

	## Adım 20 düzeltme: açık zeminde kaybolmasın: koyu dış çizgi, yeşil-altın halka ve dikey ışık sütunu
	func _ready() -> void:
		add_to_group("void_lights")
		var hc := Color(0.78, 0.95, 0.42)
		_m = StandardMaterial3D.new()
		_m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		_m.cull_mode = BaseMaterial3D.CULL_DISABLED
		_m.albedo_color = Color(hc.r, hc.g, hc.b, 0.9)
		var dark := StandardMaterial3D.new()
		dark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		dark.albedo_color = Color(0.02, 0.06, 0.03)
		var VM = load("res://scripts/void_mark.gd")
		var outer := MeshInstance3D.new()
		outer.mesh = VM.ring_mesh(1.56, 0.2, 0.03, 0.0, 0.0, 64)
		outer.material_override = dark
		outer.position.y = 0.04
		add_child(outer)
		var gm := StandardMaterial3D.new()
		gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		gm.albedo_color = Color(0.95, 0.82, 0.4)
		_ring = MeshInstance3D.new()
		_ring.mesh = VM.ring_mesh(1.42, 0.09, 0.04, 0.0, 0.0, 64)
		_ring.material_override = gm
		_ring.position.y = 0.06
		add_child(_ring)
		var inner := MeshInstance3D.new()
		inner.mesh = VM.ring_mesh(1.3, 0.05, 0.04, 0.0, 0.0, 64)
		inner.material_override = Fx.emissive(hc, 2.0)
		inner.position.y = 0.06
		add_child(inner)
		_fill = MeshInstance3D.new()
		var dc := CylinderMesh.new()
		dc.top_radius = 1.3
		dc.bottom_radius = 1.3
		dc.height = 0.02
		_fill.mesh = dc
		_fill.material_override = _m
		_fill.position.y = 0.05
		_fill.scale = Vector3(0.01, 1, 0.01)
		add_child(_fill)
		# dikey ışık sütunu (uzaktan ve açık zeminde okunur)
		var col := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.18
		cm.bottom_radius = 0.42
		cm.height = 4.2
		cm.cap_top = false
		cm.cap_bottom = false
		col.mesh = cm
		var colm := StandardMaterial3D.new()
		colm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		colm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		colm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		colm.cull_mode = BaseMaterial3D.CULL_DISABLED
		colm.albedo_color = Color(0.85, 0.92, 0.45, 0.45)
		col.material_override = colm
		col.position.y = 2.1
		col.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(col)
		_orb = MeshInstance3D.new()
		var s := SphereMesh.new()
		s.radius = 0.34
		s.height = 0.68
		_orb.mesh = s
		_orb.material_override = Fx.emissive(Color(0.95, 0.9, 0.5), 5.0)
		_orb.position.y = 1.4
		add_child(_orb)
		_beam = MeshInstance3D.new()
		var c := CylinderMesh.new()
		c.top_radius = 0.05
		c.bottom_radius = 0.05
		c.height = 1.0
		_beam.mesh = c
		_beam.material_override = _m
		_beam.top_level = true
		add_child(_beam)
		_lt = OmniLight3D.new()
		_lt.light_color = hc
		_lt.light_energy = 1.4
		_lt.omni_range = 4.0
		_lt.position.y = 1.4
		add_child(_lt)
		for mi in find_children("*", "MeshInstance3D", true, false):
			(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		scale = Vector3.ONE * 0.01
		create_tween().tween_property(self, "scale", Vector3.ONE, 0.45).set_trans(Tween.TRANS_BACK)

	func _process(delta: float) -> void:
		_t += delta
		if not lit:
			return
		_orb.position.y = 1.4 + sin(_t * 3.0 + float(idx)) * 0.12
		var k := clampf(progress, 0.0, 1.0)
		_fill.scale = Vector3(maxf(k, 0.01), 1, maxf(k, 0.01))
		_orb.scale = Vector3.ONE * (1.0 - 0.6 * k)
		if boss != null and is_instance_valid(boss):
			var a: Vector3 = _orb.global_position
			var b: Vector3 = boss.global_position + Vector3(0, 2.2, 0)
			var d := b - a
			if d.length() > 0.1:
				var bb := Basis.looking_at(d.normalized(), Vector3.UP if absf(d.normalized().y) < 0.95 else Vector3.FORWARD)
				_beam.global_transform = Transform3D(bb * Basis(Vector3.RIGHT, PI * 0.5) * Basis.from_scale(Vector3(1, d.length(), 1)), a + d * 0.5)
			_m.albedo_color.a = 0.55 + 0.3 * sin(_t * 6.0)

	## söner (sesli/ışıklı) ya da sessizce kalkar
	func out(fx: bool) -> void:
		if not lit:
			return
		lit = false
		remove_from_group("void_lights")
		if fx:
			Fx.flash_light(global_position + Vector3(0, 1.2, 0), Color(0.72, 1.0, 0.7), 4.0, 5.0, 0.3)
		var tw := create_tween()
		tw.tween_property(self, "scale", Vector3(1.2, 0.01, 1.2), 0.35)
		tw.tween_callback(queue_free)
