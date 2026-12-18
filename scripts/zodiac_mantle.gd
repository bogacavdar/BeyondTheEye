extends RefCounted
## Local fittings for the four silhouettes, ordered shade / caster / leaper / brute.
## Each tuple gives the height, half width and depth offset of the shoulder or saddle.
const FIT := {
	"aries": [[1.15,.36,.05],[1.45,.26,0],[.91,.43,.04],[1.56,.69,0],"882e27","ffbc63"],
	"taurus": [[1.23,.27,0],[1.43,.26,0],[.69,.46,.05],[1.56,.77,0],"315447","bae380"],
	"gemini": [[1.50,.33,0],[1.42,.23,0],[1.18,.29,0],[1.55,.68,0],"374392","bce9ff"],
	"cancer": [[.84,.56,.05],[1.43,.23,0],[1.73,.50,0],[.96,.73,0],"155276","75e9cd"],
	"leo": [[.69,.32,.08],[1.45,.26,0],[.78,.37,.09],[1.38,.63,.15],"983b21","ffe094"],
	"virgo": [[1.32,.26,0],[1.4,.26,0],[.97,.28,0],[1.44,.55,0],"504465","efdbaa"],
	"libra": [[1.28,.26,0],[1.42,.25,0],[1.17,.25,0],[1.5,.69,0],"1b5959","ffce72"],
	"scorpio": [[.50,.31,0],[1.33,.25,0],[.76,.35,0],[1.25,.8,0],"50234e","cadf79"],
	"sagittarius": [[.96,.41,.15],[.96,.41,.15],[.06,.22,.04],[1.37,.60,.21],"452983","ffd277"],
	"capricorn": [[.82,.30,0],[1.4,.26,0],[.79,.56,0],[1.50,.75,0],"325575","abedff"],
	"aquarius": [[1.23,.17,0],[1.39,.24,0],[1.12,.34,0],[1.58,.66,0],"203f69","7cdeff"],
	"pisces": [[1.04,.24,0],[1.24,.22,0],[1.25,.24,0],[1.46,.81,0],"403983","68ebdc"],
}
const ROLES := ["shade","caster","leaper","brute"]
static var _meshes := {}

static func equip(parent: Node3D, zone: String, kind: String) -> void:
	var role := ROLES.find(kind)
	if role < 0 or not FIT.has(zone):
		return
	var key := zone + "/" + kind
	if not _meshes.has(key):
		_meshes[key] = _forge(zone, role)
	var skin := MeshInstance3D.new()
	skin.name = "ZodiacMantle"
	skin.mesh = _meshes[key]
	parent.add_child(skin)


# A ridged lamella with a narrow contrasting bevel around the perimeter.
static func _plate(st: SurfaceTool, root: Vector3, tip: Vector3, span: Vector3, relief: Vector3, base: Color, edge: Color) -> void:
	var ridge := root.lerp(tip,.44) + relief
	var rim := [root-span*.55,root+span*.55,root.lerp(tip,.36)+span,tip,root.lerp(tip,.36)-span]
	for i in rim.size():
		var a: Vector3 = rim[i]
		var b: Vector3 = rim[(i+1)%rim.size()]
		var c := a.lerp(ridge,.105)
		var d := b.lerp(ridge,.105)
		st.set_color(edge)
		for p in [a,b,c,c,b,d]:
			st.add_vertex(p)
		st.set_color(base.lightened(.13) if i in [1,2] else base)
		for p in [c,d,ridge]:
			st.add_vertex(p)


