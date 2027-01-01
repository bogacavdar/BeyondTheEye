extends RefCounted
## SİLAH EVRİMLERİ (Adım 19, docs/ADIM_18_19.md §19.1)
## Koşul: silahın dört ustalık yuvasından üçü dolu + evrimin gezegeninden iki lütuf (kavuşum/karşıtlık da sayılır).
## Koşul tutunca sonraki boss yenildiğinde ödülden önce evrim kartı açılır; reddedilirse sonraki boss'ta yine gelir.
## Yolculuk başına tek evrim. Seçilen evrim run_boons'a "evo_*" kimliğiyle yazılır: kayıt, devam, iki oyunculu
## eşitleme (Net.sync_boons) ve yolculuk sonunda sıfırlanma lütuflarla aynı yoldan geçer.
## Kalıcı: görülen evrim kartları (Almanak'ta "???" yerine ad) ve alınmış evrimler (başarımlar) GameData'da.

const GameData = preload("res://scripts/game_data.gd")
const Boons = preload("res://scripts/boons.gd")
const WBoons = preload("res://scripts/weapon_boons.gd")

## name/desc: [İngilizce, Türkçe]. k: davranışın hasar katsayısı (DPS tablosuyla ayarlandı, tests/evrim_dps.gd)
const EVOS := [
	{"id": "evo_dawn", "weapon": "STAR SWORD", "planet": "Sun", "col": Color(1.0, 0.72, 0.28),
		"name": ["Dawn Blade", "Şafak Kılıcı"],
		"desc": ["Your finisher leaves a small sun. It bursts after 1.2 s, or at once when you dash through it", "Bitirici yere küçük bir güneş bırakır. Güneş 1,2 sn sonra patlar, içinden atılınca hemen patlar"]},
	{"id": "evo_midnight", "weapon": "STAR SWORD", "planet": "Moon", "col": Color(0.62, 0.72, 1.0),
		"name": ["Midnight", "Gece Yarısı"],
		"desc": ["Half a second after each finisher, a moonlight shade repeats the blow", "Her bitiriciden 0,5 sn sonra ay ışığından bir suret aynı vuruşu yineler"]},
	{"id": "evo_blackmoon", "weapon": "MOON SCYTHE", "planet": "Moon", "col": Color(0.55, 0.45, 0.95),
		"name": ["Black Full Moon", "Kara Dolunay"],
		"desc": ["Your heavy attack opens a dark moon that pulls foes into it", "Ağır saldırı yerinde kalan bir karanlık ay açar; ay düşmanları kendine çeker"]},
	{"id": "evo_harvest", "weapon": "MOON SCYTHE", "planet": "Saturn", "col": Color(0.9, 0.78, 0.45),
		"name": ["Harvest Time", "Hasat Vakti"],
		"desc": ["Hits mark foes (up to 5). Your finisher reaps the marks, extra damage for each", "Vuruşlar düşmana iz bırakır (en çok 5); bitirici izleri biçer, iz başına ek hasar"]},
	{"id": "evo_noon", "weapon": "SUN MACE", "planet": "Sun", "col": Color(1.0, 0.85, 0.35),
		"name": ["High Noon", "Öğle Güneşi"],
		"desc": ["Hold heavy to charge. At full charge a giant ring of light comes down", "Ağır basılı tutulunca dolar; tam dolunca dev bir ışık halkası iner"]},
	{"id": "evo_thunder", "weapon": "SUN MACE", "planet": "Jupiter", "col": Color(1.0, 0.86, 0.5),
		"name": ["Thunderclap", "Gök Gürültüsü"],
		"desc": ["Every strike on the ground sends chain lightning to the three nearest foes", "Yere her vuruş en yakın üç düşmana yıldırım zinciri yollar"]},
	{"id": "evo_perihelion", "weapon": "COMET SPEAR", "planet": "Mercury", "col": Color(0.55, 1.0, 0.88),
		"name": ["Perihelion", "Günberi"],
		"desc": ["Your heavy attack plants the spear. Dash to warp to it, cutting everything on the way", "Ağır saldırıda mızrak saplanıp kalır; atılınca mızrağa ışınlanır ve yol boyunca kesersin"]},
	{"id": "evo_undertow", "weapon": "COMET SPEAR", "planet": "Neptune", "col": Color(0.35, 0.65, 1.0),
		"name": ["Deep Current", "Derin Akıntı"],
		"desc": ["Thrusts open a water lane. Foes in it slow down and drift towards each other", "Saplamalar su yolu açar; yoldaki düşman yavaşlar ve birbirine doğru sürüklenir"]},
	{"id": "evo_ember", "weapon": "METEOR CHAIN", "planet": "Mars", "col": Color(1.0, 0.42, 0.2),
		"name": ["Ember Orbit", "Kor Yörünge"],
		"desc": ["Hits gather embers orbiting you (up to 3). Your heavy attack hurls them all", "Vurdukça çevrende dönen kor meteorlar birikir (en çok 3); ağır saldırı hepsini fırlatır"]},
	{"id": "evo_ring", "weapon": "METEOR CHAIN", "planet": "Saturn", "col": Color(0.92, 0.82, 0.55),
		"name": ["The Ring", "Halka"],
		"desc": ["Hitting with the chain's tip deals 35% more damage, with its base 20% less. The ring at the tip shows where", "Zincirin ucuyla vurmak %35 fazla, dibiyle vurmak %20 az hasar verir; uçtaki halka görünür"]},
	{"id": "evo_archer", "weapon": "CENTAUR BOW", "planet": "Jupiter", "col": Color(1.0, 0.75, 0.42),
		"name": ["Archer's Constellation", "Nişancı Takımyıldızı"],
		"desc": ["Hits pin stars on foes. At the fifth star, lines join them and they burst", "İsabetler düşmanlara yıldız takar; beşinci yıldızda aralarında çizgiler çekilir ve patlar"]},
	{"id": "evo_rose", "weapon": "CENTAUR BOW", "planet": "Venus", "col": Color(1.0, 0.5, 0.66),
		"name": ["Rose Arrow", "Gül Oku"],
		"desc": ["Arrows bloom thorned roses where they land. Roses slow foes; a foe dying beside one gives 1 health", "Oklar saplandığı yerde dikenli gül açar; gül çevresini yavaşlatır, gülün yanında ölen düşman 1 can verir"]},
]

## Davranışı yazılmış evrimler; yalnız bunlar kart olarak gelir (pilot: kılıç ve yay, sonra kalan sekiz)
const READY := ["evo_dawn", "evo_midnight", "evo_blackmoon", "evo_harvest", "evo_noon", "evo_thunder",
	"evo_perihelion", "evo_undertow", "evo_ember", "evo_ring", "evo_archer", "evo_rose"]

## Hasar katsayıları (silahın kendi vuruş hasarına oranla). tests/evrim_dps.gd ile +%15..+%25 bandına ayarlandı.
const K := {
	"dawn_sun": 0.61,          # bitiricinin bıraktığı güneşin patlaması
	"midnight": 0.5,          # suretin yinelediği vuruş
	"archer_burst": 0.2,      # beşinci yıldızda her yıldız başına patlama
	"rose_tick": 0.0,         # gül hasar vermez; yavaşlatır ve can verir
	"rose_slow": 0.45,        # gül çevresinde hız çarpanı
	"rose_bonus": 0.1,       # yavaşlamış düşmana okların ek hasarı
	"blackmoon": 1.8,         # karanlık ayın sonundaki çöküş (ağır vuruşa oranla)
	"harvest": 0.23,           # bitiricinin iz başına biçme hasarı
	"noon": 1.5,              # tam dolunca inen ışık halkası (ağır vuruşa oranla)
	"thunder": 0.34,          # yıldırım zincirinin her halkası
	"perihelion": 2.0,        # ışınlanırken yol boyunca kesme (ağır vuruşa oranla)
	"undertow": 0.23,         # su yolunun ilk dokunuşu
	"ember": 2.75,            # fırlatılan her kor meteor (ilk kombo vuruşuna oranla)
	"ring_tip": 1.35,          # zincirin ucuyla vuruş
	"ring_base": 0.8,         # zincirin dibiyle vuruş
}


static func get_evo(id: String) -> Dictionary:
	for e in EVOS:
		if String(e["id"]) == id:
			return e
	return {}


static func t(pair: Array) -> String:
	return String(pair[1]) if TranslationServer.get_locale().begins_with("tr") else String(pair[0])


static func is_evo(id: String) -> bool:
	return id.begins_with("evo_") and id != "evo_skip"


## Bu yolculuğun evrimi (yoksa ""); silah tutmuyorsa (ikinci oyuncunun başka silahı) ""
static func current(owned: Array) -> String:
	for id in owned:
		if is_evo(String(id)):
			return String(id)
	return ""


static func current_for(owned: Array, weapon: String) -> String:
	var id := current(owned)
	if id == "":
		return ""
	return id if String(get_evo(id).get("weapon", "")) == weapon else ""


static func slots_filled(owned: Array, weapon: String) -> int:
	var s := {}
	for id in owned:
		var b := WBoons.get_boon(String(id))
		if not b.is_empty() and String(b["weapon"]) == weapon:
			s[String(b["slot"])] = true
	return s.size()


static func planet_count(owned: Array, planet: String) -> int:
	var n := 0
	for id in owned:
		var b: Dictionary = Boons.get_boon(String(id))
		if b.is_empty():
			continue
		if String(b.get("planet", "")) == planet or String(b.get("planet2", "")) == planet:
			n += 1
	return n


## Koşulu tutan evrimler (kart için). Yolculukta evrim alındıysa boş.
static func offer_list(weapon: String, owned: Array) -> Array:
	if current(owned) != "":
		return []
	var out: Array = []
	if slots_filled(owned, weapon) < 3:
		return out
	for e in EVOS:
		if String(e["weapon"]) == weapon and READY.has(String(e["id"])) and planet_count(owned, String(e["planet"])) >= 2:
			out.append(e)
	return out


