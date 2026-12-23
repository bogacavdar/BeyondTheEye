extends "res://scripts/room_base.gd"

func _on_boss_killed(_b) -> void:
    if victory or ended:
        return
    for player in [hero, hero2]:
        if is_instance_valid(player):
            player.finish_combat()
    child_entered_tree.connect(_cancel_hostile_effect)
    for effect in get_children():
        _cancel_hostile_effect(effect)
    super._on_boss_killed(_b)

func _spawn_enemy(pos: Vector3, kind: String) -> void:
    if victory:
        pending = maxi(0, pending - 1)
        return
    super._spawn_enemy(pos, kind)

func _on_summon(kinds: Array) -> void:
    if not victory:
        super._on_summon(kinds)

# Only remove hostile effects. Dust, the boss death animation and exits stay active.
func _cancel_hostile_effect(effect: Node) -> void:
    if effect.is_queued_for_deletion():
        return
    if (effect.is_in_group("enemy_shot") or effect is SkyEcho
        or effect is HZ.Blast or effect is HZ.Line or effect is HZ.Pool
        or effect is HZ.Shot or effect is HZ.Spokes or effect is HZ.Gust
        or effect is EnemyScript.Bubble or effect is EnemyScript.SunBeam
        or effect is EnemyScript.TideWave or effect is EnemyScript.Fissure
        or effect is EnemyScript.ThornPatch or effect is EnemyScript.EmberBurst
        or effect is AriesScript.FireRing or effect is AriesScript.FireRain
        or effect is CancerScript.Flood or effect is CancerScript.Whirlpool
        or effect is LeoScript.Zenith or effect is LeoScript.Corona
        or effect is TaurusScript.QuakeRings or effect is TaurusScript.Beam
        or effect is TaurusScript.Stampede):
        effect.process_mode = Node.PROCESS_MODE_DISABLED
        effect.queue_free()


# Keep the original entrance animation, camera and player unlock timing.
# Block only the initial attack selection until the HUD and both players are ready.
const INTRO_REACTION_TIME := 0.35
var _waiting_for_intro := false

func _boss_intro() -> void:
    _waiting_for_intro = true
    super._boss_intro()

func _physics_process(delta: float) -> void:
    if _waiting_for_intro:
        if ended or victory or not is_instance_valid(boss):
            _waiting_for_intro = false
        else:
            if zone == "gemini":
                _hold_attack(boss.castor)
                _hold_attack(boss.pollux, 0.5) # Preserve the stagger between the twins.
            else:
                _hold_attack(boss)
            if hud._card_t < 0.0 and not hero.frozen and (not is_instance_valid(hero2) or not hero2.frozen):
                _waiting_for_intro = false
    super._physics_process(delta)

func _hold_attack(actor, stagger := 0.0) -> void:
    if is_instance_valid(actor):
        actor._global_cd = maxf(actor._global_cd, INTRO_REACTION_TIME + stagger)


# The original victory sequence owns the rewards, timed messages and exits.
func _finale() -> void:
    # A shielded summon can survive the original victory hit. Retire only
    # remaining combatants in this arena, without a second kill or loot event.
    for foe in get_tree().get_nodes_in_group("enemies"):
        if is_ancestor_of(foe) and foe is EnemyScript and not foe.is_queued_for_deletion():
            foe.process_mode = Node.PROCESS_MODE_DISABLED
            foe.queue_free()
    var dial = preload("res://scripts/finale_dial.gd").new()
    dial.room = self
    hud.get_parent().add_child(dial)
    hud.get_parent().move_child(dial, hud.get_index()+1)
    hud.hide()

func _ready() -> void:
    add_child((preload("res://scripts/cues_legacy.gd") if GameData.legacy_cues else preload("res://scripts/cues.gd")).new())
    super._ready()
