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
    if GameData.is_mobile() or not GameData.gfx_outline():
        return
    var edge := ShaderMaterial.new()
    edge.shader = preload("res://shaders/outline.gdshader")
    edge.set_shader_parameter("line_col", Color("ffbfff") if second else Color("8ee6ff"))
    edge.set_shader_parameter("width", 1.3)
    edge.render_priority = -1
    m_navy.next_pass = edge
    m_navy2.next_pass = edge

# Bind the grip visually, keeping the original weapon angle and attack logic.
func _process(delta: float) -> void:
    super._process(delta)
    if is_instance_valid(sword):
        sword.global_position = el_r.to_global(Vector3(0.0,-0.317,-0.02))
