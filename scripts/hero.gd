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
    m_navy.emission_enabled = true
    m_navy.emission = Color("884d9c") if second else Color("305493")
    m_navy2.emission_enabled = true
    m_navy2.emission = Color("326778") if second else Color("253e79")
    if m_navy.next_pass == null:
        return # Respect the outline setting.
    var edge := ShaderMaterial.new()
    edge.shader = Shader.new()
    edge.shader.code = """
shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled, fog_disabled;
uniform vec3 tint : source_color;
void vertex() {
    // Flat cape panels need joined corners, unlike the rounded hood.
    vec3 along = abs(NORMAL.z) > 0.999 && abs(VERTEX.z) < 0.015
        ? vec3(sign(VERTEX.xy), NORMAL.z * 0.2) : NORMAL;
    VERTEX += along * 0.036;
}
void fragment() { ALBEDO = tint; }
"""
    edge.set_shader_parameter("tint", Color("ffbfff") if second else Color("8ee6ff"))
    edge.render_priority = -1
    m_navy.next_pass = edge
    m_navy2.next_pass = edge
