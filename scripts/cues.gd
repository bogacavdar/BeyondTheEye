extends Node
const HZ = preload("res://scripts/hazards.gd")
const GOLD := Color(1.0,0.72,0.2)
const RED := Color(1.0,0.1,0.18)
var ink := Shader.new()

func _ready():
    process_priority = 80
    ink.code = """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform bool guard;
uniform float reach;
uniform float half_width;
uniform float arc = 7.0;
uniform float ghost = 1.0;   // rüzgâr yönü hasar vermez: saldırı işaretlerinden soluk durur
uniform float border_w = 0.044;
uniform vec4 tint : source_color = vec4(1.0,0.1,0.18,0.62);   // kenarın içindeki opak renk bandı: açık zeminde de renk doygun kalsın
varying vec2 p;
void vertex(){ p=VERTEX.xz; }
void fragment(){
    bool lane=half_width>0.0;
    float r=length(p);
    float d=lane ? half_width-abs(p.x) : reach-r;
    float phase=lane ? -p.y : atan(p.x, -p.y+0.00001)*max(6.0,round(reach*5.4))/6.2831853;
    // yelpaze: yan kenarlar da gerçek vuruş sınırı (açı > arc/2 dışarıda)
    if(!lane && arc<6.28){
        float ang=abs(atan(p.x, -p.y+0.00001));
        float sd=r*sin(arc*0.5-ang);
        if(sd<d){ d=sd; phase=r*1.15; }
    }
    float cycle=abs(fract(phase+0.5)-0.5);
    float line;
    if(guard){
        line=min(abs(d-0.067),abs(d-0.263))-0.043;
    } else {
        float dash=max(abs(d-0.085)-0.060,cycle-0.30);
        float tip=lane ? abs(fract(-p.y+abs(p.x)*0.68+0.5)-0.5) : abs(d-0.28-cycle*0.78);
        float mark=max(tip-0.055,lane ? abs(p.x)-min(half_width*0.60,0.5) : cycle-0.23);
        line=min(dash,mark);
    }
    float aa=clamp(fwidth(line)*0.55,0.006,0.034);
    float bwid=guard ? border_w*1.55 : border_w;   // 16 düzeltme: altının koyu dış çizgisi kalın
    float border=1.0-smoothstep(bwid-aa,bwid+aa,line);
    float core=1.0-smoothstep(-aa,aa,line);
    float bw=guard ? 0.46 : 0.34;
    float band=(1.0-smoothstep(bw,bw+aa*2.0,d))*smoothstep(0.02,0.02+aa*2.0,d);
    vec3 ink=mix(vec3(0.012,0.008,0.024),guard ? vec3(1.,0.86,0.42) : vec3(1.,0.86,0.84),core);
    // altın (parry): bant ve iç çizgi HDR'de parlar, iç alan yarı saydam altınla dolar (biçim farkı: dolu altın / kesik kırmızı halka)
    float fill=(guard && !lane) ? smoothstep(bw,bw+0.08,d)*0.42 : 0.0;
    // altın: doygun turuncu-altın; yalnız iç çizgi HDR parlar, bant ve dolgu beyaza kaçmaz
    vec3 tc=guard ? vec3(1.0,0.62,0.04)*1.12 : tint.rgb;
    ALBEDO=mix(tc,ink*(guard ? mix(1.0,1.5,core) : 1.0),border);
    ALPHA=max(max(border*0.95,band*tint.a),fill*tint.a)*ghost;
}
"""
    get_parent().child_entered_tree.connect(_watch)

func _watch(n: Node):
    if n is HZ.Blast or n is HZ.Line:
        n.ready.connect(_hazard.bind(n), CONNECT_ONE_SHOT)
    elif n is HZ.Pool or n is HZ.Spokes or n is HZ.Gust:
        n.ready.connect(_zone.bind(n), CONNECT_ONE_SHOT)

func _material(blockable: bool, radius: float, width: float, arc := 7.0, tint = null):
    var m:=ShaderMaterial.new()
    m.shader=ink
    m.render_priority=3
    m.set_shader_parameter("guard",blockable)
    m.set_shader_parameter("reach",radius)
    m.set_shader_parameter("half_width",width)
    m.set_shader_parameter("arc",arc)
    var c:Color=(GOLD if blockable else RED) if tint==null else tint
    c=_ink(c)
    m.set_shader_parameter("tint",Color(c.r,c.g,c.b,0.88 if c.a>0.0 else 0.0))
    return m


