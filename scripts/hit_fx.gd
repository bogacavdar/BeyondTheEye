extends RefCounted
## VURUŞ EFEKTLERİ: vuruşun "oturduğunu" hissettiren küçük ama yoğun görseller.
##  - impact(): vuruş noktasında parlayan yıldız patlaması + vuruş yönünde ışık çizgileri + kısa ışık
##  - number(): yukarı fırlayıp sönen hasar sayısı (kritik: büyük, turuncu, ünlemli)

const UI = preload("res://scripts/ui_style.gd")
const GameData = preload("res://scripts/game_data.gd")
const ImpactFx = preload("res://scripts/impact_fx.gd")


## Vuruş noktasına en yakın düşman ya da boss (gövde yarıçapı hesaba katılır)
static func _target_near(world: Node3D, pos: Vector3):
	var best = null
	var bd := 3.0
	for e in world.get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or not (e is Node3D):
			continue
		var d: Vector3 = e.global_position - pos
		d.y = 0.0
		var r: float = float(e.get("radius")) if e.get("radius") != null else 0.5
		var k := d.length() - r
		if k < bd:
			bd = k
			best = e
	return best

static var _cut_tex: ImageTexture
static var _shard: ArrayMesh


## İki ucu sivri, boyu 1 m olan ince kırık (z ekseninde)
static func shard_mesh() -> ArrayMesh:
	if _shard != null:
		return _shard
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var f := Vector3(0, 0, -0.35)
	var b := Vector3(0, 0, 0.65)
	var c := [Vector3(0.5, 0, 0), Vector3(0, 0.5, 0), Vector3(-0.5, 0, 0), Vector3(0, -0.5, 0)]
	for i in 4:
		var p: Vector3 = c[i]
		var q: Vector3 = c[(i + 1) % 4]
		for v in [f, q, p, b, p, q]:
			st.set_normal(((p + q) * 0.5).normalized())
			st.add_vertex(v)
	_shard = st.commit()
	return _shard


## Kesik parıltısı: ortası dolgun, uçlara doğru iğne gibi incelen ışık
static func _cut_texture() -> ImageTexture:
	if _cut_tex != null:
		return _cut_tex
	var img := Image.create(128, 32, false, Image.FORMAT_RGBA8)
	for y in 32:
		for x in 128:
			var u := absf((float(x) + 0.5) / 64.0 - 1.0)
			var v := absf((float(y) + 0.5) / 16.0 - 1.0)
			var w := pow(1.0 - u, 1.5)
			var core := clampf(1.0 - v / maxf(w * 0.42, 0.02), 0.0, 1.0)
			var halo := clampf(1.0 - v / maxf(w, 0.02), 0.0, 1.0)
			img.set_pixel(x, y, Color(1, 1, 1, clampf(core * 1.4 + halo * halo * 0.4, 0.0, 1.0) * smoothstep(0.0, 0.12, 1.0 - u)))
	_cut_tex = ImageTexture.create_from_image(img)
	return _cut_tex


## Vuruşun rengi: lütuf elementi varsa onun rengi, yoksa ay ışığı
static func hit_col() -> Color:
	var E = load("res://scripts/elements.gd")
	var el := String(GameData.hero_el)
	if el != "" and E.INFO.has(el):
		return Color(E.INFO[el]["col"])
	return Color(0.72, 0.82, 1.0)


