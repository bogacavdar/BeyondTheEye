extends RefCounted
## arena_kit.gd (Adım 15): bölge arenalarının ortak yapı taşları.
## Oyun kamerası 42° aşağı bakar, görüş açısı 38°: ekranın üst kenarı bile yere iner. Kahraman ortadayken platform kenarının
## yalnız ~3 m ötesi görünür, gök hiç görünmez. Bu yüzden derinlik "aşağı doğru" kurulur: arena bir tepenin düzlüğü,
## çevresi yamaçla vadiye iner, simge yapı vadiden yükselir ve tepesi platform hizasında ekranın üst bandına girer.
## Hepsi görsel: çarpışma yok, oynanış alanı (ARENA_R 11, yürünebilir 10,6 m) değişmez.

const ARENA_R := 11.0
const BACK := Vector3(-0.70710678, 0, -0.70710678)   # kameranın baktığı yön (uzak kenar)

static var _mats := {}
static var _meshes := {}
static var rim_off := false   # ölçüm için: ortak düşman kenar ışığını kapat


## Oda çeşidi: 0-2 dövüş yerleşimleri (yerel 0,1,2,3 -> 0,1,2,0), 3 boss (en görkemli)
static func variant(room) -> int:
	if room.is_boss:
		return 3
	return int(room.local_i) % 3


static func shader_mat(key: String, path: String, params: Dictionary) -> ShaderMaterial:
	if _mats.has(key):
		return _mats[key]
	var m := ShaderMaterial.new()
	m.shader = load(path)
	for k in params:
		m.set_shader_parameter(k, params[k])
	_mats[key] = m
	return m


static func glow(key: String, c: Color, e: float) -> StandardMaterial3D:
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = e
	_mats[key] = m
	return m


static func std(key: String, c: Color, rough := 0.85, vcol := false) -> StandardMaterial3D:
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.vertex_color_use_as_albedo = vcol
	_mats[key] = m
	return m


static func add(room: Node3D, mesh: Mesh, xf: Transform3D, m: Material, shadow := true) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.transform = xf
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	room.add_child(mi)
	return mi


static func multi(room: Node3D, mesh: Mesh, xfs: Array, m: Material, shadow := true) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = xfs.size()
	for i in xfs.size():
		mm.set_instance_transform(i, xfs[i])
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	room.add_child(mi)
	return mi


## Halka arazi: iç kontur açıya göre (düzensiz kenar), halkalar dışa doğru; y = hfn(açı, r).
## shade: köşe rengi kırmızı kanalı (temas gölgesi/oyuk) = sfn(açı, r)
static func ring(rs: Array, hfn: Callable, segs: int, inner: Callable, sfn: Callable = Callable()) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var nr := rs.size()
	var verts := []
	for i in segs + 1:
		var a := TAU * float(i) / float(segs)
		var col := []
		var ri0: float = inner.call(a)
		for j in nr:
			var r: float = rs[j] if j > 0 else ri0
			if j > 0 and r < ri0 + 0.05:
				r = ri0 + 0.05 * float(j)
			var y: float = hfn.call(a, r)
			var s: float = 1.0 if not sfn.is_valid() else sfn.call(a, r)
			col.append([Vector3(cos(a) * r, y, sin(a) * r), s])
		verts.append(col)
	for i in segs:
		for j in nr - 1:
			var q := [verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]]
			for t in [[0, 2, 1], [0, 3, 2]]:
				for k in t:
					st.set_color(Color(q[k][1], q[k][1], q[k][1]))
					st.add_vertex(q[k][0])
	st.generate_normals()
	return st.commit()


