extends Node3D
const Model = preload("res://scripts/zodiac_mantle.gd")
const Foe = preload("res://scripts/enemy.gd")
func _ready():
	var gd=load("res://scripts/game_data.gd")
	gd.go_load()
	gd.start_run()
	var cam=Camera3D.new()
	add_child(cam)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=19.2
	cam.position=Vector3(0,9,-24)
	cam.look_at(Vector3.ZERO)
	var env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("20253b")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_energy=.42
	cam.environment=env
	var sun=DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees=Vector3(-45,155,0)
	sun.light_energy=.85
	var count=0
	for zone in Model.FIT:
		for kind in Model.ROLES:
			var foe=Foe.new()
			foe.kind=kind
			foe.zone=zone
			var stand=Node3D.new()
			add_child(stand)
			stand.add_child(foe)
			stand.scale=Vector3.ONE*(.65 if kind=="brute" else 1.0)
			foe.set_physics_process(false)
			foe.set_process(false)
			if zone=="aries" and kind=="leaper":
				var ram=foe.vis.find_child("Torso",true,false)
				assert(ram!=null and ram is MeshInstance3D and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("rock") is Texture2D)
				assert(ram.get_aabb().size.y>1.2 and ram.get_aabb().position.y>-.01)
				assert(foe.arm_l.get_parent()==foe.vis and foe.arm_r.get_parent()==foe.vis)
			elif zone=="aries" and kind=="brute":
				# Mars Şampiyonu: kalkan sol kolda blok düğümü, balta sağ kolda; ikisi de kor ağız/halka taşır.
				var champ=foe.vis.find_child("Torso",true,false)
				assert(champ!=null and champ.get_aabb().size.y>2.0 and champ.get_aabb().position.y>-.01)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("magma") is Texture2D)
				assert(foe.shield_node!=null and foe.shield_node.name=="Shield" and foe.shield_node.get_parent()==foe.arm_l)
				assert(absf(foe.shield_node.position.z+.3)<.01)
				var axe=foe.arm_r.find_child("Axe",true,false)
				assert(axe is MeshInstance3D)
				var hot=[]
				for part in [foe.shield_node,axe,champ]:
					for i in part.mesh.get_surface_count():
						if part.get_surface_override_material(i)==foe.m_eye:hot.append(part.name)
				assert(hot.size()==3)
			elif zone=="taurus" and kind=="brute":
				# Gültaç Golemi: iri gövde, göğüs ve omuz kristalleri yeşil kor; yumruk kristalleri kolda.
				var rock=foe.vis.find_child("Torso",true,false)
				var box=rock.get_aabb()
				assert(box.size.y>2.2 and box.size.x>1.6 and box.size.x<1.8 and box.position.y>-.01)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==0.0)
				# Göğüs halkası ve yumruk boğumları m_claw: hazırlıkta uyarı rengine geçer.
				for m in [rock,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==11)
				# Yumruk omuzdan aşağıda ve yerden yukarıda durur.
				var fist=foe.arm_r.position.y+foe.arm_r.get_aabb().position.y   # vis uzayında (doğarken vis ölçeği küçüktür)
				assert(fist>0.2 and fist<1.2)
			elif zone=="libra" and kind=="shade":
				# Hakem: cüppe ve taçlı maske tek parça; göz yarıkları m_eye, iki kılıç ağzı m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.8 and body.get_aabb().size.y<2.5 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="libra" and kind=="caster":
				# Terazi Bekçisi: cüppe, kapüşon ve sakal tek parça; gözler ve taş m_eye, asa ve kefe m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.0 and body.get_aabb().size.y<2.7 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="libra" and kind=="leaper":
				# Tüy Dansçısı: gövde, etek, kanatlar ve tepelik tek parça; gözler m_eye, parmak ucu tüyleri m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.6 and body.get_aabb().size.y<2.6 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="libra" and kind=="brute":
				# Karşı Ağırlık Golemi: gövde, miğfer ve göğüs kefesi tek parça; gözler m_eye, yumruk çivileri m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.0 and body.get_aabb().size.y<2.7 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="scorpio" and kind=="shade":
				# Zehirli İğne: kabuk, bacaklar ve kuyruk tek parça; gözler ve zehir kesesi m_eye, kıskaç ağızları m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.2 and body.get_aabb().size.y<1.8 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="scorpio" and kind=="caster":
				# Asit Tükürücü: cüppe, baş ve sırt kesesi tek parça; gözler ve kese m_eye, pençeler m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.8 and body.get_aabb().size.y<2.6 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				assert(foe.m_eye.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="scorpio" and kind=="leaper":
				# Ölü Taklitçi: kabuk, bacaklar ve kuyruk tek parça; gözler m_eye, kıskaç ağızları m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.3 and body.get_aabb().size.y<2.4 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="scorpio" and kind=="brute":
				# Kıskaçlı Titan: gövde, baş ve kuyruk tek parça; gözler ve zehir kesesi m_eye, kıskaç ağızları m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.2 and body.get_aabb().size.y<3.2 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="sagittarius" and kind=="shade":
				# Yay Mızrakçısı: gövde ve miğfer tek parça, göz yarığı m_eye; mızrak ucu ve kalkan çivisi m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.8 and body.get_aabb().size.y<2.6 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="sagittarius" and kind=="caster":
				# Yay Okçusu: gövde ve pelerin tek parça, gözler m_eye; yay uç bıçakları ve ok ucu m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.8 and body.get_aabb().size.y<2.6 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="sagittarius" and kind=="leaper":
				# Avcı Şahin: gövde, baş ve bacaklar tek parça, gözler m_eye, pençeler m_claw; kanatların tüy uçları m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.3 and body.get_aabb().size.y<2.3 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(11 if m==body else 10))
			elif zone=="sagittarius" and kind=="brute":
				# Kuşatma Devi: gövde, baş ve balista tek parça; gözler m_eye, balista okunun ucu m_claw; yumruk dikenleri m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.4 and body.get_aabb().size.y<3.4 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(11 if m==body else 10))
			elif zone=="capricorn" and kind=="shade":
				# Dağ Keçisi: tek parça gövde; gözler m_eye, iki buz boynuz ucu m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.6 and body.get_aabb().size.y<2.6 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.get_parent()==foe.vis and foe.arm_r.get_parent()==foe.vis and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				var lit=0
				for i in body.mesh.get_surface_count():lit+=int(body.get_surface_override_material(i)==foe.m_eye)+10*int(body.get_surface_override_material(i)==foe.m_claw)
				assert(lit==11)
			elif zone=="capricorn" and kind=="caster":
				# Buz Ermişi: gözler m_eye; asa ArmL'de, kristal kıymıkları m_claw; ArmR boş el.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.9 and body.get_aabb().size.y<2.8 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else (10 if m==foe.arm_l else 0)))
			elif zone=="capricorn" and kind=="leaper":
				# Çığ Yuvarlağı: tek parça gövde; gözler m_eye, burun boynuzu ucu m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.5 and body.get_aabb().size.y<2.6 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.get_parent()==foe.vis and foe.arm_r.get_parent()==foe.vis and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				var lit=0
				for i in body.mesh.get_surface_count():lit+=int(body.get_surface_override_material(i)==foe.m_eye)+10*int(body.get_surface_override_material(i)==foe.m_claw)
				assert(lit==11)
			elif zone=="capricorn" and kind=="brute":
				# Sabırlı Dev: gözler m_eye; yumruk dikenleri m_claw; buz zırh plakaları 5 adet, başta gizli.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.3 and body.get_aabb().size.y<3.2 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				assert(foe._ice_plates!=null and foe._ice_plates.get_child_count()==5)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="aquarius" and kind=="shade":
				# Fırtına Perisi: gözler m_eye; iki elde m_claw kıvılcım pençeleri.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.6 and body.get_aabb().size.y<2.8 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				assert(foe._obsidian.get_shader_parameter("glass")==1.0)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="aquarius" and kind=="caster":
				# Şimşek Bilgesi: gözler m_eye; iki avuçta m_claw kıvılcımları; küre camı açık.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.2 and body.get_aabb().size.y<3.0 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null and foe._obsidian.get_shader_parameter("glass")==1.0)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="aquarius" and kind=="leaper":
				# Testi Taşıyıcı: gözler m_eye; testi ağzı ve su pençesi m_claw; su ve cam açık.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.5 and body.get_aabb().size.y<2.5 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null and foe._obsidian.get_shader_parameter("glass")==1.0)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="aquarius" and kind=="brute":
				# İletken Golem: gözler m_eye; iki yumrukta m_claw elektrot dikenleri; cam bobinler açık.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.3 and body.get_aabb().size.y<3.2 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null and foe._obsidian.get_shader_parameter("glass")==1.0)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="pisces" and kind=="shade":
				# Rüya Balığı: gözler m_eye ve ağızdaki dişler m_claw tek gövdede; kollar boş.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.0 and body.get_aabb().size.y<1.9 and body.get_aabb().position.y>-.05)
				assert(foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				var lit=0
				for i in body.mesh.get_surface_count():lit+=int(body.get_surface_override_material(i)==foe.m_eye)+10*int(body.get_surface_override_material(i)==foe.m_claw)
				assert(lit==11)
			elif zone=="pisces" and kind=="caster":
				# Deniz Kızı: gözler m_eye; iki elin tırnakları m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.7 and body.get_aabb().size.y<2.6 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="pisces" and kind=="leaper":
				# Deniz Atı: gözler m_eye ve burun ucu dikenleri m_claw tek gövdede; kollar boş.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.6 and body.get_aabb().size.y<2.4 and body.get_aabb().position.y>-.05)
				assert(foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				var lit=0
				for i in body.mesh.get_surface_count():lit+=int(body.get_surface_override_material(i)==foe.m_eye)+10*int(body.get_surface_override_material(i)==foe.m_claw)
				assert(lit==11)
			elif zone=="pisces" and kind=="brute":
				# Leviatan Yavrusu: gözler m_eye; iki yumruğun pençeleri m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.2 and body.get_aabb().size.y<3.2 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="virgo" and kind=="brute":
				# Hasır Dev: gövde, boynuzlar ve çekirdek tek parça; gözler ve çekirdek m_eye, saman tırnaklar m_claw.
				# Yenilenme ışıması yeni modelde de görünür: dinlenip canı eksikse çekirdek ve gövde ışır.
				foe.hp=foe.max_hp*.5;foe._calm=3.0;foe.state="chase";foe._tick_wicker(.1)
				assert(foe._heal_glow>.15)
				foe.hp=foe.max_hp;foe._calm=0.0;foe._tick_wicker(.0)
				assert(foe._heal_glow==0.0)
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.0 and body.get_aabb().size.y<2.9 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="virgo" and kind=="leaper":
				# Tohum Ekici: gövde, kanatlar ve antenler tek parça; gözler m_eye, eller m_claw, sol avuçta ışıyan tohum m_eye.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.3 and body.get_aabb().size.y<2.0 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				assert(foe._obsidian.get_shader_parameter("glass")==1.0)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else (11 if m==foe.arm_l else 10)))
			elif zone=="virgo" and kind=="caster":
				# Arşivci: cüppe, kitap ve külahlı baş tek parça; gözler m_eye, kitabı tutan eller m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>2.0 and body.get_aabb().size.y<2.7 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="virgo" and kind=="shade":
				# Orakçı: cüppe ve kapüşon tek parça; maske gözleri m_eye, eller ve orak ağzı m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.8 and body.get_aabb().size.y<2.4 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="leo" and kind=="brute":
				# Nemea Aslanı: gövde, alev yele, arka bacaklar ve kuyruk tek parça; gözler m_eye, ön pençe tırnakları m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.3 and body.get_aabb().size.y<2.0 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="leo" and kind=="leaper":
				# Kumserap Avcısı: gövde, baş, arka bacaklar ve kuyruk tek parça; gözler ve taç taşı m_eye, ön pençeler m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.0 and body.get_aabb().size.y<1.7 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
			elif zone=="leo" and kind=="caster":
				# Güneşhale Rahibi: cüppe, aslan başı ve hale tek parça; madalyon ve gözler m_eye, eller ve güneş küresi m_claw.
				var robe=foe.vis.find_child("Torso",true,false)
				assert(robe!=null and robe.get_aabb().size.y>2.1 and robe.get_aabb().size.y<2.8 and robe.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [robe,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==robe else 10))
			elif zone=="leo" and kind=="shade":
				# Güneşyele Yavrusu: gövde, yele ve arka bacaklar tek parça; gözler m_eye, ön pençe tırnakları m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>.9 and body.get_aabb().size.y<1.6 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
				var paw=foe.arm_r.position.y+foe.arm_r.get_aabb().position.y
				assert(paw>-.05 and paw<.2)
			elif zone=="cancer" and kind=="brute":
				# Sarmalkabuk Yengeci: kabuk ve gövde tek parça; inci ve gözbebekleri m_eye, kıskaçlar m_claw.
				var body=foe.vis.find_child("Torso",true,false)
				assert(body!=null and body.get_aabb().size.y>1.4 and body.get_aabb().size.y<2.1 and body.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [body,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==body else 10))
				var pinch=foe.arm_r.position.y+foe.arm_r.get_aabb().position.y
				assert(pinch>.0 and pinch<.8)
			elif zone=="cancer" and kind=="leaper":
				# Ay Denizanası: çan gövdede, inci m_eye; dokunaç ve ağız kolu uçları m_claw.
				var bell=foe.vis.find_child("Torso",true,false)
				assert(bell!=null and bell.get_aabb().size.y>.5 and bell.get_aabb().size.y<1.65 and bell.get_aabb().position.y>.9)   # Revizyon 6: tepedeki büyük hilal boyu 0.85 -> 1.54 yaptı; çan aynı
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [bell,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==bell else 10))
				var tip=foe.arm_r.position.y+foe.arm_r.get_aabb().position.y
				assert(tip>.15 and tip<.6)   # dokunaç uçları yere değmez
			elif zone=="cancer" and kind=="caster":
				# Dalgataç Kâhini: gövdede inciler ve gözler m_eye; kollarda yalnız eller m_claw.
				var robe=foe.vis.find_child("Torso",true,false)
				assert(robe!=null and robe.get_aabb().size.y>2.0 and robe.get_aabb().size.y<2.6 and robe.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [robe,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==robe else 10))
			elif zone=="cancer" and kind=="shade":
				# İncikabuk Askeri: gövdede inci ve gözbebekleri m_eye; kollar yalnız kıskaç (m_claw).
				var crab=foe.vis.find_child("Torso",true,false)
				assert(crab!=null and crab.get_aabb().size.y>0.9 and crab.get_aabb().size.y<1.6 and crab.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [crab,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==crab else 10))
				var pinch=foe.arm_r.position.y+foe.arm_r.get_aabb().position.y   # kıskaç yerin üstünde
				assert(pinch>0.05 and pinch<0.8)
			elif zone=="gemini" and kind=="brute":
				# Aynakalkan Muhafız: gövdede vizör ve göğüs çekirdeği m_eye; yumruklar m_claw, sol koldaki kalkan taşı m_eye; oyun aynası duruyor.
				var guard=foe.vis.find_child("Torso",true,false)
				assert(guard!=null and guard.get_aabb().size.y>2.0 and guard.get_aabb().size.y<2.6 and guard.get_aabb().position.y>-.05)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe._mirror_node!=null and foe._mirror_dome!=null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				for m in [guard,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==guard else 11 if m==foe.arm_l else 10))
				var fist=foe.arm_r.position.y+foe.arm_r.get_aabb().position.y
				assert(fist>0.2 and fist<1.2)
			elif zone=="gemini" and kind=="leaper":
				# İkizbaş Kartal: iki başlı gövde; gözler ve göğüs taşı m_eye, pençeler m_claw; tüylü kanatların ucu m_claw.
				var bird=foe.vis.find_child("Torso",true,false)
				assert(bird!=null and bird.get_aabb().size.y>1.5 and bird.get_aabb().size.y<2.0 and bird.get_aabb().position.y>-.15)   # pençe uçları ayak altına kıvrılır; kuş süzülür
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				assert(foe.arm_r.get_aabb().size.x>1.5 and foe.arm_l.get_aabb().size.x>1.5)   # geniş kanat açıklığı
				for m in [bird,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(11 if m==bird else 10))
			elif zone=="gemini" and kind=="caster":
				# Yelkanat Habercisi: asa sağ kolda; küre ve gözler m_eye, eldivenler ve asa kanatları m_claw.
				var robe=foe.vis.find_child("Torso",true,false)
				assert(robe!=null and robe.get_aabb().size.y>2.1 and robe.get_aabb().position.y>-.01)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)
				var staff=foe.arm_r.find_child("Staff",true,false)
				assert(staff is MeshInstance3D and staff.get_aabb().size.y>2.0)
				for m in [robe,foe.arm_l,foe.arm_r,staff]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==robe else (11 if m==staff else 10)))
			elif zone=="gemini" and kind=="shade":
				# Aynayüz: gümüş/gece mavisi ikiz gölge; maskelerdeki gözler ve göğüs işareti m_eye, bıçak pençeler m_claw.
				var twin=foe.vis.find_child("Torso",true,false)
				var box=twin.get_aabb()
				assert(box.size.y>1.9 and box.size.y<2.45 and box.position.y>-.01)   # Revizyon 4: büyük ayna maske boyu 2.11 -> 2.39
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==null)   # gölgelendirici varsayılanı: hafif metal parıltı
				for m in [twin,foe.arm_l,foe.arm_r]:
					var lit=0
					for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==foe.m_eye)+10*int(m.get_surface_override_material(i)==foe.m_claw)
					assert(lit==(1 if m==twin else 10))
				var tip=foe.arm_r.position.y+foe.arm_r.get_aabb().position.y   # bıçak uçları yerden yukarıda
				assert(tip>0.05 and tip<1.0)
			elif zone=="taurus" and kind=="leaper":
				# Gülburun Köstebek: alçak uzun gövde, sırtta yeşil kor kristaller; pençeler ön ayak kollarında.
				var shell=foe.vis.find_child("Torso",true,false)
				var box=shell.get_aabb()
				assert(box.size.y>1.0 and box.size.y<1.5 and box.size.z>1.5 and box.position.y>-.01)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==0.0)
				var glow=0
				for i in shell.mesh.get_surface_count():glow+=int(shell.get_surface_override_material(i)==foe.m_eye)
				for a in [foe.arm_l,foe.arm_r]:
					var claws=0
					for i in a.mesh.get_surface_count():claws+=int(a.get_surface_override_material(i)==foe.m_claw)
					assert(claws==1)
				assert(glow==1)
			elif zone=="taurus" and kind=="caster":
				# Ülker Rahibesi: asa sağ kolda, kristal yeşil kor; yedi yıldızlı hale başın üstünde.
				var robe=foe.vis.find_child("Torso",true,false)
				assert(robe!=null and robe.get_aabb().size.y>2.0 and robe.get_aabb().position.y>-.01)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==0.0)
				var staff=foe.arm_r.find_child("Staff",true,false)
				assert(staff is MeshInstance3D and staff.get_aabb().size.y>2.0)
				var lit=false
				for i in staff.mesh.get_surface_count():lit=lit or staff.get_surface_override_material(i)==foe.m_eye
				assert(lit and foe._halo!=null and foe._halo.get_child_count()==7 and foe._halo.position.y>robe.get_aabb().end.y)
			elif zone=="taurus" and kind=="shade":
				# Gül Dikeni: Boğa paletinde yosun dokusu (metalsiz), yeşil kor gözler, pembe diken pençeler.
				var bush=foe.vis.find_child("Torso",true,false)
				assert(bush!=null and bush.get_aabb().size.y>1.9 and bush.get_aabb().position.y>-.01)
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR" and foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("metal")==0.0)
				assert(foe.m_claw.albedo_color.r>foe.m_claw.albedo_color.g)
				var lit=0
				for part in [bush,foe.arm_l,foe.arm_r]:
					for i in part.mesh.get_surface_count():
						var m=part.get_surface_override_material(i)
						if m==foe.m_eye:lit+=1
						if m==foe.m_claw:lit+=10
				assert(lit==31)
			elif zone=="aries" and kind in ["shade","caster"]:
				assert(foe.arm_l.name=="ArmL" and foe.arm_r.name=="ArmR")
				assert(foe.vis.find_child("Torso",true,false)!=null)
				assert(foe.vis.get_node_or_null("ZodiacMantle")==null)
				assert(foe._obsidian!=null and foe._obsidian.get_shader_parameter("rock") is Texture2D)
				if kind=="caster":
					var orb=foe.arm_r.find_child("Orb",true,false)
					assert(orb!=null and orb.get_surface_override_material(0) is ShaderMaterial)
			else:
				var item=foe.vis.get_node("ZodiacMantle")
				assert(item.mesh.get_surface_count()==1 and item.mesh.get_aabb().size.is_finite())
				assert(item.mesh==Model._meshes[zone+"/"+kind])
			foe.hp_bar.hide()
			foe.body_root.rotation.y=.49
			stand.position=Vector3((3.5-count%8)*3.59,6.32-int(count/8.0)*3.02,0)
			count+=1
	assert(count==48)
	# Gülçakıl (golemden kopan taşçık): küçük ama okunur; yüz kristali ve gözler m_eye, boynuzlar ve pençeler m_claw. Revizyon 3: gövde alçak ve yatay (~0.85).
	var peb=Foe.new()
	peb.zone="taurus"
	peb.kind="shade"
	peb.pebble=true
	add_child(peb)
	peb.set_physics_process(false)
	peb.set_process(false)
	var rock=peb.vis.find_child("Torso",true,false)
	assert(rock!=null and rock.get_aabb().size.y>.75 and rock.get_aabb().size.y<1.6 and rock.get_aabb().position.y>-.01)
	assert(rock.get_aabb().size.z>1.25*rock.get_aabb().size.y)   # Revizyon 3: yatay gövde; Revizyon 5: üstündeki büyük gül tomurcuğu yüksekliği 0.85 -> 1.31 yaptı
	assert(peb.arm_l.name=="ArmL" and peb.arm_r.name=="ArmR" and peb.vis.get_node_or_null("ZodiacMantle")==null)
	assert(peb._obsidian!=null and peb._obsidian.get_shader_parameter("metal")==0.0)
	for m in [rock,peb.arm_l,peb.arm_r]:
		var lit=0
		for i in m.mesh.get_surface_count():lit+=int(m.get_surface_override_material(i)==peb.m_eye)+10*int(m.get_surface_override_material(i)==peb.m_claw)
		assert(lit==(11 if m==rock else 10))
	peb.queue_free()
	for i in 60:await get_tree().process_frame
	print("MODELS OK ",count)
	if DisplayServer.get_name()!="headless":
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("res://.godot/verification/models13.png")
	get_tree().quit()
