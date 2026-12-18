extends CharacterBody3D
## Yolcu • rigged model authored in Blender. Local axes face -Z.
const TRAVELLER = preload("res://assets/models3d/yolcu.glb")
var rig: Skeleton3D
var _drivers: Array[Node3D] = []
var _pre: Array[Basis] = []
var _post: Array[Basis] = []
var _breath: int

const SPEED := 6.0
const ACCEL := 120.0      # hızlanma (eskiden 50: yön değiştirince ağır kalıyordu)
const BRAKE := 260.0      # ters yöne basınca / bırakınca anında fren
const DASH_SPEED := 14.0   # ~2.2 m
const DASH_TIME := 0.16

var camera = null
var frozen := false
var bound_radius := 12.6
var dash_t := 0.0
var dash_cd := 0.0
var dash_dir := Vector3.FORWARD
var walk_t := 0.0
var walk_amt := 0.0
var _t := 0.0

var pivot: Node3D
var body: Node3D        # kalçadan yukarısı (eğilme için)
var chest: Node3D
var head: Node3D
var hip_l: Node3D
var hip_r: Node3D
var knee_l: Node3D
var knee_r: Node3D
var sh_l: Node3D
var sh_r: Node3D
var el_l: Node3D
var el_r: Node3D
var cape: Node3D
var trail: CPUParticles3D

var m_navy: StandardMaterial3D
var m_navy2: StandardMaterial3D
var m_eye: StandardMaterial3D


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.35
	cap.height = 1.8
	cs.shape = cap
	cs.position.y = 0.9
	add_child(cs)

	_materials()
	pivot = Node3D.new()
	add_child(pivot)
	_build_body()

	var l := OmniLight3D.new()
	l.light_color = Color(1.0, 0.85, 0.55)
	l.light_energy = 0.8
	l.omni_range = 5.0
	l.position = Vector3(0, 2.3, -0.4)
	add_child(l)

	# atılırken bırakılan altın toz izi
	trail = CPUParticles3D.new()
	trail.amount = 40
	trail.lifetime = 0.5
	var tm := SphereMesh.new()
	tm.radius = 0.04
	tm.height = 0.08
	trail.mesh = tm
	trail.material_override = m_eye
	trail.gravity = Vector3(0, 0.5, 0)
	trail.spread = 180.0
	trail.initial_velocity_min = 0.2
	trail.initial_velocity_max = 0.8
	trail.local_coords = false
	trail.emitting = false
	trail.position = Vector3(0, 0.9, 0)
	add_child(trail)


func _materials() -> void:
	# Existing dash particles keep their own gold tint.
	m_eye = StandardMaterial3D.new()
	m_eye.albedo_color = Color(0, 0, 0)
	m_eye.emission_enabled = true
	m_eye.emission = Color(1.0, 0.85, 0.4)
	m_eye.emission_energy_multiplier = 6.0


# ---------------------------------------------------------------- yardımcılar

func _joint(parent: Node3D, pos: Vector3) -> Node3D:
	var n := Node3D.new()
	n.position = pos
	parent.add_child(n)
	return n


func _build_body() -> void:
	var visual := TRAVELLER.instantiate() as Node3D
	motion = _joint(pivot,Vector3.ZERO)
	motion.add_child(visual)
	rig = visual.find_child("Skeleton3D",true,false) as Skeleton3D
	var mesh := rig.get_node("Starweaver") as MeshInstance3D
	for i in mesh.mesh.get_surface_count():
		var source := mesh.mesh.surface_get_material(i) as StandardMaterial3D
		if source.resource_name in ["Indigo","Night"]:
			var cloth := source.duplicate() as StandardMaterial3D
			mesh.set_surface_override_material(i,cloth)
			if source.resource_name=="Indigo": m_navy=cloth
			else: m_navy2=cloth

	# Use the same control nodes as the combat, hub and network pose code.
	var controls := {}
	for i in rig.get_bone_count():
		var parent := rig.get_bone_parent(i)
		var rest := rig.get_bone_global_rest(i)
		var base := rig.get_bone_global_rest(parent) if parent>=0 else Transform3D.IDENTITY
		var joint := _joint(_drivers[parent] if parent>=0 else motion, rest.origin-base.origin)
		controls[rig.get_bone_name(i)] = joint
		_drivers.append(joint)
		_pre.append(base.basis.orthonormalized().transposed())
		_post.append(rest.basis.orthonormalized())
	body=controls.Body
	chest=controls.Chest
	head=controls.Head
	cape=controls.Cape
	hem=controls.Hem
	ankle_l=controls.AnkleL
	ankle_r=controls.AnkleR
	hip_l=controls.HipL
	hip_r=controls.HipR
	knee_l=controls.KneeL
	knee_r=controls.KneeR
	sh_l=controls.ShoulderL
	sh_r=controls.ShoulderR
	el_l=controls.ElbowL
	el_r=controls.ElbowR
	sh_l.rotation.z=-0.10
	sh_r.rotation.z=0.10
	_breath=rig.find_bone("Chest")
	_sync_rig()


