extends "res://scripts/combat_hud_base.gd"

const DARK := Color("090e26")
const LIGHT := Color("fff5dc")
const KEYS_MOUSE := ["Q","E","R","RMB","SPACE","Shift"]
const KEYS_PAD := ["LB","RB","RT","Y","A","B"]
const Fin = preload("res://scripts/finisher.gd")
var _fin_on := false   # a kneeling foe is in reach: the heavy key becomes the finisher
const ACTIONS := ["HEAVY ATTACK","DASH","PARRY"]
const KINDS := ["heavy","dash","parry"]
var _body: Font = ThemeDB.fallback_font
var _name_cache := {}

func _width(s: String, fs: int) -> float:
    return _body.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x

func _fit_name(s: String, width: int) -> Array:
    var key := s + "|" + str(width)
    if _name_cache.has(key):
        return _name_cache[key]
    for fs in range(23,11,-1):
        var lines := [s]
        var widest := _width(s,fs)
        for i in s.length():
            if s[i] != " ": continue
            var first := s.left(i)
            var second := s.substr(i+1)
            var w := maxf(_width(first,fs),_width(second,fs))
            if widest>width and w<widest:
                lines=[first,second]
                widest=w
        if widest<=width:
            _name_cache[key]=[lines,fs]
            return _name_cache[key]
    return [[s],12]

func _centered(s: String, c: Vector2, fs: int, color: Color) -> void:
    var at := c+Vector2(-_width(s,fs)*0.5,(_body.get_ascent(fs)-_body.get_descent(fs))*0.5)
    _cv.draw_string(_body,at.round(),s,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,color)

func _draw_slots() -> void:
    var pad: bool = GameData.input_mode=="pad"
    var keys := KEYS_PAD if pad else KEYS_MOUSE
    # From the third chamber on the names are known: keep icons, keys and timers only.
    var compact: bool = room >= 3 and not tutorial_mode and not hub_mode
    var tall := 92.0 if compact else 152.0
    var pitch := minf(190.0 if compact else 210.0, floorf((size.x-64.0)/6.0))
    var top := size.y-16.0-tall
    var left := size.x*0.5-3*pitch
    var bar := Rect2(left,top,pitch*6,tall)
    _cv.draw_rect(bar,Color(DARK,0.94))
    _cv.draw_rect(bar,Color(UI.GOLD,0.65),false,2.0)
    _fin_on = hero.state!="finish" and Fin.target(hero)!=null
    for i in 6:
        var x := left+pitch*(i+0.5)
        var slot := Rect2(left+pitch*i,top,pitch,tall)
        if i>0:
            var edge := Vector2(slot.position.x,top+15)
            _cv.draw_line(edge,edge+Vector2(0,tall-30.0),Color(UI.GOLD,0.62 if i==3 else 0.23),2)
        var label: String
        var icon: String
        var fraction: float
        var wait := 0.0
        if i<3:
            var skill: Dictionary = hero.kit.skills[i]
            label=tr(String(skill.name))
            icon=String(skill.type)
            wait=hero.skill_cd[i]
            fraction=hero.skill_cd[i]/maxf(hero.SKILL_CD[i],0.01)
        else:
            label=tr(ACTIONS[i-3])
            if i==5 and GameData.lang=="tr": label="SAVUŞTURMA"
            icon=KINDS[i-3]
            if i==3 and _fin_on:
                label=tr("FINISHER")
            match i:
                3: fraction=0.0 if _fin_on else (hero.heavy_cd/hero.heavy_cd_max if hero.heavy_cd_max>0.0 else 0.0)
                4: fraction=hero.dash_cd/maxf(hero.dash_cd_full,0.01)
                5: fraction=hero._parry_cd/hero.PARRY_COOLDOWN
        fraction=clampf(fraction,0.0,1.0)
        var ready_now := fraction<=0.0
        if i==3 and _fin_on:
            _cv.draw_rect(slot.grow(-4),Color(Fin.Poise.LINE,0.16+0.10*sin(_t*9.0)))
            _cv.draw_rect(slot.grow(-4),Color(Fin.Poise.LINE,0.9),false,2)
        var ink := UI.GOLD if ready_now else Color("a4acc7")
        if tut_slots.has(i):
            var pulse := 0.5+0.5*sin(_t*6.0)
            _cv.draw_rect(slot.grow(-2),Color(UI.GOLD,0.1+0.1*pulse))
            _cv.draw_rect(slot.grow(-3),Color(UI.GOLD,0.65+0.35*pulse),false,3)
        var key: String = keys[i] if pad or i==5 else tr(keys[i])
        var key_size := 24
        while _width(key,key_size)>pitch-116 and key_size>14: key_size-=1
        var kw := maxf(54,_width(key,key_size)+18)
        var c := Vector2(x-kw/2-8,top+48)
        var kc := Vector2(x+40,top+48)
        _cv.draw_circle(c,34,Color("111938"),true,-1,true)
        if wait>=1.0:
            _centered(str(ceili(wait)),c,30,LIGHT)
        else:
            _icon(icon,c,19,ink)
        _cv.draw_arc(c,34,0,TAU,64,Color(ink,0.22),2.5,true)
        if fraction<1.0:
            _cv.draw_arc(c,34,-PI/2,-PI/2+TAU*(1.0-fraction),64,UI.GOLD,3,true)
        if i==4 and hero.dash_max>1:
            for k in hero.dash_max:
                var dot:=c+Vector2((k-(hero.dash_max-1)*0.5)*13,24)
                _cv.draw_circle(dot,4,UI.GOLD if k<hero.dash_charges else DARK,true,-1,true)
                _cv.draw_circle(dot,4,UI.GOLD,false,1,true)
        var badge:=Rect2(kc-Vector2(kw/2,20),Vector2(kw,40))
        _cv.draw_rect(badge,Color("1c294b"))
        _cv.draw_rect(badge,Color(ink,0.83),false,1.6)
        _centered(key,kc,key_size,LIGHT)
        if compact:
            continue
        var fit:=_fit_name(label,int(pitch-14))
        var lines: Array=fit[0]
        for j in lines.size():
            _centered(lines[j],Vector2(x,top+116+(j-(lines.size()-1)*0.5)*27),fit[1],LIGHT if ready_now else Color("b8c3df"))