## Kartların altındaki ilerleme satırı: en yakın evrim. Görülmemiş evrimin adı "???". En az iki adım atılmadıysa "".
static func progress_line(weapon: String, owned: Array) -> String:
	if current(owned) != "":
		return ""
	var sl := mini(slots_filled(owned, weapon), 3)
	var best: Dictionary = {}
	var bp := -1
	for e in EVOS:
		if String(e["weapon"]) != weapon or not READY.has(String(e["id"])):
			continue
		var p := mini(planet_count(owned, String(e["planet"])), 2)
		if p > bp:
			bp = p
			best = e
	if best.is_empty() or sl + bp < 2:
		return ""
	var nm := t(best["name"]) if GameData.evo_seen.has(String(best["id"])) else "???"
	var pl: String = TranslationServer.translate(String(Boons.PLANETS[String(best["planet"])]["name"])).capitalize()
	return TranslationServer.translate("Evolution: %s  %d/3 masteries, %d/2 %s") % [nm, sl, bp, pl]


static func card(e: Dictionary) -> Dictionary:
	return {"id": e["id"], "planet": e["planet"], "evo": true, "weapon_name": e["weapon"],
		"glyph": String(Boons.PLANETS[String(e["planet"])]["glyph"]), "name": t(e["name"]), "desc": t(e["desc"])}


static func skip_card() -> Dictionary:
	return {"id": "evo_skip", "planet": "Saturn", "evo": true, "glyph": "…", "name": TranslationServer.translate("Not Yet"), "desc": TranslationServer.translate("The card returns after the next boss")}


## Kart görüldü (Almanak'ta adı açılır)
static func mark_seen(ids: Array) -> void:
	for id in ids:
		if not GameData.evo_seen.has(String(id)):
			GameData.evo_seen.append(String(id))


## Evrim alındı: kalıcı kayıt ve başarımlar (ilk evrim, bir silahın iki evrimi, 12 evrimin tamamı)
static func record(id: String) -> void:
	mark_seen([id])
	if not GameData.evo_got.has(id):
		GameData.evo_got.append(id)
	var Ach = load("res://scripts/achievements.gd")
	Ach.unlock("EVO_FIRST")
	var w := String(get_evo(id)["weapon"])
	var n := 0
	for e in EVOS:
		if String(e["weapon"]) == w and GameData.evo_got.has(String(e["id"])):
			n += 1
	if n >= 2:
		Ach.unlock("EVO_PAIR")
	if GameData.evo_got.size() >= EVOS.size():
		Ach.unlock("EVO_ALL")


# ---------------------------------------------------------------- görünüş

## Evrilmiş silah: yeni büyük siluet parçaları (taç, hilal, halka, çiçek...) ve gezegenin rengi
static func decorate(g: Node3D, id: String) -> void:
	if id == "" or g == null:
		return
	var e := get_evo(id)
	var c: Color = e.get("col", Color.WHITE)
	var glow := StandardMaterial3D.new()
	glow.albedo_color = c
	glow.emission_enabled = true
	glow.emission = c
	glow.emission_energy_multiplier = 4.0
	var gold := StandardMaterial3D.new()
	gold.albedo_color = Color(0.95, 0.75, 0.35)
	gold.metallic = 0.9
	gold.roughness = 0.3
	var dark := StandardMaterial3D.new()
	dark.albedo_color = Color(0.08, 0.08, 0.16)
	dark.metallic = 0.6
	dark.roughness = 0.35
	var n0 := g.get_child_count()   # yalnız eski silahın parçaları evrim rengine döner (yeni malzemeler korunur)
	match id:
		"evo_dawn":
			# güneş tacı: balçakta ışınlı büyük disk, bıçak ucunda ikinci küçük güneş
			_add(g, _torus(0.2, 0.035), Vector3(0, 0.2, 0), gold, Vector3(PI * 0.5, 0, 0))
			_add(g, _cyl(0.17, 0.03), Vector3(0, 0.2, 0), glow, Vector3(PI * 0.5, 0, 0))
			for i in 10:
				var a := TAU * float(i) / 10.0
				_add(g, _cone(0.04, 0.26), Vector3(cos(a) * 0.32, 0.2 + sin(a) * 0.32, 0), gold, Vector3(0, 0, a - PI * 0.5))
			_add(g, _sphere(0.09), Vector3(0, 1.62, 0), glow)
			_add(g, _box(Vector3(0.16, 1.1, 0.02)), Vector3(0, 0.86, 0), glow)
		"evo_midnight":
			# hilal muhafaza; iki ince ay ışığı kenarın arası sivri uçlu koyu mavi çelik bıçak (Adım 19 düzeltmesi)
			for i in 9:
				var tt := float(i) / 8.0
				var a := lerpf(-1.25, 1.25, tt)
				_add(g, _box(Vector3(0.1, lerpf(0.04, 0.13, 1.0 - absf(tt - 0.5) * 2.0), 0.03)), Vector3(sin(a) * 0.38, 0.18 + cos(a) * 0.2 - 0.12, 0), gold, Vector3(0, 0, -a))
			var steel := StandardMaterial3D.new()
			steel.albedo_color = Color(0.16, 0.22, 0.48)
			steel.metallic = 0.85
			steel.roughness = 0.25
			steel.emission_enabled = true
			steel.emission = Color(0.1, 0.16, 0.4)
			steel.emission_energy_multiplier = 0.6
			_add(g, _box(Vector3(0.2, 1.2, 0.035)), Vector3(0, 0.82, 0), steel)
			var tip := PrismMesh.new()
			tip.size = Vector3(0.2, 0.34, 0.035)
			_add(g, tip, Vector3(0, 1.59, 0), steel)
			_add(g, _box(Vector3(0.028, 1.22, 0.045)), Vector3(0.1, 0.82, 0), glow)
			_add(g, _box(Vector3(0.028, 1.22, 0.045)), Vector3(-0.1, 0.82, 0), glow)
			_add(g, _box(Vector3(0.02, 1.0, 0.05)), Vector3(0, 0.8, 0), gold)
		"evo_archer":
			# kollarda takımyıldız: uçlarda dört köşeli yıldızlar, aralarında ışık çizgisi; tutamakta taç halkası
			for sd: float in [1.0, -1.0]:
				for k in 3:
					var p := Vector3(0, (0.3 + 0.26 * float(k)) * sd, 0.03 * float((k + 1) * (k + 1)) - 0.18)
					_add(g, _sphere(0.055 + 0.02 * float(k)), p, glow)
				_add(g, _cone(0.05, 0.3), Vector3(0, 0.98 * sd, 0.3), glow, Vector3(0 if sd > 0.0 else PI, 0, 0))
			_add(g, _torus(0.16, 0.03), Vector3(0, 0, 0), gold, Vector3(0, 0, PI * 0.5))
			_add(g, _box(Vector3(0.015, 1.7, 0.015)), Vector3(0, 0, -0.18), glow)
		"evo_rose":
			# tutamakta açmış gül; kollar kalın bordo sarmaşık, dışa bakan belirgin dikenler (Adım 19 düzeltmesi)
			for k in 6:
				var a := TAU * float(k) / 6.0
				_add(g, _sphere(0.07), Vector3(0, sin(a) * 0.08, -0.08 + cos(a) * 0.08), glow)
			_add(g, _sphere(0.06), Vector3(0, 0, -0.1), gold)
			var vine := StandardMaterial3D.new()
			vine.albedo_color = Color(0.5, 0.07, 0.17)
			vine.roughness = 0.55
			vine.emission_enabled = true
			vine.emission = Color(0.45, 0.05, 0.15)
			vine.emission_energy_multiplier = 0.7
			var thorn := StandardMaterial3D.new()
			thorn.albedo_color = Color(1.0, 0.55, 0.68)
			thorn.emission_enabled = true
			thorn.emission = Color(1.0, 0.4, 0.58)
			thorn.emission_energy_multiplier = 1.6
			for sd: float in [1.0, -1.0]:
				var prev := Vector3(0, 0.1 * sd, 0)
				for k in range(1, 5):
					var p := Vector3(0, (0.1 + 0.16 * float(k)) * sd, 0.028 * float(k * k))
					var seg := _add(g, _box(Vector3(0.1, prev.distance_to(p) + 0.04, 0.08)), (prev + p) * 0.5, vine)
					seg.rotation.x = atan2(p.z - prev.z, p.y - prev.y)
					# diken: kolun sırtından (−Z, okçunun karşısı) ve yanlarından dışa
					_add(g, _cone(0.035, 0.16), p + Vector3(0, 0, -0.06), thorn, Vector3(-PI * 0.5, 0, 0))
					_add(g, _cone(0.03, 0.13), (prev + p) * 0.5 + Vector3(0.06 * (1.0 if k % 2 == 0 else -1.0), 0, -0.02), thorn, Vector3(0, 0, -PI * 0.5 if k % 2 == 0 else PI * 0.5))
					prev = p
				_add(g, _box(Vector3(0.02, 0.22, 0.1)), Vector3(0, 0.32 * sd, -0.12), glow, Vector3(0.5 * sd, 0, 0))
		"evo_blackmoon":
			# hilalin yerine kara dolunay: sapın ucunda koyu büyük disk, çevresinde ince ışık halkası, iki yanda küçük aylar
			_add(g, _cyl(0.42, 0.04), Vector3(0, 1.45, 0), dark, Vector3(PI * 0.5, 0, 0))
			_add(g, _torus(0.44, 0.04), Vector3(0, 1.45, 0), glow, Vector3(PI * 0.5, 0, 0))
			_add(g, _sphere(0.08), Vector3(0.6, 1.2, 0), glow)
			_add(g, _sphere(0.06), Vector3(-0.58, 1.7, 0), glow)
		"evo_harvest":
			# hasat orağı: sapa bilezikle bağlı, aşağı kıvrılan ikinci altın orak ağzı (Adım 19 düzeltmesi: dağınık parça yok)
			_add(g, _cyl(0.05, 0.08), Vector3(0, 0.87, 0), gold)
			var cc := Vector3(-0.45, 0.95, 0)
			var n := 14
			for i in n:
				var a0 := lerpf(-0.17, -1.75, float(i) / float(n))
				var a1 := lerpf(-0.17, -1.75, float(i + 1) / float(n))
				var p0 := cc + Vector3(cos(a0), sin(a0), 0) * 0.45
				var p1 := cc + Vector3(cos(a1), sin(a1), 0) * 0.45
				var w := lerpf(0.11, 0.025, float(i) / float(n - 1))
				var seg := _add(g, _box(Vector3(p0.distance_to(p1) + 0.02, w, 0.02)), (p0 + p1) * 0.5, gold)
				seg.rotation.z = atan2(p1.y - p0.y, p1.x - p0.x)
			_add(g, _box(Vector3(0.02, 0.5, 0.025)), Vector3(-0.3, 0.62, 0), glow, Vector3(0, 0, 0.75))
		"evo_noon":
			# öğle güneşi: başın çevresinde geniş ışın tacı ve büyük halka
			_add(g, _torus(0.5, 0.05), Vector3(0, 0.95, 0), gold, Vector3(PI * 0.5, 0, 0))
			for i in 12:
				var a := TAU * float(i) / 12.0
				_add(g, _cone(0.05, 0.34), Vector3(cos(a) * 0.68, 0.95 + sin(a) * 0.68, 0), glow, Vector3(0, 0, a - PI * 0.5))
		"evo_thunder":
			# gök gürültüsü: gürz başını çevreleyen, boyları farklı üç yıldırım biçimli metal çıkıntı (Adım 19 düzeltmesi: asimetrik)
			var hc := Vector3(0, 0.95, 0)
			for spec in [[0.55, 0.62, 1.0], [2.35, 0.48, -1.0], [4.2, 0.38, 1.0]]:
				var ang: float = spec[0]
				var ln: float = spec[1]
				var flip: float = spec[2]
				var out := Vector3(cos(ang), sin(ang), 0)
				var sd := Vector3(-out.y, out.x, 0) * flip
				var pts := [hc + out * 0.22, hc + out * (0.22 + ln * 0.45) + sd * 0.12, hc + out * (0.22 + ln * 0.6) - sd * 0.06, hc + out * (0.22 + ln)]
				for k in 3:
					var a: Vector3 = pts[k]
					var b: Vector3 = pts[k + 1]
					var seg := _add(g, _box(Vector3(lerpf(0.09, 0.045, float(k) / 2.0), a.distance_to(b) + 0.03, 0.05)), (a + b) * 0.5, gold)
					seg.rotation.z = atan2(-(b.x - a.x), b.y - a.y)
				_add(g, _cone(0.04, 0.12), pts[3] + out * 0.05, glow, Vector3(0, 0, atan2(-out.x, out.y)))
		"evo_perihelion":
			# günberi: uzun, geniş kanatlı uç ve uçta kor halkası
			_add(g, _cone(0.14, 0.7), Vector3(0, 2.05, 0), glow)
			for sd: float in [1.0, -1.0]:
				_add(g, _box(Vector3(0.32, 0.05, 0.03)), Vector3(0.16 * sd, 1.72, 0), gold, Vector3(0, 0, 0.5 * sd))
			_add(g, _torus(0.2, 0.03), Vector3(0, 1.9, 0), glow, Vector3(PI * 0.5, 0, 0))
		"evo_undertow":
			# derin akıntı: üç dişli zıpkın ucu ve sapa dolanan su sarmalı
			for sd: float in [-1.0, 0.0, 1.0]:
				_add(g, _cone(0.05, 0.4), Vector3(0.14 * sd, 1.95 - absf(sd) * 0.08, 0), glow)
			_add(g, _box(Vector3(0.34, 0.05, 0.04)), Vector3(0, 1.72, 0), gold)
			# sapa dolanan kesintisiz turkuaz su şeridi (Adım 19 düzeltmesi: noktalar yerine birbirine değen kısa parçalar)
			var wm := StandardMaterial3D.new()
			wm.albedo_color = Color(0.35, 0.95, 0.95)
			wm.emission_enabled = true
			wm.emission = Color(0.25, 0.85, 0.95)
			wm.emission_energy_multiplier = 2.5
			var prevw := Vector3(0.07, 0.15, 0)
			for k in range(1, 33):
				var a := float(k) * 0.42
				var pw := Vector3(cos(a) * 0.07, 0.15 + 0.045 * float(k), sin(a) * 0.07)
				var sg := _add(g, _cyl(0.022, prevw.distance_to(pw) + 0.02), (prevw + pw) * 0.5, wm)
				sg.basis = _along(pw - prevw)
				prevw = pw
		"evo_ember":
			# kor yörünge: meteor taşının çevresinde üç küçük kor ve kalın halka
			_add(g, _torus(0.24, 0.035), Vector3(0.22, 1.05, 0), gold, Vector3(PI * 0.5, 0, 0))
			for k in 3:
				var a := TAU * float(k) / 3.0
				_add(g, _sphere(0.07), Vector3(0.22 + cos(a) * 0.34, 1.05 + sin(a) * 0.34, 0), glow)
		"evo_ring":
			# halka: zincirin ucunda kalın, eğik metal Satürn halkası; içinde ince ışık çizgisi (Adım 19 düzeltmesi)
			var rt := TorusMesh.new()
			rt.inner_radius = 0.26
			rt.outer_radius = 0.44
			rt.rings = 32
			rt.ring_segments = 8
			var ringm := _add(g, rt, Vector3(0.22, 1.05, 0), gold, Vector3(0.4, 0, 0.3))
			ringm.scale = Vector3(1, 0.35, 1)
			_add(g, _torus(0.25, 0.025), Vector3(0.22, 1.05, 0), glow, Vector3(0.4, 0, 0.3))
		_:
			_add(g, _torus(0.18, 0.03), Vector3(0, 0.3, 0), glow, Vector3(PI * 0.5, 0, 0))
	# gezegen renginde ince kenar ışığı: eski parlak parçalar da evrim rengine döner
	for ci in n0:
		var ch := g.get_child(ci)
		if ch is MeshInstance3D:
			var m := (ch as MeshInstance3D).material_override as StandardMaterial3D
			if m != null and m.emission_enabled and m != glow:
				var m2 := m.duplicate() as StandardMaterial3D
				m2.albedo_color = c
				m2.emission = c
				(ch as MeshInstance3D).material_override = m2


