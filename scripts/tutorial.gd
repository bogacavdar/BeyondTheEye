extends "res://scripts/tutorial_base.gd"

# Scale the normal window, keeping the player's existing modifiers.
const LESSON_WINDOWS := [2.0, 1.5, 1.0]

func _begin(n: int) -> void:
    super._begin(n)
    if n == 6:
        hero.parry_mult = LESSON_WINDOWS[0]
    elif n > 6:
        hero.parry_mult = 1.0

# Two missed red attacks bring the help forward and slow the next warning.
var _missed := 0

func _on_attack_done(parryable: bool, e) -> void:
    var before: int = dodges
    super._on_attack_done(parryable, e)
    if step != 4 or nice_t >= 0.0 or parryable or not is_instance_valid(e):
        return
    if dodges > before:
        _missed = 0
        e.windup_mult = 1.8
        return
    _missed += 1
    if _missed >= 2:
        idle_t = maxf(idle_t, IDLE_HINT + 0.1)
        e.windup_mult = 2.6

func _on_parried() -> void:
    var previous: int = parries
    super._on_parried()
    if step == 6 and parries > previous:
        hero.parry_mult = LESSON_WINDOWS[mini(parries, 2)]
        fb_t = 0.0

func _t(s: String) -> String:
    if step == 4 and s == STEPS[4]["text"]:
        return "Kızıl saldırı karşılanmaz. Alan dolmak üzereyken atıl!" if GameData.lang=="tr" else "Red attacks can't be blocked. Dash just before the area fills!"
    if step == 4 and s == "Dash as the red warning fills":
        return ("Kızıl alan dolarken bas: %s" if GameData.lang=="tr" else "Press as the red area fills: %s") % _key("dash")
    if step != 6:
        return super._t(s)
    var turkish: bool = GameData.lang == "tr"
    if s == "PARRY":
        return "SAVUŞTURMA" if turkish else "PARRY"
    if s == STEPS[6]["text"]:
        match parries:
            0:
                return "Çift altın çizgide savuştur. İlk başarıya dek süren iki kat." if turkish else "Parry at the double gold line. Start with twice the usual time."
            1:
                return "Şimdi süren daha kısa. Darbeye biraz daha yakın bas." if turkish else "The window is shorter now. Press a little closer to impact."
            2:
                return "Savaşta da süren bu kadar. Darbeden hemen önce bas." if turkish else "This is the normal timing. Press just before impact."
            _:
                return "Üç kez savuşturdun. Şimdi düşmanı yen." if turkish else "Three parries complete. Now defeat the enemy."
    if s == "Parried! It's stunned — strike now" and parries < 3:
        return "Başarılı! Sıradaki altın uyarıyı bekle." if turkish else "Success! Wait for the next gold warning."
    return super._t(s)

func _ready() -> void:
    add_child((preload("res://scripts/cues_legacy.gd") if GameData.legacy_cues else preload("res://scripts/cues.gd")).new())
    super._ready()
    get_tree().root.child_entered_tree.connect(_lesson_notice)

# Achievement popups animate vertically on a separate canvas.
func _lesson_notice(node: Node) -> void:
    if step == 6 and node is CanvasLayer and node.layer == 90:
        _place_notice.call_deferred(node)

func _place_notice(layer) -> void:
    if not is_instance_valid(layer) or not is_inside_tree() or layer.get_child_count() != 1:
        return
    var panel = layer.get_child(0)
    if not panel is PanelContainer:
        return
    var width := get_viewport().get_visible_rect().size.x
    var space := width * 0.5 - 552.0
    var factor := minf(1.0, space / maxf(520.0, panel.get_combined_minimum_size().x))
    if factor >= 0.65:
        panel.scale = Vector2.ONE * factor
        panel.position.x = width * 0.5 + 536.0
        layer.offset.y = 48.0
    else:
        layer.offset.y = 310.0
