extends RefCounted
## KUSURSUZ KAÇIŞ: kızıl saldırıdan son anda atılmanın ödülü (docs/DOVUS_PLANI.md, 1. adım).
## İki yolu var: (a) darbe atılmanın dokunulmazlığına denk gelir (hero_base.take_damage),
## (b) atılma başlarken kızıl işaretin içindeydin ve işaret WINDOW saniye içinde vurdu; sen çıkmıştın.
## Yerde kalan alanlar (sel, girdap) ve yansıyan hasar sayılmaz: hero.soft_hit.

const Cues = preload("res://scripts/cues.gd")
const WINDOW := 0.24          # atılma süresi 0,16 + dokunulmazlık payı 0,08
const PRIMED := 1.6           # güçlü vuruşun bekleme süresi (oyun sn)
const POWER := 1.6            # sonraki saldırının hasar çarpanı
const MOON := Color(0.72, 0.84, 1.0)
static var _sh: Shader


## Atılma başlarken içinde durulan kızıl işaretler
static func threats(tree: SceneTree, at: Vector3) -> Array:
	var out: Array = []
	for m in tree.get_nodes_in_group("bte_dash_marks"):
		var s = m.get_parent()
		if m.is_visible_in_tree() and _inside(m.material_override, m.global_transform.affine_inverse() * at):
			out.append({"src": s, "left": float(s.delay) - float(s._t)})
	for e in tree.get_nodes_in_group("enemies"):
		if not "tele" in e or e.get("dead") == true:
			continue
		var t = e.tele
		if t == null or not is_instance_valid(t) or not t.is_visible_in_tree():
			continue
		var o = t.material_overlay
		if o is ShaderMaterial and o.shader == Cues.ink and _inside(o, t.global_transform.affine_inverse() * at):
			out.append({"src": e, "st": String(e.state)})
	return out


## İşaretin gölgelendiricisindeki ölçülerle aynı şekil; altın işaret sayılmaz
static func _inside(m: ShaderMaterial, p: Vector3) -> bool:
	if bool(m.get_shader_parameter("guard")):
		return false
	var reach := float(m.get_shader_parameter("reach")) + 0.25
	var hw := float(m.get_shader_parameter("half_width"))
	if hw > 0.0:
		var zoff = m.get_shader_parameter("zoff")
		var along := (0.0 if zoff == null else float(zoff)) - p.z
		return absf(p.x) <= hw + 0.3 and along >= -0.3 and along <= reach
	var r := Vector2(p.x, p.z).length()
	if r > reach:
		return false
	var arc := float(m.get_shader_parameter("arc"))
	return arc > 6.28 or r < 0.3 or absf(atan2(p.x, -p.z)) <= arc * 0.5


## Listedeki işaretlerden biri az önce vurdu mu (sersemleyen, ölen ya da vazgeçen düşman sayılmaz)
static func fired(list: Array, since: float) -> bool:
	for w in list:
		var s = w["src"]
		if w.has("left"):
			if since >= float(w["left"]):
				return true
			continue
		if s == null or not is_instance_valid(s) or s.get("dead") == true or s.tele.visible:
			continue
		var st := String(s.state)
		if st == "act" or st == "recover" or (String(w["st"]) == "shell" and st == "chase"):
			return true
	return false


## Kahramanın atıldığı yerde kalan ay ışığı silüeti: darbeyi o yer
static func echo(h: Node3D, from: Vector3) -> void:
	if DisplayServer.get_name() == "headless":
		return
	if _sh == null:
		_sh = Shader.new()
		_sh.code = """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec4 col : source_color = vec4(0.72,0.84,1.0,1.0);
uniform float age = 0.0;
void fragment(){
    float rim=pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),1.8);
    ALBEDO=mix(vec3(0.10,0.20,0.52),mix(vec3(0.32,0.58,1.0),vec3(0.9,0.96,1.0),rim*rim),rim);
    ALPHA=(0.30+0.70*rim)*(1.0-age)*(1.0-age);
}
"""
	var m := ShaderMaterial.new()
	m.shader = _sh
	m.set_shader_parameter("col", MOON)
	var root := Node3D.new()
	h.get_parent().add_child(root)
	root.global_position = from
	var skel: MeshInstance3D = h.rig.get_node("Starweaver")
	_copy(root, skel.bake_mesh_from_current_skeleton_pose(), skel.global_transform, h.global_position, m)
	if is_instance_valid(h.sword):
		for p in h.sword.find_children("*", "MeshInstance3D", true, false):
			if p.is_visible_in_tree() and p.mesh != null:
				_copy(root, p.mesh, p.global_transform, h.global_position, m)
	var tw := root.create_tween().set_ignore_time_scale(true)
	tw.tween_method(func(k: float): m.set_shader_parameter("age", k), 0.0, 1.0, 0.55)
	tw.tween_callback(root.queue_free)


static func _copy(root: Node3D, mesh: Mesh, tr: Transform3D, hero_at: Vector3, m: Material) -> void:
	var c := MeshInstance3D.new()
	c.mesh = mesh
	c.material_override = m
	c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(c)
	c.global_transform = Transform3D(tr.basis, root.global_position + tr.origin - hero_at)