static func _glow(c: Color, add := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	if add:
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.albedo_color = c
	return m


## Vuruş noktasında patlama. dir: vuruşun yönü (düşmana doğru)
static func impact(world: Node3D, pos: Vector3, dir: Vector3, color: Color, big := false) -> void:
	if world == null or not is_instance_valid(world):
		return
	# Adım 16: vurulan düşmanın/boss'un malzeme parçacığı (en yakın hedef; boss dosyalarına dokunmadan)
	if ImpactFx.on():
		ImpactFx.hit(world, _target_near(world, pos), pos, dir, big)
	# oyundaki genel sarı vuruş rengi yerine kahramanın kendi rengi; özel renkler (kalkan, ayna, gül) korunur
	var warm: bool = color.r > 0.95 and color.g > 0.7 and color.b < 0.72
	var c: Color = hit_col() if warm else color
	var root := Node3D.new()
	world.add_child(root)
	root.global_position = pos
	var cam := world.get_viewport().get_camera_3d()
	var d := dir.normalized() if dir.length() > 0.01 else Vector3.FORWARD
	# 1) kesik parıltısı: kameraya dönük, vuruş yönünü çaprazlayan iki ışık iğnesi
	if cam != null:
		var cb := cam.global_transform.basis.orthonormalized()
		var across := atan2(d.dot(cb.y), d.dot(cb.x)) + PI * 0.5
		var tilt := randf_range(0.35, 0.75) * (1.0 if randf() < 0.5 else -1.0)
		for i in 2:
			var cut := MeshInstance3D.new()
			var q := QuadMesh.new()
			var ln := (1.9 if i == 0 else 1.0) * (1.65 if big else 1.0)
			q.size = Vector2(ln, ln * (0.17 if i == 0 else 0.13))
			cut.mesh = q
			var cm := _glow(c.lerp(Color.WHITE, 0.72), true)
			cm.albedo_texture = _cut_texture()
			cm.no_depth_test = true
			cm.render_priority = 5
			cut.material_override = cm
			cut.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(cut)
			cut.global_basis = cb * Basis(Vector3(0, 0, 1), across + (tilt if i == 0 else tilt - 1.45))
			cut.scale = Vector3(0.45, 1.5, 1.0)
			var dur := 0.13 if not big else 0.19
			var tw := cut.create_tween().set_parallel(true)
			tw.tween_property(cut, "scale", Vector3(1.25, 0.15, 1.0), dur).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
			tw.tween_property(cm, "albedo_color:a", 0.0, dur * 0.5).set_delay(dur * 0.5)
	# 2) vuruş yönünde fırlayan sivri kırıklar
	var sm := _glow(c.lerp(Color.WHITE, 0.45))
	var n := 5 if not big else 10
	for i in n:
		var sk := MeshInstance3D.new()
		sk.mesh = shard_mesh()
		sk.material_override = sm
		sk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(sk)
		var v := (d + Vector3(randf_range(-0.6, 0.6), randf_range(-0.15, 0.6), randf_range(-0.6, 0.6))).normalized()
		sk.look_at(sk.global_position + v, Vector3.UP if absf(v.y) < 0.95 else Vector3.RIGHT)
		var ln := randf_range(0.35, 0.75) * (1.5 if big else 1.0)
		sk.scale = Vector3(0.07, 0.07, ln)
		var st := sk.create_tween().set_parallel(true)
		var far := randf_range(0.9, 1.9) * (1.5 if big else 1.0)
		var life := randf_range(0.16, 0.26)
		st.tween_property(sk, "position", v * far, life).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUART)
		st.tween_property(sk, "scale", Vector3(0.012, 0.012, ln * 0.5), life).set_ease(Tween.EASE_IN)
	var l := OmniLight3D.new()
	l.light_color = c.lerp(Color.WHITE, 0.3)
	l.light_energy = 1.2 if not big else 2.4   # açık renkli gövdeyi beyaza patlatmasın
	l.omni_range = 3.0 if not big else 5.0
	root.add_child(l)
	l.create_tween().tween_property(l, "light_energy", 0.0, 0.15)
	var end := root.create_tween()
	end.tween_interval(0.35)
	end.tween_callback(root.queue_free)


## Kritik sayı: vuruş renginin açık hâli (turuncu yerine)
static func crit_col() -> Color:
	return hit_col().lerp(Color.WHITE, 0.35)


## Aynı hedefe art arda gelen vuruşlar tek sayıda toplanır (üst üste binen sayılar okunmuyordu)
const MERGE_MS := 380
const MERGE_MAX_MS := 1000
static var _live: Array = []   # [etiket, konum, toplam, ilk an, son an, canlandırma, kritik]


