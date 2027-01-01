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
    _log_end("gecti")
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
    _hold_minions(delta)
    _tend_poise()
    super._physics_process(delta)

# A hit lights the body up but keeps its own colours. This node runs after the
# heroes strike and before the foes draw: hit-stop slows time, so even a single
# full flash would hang on screen as a plain white body.
class FlashCap extends Node:
    const CAP := 0.24
    var room

    func _physics_process(_delta: float) -> void:
        for foe in get_tree().get_nodes_in_group("enemies"):
            _limit(foe)
        if is_instance_valid(room.boss):
            _limit(room.boss)

    func _limit(foe) -> void:
        if "_flash" in foe and foe._flash > CAP:
            foe._flash = CAP

func _add_flash_cap() -> void:
    var cap := FlashCap.new()
    cap.room = self
    add_child(cap)
    var at: int = hero.get_index()
    if is_instance_valid(hero2):
        at = maxi(at, hero2.get_index())
    move_child(cap, at + 1)

# ROOM LOG: one line per finished chamber in user://oda_kaydi.jsonl. It stays on
# the player's computer; testers may send it by hand.
const LOG_PATH := "user://oda_kaydi.jsonl"
const LOG_MAX := 1000000
var _log := {"hasar": 0, "savusturma": 0, "kacis": 0, "kusursuz": 0, "diz": 0, "bitirici": 0, "yuklenen": 0, "dizi": 0}
var _log_t0 := 0
var _log_hp := 0.0
var _logged := false

func _log_start() -> void:
    if not is_instance_valid(hero):
        return
    _log_t0 = Time.get_ticks_msec()
    _log_hp = hero.hp
    _strings0 = Rhythm.count
    hero.hurt.connect(func(): _log["hasar"] += 1)
    hero.parried.connect(func(): _log["savusturma"] += 1)
    hero.dodged.connect(func(_p): _log["kacis"] += 1)
    hero.finished.connect(func(_foe): _log["bitirici"] += 1)
    hero.charged.connect(func(): _log["yuklenen"] += 1)
    hero.perfect_dodge.connect(func(): _log["kusursuz"] += 1)

func _log_end(result: String) -> void:
    if _logged or is_rest or is_hidden or not is_instance_valid(hero):
        return
    _logged = true
    var row := {"bolge": zone, "oda": local_i + 1, "sonuc": result, "silah": GameData.chosen_weapon,
        "sn": snappedf((Time.get_ticks_msec() - _log_t0) / 1000.0, 0.1), "can_giris": roundi(_log_hp), "can_cikis": roundi(hero.hp)}
    row.merge(_log)
    var old := FileAccess.file_exists(LOG_PATH)
    var file := FileAccess.open(LOG_PATH, FileAccess.READ_WRITE if old else FileAccess.WRITE)
    if file == null or file.get_length() > LOG_MAX:
        return
    file.seek_end()
    file.store_line(JSON.stringify(row))

func _on_cleared() -> void:
    _log_end("gecti")
    super._on_cleared()

func _on_hero_died() -> void:
    _log_end("oldu")
    super._on_hero_died()

# While a boss teaches its own mechanic, summons finish the current attack but
# do not start another one.
const MECHANIC_HOLD := 4.0
var _mechanic_t := 0.0

func _on_boss_hint(_title: String, _line: String) -> void:
    _mechanic_t = MECHANIC_HOLD

func _hold_minions(delta: float) -> void:
    if not is_boss or victory or not is_instance_valid(boss):
        return
    if boss.has_signal("hint") and not boss.hint.is_connected(_on_boss_hint):
        boss.hint.connect(_on_boss_hint)
    _mechanic_t = maxf(_mechanic_t - delta, 0.0)
    if _mechanic_t <= 0.0:
        for effect in get_children():
            if (effect is LeoScript.Zenith or effect is CancerScript.Flood
                or effect is CancerScript.Whirlpool or effect is TaurusScript.Stampede):
                _mechanic_t = 0.05
                break
    if _mechanic_t <= 0.0:
        return
    for foe in get_tree().get_nodes_in_group("enemies"):
        if foe != boss and foe is EnemyScript and is_ancestor_of(foe):
            _hold_attack(foe)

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
    _add_flash_cap()
    _log_start()


# BALANCE: large foes carry a thin pale line; an empty line brings them to their knees.
const Poise = preload("res://scripts/poise.gd")

func _tend_poise() -> void:
    var main = boss if is_instance_valid(boss) else (hud.boss if hud != null and is_instance_valid(hud.boss) else null)
    var kneels := 0
    for foe in get_tree().get_nodes_in_group("enemies"):
        if not is_ancestor_of(foe):
            continue
        Poise.attach(foe, main)
        var p = foe.get_node_or_null("Poise")
        if p == null:
            continue
        kneels += p.breaks
        if p.kneeling and not bool(GameData.hints.get("finisher", false)):
            GameData.mark_hint("finisher")
            hud.show_hint("FINISHER", "The foe is on its knees. Step close and use your heavy attack for a finishing blow.", Poise.LINE, 7.0)
        if p.value < p.maxv * 0.8 and not bool(GameData.hints.get("poise", false)):
            GameData.mark_hint("poise")
            hud.show_hint("BALANCE", "Heavy attacks, parries and counters drain the pale line. Empty it and the foe kneels: double damage.", Poise.LINE, 7.0)
    if kneels > _kneels_live:
        _log["diz"] += kneels - _kneels_live
    _kneels_live = kneels
    _log["dizi"] = Rhythm.count - _strings0
    if _log["dizi"] > 0 and not bool(GameData.hints.get("rhythm", false)):
        GameData.mark_hint("rhythm")
        hud.show_hint("MIXED STRING", "Some foes chain gold and crimson blows. Parry gold to break the string, or outlast it: the foe is left winded and open.", Poise.LINE, 8.0)
    if hero.heavies >= 4 and not bool(GameData.hints.get("charge", false)) and bool(GameData.hints.get("poise", false)) and String(hero.evo) != "evo_noon":
        GameData.mark_hint("charge")
        hud.show_hint("CHARGED BLOW", "Hold your heavy attack and let go the moment the weapon turns white: double damage, double balance.", Poise.LINE, 8.0)

var _kneels_live := 0
const Rhythm = preload("res://scripts/rhythm.gd")
var _strings0 := 0