# Red edge on damage: a soft shader below every panel, so the interface keeps
# its own colours. The side the blow came from is a little stronger.
var _edge: ColorRect = null
var _edge_side := Vector2.ZERO
var _hp_seen := -1.0

func hurt_flash() -> void:
    super.hurt_flash()
    _edge_side = Vector2.ZERO
    var cam := get_viewport().get_camera_3d()
    var dir = hero.get("last_hit_dir") if is_instance_valid(hero) else null
    if cam != null and dir is Vector3:
        var b := cam.global_transform.basis
        var ahead := Vector3(b.z.x,0.0,b.z.z).normalized()
        _edge_side = Vector2(-dir.dot(b.x),-dir.dot(ahead)).limit_length(1.0)

func _process(delta: float) -> void:
    super._process(delta)
    if _edge == null:
        _edge = ColorRect.new()
        _edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
        _edge.show_behind_parent = true
        var mat := ShaderMaterial.new()
        mat.shader = preload("res://shaders/hurt_edge.gdshader")
        _edge.material = mat
        add_child(_edge)
        move_child(_edge,0)
    _edge.visible = _hurt > 0.0 and not hub_mode
    if _edge.visible:
        _edge.position = Vector2.ZERO
        _edge.size = size
        _edge.material.set_shader_parameter("power",0.62*_hurt)
        _edge.material.set_shader_parameter("side",_edge_side)

# The base HUD paints the introductory strip before its text. Suppress
# both while a door prompt occupies that area, without changing game time.
func _draw() -> void:
    var clock_before := _t
    if (room > 1 or not prompt.is_empty()) and _t < 15.0:
        _t += TAU*3.0
    super._draw()
    _t = clock_before

func _draw_low(layer: CanvasItem) -> void:
    var clock_before := _t
    if (room > 1 or not prompt.is_empty()) and _t < 15.0:
        _t += TAU*3.0
    super._draw_low(layer)
    _t = clock_before

func _text_keys(s: String, pos: Vector2, fsize: int, col: Color, keys: Array) -> void:
    if fsize!=16:
        super._text_keys(s,pos,fsize,col,keys)
        return
    if not prompt.is_empty(): return
    if GameData.lang=="tr":
        s=s.replace("parry","savuştur").replace("altın uyarılar","çift altın çizgi").replace("kızıl uyarılar","kızıl alan")
    else:
        s=s.replace("gold warnings","double gold line").replace("red warnings","red area")
    var fs:=22
    while _width(s,fs)>size.x-80 and fs>14: fs-=1
    var w:=_width(s,fs)+42
    var c:=Vector2(pos.x,size.y-202)
    _cv.draw_rect(Rect2(c-Vector2(w/2,22),Vector2(w,44)),Color(DARK,col.a))
    _centered(s,c,fs,Color(LIGHT,minf(1.0,col.a/0.85)))

func _text(s: String, pos: Vector2, fsize: int, col: Color, center:=true, f: Font=null, key_name:=false) -> void:
    if not key_name and f==null and center and fsize==18 and " / " in s and (pos.y==59 or pos.y==115):
        super._text(s,pos,21,LIGHT,true,_body)
        return
    if not key_name and f==null and fsize<=20 and not tutorial_mode:
        if not center and pos.x==40 and pos.y>=96 and pos.y<=260:
            var fs:=21
            if s==tr("Your element: none (take planet blessings)"):
                s="Element yok · Lütuf al" if GameData.lang=="tr" else "No element · Take a blessing"
            while _width(s,fs)>380 and fs>14: fs-=1
            super._text(s,pos,fs,Color(col,maxf(0.92,col.a)),false,_body)
            return
        if fsize==16 and not center and pos.x>size.x*0.65 and pos.y==86:
            var w:=_width(s,20)
            _cv.draw_rect(Rect2(size.x-52-w,pos.y-23,w+24,30),Color(DARK,0.96))
            super._text(s,Vector2(size.x-40,pos.y)-Vector2(w,0),20,col,false,_body)
            return
        if center and (s==tr("REWARD") or (pos.y==74 and pos.x==size.x*0.5)):
            super._text(s,pos,20,LIGHT,true,_body)
            return
    super._text(s,pos,fsize,col,center,f,key_name)
