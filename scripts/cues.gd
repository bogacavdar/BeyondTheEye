extends Node
const HZ = preload("res://scripts/hazards.gd")
const GOLD := Color(1.0,0.72,0.2)
const RED := Color(1.0,0.1,0.18)
# Oyun kodundaki GOLD ve RED anlam taşır; ekrana çizilen tonlar bunlardır
const MOONGOLD := Color(1.0,0.80,0.46)
const CRIMSON := Color(0.92,0.07,0.26)
static var ink: Shader

func _ready():
    process_priority = 80
    _make_ink()
    get_parent().child_entered_tree.connect(_watch)

static func _make_ink() -> void:
    if ink!=null: return
    ink=Shader.new()
    ink.code = """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Büyü izi: ince ışık kenarı, içeri sönen parıltı, vuruş anına doğru dolan yüzey.
// Kaç (kızıl): kenarı alev gibi dalgalı, tek çizgi. Savuştur (altın): düzgün çift çizgi ve üstünde yürüyen inciler.
uniform bool guard;
uniform float reach;
uniform float half_width;
uniform float arc = 7.0;
uniform float ghost = 1.0;
uniform float hole = 0.0;     // iç boşluk (halka)
uniform float zoff = 0.0;     // şerit ağının ortası merkezdeyse yarı boyu
uniform float prog = 0.0;     // 0 = yeni belirdi, 1 = vuruyor
uniform float flash = 0.0;    // vurduğu anın parlaması (1 -> 0)
uniform bool wind = false;    // rüzgâr: kenar yok, yalnız akan ışık
uniform vec4 tint : source_color = vec4(0.92,0.07,0.26,1.0);
varying vec2 p;
float hs(vec2 q){ q=fract(q*vec2(123.34,345.45)); q+=dot(q,q+34.345); return fract(q.x*q.y); }
float vn(vec2 q){ vec2 i=floor(q); vec2 f=fract(q); f=f*f*(3.0-2.0*f);
    return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y); }
void vertex(){ p=VERTEX.xz; }
void fragment(){
    bool lane=half_width>0.0;
    float r=length(p);
    float along=lane ? zoff-p.y : r;
    float d=lane ? min(half_width-abs(p.x),reach-along) : reach-r;
    if(hole>0.0) d=min(d,r-hole);
    float walk=lane ? along : atan(p.x,-p.y+0.00001)*reach;   // kenar boyunca metre
    if(!lane && arc<6.28){
        float ang=abs(atan(p.x,-p.y+0.00001));
        float sd=r*sin(clamp(arc*0.5-ang,-1.57,1.57));
        if(sd<d){ d=sd; walk=r; }
    }
    float aa=clamp(fwidth(d),0.004,0.05);
    float inside=smoothstep(0.0,aa*1.5,d);
    float smoke=vn(p*1.1+vec2(TIME*0.35,-TIME*0.22))*0.6+vn(p*2.7-vec2(TIME*0.5,TIME*0.3))*0.4;
    float ragged=guard ? 0.5 : vn(vec2(walk*2.6,TIME*2.4));
    float line=1.0-smoothstep(0.028,0.028+aa*1.5,abs(d-0.05));
    float room=lane ? clamp(1.1/half_width,1.0,2.2) : 1.0;     // dar şeritte parıltı ortayı doldurmasın
    float glow=exp(-max(d,0.0)*(guard ? 5.5 : mix(7.5,2.8,ragged)*room));
    float q=(along-hole)/max(reach-hole,0.01);
    float swept=1.0-smoothstep(prog-0.05,prog+0.02,q);
    float crest=exp(-abs(q-prog)*(reach-hole)*4.5)*step(0.02,prog)*(1.0-smoothstep(0.93,1.0,prog));
    float hot=smoothstep(0.80,1.0,prog);
    float deco=0.0;
    if(guard){
        deco=(1.0-smoothstep(0.016,0.016+aa*1.5,abs(d-0.25)))*0.75;
        float cell=(fract(walk/0.85+TIME*0.35)-0.5)*0.85;
        float bead=abs(cell)*0.8+abs(d-0.15);
        deco=max(deco,1.0-smoothstep(0.052,0.052+aa*1.5,bead));
    }
    if(lane){
        float st=vn(vec2(p.x*6.0,along*0.55-TIME*4.5));
        deco=max(deco,smoothstep(0.62,0.95,st)*0.55*smoothstep(0.0,0.3,half_width-abs(p.x)));
    }
    float bright=clamp(max(line,deco)+crest*0.55,0.0,1.0);
    float body=0.20+0.10*smoke+glow*0.30+swept*(0.08+0.12*smoke)+hot*0.06;
    float a=max(body,max(line*0.96,max(deco*0.85,crest*0.6)));
    vec3 deep=tint.rgb*0.20;      // iç yüzey koyu: karanlık zeminde parlayan disk olmaz, açık zeminde yine okunur
    vec3 col=mix(deep,tint.rgb,clamp(glow*glow*0.85+swept*(0.06+0.22*smoke*smoke)+hot*0.12,0.0,1.0));
    col=mix(col,mix(tint.rgb,vec3(1.0,0.95,0.92),guard ? 0.62 : 0.5)*(1.12+0.35*hot),bright);
    if(wind){ a=deco*0.8; col=vec3(0.86,0.92,1.0); }
    float tail=lane ? smoothstep(0.0,min(1.6,reach*0.25),along) : 1.0;   // şerit kaynağında yumuşak başlar
    if(flash>0.0){ a=flash*(0.35+0.65*glow+0.35*smoke); col=mix(tint.rgb,vec3(1.0,0.96,0.94),0.35+0.4*glow)*1.2; }
    ALBEDO=col;
    ALPHA=clamp(a,0.0,1.0)*inside*mix(0.25,1.0,tail)*ghost;
}
"""