static func _add(root: Node3D, mesh: Mesh, pos: Vector3, m: Material, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.position = pos
	mi.rotation = rot
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.name = "Evo%d" % root.get_child_count()   # her parça ayrı ad (aynı adlı kardeşler @MeshInstance3D@ olur)
	root.add_child(mi)
	return mi


## +Y ekseni verilen yöne bakan taban (silindir parçalarını bir doğru boyunca dizmek için)
static func _along(d: Vector3) -> Basis:
	var y := d.normalized()
	var x := y.cross(Vector3.FORWARD)
	if x.length() < 0.01:
		x = y.cross(Vector3.RIGHT)
	x = x.normalized()
	return Basis(x, y, x.cross(y).normalized()).orthonormalized()


static func _box(s: Vector3) -> BoxMesh:
	var b := BoxMesh.new()
	b.size = s
	return b


static func _cyl(r: float, h: float) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = r
	c.bottom_radius = r
	c.height = h
	c.radial_segments = 20
	return c


static func _cone(r: float, h: float) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = 0.0
	c.bottom_radius = r
	c.height = h
	c.radial_segments = 8
	return c


static func _sphere(r: float) -> SphereMesh:
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0
	s.radial_segments = 12
	s.rings = 6
	return s


static func _torus(r: float, w: float) -> TorusMesh:
	var t := TorusMesh.new()
	t.inner_radius = r - w * 0.5
	t.outer_radius = r + w * 0.5
	t.rings = 24
	t.ring_segments = 6
	return t


## Kahramanın silah modelini (evrim değiştiyse) yeniden kurar
static func rebuild(h) -> void:
	if h == null or not is_instance_valid(h) or h.blade_pivot == null:
		return
	if h.sword != null and is_instance_valid(h.sword):
		h.sword.queue_free()
	var Weapons = load("res://scripts/celestial_weapons.gd")
	var col: Color = h._col
	if h.evo != "":
		col = get_evo(h.evo)["col"]
	h.sword = Weapons.build(h.weapon_id, col)
	h.sword.position = Vector3(0, 0, -0.18)
	h.blade_pivot.add_child(h.sword)
	decorate(h.sword, h.evo)


## Evrim anı (1,5 sn; oyunu durdurmaz, tuşla beklemez): silah ışıkla değişir, adı ekranda
static func ceremony(h, room) -> void:
	if h == null or not is_instance_valid(h) or h.evo == "":
		return
	var e := get_evo(h.evo)
	var c: Color = e["col"]
	var J = load("res://scripts/juice.gd")
	J.ring_wave(h.get_parent(), h.global_position + Vector3(0, 0.2, 0), c, 4.0, 0.6)
	Fx.flash_light(h.global_position + Vector3(0, 2.0, 0), c, 4.0, 7.0, 1.0)
	Fx.sparks(h.global_position + Vector3(0, 1.4, 0), Vector3.UP, true)
	Sfx.play("evo_ascend", -5.0, 0.0, 0)
	if room != null and room.get("hud") != null:
		room.hud.banner(t(e["name"]).to_upper(), t(e["desc"]))
	if h.sword != null and is_instance_valid(h.sword):
		h.sword.scale = Vector3.ONE * 0.2
		var tw: Tween = h.sword.create_tween()
		tw.tween_property(h.sword, "scale", Vector3.ONE * 1.25, 0.6).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(h.sword, "scale", Vector3.ONE, 0.9)


# ---------------------------------------------------------------- oynanış kancaları (hero_base çağırır)

static func _st(h) -> Dictionary:
	if not h.has_meta("evo_st"):
		h.set_meta("evo_st", {})
	return h.get_meta("evo_st")


## Yakın dövüş vuruşu çözüldükten sonra (bitirici, ağır vb.)
static func on_strike(h, finisher: bool, heavy: bool, kind: String, bonus: float, xm: float, rng: float, half_arc: float) -> void:
	match String(h.evo):
		"evo_dawn":
			if finisher and not heavy and kind == "combo":
				var s := DawnSun.new()
				s.hero = h
				s.dmg = float(h.calc_damage(float(h._atk["dmg"]) * float(K["dawn_sun"]), bonus, xm)[0])
				h.get_parent().add_child(s)
				s.global_position = h.global_position + (h.aim as Vector3) * rng * 0.8
		"evo_midnight":
			if finisher and not heavy and kind == "combo":
				var m := MidnightShade.new()
				m.hero = h
				m.base = float(h._atk["dmg"]) * float(K["midnight"])
				m.bonus = bonus
				m.xm = xm
				m.rng = rng
				m.half_arc = half_arc
				m.a0 = float(h._atk["a0"])
				m.a1 = float(h._atk["a1"])
				m.kb = float(h._atk["kb"])
				m.aim = h.aim
				m.sw_basis = h.pivot.global_transform.basis
				h.get_parent().add_child(m)
				m.global_position = h.global_position
		"evo_blackmoon":
			if heavy:
				var bm := BlackMoon.new()
				bm.hero = h
				bm.dmg = float(h.calc_damage(float(h._atk["dmg"]) * float(K["blackmoon"]), bonus, xm)[0])
				h.get_parent().add_child(bm)
				bm.global_position = h.global_position + (h.aim as Vector3) * minf(rng, 2.6)
		"evo_harvest":
			if finisher and not heavy:
				var reaped := 0
				for e in h.get_tree().get_nodes_in_group("enemies"):
					if not is_instance_valid(e) or e.dead or not e.has_meta("harvest"):
						continue
					var to: Vector3 = e.global_position - h.global_position
					to.y = 0.0
					if to.length() > 7.0:
						continue
					var n := int(e.get_meta("harvest"))
					e.remove_meta("harvest")
					var mk = e.get_node_or_null("HarvestMarks")
					if mk != null:
						mk.queue_free()
					var d: float = float(h.calc_damage(float(h._atk["dmg"]) * float(K["harvest"]) * float(n), bonus, xm)[0])
					e.take_hit(d, to.normalized() if to.length() > 0.1 else h.aim, 1.0, false)
					h._on_dealt(d, e)
					Fx.sparks(e.global_position + Vector3(0, 1.2, 0), Vector3.UP, true)
					reaped += n
				if reaped > 0:
					Sfx.play("ev_harvest", -8.0, 0.05, 60)
		"evo_thunder":
			if heavy or finisher:
				var near: Array = []
				var hp: Vector3 = h.global_position
				for e in h.get_tree().get_nodes_in_group("enemies"):
					if is_instance_valid(e) and not e.dead and e.global_position.distance_to(hp) < 8.0:
						near.append(e)
				near.sort_custom(func(a, b): return a.global_position.distance_to(hp) < b.global_position.distance_to(hp))
				var from: Vector3 = hp + (h.aim as Vector3) * rng * 0.6 + Vector3(0, 0.3, 0)
				var dd: float = float(h.calc_damage(float(h._atk["dmg"]) * float(K["thunder"]), bonus, xm)[0])
				for i in mini(3, near.size()):
					var e = near[i]
					var to: Vector3 = e.global_position + Vector3(0, 1.1, 0)
					_bolt(h.get_parent(), from, to)
					var dir: Vector3 = to - from
					dir.y = 0.0
					e.take_hit(dd, dir.normalized() if dir.length() > 0.05 else h.aim, 0.5, false)
					h._on_dealt(dd, e)
					from = to
				if not near.is_empty():
					Sfx.play("ev_thunder", -10.0, 0.08, 60)
		"evo_perihelion":
			if heavy:
				var s := _st(h)
				var old = s.get("spear")
				if old != null and is_instance_valid(old):
					old.queue_free()
				var sp := PlantedSpear.new()
				sp.dmg = float(h.calc_damage(float(h._atk["dmg"]) * float(K["perihelion"]), bonus, xm)[0])
				h.get_parent().add_child(sp)
				sp.global_position = h.global_position + (h.aim as Vector3) * (rng + 0.4)
				s["spear"] = sp
		"evo_undertow":
			if not heavy:
				var ln := WaterLane.new()
				ln.hero = h
				ln.length = rng + 1.6
				ln.dmg = float(h.calc_damage(float(h._atk["dmg"]) * float(K["undertow"]), bonus, xm)[0])
				h.get_parent().add_child(ln)
				ln.global_position = Vector3(h.global_position.x, 0.0, h.global_position.z)
				ln.rotation.y = atan2(-(h.aim as Vector3).x, -(h.aim as Vector3).z)
		"evo_ring":
			# Adım 19 düzeltmesi: uç bölgesi görünür. Yayın en dışında 25 cm kalınlığında düz altın şerit (parlamaz)
			var SlashFx = load("res://scripts/slash_fx.gd")
			var bd = SlashFx.band(float(h._atk["a0"]), float(h._atk["a1"]), maxf(rng - 0.25, 0.3), rng, Color(1.0, 0.8, 0.3, 0.85), 0.32)
			h.get_parent().add_child(bd)
			bd.global_transform = Transform3D(h.pivot.global_transform.basis, h.global_position + Vector3(0, 1.0, 0))
		"evo_ember":
			if heavy:
				var s := _st(h)
				var d: float = float(h.calc_damage(float(h.kit["combo"][0]["dmg"]) * float(K["ember"]), bonus, xm)[0])
				var k := 0
				for em in s.get("embers", []):
					if is_instance_valid(em):
						em.launch(d, h.aim, 0.12 * float(k))   # sırayla: üç kor aynı karede aynı hedefe binmez
						k += 1
				s["embers"] = []


## Her isabet (yakın ve ok)
static func on_hit(h, e, dmg: float, heavy: bool) -> void:
	if e == null or not is_instance_valid(e):
		return
	match String(h.evo):
		"evo_archer":
			var s := _st(h)
			var stars: Array = s.get("stars", [])
			if not e.dead:
				var pin := StarPin.new()
				e.add_child(pin)
				pin.position = Vector3(randf_range(-0.3, 0.3), 1.6 + 0.25 * float(stars.size()), randf_range(-0.3, 0.3))
				stars.append([e, pin])
			s["stars"] = stars
			if stars.size() >= 5:
				s["stars"] = []
				var c := Constellation.new()
				c.hero = h
				c.stars = stars
				c.dmg = float(h.calc_damage(float(h.kit["combo"][0]["dmg"]) * float(K["archer_burst"]), 0.0, 1.0)[0])
				h.get_parent().add_child(c)
		"evo_rose":
			var s := _st(h)
			var roses: Array = s.get("roses", [])
			roses = roses.filter(func(r): return is_instance_valid(r))
			var near := false
			for r in roses:
				if (r.global_position - e.global_position).length() < 1.6:
					near = true
			if not near and roses.size() < 5:
				var r := Rose.new()
				r.hero = h
				h.get_parent().add_child(r)
				r.global_position = Vector3(e.global_position.x, 0.02, e.global_position.z)
				roses.append(r)
			s["roses"] = roses
		"evo_harvest":
			if not heavy and not e.dead:
				var n := mini(int(e.get_meta("harvest", 0)) + 1, 5)
				e.set_meta("harvest", n)
				var mk = e.get_node_or_null("HarvestMarks")
				if mk == null:
					mk = HarvestMarks.new()
					mk.name = "HarvestMarks"
					e.add_child(mk)
				mk.count = n
		"evo_ember":
			if not heavy:
				var s := _st(h)
				var emb: Array = s.get("embers", [])
				emb = emb.filter(func(x): return is_instance_valid(x))
				var now := Time.get_ticks_msec() / 1000.0
				if emb.size() < 3 and float(s.get("ember_cd", 0.0)) < now:
					s["ember_cd"] = now + 0.3
					var em := Ember.new()
					em.hero = h
					em.phase = TAU * float(emb.size()) / 3.0
					h.get_parent().add_child(em)
					em.global_position = h.global_position + Vector3(0, 1.0, 0)
					emb.append(em)
				s["embers"] = emb


## Ok hasarı çarpanı (Gül Oku: yavaşlamış düşmana ek hasar)
static func arrow_mult(h, e) -> float:
	if String(h.evo) == "evo_rose" and e != null and is_instance_valid(e) and e.has_meta("rose_t") and float(e.get_meta("rose_t")) > Time.get_ticks_msec() / 1000.0:
		return 1.0 + float(K["rose_bonus"])
	return 1.0


static func on_dash(h) -> void:
	var s := _st(h)
	s["dash_until"] = Time.get_ticks_msec() / 1000.0 + float(h.DASH_TIME) + 0.05
	if String(h.evo) == "evo_perihelion":
		var sp = s.get("spear")
		if sp != null and is_instance_valid(sp):
			s["spear"] = null
			var a: Vector3 = h.global_position
			var b: Vector3 = sp.global_position
			b.y = a.y
			var ab := b - a
			# yol boyunca kes: doğru parçasına 1,2 m'den yakın her düşman
			for e in h.get_tree().get_nodes_in_group("enemies"):
				if not is_instance_valid(e) or e.dead:
					continue
				var p: Vector3 = e.global_position
				p.y = a.y
				var tt := clampf((p - a).dot(ab) / maxf(ab.length_squared(), 0.01), 0.0, 1.0)
				if p.distance_to(a + ab * tt) < 1.2 + float(e.radius):
					e.take_hit(float(sp.dmg), ab.normalized() if ab.length() > 0.1 else h.aim, 1.0, true)
					h._on_dealt(float(sp.dmg), e)
			_trail(h.get_parent(), a, b, get_evo("evo_perihelion")["col"])
			h.global_position = b
			Sfx.play("ev_warp", -7.0, 0.03, 0)
			sp.queue_free()


## Halka: zincirin ucuyla vuruş %35 fazla, dibiyle %20 az (menzilin dış %40'ı uç, içteki %35'i dip)
static func reach_mult(h, dist: float, rng: float) -> float:
	if String(h.evo) != "evo_ring":
		return 1.0
	if dist >= rng * 0.6:
		Sfx.play("ev_ring_tip", -12.0, 0.06, 70)
		return float(K["ring_tip"])
	if dist <= rng * 0.35:
		return float(K["ring_base"])
	return 1.0


## Her kare (kahramanın _physics_process başında). Öğle Güneşi: ağır basılı tutuldukça dolar
## (dokunmatikte ağır düğmesi parmak kalkana dek basılı kalır, aynı yol çalışır)
static func tick(h, delta: float) -> void:
	if String(h.evo) != "evo_noon":
		return
	var s := _st(h)
	var ch: float = float(s.get("noon", 0.0))
	var held: bool = h._held("heavy") and not h.dead
	if not held:
		s["noon_lock"] = false
	if held and not bool(s.get("noon_lock", false)):
		ch = minf(ch + delta, 1.0)
	else:
		ch = maxf(ch - delta * 2.5, 0.0)
	var vis = s.get("noon_vis")
	if ch > 0.2 and (vis == null or not is_instance_valid(vis)):
		vis = NoonCharge.new()
		h.add_child(vis)
		s["noon_vis"] = vis
	if vis != null and is_instance_valid(vis):
		vis.fill = clampf((ch - 0.2) / 0.8, 0.0, 1.0)
		if ch <= 0.0:
			vis.queue_free()
			s["noon_vis"] = null
	if held and ch >= 1.0:
		ch = 0.0
		s["noon_lock"] = true   # bir sonraki halka için ağırı bırakıp yeniden basmak gerekir
		var r := NoonRing.new()
		r.hero = h
		r.dmg = float(h.calc_damage(float(h.kit["heavy"]["dmg"]) * float(K["noon"]), 0.0, 1.0)[0])
		h.get_parent().add_child(r)
		var off: Vector3 = h.aim_point - h.global_position
		off.y = 0.0
		if off.length() > 4.0:
			off = off.normalized() * 4.0
		r.global_position = Vector3(h.global_position.x + off.x, 0.0, h.global_position.z + off.z)
		if vis != null and is_instance_valid(vis):
			vis.queue_free()
		s["noon_vis"] = null
	s["noon"] = ch


static func _unlit(c: Color, add := true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if add:
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.albedo_color = c
	return m


## Gök Gürültüsü: iki nokta arasında dallanan, elektrik mavisi zikzak şimşek (0,3 sn).
## Adım 19 düzeltmesi: sarı yerine mavi (altın saldırı yayından ayrışsın), çekirdek + yarı saydam kılıf, iki yan dal.
static func _bolt(parent: Node, a: Vector3, b: Vector3) -> void:
	var root := Node3D.new()
	root.name = "EvoBolt"
	parent.add_child(root)
	var core := _unlit(Color(0.62, 0.85, 1.0, 0.95))
	var halo := _unlit(Color(0.25, 0.55, 1.0, 0.4))
	var pts: Array = [a]
	var n := 6
	for i in range(1, n + 1):
		var p := a.lerp(b, float(i) / float(n))
		if i < n:
			p += Vector3(randf_range(-0.3, 0.3), randf_range(-0.18, 0.18), randf_range(-0.3, 0.3))
		pts.append(p)
	for i in range(1, pts.size()):
		_seg(root, pts[i - 1], pts[i], 0.06, core)
		_seg(root, pts[i - 1], pts[i], 0.2, halo)
	# dallar: iki ara noktadan kısa, incelen kollar
	for k in [2, 4]:
		var o: Vector3 = pts[k]
		var dirv: Vector3 = (pts[k + 1] - pts[k - 1]).normalized()
		var side := dirv.cross(Vector3.UP).normalized() * (1.0 if randf() < 0.5 else -1.0)
		var q1: Vector3 = o + (dirv * 0.25 + side * 0.45) + Vector3(0, randf_range(-0.2, 0.1), 0)
		var q2: Vector3 = q1 + (dirv * 0.15 + side * 0.3) + Vector3(0, -0.15, 0)
		_seg(root, o, q1, 0.04, core)
		_seg(root, q1, q2, 0.03, core)
		_seg(root, o, q1, 0.13, halo)
	var tw := root.create_tween().set_parallel(true)
	tw.tween_property(core, "albedo_color:a", 0.0, 0.3).set_ease(Tween.EASE_IN)
	tw.tween_property(halo, "albedo_color:a", 0.0, 0.3).set_ease(Tween.EASE_IN)
	tw.chain().tween_callback(root.queue_free)


static func _seg(root: Node3D, p0: Vector3, p1: Vector3, w: float, m: Material) -> void:
	var ln := p0.distance_to(p1)
	if ln < 0.03:
		return
	var mi := MeshInstance3D.new()
	var bx := BoxMesh.new()
	bx.size = Vector3(w, w, ln + w * 0.5)
	mi.mesh = bx
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mi)
	var up := Vector3.UP if absf((p1 - p0).normalized().dot(Vector3.UP)) < 0.98 else Vector3.RIGHT
	mi.global_transform = Transform3D(Basis.looking_at(p1 - p0, up), (p0 + p1) * 0.5)


## Günberi: ışınlanma yolunda kalan ince kuyrukluyıldız izi
static func _trail(parent: Node, a: Vector3, b: Vector3, c: Color) -> void:
	var mi := MeshInstance3D.new()
	var bx := BoxMesh.new()
	bx.size = Vector3(0.35, 0.04, maxf(a.distance_to(b), 0.1))
	mi.mesh = bx
	var m := _unlit(Color(c.r, c.g, c.b, 0.7))
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	if a.distance_to(b) > 0.1:
		mi.global_transform = Transform3D(Basis.looking_at(b - a, Vector3.UP), (a + b) * 0.5 + Vector3(0, 0.5, 0))
	var tw := mi.create_tween()
	tw.tween_property(m, "albedo_color:a", 0.0, 0.35)
	tw.tween_callback(mi.queue_free)


# ---------------------------------------------------------------- düğümler

## Şafak Kılıcı: yere bırakılan küçük güneş; 1,2 sn sonra (ya da kahraman içinden atılınca) patlar
class DawnSun extends Node3D:
	var hero = null
	var dmg := 10.0
	var radius := 2.4
	var _t := 0.0
	var _core: MeshInstance3D
	var _ring: MeshInstance3D
	var _done := false

	func _ready() -> void:
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(1.0, 0.75, 0.3)
		m.emission_enabled = true
		m.emission = Color(1.0, 0.7, 0.25)
		m.emission_energy_multiplier = 5.0
		_core = MeshInstance3D.new()
		var s := SphereMesh.new()
		s.radius = 0.28
		s.height = 0.56
		_core.mesh = s
		_core.material_override = m
		_core.position.y = 0.55
		_core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_core)
		# zeminde patlama alanını gösteren ince halka (saldırı işareti değil, sıcak altın)
		var tm := TorusMesh.new()
		tm.inner_radius = radius - 0.06
		tm.outer_radius = radius
		tm.rings = 48
		tm.ring_segments = 4
		var rm := StandardMaterial3D.new()
		rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		rm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		rm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		rm.albedo_color = Color(1.0, 0.72, 0.3, 0.45)
		_ring = MeshInstance3D.new()
		_ring.mesh = tm
		_ring.material_override = rm
		_ring.scale = Vector3(1, 0.2, 1)
		_ring.position.y = 0.06
		_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_ring)
		Sfx.play("ev_dawn_sun", -13.0, 0.04, 80)

	func _physics_process(delta: float) -> void:
		if _done:
			return
		_t += delta
		_core.scale = Vector3.ONE * (0.8 + 0.25 * sin(_t * 18.0) + _t * 0.4)
		var trig := _t >= 1.2
		if hero != null and is_instance_valid(hero):
			var st: Dictionary = hero.get_meta("evo_st", {})
			if float(st.get("dash_until", 0.0)) > Time.get_ticks_msec() / 1000.0:
				var d: Vector3 = hero.global_position - global_position
				d.y = 0.0
				if d.length() < 1.3:
					trig = true
		if trig:
			_burst()

	func _burst() -> void:
		_done = true
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e) or e.dead:
				continue
			var to: Vector3 = e.global_position - global_position
			to.y = 0.0
			if to.length() > radius + float(e.radius):
				continue
			e.take_hit(dmg, to.normalized() if to.length() > 0.1 else Vector3.FORWARD, 2.0, false)
			if hero != null and is_instance_valid(hero):
				hero._on_dealt(dmg, e)
		Fx.flash_light(global_position + Vector3(0, 1.0, 0), Color(1.0, 0.72, 0.3), 5.0, radius * 2.2, 0.35)
		load("res://scripts/juice.gd").ring_wave(get_parent(), global_position + Vector3(0, 0.15, 0), Color(1.0, 0.72, 0.3), radius, 0.35)
		Fx.shake(0.18)
		Sfx.play("ev_dawn_boom", -9.0, 0.05, 60)
		queue_free()