func _process(_delta: float) -> void:
	_sync_rig()


func _sync_rig() -> void:
	# Convert controller rotations to each bone's parent space.
	for i in _drivers.size():
		var pose := _pre[i] * _drivers[i].basis * _post[i]
		rig.set_bone_pose_rotation(i,pose.get_rotation_quaternion())
	rig.set_bone_pose_position(_breath,_pre[_breath]*chest.position)


# ---------------------------------------------------------------- hareket

func _physics_process(delta: float) -> void:
	_t += delta
	dash_cd -= delta
	var move := Vector3.ZERO
	if not frozen and camera != null:
		var input := Input.get_vector("move_left", "move_right", "move_up", "move_down")
		var b: Basis = camera.global_transform.basis
		var fwd := -b.z
		fwd.y = 0.0
		fwd = fwd.normalized()
		var right := b.x
		right.y = 0.0
		right = right.normalized()
		move = right * input.x - fwd * input.y
		if move.length() > 1.0:
			move = move.normalized()
		if Input.is_action_just_pressed("dash") and dash_cd <= 0.0:
			dash_dir = move.normalized() if move.length() > 0.1 else -pivot.global_transform.basis.z
			dash_t = DASH_TIME
			dash_cd = 0.5
			Sfx.play("dash", -10.0)

	if dash_t > 0.0:
		dash_t -= delta
		velocity = dash_dir * DASH_SPEED
	else:
		var sp := SPEED * (1.6 if Input.is_action_pressed("sprint") else 1.0)
		velocity = _steer(velocity, move * sp, delta)
	velocity.y = 0.0
	trail.emitting = dash_t > 0.0
	move_and_slide()

	# platformun dışına çıkma
	var flat := Vector2(global_position.x, global_position.z)
	if flat.length() > bound_radius:
		flat = flat.normalized() * bound_radius
		global_position = Vector3(flat.x, 0.0, flat.y)
	global_position.y = 0.0

	var hv := Vector3(velocity.x, 0, velocity.z)
	var spd := hv.length()
	if spd > 0.3:
		pivot.rotation.y = lerp_angle(pivot.rotation.y, atan2(-hv.x, -hv.z), minf(22.0 * delta, 1.0))
	_animate(delta, spd)
	if camera != null:
		camera.look_ahead = Vector3.ZERO


# All offsets are local to the model. The gameplay pivot keeps its aim basis.
var motion: Node3D
var ankle_l: Node3D
var ankle_r: Node3D
var hem: Node3D
var _pace := 0.0
var _cloth := 0.15
var _hem_angle := 0.0
var _cloth_clock := 0.0
var _stride := 0.0
var _dash_blend := 0.0


# Two-link sagittal IK. The ankle is 10 cm above the sole.
func _plant(left: bool, forward: float, lift: float, pitch: float, spread: float) -> void:
	var thigh := hip_l if left else hip_r
	var shin := knee_l if left else knee_r
	var foot := ankle_l if left else ankle_r
	var height := 0.82 + motion.position.y - lift
	var reach := clampf(Vector2(forward,height).length(),0.085,0.82)
	var knee := -acos(clampf((reach*reach-0.44*0.44-0.38*0.38)/(2.0*0.44*0.38),-1,1))
	var hip := atan2(forward,height)-atan2(0.38*sin(knee),0.44+0.38*cos(knee))
	var side := -1.0 if left else 1.0
	thigh.rotation = Vector3(hip,0,side*spread)
	shin.rotation = Vector3(knee,0,0)
	foot.rotation = Vector3(pitch-hip-knee,-side*0.06,-side*spread)