func _plane(w: float, l: float, guard: bool) -> MeshInstance3D:
    var mark:=MeshInstance3D.new()
    mark.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var strip:=PlaneMesh.new()
    strip.size=Vector2(w,l)
    mark.mesh=strip
    mark.material_override=_material(guard,l,w*0.5)
    mark.name="DashCue"
    return mark


## Kalıcı alanlar (Pool), dönen kollar (Spokes) ve rüzgâr (Gust): aynı iki katmanlı kenar, kırmızı = kaç (kesik)
func _zone(n):
    if n is HZ.Pool:
        var mark:=MeshInstance3D.new()
        mark.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        var disc:=CylinderMesh.new()
        disc.top_radius=n.radius
        disc.bottom_radius=n.radius
        disc.height=0.001
        disc.cap_bottom=false
        mark.mesh=disc
        mark.material_override=_material(false,n.radius,0.0,7.0,n.col)
        mark.position.y=0.08
        mark.name="DashCue"
        n.add_child(mark)
    elif n is HZ.Spokes:
        for pv in n.get_children():
            if not (pv is Node3D) or pv is MeshInstance3D: continue
            var mark:=_plane(n.width,n.length,false)
            mark.material_override.set_shader_parameter("tint",Color(_ink(n.col),0.88))
            mark.position=Vector3(0,0.09,-n.length*0.5-1.0)
            pv.add_child(mark)
    elif n is HZ.Gust:
        # itme yönünü gösteren üç ok şeridi; hasar yok, yalnız yön (kesik = kaç anlamı korunur)
        var side:=Vector3(-n.dir.z,0,n.dir.x)
        for k in [-1,0,1]:
            var mark:=_plane(1.1,n.bounds*1.6,false)
            mark.material_override.set_shader_parameter("tint",Color(0,0,0,0))
            mark.material_override.set_shader_parameter("ghost",0.42)
            mark.name="DashCue%d" % (k+1)   # aynı adla eklenirse Godot yeniden adlandırır
            mark.top_level=true
            n.add_child(mark)
            mark.global_transform=Transform3D(Basis.looking_at(n.dir,Vector3.UP),side*float(k)*n.bounds*0.45+Vector3(0,0.09,0))
        n.add_to_group("bte_gust_cues")
    n.add_to_group("bte_zone_cues")

func _hazard(n):
    # Blast and Line call hurt with parry=false, regardless of elemental tint.
    if n.dmg <= 0: return
    var mark:=MeshInstance3D.new()
    mark.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    if n is HZ.Blast:
        var disc:=CylinderMesh.new()
        disc.top_radius=n.radius
        disc.bottom_radius=n.radius
        disc.height=0.001
        disc.cap_bottom=false
        mark.mesh=disc
        mark.material_override=_material(_gold(n.col),n.radius,0.0,7.0,n.col)
        mark.position.y=0.083
    else:
        var strip:=PlaneMesh.new()
        strip.size=Vector2(n.width,n.length)
        mark.mesh=strip
        mark.position=Vector3(0,0.095,-n.length*0.5)
        mark.material_override=_material(false,n.length,n.width*0.5,7.0,n.col)
    mark.name="DashCue"
    n.add_child(mark)

    mark.add_to_group("bte_dash_marks")

# Pale element tints read as plain white blocks. Keep the hue, add saturation
# and lower the brightness so that the edge and the arrows stay visible.
func _ink(c: Color) -> Color:
    if c.a<=0.0 or c.s>=0.55: return c
    return Color.from_hsv(c.h if c.s>0.04 else 0.58,0.55,minf(c.v,0.86),c.a)

# When several floor strikes are waiting at once, the later ones step back so
# that the next one to land reads first. A lone strike never fades.
const CROWD := 3
const SOON := 0.55
func _crowd():
    var live:=[]
    for mark in get_tree().get_nodes_in_group("bte_dash_marks"):
        if mark.visible and mark.is_inside_tree(): live.append(mark)
    for mark in live:
        var left:float=mark.get_parent().delay-mark.get_parent()._t
        var ghost:=1.0
        if live.size()>=CROWD: ghost=lerpf(1.0,0.5,smoothstep(SOON,SOON+0.35,left))
        mark.material_override.set_shader_parameter("ghost",ghost)

