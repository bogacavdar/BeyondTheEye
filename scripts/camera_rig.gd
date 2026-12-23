extends Camera3D

const GameData = preload("res://scripts/game_data.gd")
## İzometrik takip kamerası: yumuşak takip, nişan yönüne hafif kayma, sarsıntı.

var target: Node3D = null
var offset := Vector3(11.0, 17.0, 11.0)
var follow_speed := 7.0
var look_ahead := Vector3.ZERO
var trauma := 0.0
var shake_power := 0.5
var _snapped := false


func _ready() -> void:
	fov = 38.0
	far = 200.0
	current = true
	basis = Basis.looking_at(-offset.normalized(), Vector3.UP)


func add_trauma(amount: float) -> void:
	trauma = minf(trauma + amount, 1.0)


## Yönlü sarsıntı: aynı güç, ama titreşimin bir kısmı darbe yönünde tek bir itme olarak gelir
var _kick := Vector2.ZERO
var _kick_v := Vector2.ZERO
func add_trauma_dir(amount: float, dir: Vector3) -> void:
	add_trauma(amount * 0.7)
	var sx := dir.dot(global_basis.x)
	var sy := dir.dot(global_basis.y) - dir.dot(global_basis.z) * 0.5
	var v := Vector2(sx, sy)
	if v.length() > 0.01:
		_kick_v += v.normalized() * amount * shake_power * 6.0


func _process(delta: float) -> void:
	if target == null or not is_instance_valid(target):
		return
	var desired := target.global_position + offset + look_ahead
	if not _snapped:
		global_position = desired
		_snapped = true
	else:
		global_position = global_position.lerp(desired, 1.0 - exp(-follow_speed * delta))

	trauma = maxf(trauma - delta * 2.5, 0.0)
	var s := trauma * trauma * shake_power * GameData.shake_mult
	# itme: yay (sönümlü), ayardaki güçle ölçeklenir
	_kick_v += (-_kick * 220.0 - _kick_v * 22.0) * delta
	_kick += _kick_v * delta
	var km := minf(GameData.shake_mult, 1.5)
	h_offset = randf_range(-1.0, 1.0) * s + _kick.x * km
	v_offset = randf_range(-1.0, 1.0) * s + _kick.y * km