## Düzensiz alçak çokyüzlü kaya (ortak ağ, tohuma göre birkaç çeşit)
static func rock_mesh(seed: int, flat := 0.7) -> ArrayMesh:
	var key := "rock%d_%.2f" % [seed, flat]
	if _meshes.has(key):
		return _meshes[key]
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var sm := SphereMesh.new()
	sm.radial_segments = 9
	sm.rings = 5
	sm.radius = 1.0
	sm.height = 2.0
	var arr := sm.get_mesh_arrays()
	var vs: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	var off := {}
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ph := Vector3(rng.randf() * 10, rng.randf() * 10, rng.randf() * 10)
	for i in idx.size():
		var v: Vector3 = vs[idx[i]]
		var kk := "%.3f,%.3f,%.3f" % [v.x, v.y, v.z]
		if not off.has(kk):
			var d := 0.75 + 0.5 * (0.5 + 0.5 * sin(v.x * 3.1 + ph.x) * cos(v.z * 2.7 + ph.z) + 0.3 * sin(v.y * 4.3 + ph.y))
			var w := Vector3(v.x * d, v.y * d * flat, v.z * d)
			if w.y < -0.15:
				w.y = -0.15 - (w.y + 0.15) * 0.2   # tabanı düz: yere otursun
			off[kk] = w
		st.add_vertex(off[kk])
	st.generate_normals()
	var m := st.commit()
	_meshes[key] = m
	return m


## Ot öbeği: çapraz duran sivri yaprak demeti (tek ağ, MultiMesh için)
static func tuft_mesh(h := 0.55, blades := 7) -> ArrayMesh:
	var key := "tuft%.2f_%d" % [h, blades]
	if _meshes.has(key):
		return _meshes[key]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for b in blades:
		var a := TAU * float(b) / float(blades) + 0.3 * sin(float(b) * 7.1)
		var d := Vector3(cos(a), 0, sin(a))
		var side := Vector3(-d.z, 0, d.x) * 0.045
		var lean := d * (0.12 + 0.1 * float(b % 3))
		var hh := h * (0.7 + 0.3 * float((b * 5) % 4) / 3.0)
		var p0 := d * 0.04 - side
		var p1 := d * 0.04 + side
		var tip := lean + Vector3(0, hh, 0)
		for v in [[p0, 0.35], [p1, 0.35], [tip, 1.0]]:
			st.set_color(Color(v[1], v[1], v[1]))
			st.set_normal(Vector3(0, 1, 0))
			st.add_vertex(v[0])
	var m := st.commit()
	_meshes[key] = m
	return m


## Sancak: direk ve rüzgârda kıvrılmış kumaş (tek ağ)
static func banner_mesh() -> ArrayMesh:
	if _meshes.has("banner"):
		return _meshes["banner"]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# kumaş: 6x3 ızgara, yatay dalga
	var W := 6
	var H := 4
	for i in W:
		for j in H:
			var q := []
			for d in [[0, 0], [1, 0], [1, 1], [0, 1]]:
				var u := float(i + d[0]) / W
				var v := float(j + d[1]) / H
				q.append(Vector3(0.08 + u * 1.3, 3.6 - v * 2.2 - u * 0.25 * v, sin(u * 5.0) * 0.18 * u))
			for t in [[0, 1, 2], [0, 2, 3]]:
				for k in t:
					st.set_color(Color(1, 1, 1))
					st.add_vertex(q[k])
	st.generate_normals()
	var cloth := st.commit()
	_meshes["banner"] = cloth
	return cloth


static func pole_mesh(h := 4.0) -> ArrayMesh:
	var key := "pole%.1f" % h
	if _meshes.has(key):
		return _meshes[key]
	var c := CylinderMesh.new()
	c.top_radius = 0.05
	c.bottom_radius = 0.08
	c.height = h
	c.radial_segments = 6
	c.rings = 1
	var st := SurfaceTool.new()
	st.create_from(c, 0)
	var m := st.commit()
	_meshes[key] = m
	return m


