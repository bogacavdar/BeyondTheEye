extends RefCounted
## YÜKLENEN AĞIR SALDIRI (docs/DOVUS_PLANI.md, 4. adım): ağır tuşu basılı tutulursa kahraman hamlenin en gergin anında bekler.
## Silah bembeyaz parladığı an bırakılırsa darbe POWER kat vurur; erken ya da geç bırakılırsa normal ağır vurur.
## Kısa basış eskisi gibi hemen vurur. Beklerken yavaş yürünür, nişan döner; atılma iptal eder, darbe yiyen yükü kaybeder.

const KINDS := ["heavy", "combo_heavy"]
const HOLD_AT := 0.65         # hazırlığın bu oranında durur
const FULL := 0.50            # parlama anı
const WINDOW := 0.25          # parlama süresi
const GRACE := 0.05           # parlamadan hemen önce bırakana pay
const LIMIT := 1.15           # bundan uzun tutulursa kendiliğinden vurur (normal)
const POWER := 2.0            # hasar ve denge çarpanı
const WALK := 0.35
const MOON := Color(0.86, 0.92, 1.0)


static func reset(h) -> void:
	h.chg_t = -1.0
	h.chg_done = false
	h.chg_pow = 1.0
	h.chg_w = 0.0
	_glow(h, 0.0)


static func can(h) -> bool:
	return h._atk_kind in KINDS and not h._atk_hit and not h.chg_done and String(h.evo) != "evo_noon"   # Öğle Güneşi'nin kendi dolumu var


## true: hamle bekliyor, saldırı saati ilerlemesin
static func tick(h, delta: float, move: Vector3, wind: float) -> bool:
	if h.chg_t < 0.0:
		if not can(h) or h._atk_t < wind * HOLD_AT:
			return false
		if not h._held("heavy"):
			h.chg_done = true
			return false
		h.chg_t = 0.0
	var was: float = h.chg_t
	h.chg_t += delta
	var t: float = h.chg_t
	h._atk_t = wind * HOLD_AT
	h.chg_w = minf(h.chg_w + delta * 7.0, 1.0)
	h.velocity = h.velocity.move_toward(move * h.SPEED * WALK, 40.0 * delta)
	h.pivot.rotation.y = lerp_angle(h.pivot.rotation.y, atan2(-h.aim.x, -h.aim.z), minf(16.0 * delta, 1.0))
	if was < 0.12 and t >= 0.12:
		Sfx.play("switch", -16.0, 0.0, 0, 0.55)
	if was < FULL and t >= FULL:
		Sfx.play("switch", -5.0, 0.0, 0, 1.7)
		Sfx.play("finisher", -17.0, 0.0, 0, 2.0)
		_glint(h)
		Fx.flash_light(h.global_position + Vector3(0, 1.4, 0), MOON, 3.0, 4.0, 0.2)
	var bright := 0.0
	if t < FULL:
		bright = 0.45 * smoothstep(0.1, FULL, t)
	elif t < FULL + WINDOW:
		bright = 1.0
	else:
		bright = 0.15 * (1.0 - smoothstep(FULL + WINDOW, LIMIT, t))
	_glow(h, bright)
	if h._held("heavy") and t < LIMIT:
		return true
	_release(h, t)
	return false


static func _release(h, t: float) -> void:
	var full: bool = t >= FULL - GRACE and t <= FULL + WINDOW
	h.chg_t = -1.0
	h.chg_done = true
	h.chg_pow = POWER if full else 1.0
	if h.heavy_cd_max > 0.0:
		h.heavy_cd = h.heavy_cd_max
	h._soft_aim((float(h._atk["wind"]) + float(h._atk["act"])) * h._speed_k() + 0.05)
	h.pivot.rotation.y = atan2(-h.aim.x, -h.aim.z)
	if full:
		_glow(h, 1.0)
		Sfx.play("swing", -2.0, 0.03, 0, h._swing_pitch() * 0.55)
		h.charged.emit()
	else:
		_glow(h, 0.0)
		Sfx.play("swing", -6.0, 0.05, 0, h._swing_pitch() * 0.85)


## Darbe anı: dolu vuruşun ek ağırlığı
static func land(h, hits: int, rng: float) -> void:
	_glow(h, 0.0)
	if h.chg_pow <= 1.0:
		return
	var at: Vector3 = h.global_position + h.aim * minf(rng * 0.6, 2.4)
	if not bool(h.kit.get("ranged", false)):
		h.Finisher._crack(h.get_parent(), at, 1.9 if h.weapon_id != "SUN MACE" else 2.8, h._slash_col().lerp(MOON, 0.6))
	if hits > 0 or bool(h.kit.get("ranged", false)):
		Fx.hitstop(0.2)
		Fx.shake_dir(0.7, h.aim)
		Sfx.play("heavyhit", -3.0, 0.03, 0, 0.75)


