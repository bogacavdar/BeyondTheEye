extends Control
const UI = preload("res://scripts/ui_style.gd")
const VoidMark = preload("res://scripts/void_mark.gd")
const GOLD = Color("f2ce82")
const IVORY = Color("fff1c6")
const INK = Color("080d27")
var room
var elapsed := 0.0
var count := 0
var last_title := ""
var reveal := 0.0
var heading: Label
var detail: Label
# Adım 17: kadranda on üç yer; Akrep (7) ile Yay'ın arasındaki sekizinci yer karanlık kalır, hiç yanmaz
const GAP := 8
const SLOTS := 13
const Story = preload("res://scripts/story.gd")

func _ready() -> void:
    mouse_filter = Control.MOUSE_FILTER_IGNORE
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    heading = UI.label("",52,GOLD,3)
    detail = UI.label("",29,IVORY,2)
    for label in [heading,detail]:
        label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
        label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
        label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        label.mouse_filter = Control.MOUSE_FILTER_IGNORE
        label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
        add_child(label)
    resized.connect(_layout)
    _layout()
    modulate.a = 0.0

func _layout() -> void:
    var x := size.x * 0.71
    var y := size.y * 0.55
    var width := size.x * 0.51
    heading.position = Vector2(x-width/2,y-152)
    heading.size = Vector2(width,134)
    detail.position = Vector2(x-width*0.43,y+20)
    detail.size = Vector2(width*0.86,100)

func _process(delta: float) -> void:
    if not room.doors.is_empty() or room.ended:
        room.hud._banner_t = 0.0
        room.hud.show()
        hide()
        queue_free()
        return
    elapsed += delta
    modulate.a = minf(1.0,elapsed*3.5)
    if last_title != room.hud._banner_a:
        last_title = room.hud._banner_a
        heading.text = tr(last_title)
        detail.text = room.hud._banner_b
        reveal = 0.0
    reveal = minf(1.0,reveal+delta*3.5)
    heading.modulate.a = reveal
    detail.modulate.a = reveal
    while count < 12 and elapsed >= count*0.25:
        Sfx.play("coin",-10.0,0.0,0,0.6+0.08*count)
        count += 1
    queue_redraw()

func _star(p: Vector2, r: float, color: Color) -> void:
    var points := PackedVector2Array()
    for k in 8:
        points.append(p+Vector2.from_angle(k*PI/4.0)*r*(1.0 if k%2==0 else 0.27))
    draw_colored_polygon(points,color)