## Gece Yarısı: 0,5 sn sonra aynı yerden aynı vuruşu yineleyen ay ışığı sureti
class MidnightShade extends Node3D:
	var hero = null
	var base := 10.0
	var bonus := 0.0
	var xm := 1.0
	var rng := 2.0
	var half_arc := 1.0
	var a0 := 0.0
	var a1 := 1.0
	var kb := 1.0
	var aim := Vector3.FORWARD
	var sw_basis := Basis()
	var _t := 0.0
	var _ghost: Node3D
	var _arm: Node3D
	var _sm: ShaderMaterial
	var _side := Vector3.RIGHT

	func _ready() -> void:
		# Adım 19 düzeltmesi: suret kahramanın 0,8 m yanında belirir (üst üste binmez), kendi kılıcını kaldırır,
		# vuruş anında öne atılıp savurur. Vuruşun alanı ve hasarı değişmedi (yine bitiricinin yerinden).
		_side = aim.cross(Vector3.UP).normalized()
		if _side.length() < 0.1:
			_side = Vector3.RIGHT
		_sm = ShaderMaterial.new()
		_sm.shader = preload("res://shaders/suret.gdshader")
		_sm.set_shader_parameter("body", Color(0.3, 0.4, 0.95, 0.3))
		_sm.set_shader_parameter("rim", Color(0.72, 0.82, 1.0, 0.95))
		_sm.set_shader_parameter("fade", 0.0)
		_ghost = Node3D.new()
		add_child(_ghost)
		_ghost.position = _side * 0.8
		_ghost.rotation.y = atan2(-aim.x, -aim.z)
		var body := MeshInstance3D.new()
		var cp := CapsuleMesh.new()
		cp.radius = 0.3
		cp.height = 1.5
		body.mesh = cp
		body.position.y = 0.8
		var head := MeshInstance3D.new()
		var hs := SphereMesh.new()
		hs.radius = 0.2
		hs.height = 0.4
		head.mesh = hs
		head.position.y = 1.72
		_arm = Node3D.new()
		_arm.position = Vector3(0.28, 1.25, 0)
		var blade := MeshInstance3D.new()
		var bx := BoxMesh.new()
		bx.size = Vector3(0.09, 1.25, 0.04)
		blade.mesh = bx
		blade.position.y = 0.62
		_arm.add_child(blade)
		_arm.rotation.x = 0.4
		_ghost.add_child(body)
		_ghost.add_child(head)
		_ghost.add_child(_arm)
		for mi in [body, head, blade]:
			(mi as MeshInstance3D).material_override = _sm
			(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	func _physics_process(delta: float) -> void:
		_t += delta
		var fade := clampf(_t / 0.3, 0.0, 1.0) if _t < 0.5 else maxf(1.0 - (_t - 0.5) / 0.35, 0.0)
		_sm.set_shader_parameter("fade", fade)
		if _t < 0.5:
			# kılıcı başının üstüne kaldırır
			_arm.rotation.x = lerpf(0.4, -2.4, clampf(_t / 0.45, 0.0, 1.0))
		else:
			# savurur ve vuruş yönüne yarım adım atılır
			var k := clampf((_t - 0.5) / 0.12, 0.0, 1.0)
			_arm.rotation.x = lerpf(-2.4, 1.3, k)
			_ghost.position = _side * 0.8 + aim * 0.5 * k
		if _t >= 0.5 and get_meta("struck", false) == false:
			set_meta("struck", true)
			_strike()
		if _t > 0.85:
			queue_free()

	func _strike() -> void:
		if hero == null or not is_instance_valid(hero):
			return
		var SlashFx = load("res://scripts/slash_fx.gd")
		var fx = SlashFx.make(a0, a1, 0.45, rng, Color(0.62, 0.72, 1.0))
		get_parent().add_child(fx)
		fx.global_transform = Transform3D(sw_basis, global_position + Vector3(0, 1.05, 0))
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e) or e.dead:
				continue
			var to: Vector3 = e.global_position - global_position
			to.y = 0.0
			var dist := to.length()
			if dist > rng + float(e.radius):
				continue
			if dist > 0.3 and aim.angle_to(to / dist) > half_arc:
				continue
			var res: Array = hero.calc_damage(base, bonus, xm)
			e.take_hit(float(res[0]), to.normalized() if dist > 0.1 else aim, kb, true, bool(res[1]))
			hero._on_dealt(float(res[0]), e)
		Sfx.play("ev_midnight", -9.0, 0.05, 60)


