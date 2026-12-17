extends "res://scripts/menu_base.gd"

const SIGN_KEYS := ["ARIES","TAURUS","GEMINI","CANCER","LEO","VIRGO","LIBRA","SCORPIO","SAGITTARIUS","CAPRICORN","AQUARIUS","PISCES"]
var _sky_line: Label
var _tagline: Label
var _spacer: Control

func _build_ui() -> void:
    super._build_ui()
    var column := main_box.get_parent()
    for child in column.get_children():
        if child is Label and child != _title:
            _tagline = child
    _spacer = column.get_child(main_box.get_index()-1)
    for child in column.get_parent().get_children():
        if child is Label and child.anchor_left == 0.0 and child.anchor_top == 1.0:
            _sky_line = child
            break
    if is_instance_valid(_sky_line):
        _sky_line.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
        _sky_line.add_theme_font_size_override("font_size", 20)
        _sky_line.add_theme_constant_override("outline_size", 4)
        _sky_line.add_theme_color_override("font_outline_color", UI.DEEP)
        _sky_line.offset_top = -66
        _sky_line.offset_bottom = -30
    settings_panel.visibility_changed.connect(_update_layout)
    slots_box.visibility_changed.connect(_update_layout)
    _update_layout()
    _refresh_menu_language()

func _update_layout() -> void:
    main_box.get_parent().visible = not settings_panel.visible
    if is_instance_valid(_sky_line):
        _sky_line.visible = not settings_panel.visible
    if is_instance_valid(_tagline):
        _tagline.visible = not slots_box.visible
    if is_instance_valid(_spacer):
        _spacer.visible = not slots_box.visible

func _notification(what: int) -> void:
    if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
        _refresh_menu_language.call_deferred()

func _refresh_menu_language() -> void:
    if not is_inside_tree():
        return
    if is_instance_valid(_sky_line):
        _sky_line.text = tr("THE SUN IS IN %s") % tr(SIGN_KEYS[_sun_sign]) + "    ·    " + tr("MOON: %s") % tr(_moon_phase_today())
    for f in flags:
        f.selected = f.code == GameData.lang
    if slots_box.visible:
        _del_armed = 0
        _build_slots()
    for pick in settings_panel.find_children("*","OptionButton",true,false):
        if pick.item_count == 3:
            for i in 3:
                pick.set_item_text(i, tr(["Low","Medium","High"][i]))
        elif pick.item_count == 6:
            pick.set_item_text(0, tr("Unlimited"))
    for label in settings_panel.find_children("*","Label",true,false):
        if label.text in ["(next room)", "(sonraki odada)"]:
            label.text = "(next room)"
    if settings_panel.visible:
        for flag in settings_panel._flags:
            flag.selected = flag.code == GameData.lang
        settings_panel._reset_armed = false
        settings_panel._reset_btn.text = "RESET PROGRESS"