func _draw() -> void:
    draw_rect(Rect2(Vector2.ZERO,size),Color(0.017,0.026,0.096,0.86))
    var c := size*Vector2(0.247,0.53)
    var r := minf(size.y*0.34,size.x*0.193)
    var center := size*Vector2(0.71,0.55)
    for j in 105:
        var p := Vector2(fmod(j*773.31,size.x),fmod(j*j*39.33,size.y))
        draw_circle(p,1.0+j%3*0.45,Color(IVORY,0.28+0.2*sin(elapsed*2+j)),true,-1,true)
    draw_circle(c,r,Color(INK,0.94),true,-1,true)
    for f in [1.0,0.978,0.69,0.665,0.38]:
        draw_arc(c,r*f,0,TAU,240,Color(GOLD,0.65 if f==1.0 else 0.37),2,true)
    for j in 120:
        var d := Vector2.from_angle(j*TAU/120)
        draw_line(c+d*r*0.977,c+d*r*(0.942 if j%5==0 else 0.964),Color(GOLD,0.62),1.6,true)
    var font := UI.symbol_font()
    var fs := int(r*0.178)
    var hw := PI/float(SLOTS)
    for j in 12:
        var sj: int = j if j < GAP else j+1
        var a := -PI/2+sj*TAU/SLOTS
        var d := Vector2.from_angle(a)
        var edge := Vector2.from_angle(a-hw)
        var k := clampf((elapsed-j*0.25)/0.32,0.0,1.0)
        var p := c+d*r*0.822
        draw_line(c+edge*r*0.69,c+edge*r*0.978,Color(GOLD,0.52),1.8,true)
        if j == 11 or sj+1 == GAP:
            var e2 := Vector2.from_angle(a+hw)
            draw_line(c+e2*r*0.69,c+e2*r*0.978,Color(GOLD,0.52),1.8,true)
        draw_arc(c,r*0.69,a-hw,a+hw,24,Color(GOLD,k),3.0,true)
        _star(c+d*r*0.61,5.0+4*k,Color(IVORY,0.24+0.76*k))
        var glyph := String.chr(0x2648+j)+"\uFE0E"
        var w := font.get_string_size(glyph,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x
        var baseline := (font.get_ascent(fs)-font.get_descent(fs))*0.5
        draw_string(font,p+Vector2(-w/2,baseline),glyph,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,Color(IVORY,0.18+k*0.82))
    # karanlık on üçüncü yer: yanmaz, sembolü yok
    var ga := -PI/2+GAP*TAU/SLOTS
    var gd := Vector2.from_angle(ga)
    var dark := PackedVector2Array()
    for q in 13:
        dark.append(c+Vector2.from_angle(ga-hw+2*hw*q/12.0)*r*0.975)
    for q in 13:
        dark.append(c+Vector2.from_angle(ga+hw-2*hw*q/12.0)*r*0.695)
    draw_colored_polygon(dark,Color(0.0,0.0,0.01,0.97))
    draw_arc(c,r*0.69,ga-hw,ga+hw,24,Color(0.3,0.3,0.36,0.5),1.5,true)
    # boş on üçüncü yer: ortak motif (açılış, Anılar, ad anı, gizli kapı ile aynı)
    VoidMark.draw(self,c+gd*r*0.835,r*0.105,1.0)
    var progress := clampf(elapsed/3.1,0.0,1.0)
    draw_arc(c,r*0.38,-PI/2,-PI/2+TAU*progress,160,GOLD,2.5,true)
    for j in 12:
        var a := j*TAU/12+elapsed*0.08
        draw_line(c+Vector2.from_angle(a)*r*0.22,c+Vector2.from_angle(a)*r*0.32,Color(GOLD,0.54),1.7,true)
    _star(c,r*(0.15+0.025*sin(elapsed*2)),IVORY)
    for side in [-1,1]:
        draw_line(center+Vector2(side*24,0),center+Vector2(side*size.x*0.155,0),Color(GOLD,0.75),2,true)
    _star(center,12,GOLD)
    _story_overlay()


## Adım 17: HUD bu sırada gizli; arınma sözü kadranın altında çizilir (ad anı kadrandan önce, HUD'da oynar)
func _story_overlay() -> void:
    var hud = room.hud
    var font := UI.story_font()
    if hud._pcard_t >= 0.0 and not hud._pcard.is_empty():
        var k := size.y/1080.0
        var pa := clampf(hud._pcard_t*2.0,0.0,1.0)*clampf((hud._pcard_dur-hud._pcard_t)*1.5,0.0,1.0)
        var lines: Array = hud._pcard["lines"]
        var wf: Array = hud._wrap_fit(lines,int(32*k+0.5),size.x*0.8,3,font)
        var fs := int(wf[0])
        var n := 0
        for rows in wf[1]:
            n += (rows as Array).size()
        var y := size.y*0.97-float(n-1)*(fs+10.0)
        draw_rect(Rect2(0,y-fs-70.0*k,size.x,size.y-(y-fs-70.0*k)),Color(0.01,0.015,0.05,0.8*pa))
        for rows in wf[1]:
            for row in rows:
                var w := font.get_string_size(String(row),HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x
                draw_string_outline(font,Vector2(size.x*0.5-w/2,y),String(row),HORIZONTAL_ALIGNMENT_LEFT,-1,fs,6,Color(0.02,0.03,0.1,0.85*pa))
                draw_string(font,Vector2(size.x*0.5-w/2,y),String(row),HORIZONTAL_ALIGNMENT_LEFT,-1,fs,Color(IVORY,pa))
                y += float(fs)+10.0
        var hd := String(hud._pcard["glyph"])+"\uFE0E  "+String(hud._pcard["name"])
        var sf := UI.symbol_font()
        var hfs := int(40*k+0.5)
        var w3 := sf.get_string_size(hd,HORIZONTAL_ALIGNMENT_LEFT,-1,hfs).x
        var y0 := size.y*0.97-float(n-1)*(fs+10.0)-fs-22.0*k
        draw_string(sf,Vector2(size.x*0.5-w3/2,y0),hd,HORIZONTAL_ALIGNMENT_LEFT,-1,hfs,Color(GOLD,pa))
