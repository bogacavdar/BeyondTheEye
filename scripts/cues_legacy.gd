extends Node
## Adım 16b öncesi saldırı işareti kenarı (GameData.legacy_cues ile; karşılaştırma ve test için)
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
varying vec2 p;
void vertex(){ p=VERTEX.xz; }
void fragment(){
    bool lane=half_width>0.0;
    float r=length(p);
    float d=lane ? half_width-abs(p.x) : reach-r;
    float phase=lane ? -p.y : atan(p.x, -p.y+0.00001)*max(6.0,round(reach*5.4))/6.2831853;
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
    float border=1.0-smoothstep(0.031-aa,0.031+aa,line);
    float core=1.0-smoothstep(-aa,aa,line);
    ALBEDO=mix(vec3(0.012,0.008,0.024),guard ? vec3(1.,0.94,0.66) : vec3(1.,0.86,0.84),core);
    ALPHA=border*0.95;
}
"""
    get_parent().child_entered_tree.connect(_watch)

func _watch(n: Node):
    if n is HZ.Blast or n is HZ.Line:
        n.ready.connect(_hazard.bind(n), CONNECT_ONE_SHOT)

func _material(blockable: bool, radius: float, width: float):
    var m:=ShaderMaterial.new()
    m.shader=ink
    m.render_priority=3
    m.set_shader_parameter("guard",blockable)
    m.set_shader_parameter("reach",radius)
    m.set_shader_parameter("half_width",width)
    return m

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
        mark.material_override=_material(false,n.radius,0.0)
        mark.position.y=0.083
    else:
        var strip:=PlaneMesh.new()
        strip.size=Vector2(n.width,n.length)
        mark.mesh=strip
        mark.position=Vector3(0,0.095,-n.length*0.5)
        mark.material_override=_material(false,n.length,n.width*0.5)
    mark.name="DashCue"
    n.add_child(mark)

    mark.add_to_group("bte_dash_marks")

func _process(_delta):
    for mark in get_tree().get_nodes_in_group("bte_dash_marks"):
        var source=mark.get_parent()
        if source._t>=source.delay: mark.hide()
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
        var key:=Vector3(-bounds.position.z,width,float(blockable))
        if t.get_meta("cue_key",Vector3.ZERO)!=key or t.material_overlay==null:
            t.material_overlay=_material(blockable,key.x,width)
            t.set_meta("cue_key",key)