## Simge yapı: GLB yükle, yüzeyleri malzeme adına göre bölgenin malzemesine bağla
static func landmark(room: Node3D, path: String, xf: Transform3D, mats: Dictionary) -> Node3D:
	var scene: PackedScene = load(path)
	var n: Node3D = scene.instantiate()
	n.transform = xf
	room.add_child(n)
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var sm: Material = mi.mesh.surface_get_material(i)
			var nm := String(sm.resource_name) if sm != null else ""
			for k in mats:
				if nm.begins_with(k):
					mi.set_surface_override_material(i, mats[k])
	return n


## Arena merkezli simge yapı (köken = arena merkezi, kenarı saran alçak parçalar). yaw: çeşide göre döndürme.
## Grup 2 ve sonrası bunu kullanır: kahraman merkezdeyken bile yapının parçaları ekranın üst bandında okunur.
static func ring_landmark(room: Node3D, path: String, yaw: float, s: float, mats: Dictionary, y := 0.0) -> Node3D:
	var n := landmark(room, path, Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * s), Vector3(0, y, 0)), mats)
	room.set_meta("landmark", n)
	room.set_meta("landmark_dir", BACK.rotated(Vector3.UP, yaw))
	return n


## GLB içindeki ilk ağ (MultiMesh ile çoğaltılan sahne parçaları için; tek malzemeli)
static func prop_mesh(path: String) -> Mesh:
	if _meshes.has(path):
		return _meshes[path]
	var n: Node = (load(path) as PackedScene).instantiate()
	var mi: MeshInstance3D = n.find_children("*", "MeshInstance3D", true, false)[0]
	var m: Mesh = mi.mesh
	n.free()
	_meshes[path] = m
	return m


## Yere düşen sıcak ışık havuzu: ışıksız, toplamalı yumuşak disk (her kalitede); yüksek kalitede ayrıca gerçek ışık
static func light_pool(room: Node3D, pos: Vector3, c: Color, r: float, energy: float, real := true) -> void:
	var q := QuadMesh.new()
	q.size = Vector2(r * 2.0, r * 2.0)
	q.orientation = PlaneMesh.FACE_Y
	var m := shader_mat("pool_%s_%.1f" % [c.to_html(false), energy], "res://shaders/arena/pool.gdshader", {"col": c, "energy": energy})
	add(room, q, Transform3D(Basis(), pos + Vector3(0, 0.035, 0)), m, false)
	var GD = load("res://scripts/game_data.gd")
	if real and int(GD.gfx_quality) >= 1 and not bool(GD.is_web()):
		var l := OmniLight3D.new()
		l.light_color = c
		l.light_energy = energy * 1.4
		l.omni_range = r * 1.25
		l.shadow_enabled = false
		l.position = pos + Vector3(0, 1.6, 0)
		room.add_child(l)


## Simge yapıyı yerleştir: kemerin önü kameraya döner, tepesi top_y'ye oturur (model kutusundan ölçülür).
## Kamera 42° aşağı bakar: kahraman arka yarıya geçtikçe yapının tepesi ekranın üst bandına girer, ortadayken yalnız ucu görünür.
static func landmark_at(room: Node3D, path: String, dir: Vector3, D: float, s: float, top_y: float, mats: Dictionary) -> Node3D:
	var yaw := atan2(dir.x, dir.z) + PI
	var n := landmark(room, path, Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * s), dir * D), mats)
	var bb := aabb_of(n)
	n.position.y += top_y - bb.end.y
	room.set_meta("landmark", n)
	room.set_meta("landmark_dir", dir)
	return n


## Simge yapının önündeki kenar parçası alçalsın (yapıyı örtmesin): 0,45-1 çarpanı
static func clear_k(room: Node3D, a: float) -> float:
	if not room.has_meta("landmark_dir"):
		return 1.0
	var d: Vector3 = room.get_meta("landmark_dir")
	var da := absf(wrapf(a - atan2(d.z, d.x), -PI, PI))
	return lerpf(0.45, 1.0, smoothstep(0.18, 0.45, da))


