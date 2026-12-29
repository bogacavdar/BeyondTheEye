extends "res://scripts/hero_base.gd"

var victory_safe := false
var last_hit_dir := Vector3.ZERO   # the interface leans its red edge towards the attacker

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
    last_hit_dir = from_dir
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
    xray.set_shader_parameter("strength", 0.9)
    xray.render_priority = 6
    m_navy.next_pass = xray
    m_navy2.next_pass = xray
    _xray = xray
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
    _arrow = Label3D.new()
    _arrow.name = "HeroArrow"
    _arrow.text = "▼"
    _arrow.font = load("res://scripts/ui_style.gd").symbol_font()
    _arrow.font_size = 64
    _arrow.pixel_size = 0.007
    _arrow.outline_size = 18
    _arrow.outline_modulate = Color(0.01, 0.03, 0.08, 1.0)
    _arrow.modulate = tint
    _arrow.billboard = BaseMaterial3D.BILLBOARD_ENABLED
    _arrow.no_depth_test = true
    _arrow.render_priority = 8
    _arrow.outline_render_priority = 7
    _arrow.position = Vector3(0.0, 2.35, 0.0)
    _arrow.visible = false
    add_child(_arrow)

# The arrow shows only while a large foe stands between the camera and the hero.
var _arrow: Label3D
var _cover := 0.0

func _tick_arrow(delta: float) -> void:
    if not is_instance_valid(_arrow):
        return
    var covered := false
    var cam := get_viewport().get_camera_3d()
    if cam != null and not dead:
        var from := cam.global_position
        var to := global_position + Vector3(0.0, 0.9, 0.0) - from
        var far := to.length()
        var dir := to / maxf(far, 0.01)
        for foe in get_tree().get_nodes_in_group("enemies"):
            if not is_instance_valid(foe) or foe.get("dead") == true:
                continue
            var wide := float(foe.radius) if foe.get("radius") != null else 0.5
            if wide < 0.6:
                continue
            var rel: Vector3 = foe.global_position + Vector3(0.0, wide * 1.3, 0.0) - from
            var along := rel.dot(dir)
            if along < far - 0.5 and (rel - dir * along).length() < wide * 1.15:
                covered = true
                break
    _cover = move_toward(_cover, 1.0 if covered else 0.0, delta * 6.0)
    _arrow.visible = _cover > 0.05
    _arrow.modulate.a = _cover
    _arrow.outline_modulate.a = _cover

# The weapon joins the silhouette: it shows where the hidden hero is striking.
var _xray: ShaderMaterial
var _xray_on = null

func _weapon_xray() -> void:
    if _xray == null or not is_instance_valid(sword) or _xray_on == sword:
        return
    _xray_on = sword
    for part in sword.find_children("*", "MeshInstance3D", true, false):
        if part.material_overlay == null and not part.transparency > 0.0:
            part.material_overlay = _xray

# Bind the grip visually, keeping the original weapon angle and attack logic.
func _process(delta: float) -> void:
    super._process(delta)
    _tick_arrow(delta)
    _weapon_xray()
    if is_instance_valid(sword):
        sword.global_position = el_r.to_global(Vector3(0.0,-0.317,-0.02))