## Kod içinden aynı görünüşte yer izi: disk (hole > 0 ise halka) ve şerit. prog / ghost / flash değerini çağıran yürütür.
static func disc(r: float, col: Color, hole := 0.0) -> MeshInstance3D:
    var m:=MeshInstance3D.new()
    m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var c:=PlaneMesh.new()
    c.size=Vector2(r*2.0,r*2.0)
    m.mesh=c
    m.material_override=_material(false,r,0.0,7.0,col)
    m.material_override.set_shader_parameter("hole",hole)
    return m

static func lane(w: float, l: float, col: Color) -> MeshInstance3D:
    var m:=MeshInstance3D.new()
    m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var c:=PlaneMesh.new()
    c.size=Vector2(w,l)
    m.mesh=c
    m.material_override=_material(false,l,w*0.5,7.0,col)
    m.material_override.set_shader_parameter("zoff",l*0.5)
    return m

static func put(m: MeshInstance3D, key: String, v: float) -> void:
    m.material_override.set_shader_parameter(key,v)


func _watch(n: Node):
    # Koç'un kendi dosyası değişmez: ateş halkası ve alev yağmuru buradan giydirilir
    if "max_r" in n and "dur" in n and "_ring" in n: n.ready.connect(_fire_ring.bind(n), CONNECT_ONE_SHOT)
    elif "_drops" in n and "bounds" in n: n.ready.connect(_fire_rain.bind(n), CONNECT_ONE_SHOT)
    if n is HZ.Blast or n is HZ.Line:
        n.ready.connect(_hazard.bind(n), CONNECT_ONE_SHOT)
    elif n is HZ.Pool or n is HZ.Spokes or n is HZ.Gust:
        n.ready.connect(_zone.bind(n), CONNECT_ONE_SHOT)

const EMBER := Color(0.82,0.20,0.10)
func _fire_ring(n) -> void:
    n._ring.hide()
    var m:=disc(n.max_r+1.0,EMBER,0.1)
    m.position.y=0.09
    put(m,"prog",1.0)
    n.add_child(m)
    n.set_meta("cue",m)
    n.add_to_group("bte_fire_rings")

func _fire_rain(n) -> void:
    var marks:=[]
    for dr in n._drops:
        dr[2].hide()
        var m:=disc(n.radius,RED)
        n.add_child(m)
        m.global_position=dr[0]+Vector3(0,0.083,0)
        marks.append(m)
    n.set_meta("cue",marks)
    n.add_to_group("bte_fire_rains")

func _fire_tick() -> void:
    for n in get_tree().get_nodes_in_group("bte_fire_rings"):
        var r:float=maxf(n._t/n.dur*n.max_r,0.1)
        var m:MeshInstance3D=n.get_meta("cue")
        put(m,"reach",r+0.35)
        put(m,"hole",maxf(r-0.75,0.01))
        put(m,"ghost",n._mat.albedo_color.a)
    for n in get_tree().get_nodes_in_group("bte_fire_rains"):
        for i in n._drops.size():
            var m:MeshInstance3D=n.get_meta("cue")[i]
            m.visible=not n._drops[i][3]
            put(m,"prog",clampf(n._t/float(n._drops[i][1]),0.0,1.0))

static func _material(blockable: bool, radius: float, width: float, arc := 7.0, tint = null):
    var m:=ShaderMaterial.new()
    m.shader=ink
    m.render_priority=3
    m.set_shader_parameter("guard",blockable)
    m.set_shader_parameter("reach",radius)
    m.set_shader_parameter("half_width",width)
    m.set_shader_parameter("arc",arc)
    var c:Color=(GOLD if blockable else RED) if tint==null else tint
    if c.is_equal_approx(GOLD): c=MOONGOLD
    elif c.a>0.0 and c.r>0.85 and c.g<0.3 and c.b<0.35: c=CRIMSON
    c=_ink(c)
    m.set_shader_parameter("tint",Color(c.r,c.g,c.b,1.0))
    return m