## Nişancı Takımyıldızı: düşmanın üstünde dönen küçük yıldız
class StarPin extends Node3D:
	var _t := 0.0

	func _ready() -> void:
		Sfx.play("ev_star_ping", -17.0, 0.06, 40, 1.25)
		var mi := MeshInstance3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(0.34, 0.34)
		mi.mesh = q
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_texture = _star_tex()
		m.albedo_color = Color(1.0, 0.82, 0.5)
		m.no_depth_test = true
		m.render_priority = 2
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

	func _process(delta: float) -> void:
		_t += delta
		scale = Vector3.ONE * (1.0 + 0.15 * sin(_t * 8.0))

	static func _star_tex() -> Texture2D:
		var img := Image.create(32, 32, false, Image.FORMAT_RGBA8)
		for y in 32:
			for x in 32:
				var p := Vector2(x - 15.5, y - 15.5) / 15.5
				var v := maxf(1.0 - (absf(p.x) * 3.0 + absf(p.y) * 0.6), 0.0) + maxf(1.0 - (absf(p.y) * 3.0 + absf(p.x) * 0.6), 0.0)
				v = clampf(v * 1.4 + maxf(0.0, 1.0 - p.length() * 2.6), 0.0, 1.0)
				img.set_pixel(x, y, Color(1, 1, 1, v))
		return ImageTexture.create_from_image(img)