func _step_leg(left: bool, phase: float, stride: float, contact: float, run: float) -> void:
	var along := 1.0-2.0*phase/contact
	var lift := 0.0
	var pitch := 0.0
	if phase>contact:
		var swing := (phase-contact)/(1.0-contact)
		var arc := sin(PI*swing)
		along = -cos(PI*swing)-0.24*sin(TAU*swing)
		lift = arc*arc*(0.135+0.15*run)*(1.0+0.45*cos(PI*swing))
		pitch = -arc*(0.43+0.52*run)*cos(PI*swing)
	var rest := 0.084 if left else -0.084
	_plant(left,lerpf(rest,along*stride,walk_amt),lift*walk_amt,pitch*walk_amt,0.05)


func _animate(delta: float, spd: float) -> void:
	var speed := clampf(spd,0.0,10.5)
	var run := smoothstep(6.0,9.5,speed)
	_pace = lerpf(_pace,run,1.0-exp(-15.0*delta))
	walk_amt = move_toward(walk_amt,clampf(speed/3.5,0.0,1.0),delta*8.0)
	var rate := 1.1+0.17*speed
	var contact := lerpf(0.49,0.33,smoothstep(1.0,6.0,speed))-0.073*run
	_stride = lerpf(_stride,minf(0.425,speed*contact/(2.0*rate)),1.0-exp(-24.0*delta))
	walk_t = fposmod(walk_t+delta*rate*walk_amt,1.0)
	var cycle := TAU*(walk_t-contact*0.5)
	var sway := sin(cycle)*walk_amt
	var breath := sin(_t*2.6)*(1.0-walk_amt)
	var bob := (1.0-cos(2.0*cycle)) * 0.5
	pivot.position.y = 0.0
	motion.position = Vector3(-0.024*cos(cycle)*walk_amt,-0.018-walk_amt*(0.078+0.025*_pace-bob*(0.054+0.046*_pace)),0)
	motion.rotation = Vector3.ZERO
	_step_leg(true,walk_t,_stride,contact,_pace)
	_step_leg(false,fposmod(walk_t+0.5,1.0),_stride,contact,_pace)
	body.rotation = Vector3(-0.045-walk_amt*(0.14+0.21*_pace),0.06*sway,0.035*sway)
	chest.position.y = 0.12+0.008*breath
	chest.rotation = Vector3(0.035,0.17*sway-0.10*(1.0-walk_amt),-0.042*sway)
	head.rotation = Vector3(-body.rotation.x*0.75-0.036+0.025*breath,-chest.rotation.y*0.8,0.0)
	sh_l.rotation = Vector3(0.03+sway*(0.52+0.33*_pace),0,-0.14)
	sh_r.rotation = Vector3(0.12-sway*(0.27+0.11*_pace),0,0.18)
	el_l.rotation = Vector3(0.24+walk_amt*(0.54+0.49*_pace)+0.15*sway,0,0)
	el_r.rotation = Vector3(0.43+walk_amt*0.26-0.12*sway,0,0)
	_cloth_clock = fposmod(_cloth_clock+delta*(3.7+speed*0.69),TAU)
	_dash_blend = move_toward(_dash_blend,1.0 if dash_t>0.0 else 0.0,delta*(30.0 if dash_t>0.0 else 8.0))
	var lift := 0.16+walk_amt*(0.44+0.21*_pace)+_dash_blend*0.46
	_cloth = lerpf(_cloth,lift,1.0-exp(-13.0*delta))
	_hem_angle = lerpf(_hem_angle,_cloth,1.0-exp(-7.0*delta))
	cape.rotation = Vector3(-_cloth+0.037*sin(_cloth_clock),-0.11*sway,0.04*sway)
	hem.rotation = Vector3((_cloth-_hem_angle)*0.7+sin(_cloth_clock-0.9)*(0.046+0.12*walk_amt),0,-0.09*sway)


## Tepkili hareket: yeni yön mevcut hızla ters düşüyorsa hız o eksende anında kesilir,
## böylece sağdan sola geçişte "kayma" olmaz; karakter tuşa basıldığı an döner.
func _steer(v: Vector3, target: Vector3, delta: float) -> Vector3:
	var flat := Vector3(v.x, 0.0, v.z)
	if target.length() < 0.01:
		return flat.move_toward(Vector3.ZERO, BRAKE * delta)
	var dir := target.normalized()
	var along := flat.dot(dir)
	if along < 0.0:
		flat -= dir * along   # ters yöndeki bileşeni sıfırla
	var side := flat - dir * flat.dot(dir)
	flat -= side * minf(18.0 * delta, 1.0)   # yan kaymayı hızla sönümle
	return flat.move_toward(target, ACCEL * delta)
