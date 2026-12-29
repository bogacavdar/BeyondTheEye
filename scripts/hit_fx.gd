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

static var _star_mat: StandardMaterial3D
static var _streak_mat: StandardMaterial3D
static var _streak_mesh: BoxMesh


static func _mats() -> void:
	if _star_mat != null:
		return
	_star_mat = StandardMaterial3D.new()
	_star_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_star_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_star_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_star_mat.no_depth_test = true
	_star_mat.albedo_color = Color(1.0, 0.95, 0.8, 1.0)
	_streak_mat = StandardMaterial3D.new()
	_streak_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_streak_mat.albedo_color = Color(1.0, 0.92, 0.7)
	_streak_mat.emission_enabled = true
	_streak_mat.emission = Color(1.0, 0.85, 0.5)
	_streak_mat.emission_energy_multiplier = 6.0
	_streak_mesh = BoxMesh.new()
	_streak_mesh.size = Vector3(0.035, 0.035, 0.5)


## Vuruş noktasında patlama. dir: vuruşun yönü (düşmana doğru)
static func impact(world: Node3D, pos: Vector3, dir: Vector3, color: Color, big := false) -> void:
	if world == null or not is_instance_valid(world):
		return
	_mats()
	# Adım 16: vurulan düşmanın/boss'un malzeme parçacığı (en yakın hedef; boss dosyalarına dokunmadan)
	if ImpactFx.on():
		ImpactFx.hit(world, _target_near(world, pos), pos, dir, big)
	var root := Node3D.new()
	world.add_child(root)
	root.global_position = pos
	# kameraya dönük dört kollu yıldız parlaması
	var star := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(1.0, 1.0)
	star.mesh = q
	var sm := _star_mat.duplicate() as StandardMaterial3D
	sm.albedo_color = Color(lerp(1.0, color.r, 0.7), lerp(1.0, color.g, 0.7), lerp(1.0, color.b, 0.7), 0.7)
	sm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	sm.albedo_texture = _star_texture()
	star.material_override = sm
	star.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(star)
	var s0 := 0.6 if not big else 1.1
	star.scale = Vector3.ONE * s0 * 0.4
	var tw := star.create_tween().set_parallel(true)
	tw.tween_property(star, "scale", Vector3.ONE * s0 * 1.6, 0.14).set_ease(Tween.EASE_OUT)
	tw.tween_property(sm, "albedo_color:a", 0.0, 0.16).set_delay(0.04)
	# vuruş yönünde fırlayan ışık çizgileri
	var n := 5 if not big else 9
	var d := dir.normalized() if dir.length() > 0.01 else Vector3.FORWARD
	for i in n:
		var sk := MeshInstance3D.new()
		sk.mesh = _streak_mesh
		sk.material_override = _streak_mat
		sk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(sk)
		var spread := Vector3(randf_range(-0.7, 0.7), randf_range(-0.3, 0.6), randf_range(-0.7, 0.7))
		var v := (d + spread).normalized()
		sk.look_at(sk.global_position + v, Vector3.UP if absf(v.y) < 0.95 else Vector3.RIGHT)
		var dist := randf_range(0.6, 1.3) * (1.4 if big else 1.0)
		var st := sk.create_tween().set_parallel(true)
		st.tween_property(sk, "position", v * dist, 0.16).set_ease(Tween.EASE_OUT)
		st.tween_property(sk, "scale", Vector3(0.2, 0.2, 0.1), 0.16).set_ease(Tween.EASE_IN)
	var l := OmniLight3D.new()
	l.light_color = color
	l.light_energy = 1.4 if not big else 2.6   # açık renkli gövdeyi beyaza patlatmasın
	l.omni_range = 3.0 if not big else 5.0
	root.add_child(l)
	var lt := l.create_tween()
	lt.tween_property(l, "light_energy", 0.0, 0.15)
	var end := root.create_tween()
	end.tween_interval(0.3)
	end.tween_callback(root.queue_free)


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
			l.modulate = Color(1.0, 0.55, 0.2)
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
	l.modulate = Color(1.0, 0.55, 0.2) if crit else Color(1.0, 0.92, 0.7)
	if col.a > 0.0:
		l.modulate = col
	world.add_child(l)
	l.global_position = pos + _free_spot(world, pos)
	var tw := _fly(l, crit)
	if value > 0.0:
		var now := Time.get_ticks_msec()
		_live.append([l, pos, value, now, now, tw, crit])


## Yumuşak dört kollu yıldız dokusu (bir kez üretilir)
static var _tex: ImageTexture
static func _star_texture() -> ImageTexture:
	if _tex != null:
		return _tex
	var sz := 64
	var img := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	for y in sz:
		for x in sz:
			var u := (float(x) + 0.5) / float(sz) * 2.0 - 1.0
			var v := (float(y) + 0.5) / float(sz) * 2.0 - 1.0
			var r := sqrt(u * u + v * v)
			var core := clampf(1.0 - r * 2.2, 0.0, 1.0)
			var arm_h := clampf(1.0 - absf(v) * 14.0, 0.0, 1.0) * clampf(1.0 - absf(u), 0.0, 1.0)
			var arm_v := clampf(1.0 - absf(u) * 14.0, 0.0, 1.0) * clampf(1.0 - absf(v), 0.0, 1.0)
			var a := clampf(core * core + arm_h + arm_v, 0.0, 1.0)
			img.set_pixel(x, y, Color(1, 1, 1, a))
	_tex = ImageTexture.create_from_image(img)
	return _tex