## Beşinci yıldız: yıldızlar arasında çizgiler çekilir, sonra her yıldız patlar
class Constellation extends Node3D:
	var hero = null
	var stars: Array = []
	var dmg := 10.0
	var _t := 0.0
	var _lines: Array = []

	func _ready() -> void:
		var pts: Array = []
		for s in stars:
			if is_instance_valid(s[1]):
				pts.append((s[1] as Node3D).global_position)
		for i in pts.size() - 1:
			_lines.append(_line(pts[i], pts[i + 1]))
		Sfx.play("ev_star_ping", -9.0, 0.0, 0, 0.8)

	func _line(a: Vector3, b: Vector3) -> MeshInstance3D:
		var mi := MeshInstance3D.new()
		var bx := BoxMesh.new()
		var ln := maxf(a.distance_to(b), 0.05)
		bx.size = Vector3(0.07, 0.07, ln)
		mi.mesh = bx
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.no_depth_test = true
		m.render_priority = 2
		m.albedo_color = Color(0.35, 0.95, 1.0, 0.95)   # Adım 19 düzeltmesi: camgöbeği, düşman kızılının üstünde okunur
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		if a.distance_to(b) > 0.05:
			mi.global_transform = Transform3D(Basis.looking_at(b - a, Vector3.UP), (a + b) * 0.5)
		return mi

	func _physics_process(delta: float) -> void:
		_t += delta
		if _t >= 0.35 and not has_meta("boom"):
			set_meta("boom", true)
			for s in stars:
				var e = s[0]
				if is_instance_valid(s[1]):
					var p: Vector3 = (s[1] as Node3D).global_position
					Fx.flash_light(p, Color(1.0, 0.8, 0.45), 3.0, 3.0, 0.2)
					Fx.sparks(p, Vector3.UP, false)
					(s[1] as Node).queue_free()
				if is_instance_valid(e) and not e.dead:
					e.take_hit(dmg, Vector3.FORWARD, 0.5, false)
					if hero != null and is_instance_valid(hero):
						hero._on_dealt(dmg, e)
			Sfx.play("ev_star_burst", -9.0, 0.04, 60)
		# bağlantılar 0,6 sn tam görünür, sonra 0,15 sn'de söner
		for l in _lines:
			((l as MeshInstance3D).material_override as StandardMaterial3D).albedo_color.a = 0.95 * clampf((0.75 - _t) / 0.15, 0.0, 1.0)
		if _t > 0.75:
			queue_free()