static func _forge(zone: String, role: int) -> ArrayMesh:
	var row: Array = FIT[zone]
	var fit: Array = row[role]
	var origin := Vector3(0,fit[0],fit[2])
	var w := float(fit[1])
	var base := Color(row[4])
	var edge := Color(row[5])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var scale := clampf(w,.32,.64)
	for side in [-1.0,1.0]:
		var out := Vector3.RIGHT * float(side)
		var shoulder := origin + out*w*.76
		match role:
			0: # Split, overlapping shoulder guards
				for i in 3:
					var a := shoulder + Vector3(0,.27-i*.19,.12+i*.08)*scale
					_plate(st,a,a+(out*(.78-i*.12)+Vector3(0,-.58,.30))*scale,Vector3.BACK*.58*scale,(out+Vector3.UP)*.26*scale,base,edge)
			1: # A high fan, leaving the casting hands and face clear
				for i in 4:
					var a := shoulder + Vector3.BACK*(.08+.05*i)
					var end := a + out*(.52-.094*i)+Vector3(0,.03+.16*i,.05*i)
					_plate(st,a,end,(Vector3.UP-out*.44)*.113,Vector3.FORWARD*.075,base,edge)
			2: # Swept fins with staggered trailing points
				for i in 3:
					var a := shoulder + Vector3(0,.18-.20*i,-.36)*scale
					var end := a+(out*(.42+i*.25)+Vector3(0,.48-i*.21,1.98-i*.29))*scale
					_plate(st,a,end,(out-Vector3.UP)*.24*scale,(out+Vector3.UP)*.20*scale,base,edge)
			3: # Broad shield and a smaller nested boss
				var a := shoulder + Vector3.UP*scale*.46
				_plate(st,a,shoulder+(out*.70+Vector3.DOWN*.85)*scale,Vector3.BACK*.84*scale,(out*.55+Vector3.UP*.25)*scale,base,edge)
				_plate(st,a,shoulder+(out*.87+Vector3.DOWN*.23)*scale,Vector3.BACK*.46*scale,(out*.40+Vector3.UP*.19)*scale,base.lightened(.14),edge)
		# Dorsal silhouette follows the element of the sign.
		var back := origin + Vector3.BACK*w*.58 + out*w*.33
		var rise := Vector3.UP*scale
		if zone in ["aries","leo","sagittarius"]:
			_plate(st,back,back+rise*1.32+out*scale*.47+Vector3.BACK*scale*.51,out*scale*.31,Vector3.BACK*scale*.28,base,edge)
		elif zone in ["taurus","virgo","capricorn"]:
			_plate(st,back,back+rise*.91+out*scale*.58+Vector3.BACK*scale*.27,out*scale*.43,Vector3.BACK*scale*.44,base,edge)
		elif zone in ["cancer","scorpio","pisces"]:
			_plate(st,back,back+rise*.61+Vector3.BACK*scale*1.32,out*scale*.34,rise*.38,base,edge)
		else:
			_plate(st,back,back+rise*.86+out*scale*.84+Vector3.BACK*scale*.69,out*scale*.23,Vector3.BACK*scale*.22,base,edge)
	# Fit a fluted outer robe to the actual taper of each spellcaster.
	if role == 1 and zone not in ["sagittarius","pisces"]:
		var hem := .55 if zone=="aries" else (.42 if zone=="gemini" else .49)
		var low := .26 if zone=="gemini" else .15
		for i in 10:
			var a := TAU*i/10.0
			var normal := Vector3(sin(a),0,-cos(a))
			var across := Vector3(cos(a),0,sin(a))
			var collar := Vector3.UP*1.28 + normal*.265
			var point := Vector3.UP*(low+.16*(i%2)) + normal*(hem+.075)
			_plate(st,collar,point,across*.145,normal*.093,base if i%2==0 else base.darkened(.29),edge)
	if role == 3 and zone not in ["leo","sagittarius"]:
		# Leave the central channel open for glowing cores and attack tells.
		var depth := w*.78
		if zone in ["scorpio","pisces","cancer"]:
			depth = w*1.17
		for sign_x in [-1,1]:
			var side := Vector3.RIGHT*float(sign_x)
			for i in 3:
				var top := origin + side*w*.81 + Vector3(0,.16-.14*i,-depth*.39)
				var end := origin + side*w*.23 + Vector3(0,-.12-.15*i,-depth*1.08)
				_plate(st,top,end,Vector3.UP*.16,(side+Vector3.FORWARD)*.18,base,edge)
	if role == 0 and zone not in ["leo","scorpio","pisces","sagittarius","cancer"]:
		for sign_x in [-1,1]:
			var side := Vector3.RIGHT*float(sign_x)
			var top := origin + side*w*.86 + Vector3(0,.09,-w*.28)
			var end := origin + side*w*.37 + Vector3(0,-.45,-w*1.07)
			_plate(st,top,end,side*.105,Vector3.FORWARD*.15,base,edge)
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.roughness = .42
	mat.metallic = .22
	st.set_material(mat)
	st.generate_normals()
	st.index()
	return st.commit()