static func _merge(world: Node3D, pos: Vector3, value: float, crit: bool, col: Color) -> bool:
	var now := Time.get_ticks_msec()
	for i in range(_live.size() - 1, -1, -1):
		var r: Array = _live[i]
		if not is_instance_valid(r[0]) or now - int(r[4]) > MERGE_MS or now - int(r[3]) > MERGE_MAX_MS:
			_live.remove_at(i)
			continue
		if r[0].get_parent() != world or (r[1] as Vector3).distance_to(pos) > 1.0:
			continue
		r[1] = pos
		r[2] = float(r[2]) + value
		r[4] = now
		r[6] = bool(r[6]) or crit
		var l: Label3D = r[0]
		l.text = str(int(round(r[2]))) + ("!" if r[6] else "")
		l.font_size = 64 if r[6] else 50
		if crit:
			l.modulate = crit_col()
			if col.a > 0.0:
				l.modulate = col
		if r[5] != null and r[5].is_valid():
			r[5].kill()
		r[5] = _fly(l, bool(r[6]))
		return true
	return false


static func _fly(l: Label3D, crit: bool) -> Tween:
	l.modulate.a = 1.0
	l.outline_modulate.a = 1.0
	l.scale = Vector3.ONE * (0.8 if crit else 0.85)
	var tw := l.create_tween().set_parallel(true)
	tw.tween_property(l, "scale", Vector3.ONE * (1.15 if crit else 1.0), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "position:y", l.position.y + 0.9, 0.7).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "modulate:a", 0.0, 0.3).set_delay(0.45)
	tw.tween_property(l, "outline_modulate:a", 0.0, 0.3).set_delay(0.45)
	tw.chain().tween_callback(l.queue_free)
	return tw


## Sayı, hedefin adının ve can çubuğunun yanına açılır; havada başka sayı varsa boş tarafa ya da bir satır yukarı geçer
static var _side := 1.0
static func _free_spot(world: Node3D, pos: Vector3) -> Vector3:
	var right := Vector3.RIGHT
	var cam := world.get_viewport().get_camera_3d()
	if cam != null:
		right = cam.global_transform.basis.x
		right.y = 0.0
		right = right.normalized()
	_side = -_side
	for step in 5:
		for s in [_side, -_side]:
			var off: Vector3 = right * s * 0.95 + Vector3(0, 0.1 + 0.75 * float(step), 0)
			var free := true
			for r in _live:
				if not is_instance_valid(r[0]):
					continue
				# yazı yatayda geniştir: yatay ve düşey uzaklık ayrı ölçülür
				var gap: Vector3 = r[0].global_position - (pos + off)
				var up: Vector3 = cam.global_transform.basis.y if cam != null else Vector3.UP
				if absf(gap.dot(right)) < 1.5 and absf(gap.dot(up)) < 0.8:
					free = false
					break
			if free and cam != null:
				free = not _on_tag(world, cam, pos + off)
			if free:
				return off
	return right * _side * 0.95


## Nokta, başka bir seçkinin ad etiketinin üstüne düşüyor mu (ekran ölçüsüyle)
static func _on_tag(world: Node3D, cam: Camera3D, at: Vector3) -> bool:
	var s := cam.unproject_position(at)
	for e in world.get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or not e.has_method("tag_rect"):
			continue
		var box: Rect2 = e.tag_rect(cam)
		if box.has_area() and box.grow_individual(34.0, 20.0, 34.0, 30.0).has_point(s):
			return true
	return false


## Uçan hasar sayısı
static func number(world: Node3D, pos: Vector3, value: float, crit := false, col := Color(0, 0, 0, 0)) -> void:
	if world == null or not is_instance_valid(world) or not GameData.dmg_numbers:
		return
	if value > 0.0 and _merge(world, pos, value, crit, col):
		return
	var l := Label3D.new()
	l.text = str(int(round(value))) + ("!" if crit else "")
	l.font = UI.font()
	l.font_size = 64 if crit else 44
	l.pixel_size = 0.01
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.render_priority = 9
	l.outline_render_priority = 8   # koyu dış çizgi efektlerin üstünde kalsın; yoksa parlak zeminde sayı siliniyor
	l.outline_size = 14
	l.outline_modulate = Color(0.04, 0.03, 0.1, 1.0)
	l.modulate = crit_col() if crit else Color(0.97, 0.96, 0.93)
	if col.a > 0.0:
		l.modulate = col
	world.add_child(l)
	l.global_position = pos + _free_spot(world, pos)
	var tw := _fly(l, crit)
	if value > 0.0:
		var now := Time.get_ticks_msec()
		_live.append([l, pos, value, now, now, tw, crit])