## Gül Oku: okun saplandığı yerde açan dikenli gül (6 sn). Çevresini yavaşlatır; yanında ölen düşman 1 can verir.
class Rose extends Node3D:
	var hero = null
	var radius := 1.8
	var life := 6.0
	var _t := 0.0
	var _seen := {}
	var _last := {}
	const SLOW := 0.45   # gül çevresinde hız çarpanı (evolutions.gd K["rose_slow"] ile aynı)

	func _ready() -> void:
		Sfx.play("ev_rose", -13.0, 0.08, 120)
		var pm := StandardMaterial3D.new()
		pm.albedo_color = Color(0.95, 0.3, 0.45)
		pm.emission_enabled = true
		pm.emission = Color(1.0, 0.35, 0.5)
		pm.emission_energy_multiplier = 0.8
		for k in 7:
			var a := TAU * float(k) / 7.0
			var mi := MeshInstance3D.new()
			var s := SphereMesh.new()
			s.radius = 0.16
			s.height = 0.18
			mi.mesh = s
			mi.material_override = pm
			mi.position = Vector3(cos(a) * 0.16, 0.22, sin(a) * 0.16)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
		# Adım 19 düzeltmesi: 1,5 m çaplı dikenli pembe sarmaşık çelengi (koyu yeşil dikenler zeminde kayboluyordu)
		var vm := StandardMaterial3D.new()
		vm.albedo_color = Color(0.62, 0.1, 0.25)
		vm.emission_enabled = true
		vm.emission = Color(0.7, 0.12, 0.3)
		vm.emission_energy_multiplier = 0.9
		var km := StandardMaterial3D.new()
		km.albedo_color = Color(1.0, 0.5, 0.65)
		km.emission_enabled = true
		km.emission = Color(1.0, 0.4, 0.6)
		km.emission_energy_multiplier = 1.2
		for k in 2:
			var vt := TorusMesh.new()
			vt.inner_radius = 0.66 + 0.06 * float(k)
			vt.outer_radius = 0.76 + 0.06 * float(k)
			vt.rings = 28
			vt.ring_segments = 5
			var vine := MeshInstance3D.new()
			vine.mesh = vt
			vine.material_override = vm
			vine.position.y = 0.06 + 0.04 * float(k)
			vine.rotation = Vector3(0.06 * float(k * 2 - 1), 0.4 * float(k), 0.05)
			vine.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(vine)
		for k in 12:
			var a := TAU * float(k) / 12.0 + 0.2
			var th := MeshInstance3D.new()
			var c := CylinderMesh.new()
			c.top_radius = 0.0
			c.bottom_radius = 0.06
			c.height = 0.34
			c.radial_segments = 5
			th.mesh = c
			th.material_override = km
			var rr := 0.75 + (0.08 if k % 2 == 0 else -0.02)
			th.position = Vector3(cos(a) * rr, 0.2, sin(a) * rr)
			th.rotation = Vector3(sin(a) * 1.1, 0, -cos(a) * 1.1)
			th.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(th)
		# yavaşlatma alanı: zeminde soluk gül rengi halka (saydam, işaretlerin altında)
		var tm := TorusMesh.new()
		tm.inner_radius = radius - 0.05
		tm.outer_radius = radius
		tm.rings = 40
		tm.ring_segments = 4
		var rm := StandardMaterial3D.new()
		rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		rm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		rm.albedo_color = Color(1.0, 0.45, 0.6, 0.35)
		var ring := MeshInstance3D.new()
		ring.mesh = tm
		ring.material_override = rm
		ring.scale = Vector3(1, 0.15, 1)
		ring.position.y = 0.04
		add_child(ring)
		scale = Vector3.ONE * 0.2
		create_tween().tween_property(self, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

	func _physics_process(delta: float) -> void:
		_t += delta
		var now := Time.get_ticks_msec() / 1000.0
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e):
				continue
			var to: Vector3 = e.global_position - global_position
			to.y = 0.0
			var inside := to.length() < radius + float(e.radius) * 0.5
			if inside and not e.dead:
				_seen[e] = true
				e.set_meta("rose_t", now + 0.3)
				# yavaşlatma: düşmanın bu karedeki yer değiştirmesinin bir kısmı geri alınır (her düşman türünde çalışır)
				var gp: Vector3 = e.global_position
				var fr := Engine.get_physics_frames()
				if _last.has(e) and int(e.get_meta("rose_fr", -1)) != fr:
					e.set_meta("rose_fr", fr)   # üst üste binen güller bir kez yavaşlatır
					var lp: Vector3 = _last[e]
					var mv := gp - lp
					mv.y = 0.0
					if mv.length() < 1.0 and e.is_physics_processing():   # donmuş (kendi hareket etmeyen) düşman itilmez
						e.global_position = gp - mv * (1.0 - SLOW)
						gp = e.global_position
				_last[e] = gp
			else:
				_last.erase(e)
			if e.dead and _seen.has(e):
				_seen.erase(e)
				if hero != null and is_instance_valid(hero) and not hero.dead:
					hero.heal(1.0)
					Fx.sparks(e.global_position + Vector3(0, 1.0, 0), Vector3.UP, false)
		if _t > life:
			scale = Vector3.ONE * maxf(1.0 - (_t - life) * 3.0, 0.01)
			if _t > life + 0.33:
				queue_free()


## Evrim düğümlerinin ortak tabanı: saydam, ışıksız, işaretlerin altında kalan malzeme
class EvoNode extends Node3D:
	static func _unlit(c: Color, add := true) -> StandardMaterial3D:
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		if add:
			m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		m.albedo_color = c
		return m


## Kara Dolunay: ağır saldırının açtığı karanlık ay (1,6 sn). Çevresindeki düşmanları kendine çeker, sonunda çöker.
class BlackMoon extends EvoNode:
	var hero = null
	var dmg := 10.0
	var radius := 3.6
	var life := 1.6
	var _t := 0.0
	var _disk: MeshInstance3D
	var _rim: MeshInstance3D

	func _ready() -> void:
		_disk = MeshInstance3D.new()
		var s := SphereMesh.new()
		s.radius = 0.55
		s.height = 1.1
		_disk.mesh = s
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.04, 0.03, 0.09)
		m.roughness = 0.2
		m.metallic = 0.6
		_disk.material_override = m
		_disk.position.y = 1.3
		_disk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_disk)
		var tm := TorusMesh.new()
		tm.inner_radius = 0.58
		tm.outer_radius = 0.66
		tm.rings = 32
		tm.ring_segments = 6
		_rim = MeshInstance3D.new()
		_rim.mesh = tm
		_rim.material_override = _unlit(Color(0.6, 0.5, 1.0, 0.85))
		_rim.position.y = 1.3
		_rim.rotation.x = PI * 0.5
		_rim.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_rim)
		# zeminde çekim alanı: soluk mor halka (işaretlerin altında)
		var gt := TorusMesh.new()
		gt.inner_radius = radius - 0.06
		gt.outer_radius = radius
		gt.rings = 48
		gt.ring_segments = 4
		var g := MeshInstance3D.new()
		g.mesh = gt
		g.material_override = _unlit(Color(0.55, 0.45, 0.95, 0.3), false)
		g.scale = Vector3(1, 0.15, 1)
		g.position.y = 0.04
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(g)
		# Adım 19 düzeltmesi: çekim alanında merkeze akan mor sarmal (saydam, işaretlerin altında)
		var sp := MeshInstance3D.new()
		var pm := PlaneMesh.new()
		pm.size = Vector2(radius * 2.0, radius * 2.0)
		sp.mesh = pm
		var smat := ShaderMaterial.new()
		smat.shader = preload("res://shaders/sarmal.gdshader")
		sp.material_override = smat
		sp.position.y = 0.035
		sp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(sp)
		scale = Vector3.ONE * 0.2
		create_tween().tween_property(self, "scale", Vector3.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		Sfx.play("ev_moon_hum", -11.0, 0.03, 100)

	func _physics_process(delta: float) -> void:
		_t += delta
		_rim.rotation.z += delta * 3.0
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e) or e.dead:
				continue
			var to: Vector3 = global_position - e.global_position
			to.y = 0.0
			var d := to.length()
			if d < radius and d > 0.6:
				# çekim: boss'lar yarı hızda; konum küçük adımlarla kayar (her düşman türünde çalışır)
				var k := 2.2 * (0.5 if (not str(e.get("kind")) in ["shade", "caster", "leaper", "brute"]) else 1.0)   # boss: kind = burç adı
				e.global_position += to / d * minf(k * delta, d - 0.6)
		if _t >= life:
			for e in get_tree().get_nodes_in_group("enemies"):
				if not is_instance_valid(e) or e.dead:
					continue
				var to: Vector3 = e.global_position - global_position
				to.y = 0.0
				if to.length() < 2.0 + float(e.radius):
					e.take_hit(dmg, to.normalized() if to.length() > 0.1 else Vector3.FORWARD, 1.5, true)
					if hero != null and is_instance_valid(hero):
						hero._on_dealt(dmg, e)
			load("res://scripts/juice.gd").ring_wave(get_parent(), global_position + Vector3(0, 0.15, 0), Color(0.55, 0.45, 0.95), 2.2, 0.35)
			Sfx.play("ev_moon_fall", -8.0, 0.04, 80)
			queue_free()


## Hasat Vakti: düşmanın can çubuğunun üstünde iz sayısı kadar amber orak simgesi (yan yana birikir)
## Adım 19 düzeltmesi: ince çubuklar kıvılcımlar arasında kayboluyordu; koyu kenarlı orak resmi, her zaman üstte.
class HarvestMarks extends EvoNode:
	static var _tex: Texture2D = null
	var count := 1:
		set(v):
			count = v
			_build()

	func _ready() -> void:
		_build()

	static func _sickle() -> Texture2D:
		if _tex != null:
			return _tex
		var n := 48
		var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
		for y in n:
			for x in n:
				var p := Vector2(x + 0.5, y + 0.5) / float(n) * 2.0 - Vector2.ONE
				# hilal ağız: büyük dairenin içi eksi kaydırılmış dairenin içi; altta kısa sap
				var blade := p.distance_to(Vector2(0.05, 0.1)) < 0.78 and p.distance_to(Vector2(0.32, 0.32)) > 0.72 and p.y < 0.35
				var handle := absf(p.x - 0.55 + (p.y - 0.3) * 0.35) < 0.09 and p.y > 0.2 and p.y < 0.95
				var c := Color(0, 0, 0, 0)
				if blade or handle:
					c = Color(1.0, 0.72, 0.22, 1.0) if blade else Color(0.55, 0.32, 0.12, 1.0)
				img.set_pixel(x, y, c)
		# koyu kenar: dolu piksele komşu boş piksel
		var out := img.duplicate() as Image
		for y in range(1, n - 1):
			for x in range(1, n - 1):
				if img.get_pixel(x, y).a > 0.5:
					continue
				for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					if img.get_pixel(x + d.x, y + d.y).a > 0.5:
						out.set_pixel(x, y, Color(0.12, 0.05, 0.0, 1.0))
						break
		_tex = ImageTexture.create_from_image(out)
		return _tex

	func _build() -> void:
		if not is_inside_tree():
			return
		for c in get_children():
			c.queue_free()
		var e = get_parent()
		var top := 2.3
		if e != null and e.get("hp_bar") != null and is_instance_valid(e.hp_bar):
			top = float(e.hp_bar.position.y) + 0.38
		for i in count:
			var sp := Sprite3D.new()
			sp.texture = _sickle()
			sp.pixel_size = 0.011
			sp.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			sp.no_depth_test = true
			sp.render_priority = 2   # saldırı habercisi (3) her zaman üstte
			sp.shaded = false
			sp.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
			sp.position = Vector3((float(i) - float(count - 1) * 0.5) * 0.44, top + 0.06, 0)
			sp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(sp)