# ---------------------------------------------------------------- görünüm

## Silahın üstüne ay beyazı parlama: 0 kapalı, 1 tam dolu
static func _glow(h, k: float) -> void:
	if h.sword == null or not is_instance_valid(h.sword):
		return
	var m = h.sword.get_meta("chg_mat") if h.sword.has_meta("chg_mat") else null
	if m == null:
		if k <= 0.0:
			return
		m = StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.grow = true
		h.sword.set_meta("chg_mat", m)
		# silahın kendi örtü katmanı dolu (siluet): parlama aynı biçimde ikinci bir kabuk
		var far := 0.0
		var tip := Vector3.ZERO
		for g in h.sword.find_children("*", "MeshInstance3D", true, false):
			if g.mesh == null or not g.visible:
				continue
			var c := MeshInstance3D.new()
			c.name = "ChgGlow"
			c.mesh = g.mesh
			c.material_override = m
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			g.add_child(c)
			var p: Vector3 = h.sword.global_transform.affine_inverse() * (g.global_transform * g.mesh.get_aabb().get_center())
			if p.length() > far:
				far = p.length()
				tip = p
		h.sword.set_meta("chg_tip", tip)
	m.render_priority = 3
	for c in h.sword.find_children("ChgGlow*", "MeshInstance3D", true, false):
		c.visible = k > 0.0
	m.albedo_color = Color(MOON * (1.0 + 0.45 * k), k)
	m.no_depth_test = k >= 1.0   # parladığı an iri düşmanın arkasından da görünür
	m.grow_amount = 0.012 + 0.05 * maxf(k - 0.5, 0.0)


## Dolu an: silahın ucunda tek ışıltı
static func _glint(h) -> void:
	var cam: Camera3D = h.get_viewport().get_camera_3d()
	if cam == null or h.sword == null or not h.sword.has_meta("chg_tip"):
		return
	var root := Node3D.new()
	h.sword.add_child(root)
	root.position = h.sword.get_meta("chg_tip")
	root.global_basis = cam.global_transform.basis.orthonormalized()
	for i in 2:
		var q := QuadMesh.new()
		q.size = Vector2(1.9, 0.26) if i == 0 else Vector2(1.2, 0.2)
		var mi := MeshInstance3D.new()
		mi.mesh = q
		var m: StandardMaterial3D = h.Finisher.HitFx._glow(MOON, true)
		m.albedo_texture = h.Finisher.HitFx._cut_texture()
		m.no_depth_test = true
		m.render_priority = 6
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.rotation.z = 0.35 + PI * 0.5 * i
		root.add_child(mi)
		var tw := mi.create_tween().set_parallel(true)
		tw.tween_property(mi, "scale", Vector3(0.3, 0.3, 1.0), WINDOW).from(Vector3(1.2, 1.2, 1.0))
		tw.tween_property(m, "albedo_color:a", 0.0, 0.08).set_delay(WINDOW - 0.08)
	var end := root.create_tween()
	end.tween_interval(WINDOW)
	end.tween_callback(root.queue_free)


## Bekleme duruşu: daha derin gerilme, dolmaya yakın hafif titreme
static func pose(h) -> void:
	var w: float = h.chg_w * (0.0 if h._atk_hit else 1.0)
	if w <= 0.0:
		return
	var sh := 0.0
	if h.chg_t >= 0.0:
		sh = sin(h._t * 70.0) * 0.012 * smoothstep(0.15, FULL, h.chg_t)
	if h.chg_done:
		# bırakıldı: geri çekilmiş silah vuruşa doğru akar
		var wind := maxf(float(h._atk["wind"]) * h._speed_k(), 0.01)
		w *= 1.0 - smoothstep(HOLD_AT, 1.0, h._atk_t / wind)
	if not bool(h.kit.get("ranged", false)) and absf(float(h._atk["a1"]) - float(h._atk["a0"])) > 1.5:
		# savuran silahlar geriye ve yukarı çekilir; mızrak ve yay kendi gerilmesinde kalır
		h.blade_pivot.rotation.y = lerp_angle(h.blade_pivot.rotation.y, -2.2, w)
		h.sword.rotation.x = lerpf(h.sword.rotation.x, -0.75, w)
		h.sh_r.rotation = h.sh_r.rotation.lerp(Vector3(1.1, -0.9, 0.7), w)
		h.el_r.rotation.x = lerpf(h.el_r.rotation.x, 1.1, w)
		h.sh_l.rotation = h.sh_l.rotation.lerp(Vector3(1.2, 0.3, -0.2), w)
	h.motion.position.y -= 0.05 * w
	h.body.rotation.x += 0.10 * w
	h.chest.rotation.y -= 0.22 * w * (0.0 if bool(h.kit.get("ranged", false)) else 1.0)
	h.sh_r.rotation.x += sh * 2.0
	h.motion.position.x += sh
