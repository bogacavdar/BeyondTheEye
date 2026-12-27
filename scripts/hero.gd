extends "res://scripts/hero_base.gd"

var victory_safe := false

func finish_combat() -> void:
    victory_safe = true
    _pull_t = 0.0
    _slow_t = 0.0
    _poison_t = 0.0
    _poison_acc = 0.0
    _poison_dps = 0.0

func take_damage(amount: float, from_dir: Vector3, parryable := true) -> String:
    if victory_safe:
        return "miss"
    return super.take_damage(amount, from_dir, parryable)

func apply_poison(dps: float, dur: float) -> void:
    if not victory_safe:
        super.apply_poison(dps, dur)

# Block late crowd control, including deferred echoes.
func apply_pull(target: Vector3, strength: float, dur: float) -> void:
    if not victory_safe:
        super.apply_pull(target, strength, dur)

func apply_slow(mult: float, dur: float) -> void:
    if not victory_safe:
        super.apply_slow(mult, dur)


# These clothing materials belong to this hero. Never edit the shared Toon pass.
func _ready() -> void:
    super._ready()
    var second := pid == 1
    if second:
        m_navy.emission = Color("884d9c")
        m_navy2.emission = Color("326778")
        m_navy.emission_energy_multiplier = 0.85
        m_navy2.emission_energy_multiplier = 0.85
    _visibility(second)
    if GameData.is_mobile() or not GameData.gfx_outline():
        return
    var edge := ShaderMaterial.new()
    edge.shader = preload("res://shaders/outline.gdshader")
    edge.set_shader_parameter("line_col", Color("ffbfff") if second else Color("8ee6ff"))
    edge.set_shader_parameter("width", 1.3)
    edge.render_priority = -1
    edge.next_pass = m_navy.next_pass
    m_navy.next_pass = edge
    m_navy2.next_pass = edge

# Behind a large foe the clothes show as a flat silhouette; a thin ring on the
# ground marks the feet. Neither is drawn above attack warnings.
func _visibility(second: bool) -> void:
    var tint := Color("ffa6ff") if second else Color("59e6ff")
    var xray := ShaderMaterial.new()
    xray.shader = preload("res://shaders/hero_xray.gdshader")
    xray.set_shader_parameter("col", tint)
    m_navy.next_pass = xray
    m_navy2.next_pass = xray
    var ring := MeshInstance3D.new()
    ring.name = "FootRing"
    var torus := TorusMesh.new()
    torus.inner_radius = 0.56
    torus.outer_radius = 0.63
    torus.rings = 40
    torus.ring_segments = 3
    ring.mesh = torus
    var mat := StandardMaterial3D.new()
    mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    mat.no_depth_test = true
    mat.render_priority = -2
    mat.albedo_color = Color(tint, 0.75)
    ring.material_override = mat
    ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    ring.scale = Vector3(1.0, 0.05, 1.0)
    ring.position = Vector3(0.0, 0.05, 0.0)
    add_child(ring)

# Bind the grip visually, keeping the original weapon angle and attack logic.
func _process(delta: float) -> void:
    super._process(delta)
    if is_instance_valid(sword):
        sword.global_position = el_r.to_global(Vector3(0.0,-0.317,-0.02))