func _gold(c: Color) -> bool:
    return Color(c.r,c.g,c.b,1.0).is_equal_approx(GOLD)


func _arc(m: Mesh) -> float:
    if m.has_meta("cue_arc"): return m.get_meta("cue_arc")
    var a:=7.0
    if m is ArrayMesh and m.get_surface_count()>0:
        var v:PackedVector3Array=m.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
        var mx:=0.0
        for q in v:
            if Vector2(q.x,q.z).length()>0.05: mx=maxf(mx,absf(atan2(q.x,-q.z)))
        if mx<3.1: a=mx*2.0
    m.set_meta("cue_arc",a)
    return a


## 16 düzeltme: işaret burç sembolünün üstüne gelince sembol söner (işaret açıkken)
var _glyph_a := {}
func _near_glyph(g: Node3D) -> bool:
    var gp:=Vector2(g.global_position.x,g.global_position.z)
    for mark in get_tree().get_nodes_in_group("bte_dash_marks"):
        if mark.is_visible_in_tree():
            var r:float=mark.material_override.get_shader_parameter("reach")
            if Vector2(mark.global_position.x,mark.global_position.z).distance_to(gp)<maxf(r,0.6)+1.7: return true
    for z in get_tree().get_nodes_in_group("bte_zone_cues"):
        if is_instance_valid(z) and z is Node3D and z.is_inside_tree():
            for c in z.find_children("DashCue*","",true,false):
                if c.is_visible_in_tree() and Vector2(c.global_position.x,c.global_position.z).distance_to(gp)<3.6: return true
    for actor in get_tree().get_nodes_in_group("enemies"):
        if not "tele" in actor: continue
        var t=actor.tele
        if is_instance_valid(t) and t.is_visible_in_tree() and t.material_overlay is ShaderMaterial and t.material_overlay.shader==ink:
            var r2:float=t.material_overlay.get_shader_parameter("reach")
            if Vector2(t.global_position.x,t.global_position.z).distance_to(gp)<r2+1.7: return true
    return false

func _glyphs(delta):
    for g in get_tree().get_nodes_in_group("bte_floor_glyph"):
        if not _glyph_a.has(g): _glyph_a[g]=g.modulate.a
        var want:float=_glyph_a[g]*(0.12 if _near_glyph(g) else 1.0)
        g.modulate.a=move_toward(g.modulate.a,want,delta*4.0)

func _process(_delta):
    _glyphs(_delta)
    for g in get_tree().get_nodes_in_group("bte_gust_cues"):
        var on:bool=g._t<g.warn+g.dur
        for c in g.get_children():
            if c.name.begins_with("DashCue"): c.visible=on
    for mark in get_tree().get_nodes_in_group("bte_dash_marks"):
        var source=mark.get_parent()
        if source._t>=source.delay: mark.hide()
    _crowd()
    for actor in get_tree().get_nodes_in_group("enemies"):
        if not "tele" in actor: continue
        var t:MeshInstance3D=actor.tele
        if not is_instance_valid(t) or not t.is_visible_in_tree() or not t.mesh: continue
        var color:Color=t.material_override.albedo_color
        color.a=1.0
        var blockable:=color.is_equal_approx(GOLD)
        if not blockable and not color.is_equal_approx(RED):
            if t.material_overlay is ShaderMaterial and t.material_overlay.shader==ink:
                t.material_overlay=null
            continue
        var bounds:=t.mesh.get_aabb()
        var lane:bool=t.mesh is ArrayMesh and t.mesh.surface_get_array_len(0)==6
        var width:=bounds.size.x*0.5 if lane else 0.0
        var arc:=7.0 if lane else _arc(t.mesh)
        var key:=Vector4(-bounds.position.z,width,float(blockable),arc)
        if t.get_meta("cue_key",Vector4.ZERO)!=key or t.material_overlay==null:
            t.material_overlay=_material(blockable,key.x,width,arc)
            t.set_meta("cue_key",key)