## Kamera doğrulaması için: simge yapının dünya sınır kutusu
static func aabb_of(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = mi.global_transform * mi.mesh.get_aabb()
		out = b if first else out.merge(b)
		first = false
	return out


## Kar/toz/ateş böceği gibi parçacıklar için alçak çokyüzlü taneler (SphereMesh 64x32 yerine)
static func grain_mesh(r: float) -> ArrayMesh:
	var key := "grain%.3f" % r
	if _meshes.has(key):
		return _meshes[key]
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0
	s.radial_segments = 6
	s.rings = 3
	var st := SurfaceTool.new()
	st.create_from(s, 0)
	var m := st.commit()
	_meshes[key] = m
	return m


## Ekranın üst bandında görünmesi için: kahraman ortadayken üst kenar ışını, merkezden D uzaklıkta hangi y'ye iner?
## (kamera ofseti 9/11,5/9; boss odasında 1,15 kat; görüş 38°). Simge yapının tepesi bu değerin biraz üstüne konur.
static func top_ray_y(D: float, boss: bool) -> float:
	var k := 1.15 if boss else 1.0
	var hz := 12.728 * k
	var pitch := atan2(11.5 * k, hz)
	var top := pitch - deg_to_rad(19.0)
	return 11.5 * k - tan(top) * (hz + D)


## Ortak ince düşman kenar ışığı: odaya giren düşman ve boss gövde parçalarına eklemeli siluet katmanı (material_overlay).
## Saldırı habercisi, can çubuğu, kendi kaplaması olan (vuruş peçesi) ve saydam/ışıksız efekt parçaları atlanır.
## Yalnız yenilenen arenalardan çağrılır (GameData.legacy_arena açıkken arena modülü hiç çalışmaz).
static func foe_rim(room, c := Color(0.78, 0.86, 1.0), k := 0.5) -> void:
	var m := shader_mat("foe_rim_%s_%.2f" % [c.to_html(false), k], "res://shaders/arena/foe_rim.gdshader", {"col": c, "k": k})
	room.child_entered_tree.connect(func(n: Node):
		if n.get_parent() != room or n.get_script() == null:
			return
		room.get_tree().create_timer(0.3).timeout.connect(_rim_check.bind(n, room, m)))
	room.tree_exiting.connect(_rim_clear.bind(room, m))


## Oda kapanırken katmanları kaldır: Kova/Balık boss ağları katmanla birlikte silinince sürücü "material is null" yazıyordu
static func _rim_clear(room, m: Material) -> void:
	if not is_instance_valid(room):
		return
	for mi in room.find_children("*", "MeshInstance3D", true, false):
		if mi.material_overlay == m:
			mi.material_overlay = null


static func _rim_check(n, room, m: Material) -> void:
	if not is_instance_valid(n) or not is_instance_valid(room):
		return
	if n.is_in_group("enemies") or n == room.boss or String(n.get_script().resource_path).ends_with("_boss.gd"):
		_rim_apply(n, m)


static func _rim_apply(n: Node, m: Material) -> void:
	if not is_instance_valid(n):
		return
	var skip := []
	for f in ["tele", "hp_bar"]:
		if f in n and n.get(f) is Node:
			skip.append(n.get(f))
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		if mi in skip or mi.material_overlay != null or String(mi.name).begins_with("Veil") or not mi.visible:
			continue
		var mat: Material = mi.material_override
		if mat == null and mi.mesh != null and mi.mesh.get_surface_count() > 0:
			mat = mi.get_active_material(0)
		if mat == null:
			continue   # malzemesiz parça (efekt/yer tutucu): katman eklenmez
		if mat is BaseMaterial3D and (mat.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED or mat.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED):
			continue
		mi.material_overlay = m
	if not n.tree_exiting.is_connected(_rim_clear):
		n.tree_exiting.connect(_rim_clear.bind(n, m))