func _plane(w: float, l: float, guard: bool) -> MeshInstance3D:
    var mark:=MeshInstance3D.new()
    mark.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var strip:=PlaneMesh.new()
    strip.size=Vector2(w,l)
    mark.mesh=strip
    mark.material_override=_material(guard,l,w*0.5)
    mark.material_override.set_shader_parameter("zoff",l*0.5)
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
        mark.material_override=_material(false,n.radius,0.0,7.0,n.col.darkened(0.38))   # kalıcı alan: uyarıdan sakin
        mark.position.y=0.08
        mark.name="DashCue"
        mark.material_override.set_shader_parameter("prog",1.0)
        for c in n.get_children():
            if c is MeshInstance3D: c.hide()   # düz renkli eski disk
        n.add_child(mark)
    elif n is HZ.Spokes:
        for pv in n.get_children():
            if not (pv is Node3D) or pv is MeshInstance3D: continue
            var mark:=_plane(n.width,n.length,false)
            for c in pv.get_children():
                if c is MeshInstance3D: c.hide()
            mark.material_override=_material(false,n.length,n.width*0.5,7.0,n.col)
            mark.material_override.set_shader_parameter("zoff",n.length*0.5)
            mark.position=Vector3(0,0.09,-n.length*0.5-1.0)
            pv.add_child(mark)
    elif n is HZ.Gust:
        # itme yönünü gösteren üç ok şeridi; hasar yok, yalnız yön (kesik = kaç anlamı korunur)
        var side:=Vector3(-n.dir.z,0,n.dir.x)
        for k in [-1,0,1]:
            var mark:=_plane(1.1,n.bounds*1.6,false)
            mark.material_override.set_shader_parameter("wind",true)
            mark.material_override.set_shader_parameter("ghost",0.55)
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
        n._ring.hide()
        n._disc.hide()
    else:
        var strip:=PlaneMesh.new()
        strip.size=Vector2(n.width,n.length)
        mark.mesh=strip
        mark.position=Vector3(0,0.095,-n.length*0.5)
        mark.material_override=_material(false,n.length,n.width*0.5,7.0,n.col)
        mark.material_override.set_shader_parameter("zoff",n.length*0.5)
        n._bar.hide()
    mark.name="DashCue"
    n.add_child(mark)

    mark.add_to_group("bte_dash_marks")

# Pale element tints read as plain white blocks. Keep the hue, add saturation
# and lower the brightness so that the edge and the arrows stay visible.
static func _ink(c: Color) -> Color:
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
static var _clear: ImageTexture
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
    _fire_tick()
    _glyphs(_delta)
    for g in get_tree().get_nodes_in_group("bte_gust_cues"):
        var on:bool=g._t<g.warn+g.dur
        for c in g.get_children():
            if c.name.begins_with("DashCue"): c.visible=on
    for mark in get_tree().get_nodes_in_group("bte_dash_marks"):
        var source=mark.get_parent()
        mark.material_override.set_shader_parameter("prog",clampf(source._t/maxf(source.delay,0.01),0.0,1.0))
        if source._t>=source.delay:
            mark.remove_from_group("bte_dash_marks")
            if source is HZ.Line: mark.add_to_group("bte_fired_marks")
            else: mark.hide()
    for mark in get_tree().get_nodes_in_group("bte_fired_marks"):
        var source=mark.get_parent()
        mark.material_override.set_shader_parameter("ghost",1.0)
        mark.material_override.set_shader_parameter("flash",clampf(1.0-(source._t-source.delay)/0.28,0.001,1.0))
    for z in get_tree().get_nodes_in_group("bte_zone_cues"):
        if z is HZ.Pool:
            z.get_node("DashCue").material_override.set_shader_parameter("ghost",clampf(z._t/0.25,0.0,1.0)*clampf((z.life-z._t)/0.5,0.0,1.0))
        elif z is HZ.Spokes:
            for c in z.find_children("DashCue*","",true,false):
                c.material_override.set_shader_parameter("prog",clampf(z._t/maxf(z.warn,0.01),0.0,1.0))
                c.material_override.set_shader_parameter("ghost",clampf((z.life-z._t)/0.3,0.0,1.0))
    _crowd()
    for actor in get_tree().get_nodes_in_group("enemies"):
        if not "tele" in actor: continue
        var t:MeshInstance3D=actor.tele
        if not is_instance_valid(t) or not t.is_visible_in_tree() or not t.mesh: continue
        var color:Color=t.material_override.albedo_color
        color.a=1.0
        var blockable:=color.is_equal_approx(GOLD)
        var base:StandardMaterial3D=t.material_override
        if not blockable and not (color.r>0.85 and color.g<0.35 and color.b<0.35):
            if base.albedo_texture==_clear: base.albedo_texture=null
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
        # düz renkli taban çizilmez; saydamlığı vuruşa kalan süreyi söyler
        if _clear==null:
            var im:=Image.create(4,4,false,Image.FORMAT_RGBA8)
            im.fill(Color(1,1,1,0))
            _clear=ImageTexture.create_from_image(im)
        base.albedo_texture=_clear
        var old:=t.get_node_or_null("Fill")   # Juice.tele_fill: ikinci, düz renkli dolgu
        if old!=null: old.hide()
        t.material_overlay.set_shader_parameter("prog",clampf((base.albedo_color.a-0.15)/0.55,0.0,1.0))