## Öğle Güneşi: ağır basılıyken kahramanın ayağında dolan altın halka (dolunca halka iner)
class NoonCharge extends EvoNode:
	var fill := 0.0
	var _ring: MeshInstance3D
	var _m: StandardMaterial3D

	func _ready() -> void:
		Sfx.play("ev_noon_charge", -11.0, 0.0, 200)
		var tm := TorusMesh.new()
		tm.inner_radius = 0.9
		tm.outer_radius = 1.0
		tm.rings = 40
		tm.ring_segments = 4
		_ring = MeshInstance3D.new()
		_ring.mesh = tm
		_m = _unlit(Color(1.0, 0.85, 0.35, 0.3))
		_ring.material_override = _m
		_ring.scale = Vector3(1, 0.15, 1)
		_ring.position.y = 0.06
		_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_ring)

	func _process(_d: float) -> void:
		var k := lerpf(1.6, 0.6, fill)
		_ring.scale = Vector3(k, 0.15, k)
		_m.albedo_color.a = 0.25 + 0.6 * fill


## Öğle Güneşi: tam dolunca nişan noktasına yukarıdan inen dev ışık halkası
class NoonRing extends EvoNode:
	var hero = null
	var dmg := 30.0
	var radius := 3.2
	var _t := 0.0
	var _ring: MeshInstance3D
	var _done := false

	func _ready() -> void:
		var tm := TorusMesh.new()
		tm.inner_radius = radius - 0.25
		tm.outer_radius = radius
		tm.rings = 56
		tm.ring_segments = 6
		_ring = MeshInstance3D.new()
		_ring.mesh = tm
		_ring.material_override = _unlit(Color(1.0, 0.82, 0.35, 0.9))
		_ring.position.y = 6.0
		_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_ring)

	func _physics_process(delta: float) -> void:
		_t += delta
		if not _done:
			_ring.position.y = maxf(6.0 - _t * 20.0, 0.08)
			if _ring.position.y <= 0.08:
				_done = true
				for e in get_tree().get_nodes_in_group("enemies"):
					if not is_instance_valid(e) or e.dead:
						continue
					var to: Vector3 = e.global_position - global_position
					to.y = 0.0
					if to.length() < radius + float(e.radius):
						e.take_hit(dmg, to.normalized() if to.length() > 0.1 else Vector3.FORWARD, 2.5, true)
						load("res://scripts/poise.gd").hit(e, 40.0)
						if hero != null and is_instance_valid(hero):
							hero._on_dealt(dmg, e)
				Fx.flash_light(global_position + Vector3(0, 1.0, 0), Color(1.0, 0.8, 0.35), 5.0, radius * 2.0, 0.35)
				Fx.shake(0.3)
				Sfx.play("ev_noon_ring", -7.0, 0.03, 60)
		else:
			((_ring.material_override) as StandardMaterial3D).albedo_color.a = maxf(0.9 - (_t - 0.3) * 2.5, 0.0)
			if _t > 0.75:
				queue_free()


## Günberi: yere saplanıp kalan mızrak (8 sn). Atılınca kahraman ona ışınlanır.
class PlantedSpear extends EvoNode:
	var dmg := 20.0
	var _t := 0.0

	func _ready() -> void:
		var Weapons = load("res://scripts/celestial_weapons.gd")
		var g: Node3D = Weapons.build("COMET SPEAR", Color(0.55, 1.0, 0.88))
		g.rotation.x = PI   # ucu yere dönük
		g.position.y = 2.1
		add_child(g)
		var b := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 0.42
		tm.outer_radius = 0.5
		tm.rings = 32
		tm.ring_segments = 4
		b.mesh = tm
		b.material_override = _unlit(Color(0.55, 1.0, 0.88, 0.6), false)
		b.scale = Vector3(1, 0.15, 1)
		b.position.y = 0.05
		b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(b)
		Sfx.play("ev_spear_plant", -7.0, 0.05, 60)

	func _physics_process(delta: float) -> void:
		_t += delta
		if _t > 8.0:
			queue_free()


## Derin Akıntı: saplamanın açtığı su yolu (1,6 sn). Yoldaki düşman yavaşlar ve yolun ortasına sürüklenir.
class WaterLane extends EvoNode:
	var hero = null
	var length := 4.0
	var width := 1.6
	var dmg := 3.0
	var life := 1.6
	var _t := 0.0
	var _hit := {}
	var _m: ShaderMaterial

	func _ready() -> void:
		Sfx.play("ev_water", -15.0, 0.1, 90)
		# Adım 19 düzeltmesi: düz üçgen/dikdörtgen yerine ileri akan dalga desenli su (shaders/akinti.gdshader)
		var mi := MeshInstance3D.new()
		var q := PlaneMesh.new()
		q.size = Vector2(width, length)
		mi.mesh = q
		_m = ShaderMaterial.new()
		_m.shader = preload("res://shaders/akinti.gdshader")
		_m.set_shader_parameter("water", Color(0.25, 0.55, 1.0))
		_m.set_shader_parameter("foam", Color(0.7, 0.95, 1.0))
		_m.set_shader_parameter("alpha", 0.42)
		_m.set_shader_parameter("stretch", length / 1.2)
		_m.set_shader_parameter("speed", -2.2)
		mi.material_override = _m
		mi.position = Vector3(0, 0.05, -length * 0.5)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

	func _physics_process(delta: float) -> void:
		_t += delta
		var fwd := -global_transform.basis.z
		var side := global_transform.basis.x
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e) or e.dead:
				continue
			var to: Vector3 = e.global_position - global_position
			to.y = 0.0
			var along := to.dot(fwd)
			var off := to.dot(side)
			if along < 0.0 or along > length or absf(off) > width * 0.5 + float(e.radius):
				continue
			if not _hit.has(e):
				_hit[e] = true
				e.take_hit(dmg, fwd, 0.0, false)
				if hero != null and is_instance_valid(hero):
					hero._on_dealt(dmg, e)
			# sürüklenme: yolun ortasına (düşmanlar birbirine yaklaşır)
			e.global_position -= side * off * minf(delta * 2.4, 1.0)
			e.set_meta("rose_t", Time.get_ticks_msec() / 1000.0 + 0.3)
		_m.set_shader_parameter("fade", clampf((life - _t) / 0.4, 0.0, 1.0))
		if _t > life:
			queue_free()


## Kor Yörünge: kahramanın çevresinde dönen kor meteor; ağır saldırıda nişan yönüne fırlar
class Ember extends EvoNode:
	var hero = null
	var phase := 0.0
	var _fly := false
	var _dir := Vector3.FORWARD
	var _dmg := 10.0
	var _t := 0.0
	var _trail: Array = []      # Adım 19 düzeltmesi: arkada kızıl iz (4 sönen küre); saldırı yayının içinde kaybolmasın
	var _hist: Array = []
	const ORBIT := 1.3

	func _ready() -> void:
		Sfx.play("ev_ember_spawn", -16.0, 0.08, 60)
		for k in 4:
			var tm := MeshInstance3D.new()
			var ts := SphereMesh.new()
			ts.radius = 0.15 - 0.025 * float(k)
			ts.height = ts.radius * 2.0
			ts.radial_segments = 8
			ts.rings = 4
			tm.mesh = ts
			tm.material_override = _unlit(Color(1.0, 0.25, 0.08, 0.55 - 0.12 * float(k)), false)
			tm.top_level = true
			tm.visible = false
			tm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(tm)
			_trail.append(tm)
		var mi := MeshInstance3D.new()
		var s := SphereMesh.new()
		s.radius = 0.2
		s.height = 0.4
		mi.mesh = s
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(1.0, 0.45, 0.2)
		m.emission_enabled = true
		m.emission = Color(1.0, 0.4, 0.15)
		m.emission_energy_multiplier = 4.0
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

	var _delay := 0.0

	func launch(d: float, dir: Vector3, delay := 0.0) -> void:
		_dmg = d
		_dir = dir
		_delay = delay
		if delay <= 0.0:
			_go()

	func _go() -> void:
		_fly = true
		_t = 0.0
		Sfx.play("ev_ember_fly", -11.0, 0.06, 40)

	func _physics_process(delta: float) -> void:
		_t += delta
		if hero == null or not is_instance_valid(hero):
			queue_free()
			return
		if not _fly:
			if _delay > 0.0:
				_delay -= delta
				if _delay <= 0.0:
					_go()
					return
			var a := phase + _t * 3.2
			global_position = hero.global_position + Vector3(cos(a) * ORBIT, 1.1, sin(a) * ORBIT)
			_trail_step()
			if _t > 12.0:
				queue_free()
			return
		global_position += _dir * 16.0 * delta
		_trail_step()
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e) or e.dead:
				continue
			var to: Vector3 = e.global_position - global_position
			to.y = 0.0
			if to.length() < 0.6 + float(e.radius):
				_explode()
				return
		if _t > 0.6:
			_explode()

	func _trail_step() -> void:
		_hist.push_front(global_position)
		if _hist.size() > 13:
			_hist.pop_back()
		for k in _trail.size():
			var tm: MeshInstance3D = _trail[k]
			tm.global_position = _hist[mini((k + 1) * 3, _hist.size() - 1)]
			tm.visible = true

	func _explode() -> void:
		for e in get_tree().get_nodes_in_group("enemies"):
			if not is_instance_valid(e) or e.dead:
				continue
			var to: Vector3 = e.global_position - global_position
			to.y = 0.0
			if to.length() < 1.5 + float(e.radius):
				e.take_hit(_dmg, to.normalized() if to.length() > 0.1 else _dir, 1.0, false)
				if hero != null and is_instance_valid(hero):
					hero._on_dealt(_dmg, e)
		Fx.flash_light(global_position, Color(1.0, 0.45, 0.2), 3.0, 3.0, 0.2)
		Fx.sparks(global_position, Vector3.UP, true)
		Sfx.play("ev_ember_boom", -12.0, 0.06, 50)
		queue_free()
