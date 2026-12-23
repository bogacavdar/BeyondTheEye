extends RefCounted
## Adım 16b: İMZA SALDIRI POZLARI. Oyuncu saldırının türünü düşmanın duruşundan anlasın.
## 49 düşman saldırı türüne göre yedi aileye ayrılır; her ailenin belirgin hazırlık (W), vuruş (S) ve toparlanma (F) pozu var.
## Her bölgenin en sık karşılaşılan düşmanı (shade rolü, 12 düşman) ayrıca kendine özgü pozla oynar.
## Zamanlama: hazırlık pozu uyarı süresinin (windup) sonunda tam açılır; vuruş pozu hasarın verildiği karede tamamlanır
## (HIT: vuruş evresinin hangi oranında hasar uygulanıyor); toparlanma pozu toparlanma süresi içinde sönümlenir.
## Hasar, süre, menzil, hız, çarpışma aynı: burada yalnız görünüş hesaplanır. Eski görünüş: GameData.legacy_cues.

const KEYS := ["lean", "lx", "rx", "lz", "rz", "twist", "py"]
const N := {"lean": 0.0, "lx": 0.25, "rx": 0.25, "lz": 0.0, "rz": 0.0, "twist": 0.0, "py": 0.0}

## Aile: saldırı adı -> aile
const FAMILY := {
	"claw": "savurma", "rend": "savurma", "reap": "savurma", "grab": "savurma",
	"smash": "ezme", "quake": "ezme", "fissure": "ezme",
	"pounce": "atilma", "ramcharge": "atilma", "butt": "atilma",
	"burrow": "dalis", "blink": "dalis",
	"volley": "atis", "ballista": "atis", "acid": "atis", "urn": "atis", "icespikes": "atis", "bubbles": "atis", "tidewave": "atis",
	"fireball": "buyu", "bolt": "buyu", "windblade": "buyu", "stormorb": "buyu", "sunbeam": "buyu", "seals": "buyu", "verdict": "buyu", "lure": "buyu", "mirror": "buyu",
	"pulse": "nabiz", "roar": "nabiz",
}

## Hasarın vuruş evresindeki anı (enemy.gd _do_act / _set_state ile aynı): 0 = ilk kare (mermi, büyü), 1 = son kare
const HIT := {"claw": 0.4, "rend": 0.4, "smash": 0.4, "quake": 0.5, "pounce": 1.0, "ramcharge": 0.12,
	"reap": 1.0, "grab": 1.0, "butt": 1.0, "roar": 1.0}

## Aile pozları: W hazırlık tepe, S vuruş, F toparlanma başı (N'ye döner). Eksik anahtar N'den alınır.
const FAM := {
	"savurma": {
		# tek kolu omuz üstünden geriye çeker, gövdeyi burar; vuruşta kol çapraz iner, gövde öbür yana döner
		"W": {"rx": 2.6, "lx": 0.5, "rz": 0.6, "twist": 0.85, "lean": -0.15, "py": -0.05},
		"S": {"rx": -0.8, "lx": 0.3, "rz": -0.5, "twist": -0.75, "lean": 0.4},
		"F": {"rx": -0.5, "lx": 0.2, "twist": -0.45, "lean": 0.25}},
	"ezme": {
		# iki yumruk başın üstünde, parmak ucunda yükselir; vuruşta öne çöker, yumruklar yerde
		"W": {"lx": 3.0, "rx": 3.0, "lean": -0.35, "py": 0.18},
		"S": {"lx": -0.35, "rx": -0.35, "lean": 0.6, "py": -0.12},
		"F": {"lx": -0.3, "rx": -0.3, "lean": 0.45, "py": -0.08}},
	"atilma": {
		# yere yapışık çömelme, kollar geride (koşucu); vuruşta tam uzanma; toparlanmada kollar yana, denge
		"W": {"lean": 0.45, "py": -0.3, "lx": -0.9, "rx": -0.9},
		"S": {"lean": 0.6, "py": 0.0, "lx": 1.6, "rx": 1.6},
		"F": {"lean": -0.15, "lz": -0.8, "rz": 0.8, "lx": 0.4, "rx": 0.4}},
	"dalis": {
		# yana açılıp çömelir (ışınlanma / dalış hazırlığı); vuruşta öne atılır
		"W": {"lean": 0.2, "py": -0.1, "lz": -1.0, "rz": 1.0, "lx": 0.6, "rx": 0.6},
		"S": {"lean": 0.5, "lx": 1.4, "rx": 1.4},
		"F": {"lean": 0.1, "lx": 0.6, "rx": 0.6}},
	"atis": {
		# yan duruş: ön kol hedefe uzanır, arka kol geriye gerilir; bırakışta geri teper
		"W": {"twist": 0.7, "lx": 1.6, "lz": -0.7, "rx": -0.6, "rz": 1.1, "lean": -0.2, "py": 0.05},
		"S": {"twist": 0.45, "lx": 1.6, "rx": 1.5, "lean": -0.35},
		"F": {"twist": 0.25, "lx": 0.9, "rx": 0.6, "lean": -0.2}},
	"buyu": {
		# kollar göğe V açılır, havaya yükselir; bırakışta kollar ileri itilir
		"W": {"lx": 2.8, "rx": 2.8, "lz": -0.9, "rz": 0.9, "lean": -0.25, "py": 0.3},
		"S": {"lx": 1.6, "rx": 1.6, "lean": 0.3, "py": 0.15},
		"F": {"lx": 0.2, "rx": 0.2, "lean": -0.05, "py": 0.08}},
	"nabiz": {
		# içine kapanır (kollar çapraz, kambur, titrer); vuruşta patlar gibi açılır
		"W": {"lx": 1.1, "rx": 1.1, "lz": 0.9, "rz": -0.9, "lean": 0.45, "py": -0.18, "shake": 0.04},
		"S": {"lx": 0.6, "rx": 0.6, "lz": -1.5, "rz": 1.5, "lean": -0.45, "py": 0.25},
		"F": {"lean": -0.2, "py": 0.1, "lz": -0.6, "rz": 0.6}},
}

## Aile içi saldırıya özgü farklar (aynı ailede okunan ayrıntı)
const ATK := {
	"rend": {
		"W": {"lz": -1.5, "rz": 1.5, "lx": 0.9, "rx": 0.9, "lean": -0.3, "twist": 0.0, "py": -0.08},
		"S": {"lz": 0.5, "rz": -0.5, "lx": 1.3, "rx": 1.3, "twist": -1.1, "lean": 0.35}},
	"reap": {
		"W": {"rx": -1.4, "lx": 0.3, "twist": 1.1, "lean": -0.2},
		"S": {"rx": 1.4, "lx": 0.3, "twist": -1.6, "lean": 0.3}},
	"grab": {
		"W": {"lz": 1.1, "rz": -1.1, "lx": 1.2, "rx": 1.2, "lean": 0.2},
		"S": {"lz": -0.3, "rz": 0.3, "lx": 1.5, "rx": 1.5, "lean": 0.5}},
	"quake": {
		"W": {"lx": 3.1, "rx": 3.1, "lz": -0.4, "rz": 0.4, "lean": -0.25, "py": 0.55, "shake": 0.03},
		"S": {"lx": -0.3, "rx": -0.3, "lz": -0.5, "rz": 0.5, "lean": 0.5, "py": -0.15}},
	"fissure": {
		"W": {"lx": 3.1, "rx": 3.1, "lz": -0.4, "rz": 0.4, "lean": -0.25, "py": 0.45, "shake": 0.03},
		"S": {"lx": -0.3, "rx": -0.3, "lean": 0.55, "py": -0.12}},
	"ramcharge": {
		"W": {"lean": 0.5, "py": -0.1, "lx": 0.1, "rx": 0.1},
		"S": {"lean": 0.65, "py": -0.05, "lx": -0.6, "rx": -0.6},
		"F": {"lean": -0.3, "lx": 0.8, "rx": 0.8}},
	"butt": {
		"W": {"lean": -0.4, "py": 0.15, "lx": 0.6, "rx": 0.6},
		"S": {"lean": 0.7, "lx": -0.4, "rx": -0.4},
		"F": {"lean": 0.3}},
	"tidewave": {
		"W": {"lx": -1.0, "rx": -1.0, "lean": -0.3, "twist": 0.0},
		"S": {"lx": 1.8, "rx": 1.8, "lean": 0.35, "twist": 0.0}},
	"bubbles": {
		"W": {"lx": -1.0, "rx": -1.0, "lean": -0.3, "twist": 0.0, "py": 0.1},
		"S": {"lx": 1.8, "rx": 1.8, "lean": 0.35, "twist": 0.0}},
	"acid": {
		"W": {"lean": -0.4, "lx": 2.0, "rx": 2.0, "twist": 0.0, "py": 0.1},
		"S": {"lean": 0.5, "lx": 0.8, "rx": 0.8, "twist": 0.0}},
	"volley": {
		# Okçu (Adım 17 düzeltme): yay kolu önde, kiriş kolu omuz/yanak hizasına kalkık; ok gövdenin üstünde, yayla
		# aynı çizgide açıkta kalır (eskiden kiriş eli belde, ok gövdenin önünde kayboluyordu). Bırakışta kiriş eli geri açılır.
		"W": {"twist": 0.55, "lx": 1.6, "lz": -0.7, "rx": 0.55, "rz": 0.45, "lean": -0.25, "py": 0.05},
		"S": {"twist": 0.45, "lx": 1.6, "lz": -0.7, "rx": 0.3, "rz": 1.2, "lean": -0.35},
		"F": {"twist": 0.25, "lx": 0.9, "lz": -0.3, "rx": 0.4, "rz": 0.6, "lean": -0.2}},
	"roar": {
		"W": {"lean": 0.45, "py": -0.15, "lx": 0.2, "rx": 0.2, "lz": 0.3, "rz": -0.3, "shake": 0.04},
		"S": {"lean": -0.5, "py": 0.2, "lx": 0.8, "rx": 0.8, "lz": -0.9, "rz": 0.9}},
}

## 12 özel düşman: her bölgenin shade'i (en sık karşılaşılan), iki saldırısında kendine özgü poz
const SIG := {
	"aries": {"claw": {   # Kor Cini: iki pençe başın üstünde alev gibi, sekerek yukarıdan tırmalar
		"W": {"lx": 2.4, "rx": 2.4, "lz": -0.8, "rz": 0.8, "py": 0.2, "lean": -0.2, "twist": 0.0},
		"S": {"lx": 0.1, "rx": 0.1, "lz": 0.3, "rz": -0.3, "lean": 0.55, "py": 0.0, "twist": 0.0}}},
	"taurus": {"claw": {   # Gül Dikeni: kolu yerden geriye kamçı gibi çeker, şaklatır
		"W": {"rx": -1.5, "lx": 0.6, "twist": 1.2, "lean": -0.2},
		"S": {"rx": 0.9, "lx": 0.2, "twist": -1.0, "lean": 0.3}},
		"rend": {"W": {"rx": -1.5, "lx": -1.5, "twist": 0.0, "lean": -0.3, "lz": -0.5, "rz": 0.5},
		"S": {"rx": 1.2, "lx": 1.2, "lean": 0.4, "lz": 0.2, "rz": -0.2}}},
	"gemini": {"claw": {   # Aynayüz: kollar göğüste çapraz (X), vuruşta X'i açar
		# 16 düzeltme: saldıran sağ kol gövdeden ayrı, yukarıda ve dışarıda; sol kol karşıda dengede
		"W": {"rx": 2.4, "rz": 1.3, "lx": 0.3, "lz": -0.6, "twist": 0.45, "lean": -0.2},
		"S": {"rx": 0.9, "rz": 0.3, "lx": 0.2, "lz": -0.6, "twist": -0.6, "lean": 0.4}}},
	"cancer": {"claw": {   # İncikabuk Askeri: kıskaçlar önde açık, vuruşta kapanır (makas)
		# 16 düzeltme: tek kıskaç (sol) yukarıda ve açıkta, öteki aşağıda yanda; vuruşta yukarıdaki kıskaç iner
		"W": {"lx": 3.0, "lz": -0.7, "rx": -0.6, "rz": 0.8, "py": 0.0, "twist": 0.25, "lean": -0.15},
		"S": {"lx": 0.7, "lz": -0.2, "rx": -0.3, "rz": 0.6, "lean": 0.35, "twist": -0.3}}},
	"leo": {"claw": {   # Güneşyele Yavrusu: alçak çömelip pençeyi kaldırır, yerden yukarı tırmalar
		"W": {"rx": 1.8, "lx": 0.1, "py": -0.2, "lean": 0.3, "twist": 0.4},
		"S": {"rx": -0.3, "lx": 0.4, "twist": -0.5, "lean": 0.5}}},
	"virgo": {"claw": {   # Orakçı: orak başın üstünde, öne biçerek iner
		"W": {"rx": 3.0, "lx": 0.8, "twist": 0.4, "lean": -0.3},
		"S": {"rx": -0.6, "lx": 0.2, "twist": -0.4, "lean": 0.5}}},
	"libra": {"claw": {   # Hakem: kollar terazi gibi biri yukarıda biri aşağıda; vuruşta kefeler yer değiştirir
		# 16 düzeltme: kılıç kolu yana açılıp teraziden ayrı, başın üstünde; öteki kılıç aşağıda
		"W": {"lx": 1.5, "lz": -2.3, "rx": -0.6, "rz": 0.5, "twist": 0.2, "lean": -0.1},
		"S": {"lx": 0.6, "lz": -0.9, "rx": 0.2, "rz": 0.5, "twist": -0.5, "lean": 0.35}}},
	"scorpio": {"claw": {   # Zehirli İğne: kıskaçlar açık, gövde geri ve yukarı (kuyruk kalkar); vuruşta öne batırır
		"W": {"lx": 1.2, "rx": 1.2, "lz": -0.6, "rz": 0.6, "lean": -0.6, "py": 0.2, "twist": 0.0},
		"S": {"lx": 0.0, "rx": 0.0, "lz": 0.0, "rz": 0.0, "lean": 0.8, "py": 0.0, "twist": 0.0}}},
	"sagittarius": {"claw": {   # Yay Mızrakçısı: mızrağı geri çeker, düz ileri saplar
		# 16 düzeltme: mızrak gövdenin yanında, açıkta ve yatay geri çekili (gövde arkasına girmez)
		"W": {"rx": 0.5, "rz": 1.3, "lx": 0.6, "lz": -0.4, "twist": 0.35, "lean": -0.15, "py": -0.05},
		"S": {"rx": 1.6, "rz": 0.3, "lx": 0.4, "twist": -0.3, "lean": 0.55}}},
	"capricorn": {"claw": {   # Dağ Keçisi: arka ayakları üstüne şahlanır, ön toynaklarla yere iner
		"W": {"lx": 2.0, "rx": 2.0, "lean": -0.5, "py": 0.25, "twist": 0.0, "rz": 0.0},
		"S": {"lx": -0.2, "rx": -0.2, "lean": 0.5, "py": -0.05, "twist": 0.0, "rz": 0.0}}},
	"aquarius": {"claw": {   # Fırtına Perisi: kanatlar açık kendi ekseninde kurulur, dönerek keser
		"W": {"twist": 1.6, "lz": -1.2, "rz": 1.2, "lx": 0.6, "rx": 0.6, "lean": -0.1},
		"S": {"twist": -2.0, "lz": -1.4, "rz": 1.4, "lx": 0.6, "rx": 0.6, "lean": 0.3}}},
	"pisces": {"claw": {   # Rüya Balığı: geri çekilip yüzgeçleri açar, ok gibi ileri ısırır
		"W": {"lean": -0.3, "py": 0.05, "lz": -0.6, "rz": 0.6, "twist": 0.0, "rx": 0.3},
		"S": {"lean": 0.5, "lz": -0.1, "rz": 0.1, "twist": 0.0, "rx": 0.3}},
		"ramcharge": {"W": {"lean": -0.35, "py": 0.05, "lz": -0.9, "rz": 0.9, "lx": 0.25, "rx": 0.25},
		"S": {"lean": 0.55, "lz": -0.1, "rz": 0.1}}},
}


static func family(nm: String) -> String:
	return String(FAMILY.get(nm, ""))


static func signature(zone: String, kind: String, pebble: bool, nm: String) -> bool:
	return kind == "shade" and not pebble and SIG.has(zone) and SIG[zone].has(nm)


static func poses(nm: String, zone: String, sig: bool) -> Dictionary:
	var f: Dictionary = FAM[FAMILY[nm]]
	var out := {}
	for ph in ["W", "S", "F"]:
		var d: Dictionary = N.duplicate()
		d["shake"] = 0.0
		d.merge(f.get(ph, {}), true)
		if ATK.has(nm) and ATK[nm].has(ph):
			d.merge(ATK[nm][ph], true)
		if sig and SIG[zone][nm].has(ph):
			d.merge(SIG[zone][nm][ph], true)
		out[ph] = d
	if not ((ATK.has(nm) and ATK[nm].has("F")) or f.has("F")):
		out["F"] = out["S"]
	elif sig and not SIG[zone][nm].has("F"):
		# özel vuruşun toparlanması: vuruş pozunun yarısı (aile toparlanması başka bir kol kullanabilir)
		var d2 := {}
		for k in out["S"]:
			d2[k] = lerpf(float(N.get(k, 0.0)), float(out["S"][k]), 0.6)
		out["F"] = d2
	return out


static func _mix(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	var o := {}
	for k in a:
		o[k] = lerpf(float(a[k]), float(b.get(k, a[k])), t)
	return o


static func _ease(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)


## Pozu hesapla. Boş sözlük: bu saldırıya poz verilmez (eski kod çalışır).
## wl: hazırlık süresi (sn), st: evrede geçen süre, act / rec: vuruş ve toparlanma süreleri.
static func pose(zone: String, kind: String, pebble: bool, nm: String, state: String, st: float, wl: float, act: float, rec: float) -> Dictionary:
	if not FAMILY.has(nm) or nm == "burrow" or nm == "mirror":
		return {}
	var P := poses(nm, zone, signature(zone, kind, pebble, nm))
	var NN: Dictionary = N.duplicate()
	NN["shake"] = 0.0
	match state:
		"windup":
			# hazırlık pozu uyarının bittiği anda tam açılır (k = 1 tam uyarı süresi)
			var k := clampf(st / maxf(wl, 0.01), 0.0, 1.0)
			var w := _mix(NN, P["W"], _ease(k))
			w["shake"] = float(P["W"]["shake"]) * k
			return w
		"act":
			var a := clampf(st / maxf(act, 0.01), 0.0, 1.0)
			var h := float(HIT.get(nm, 0.0))
			if h <= 0.0 or a >= h:
				# hasar karesinde vuruş pozu tam; kalan vuruş süresince toparlanma başına kayar
				var rest := (a - h) / maxf(1.0 - h, 0.01) if h < 1.0 else 0.0
				return _mix(P["S"], P["F"], _ease(rest) * 0.5)
			# hazırlık tepesinden vuruşa hızlanarak (ease-in): hasar karesinde S'ye varır
			var u := a / h
			return _mix(P["W"], P["S"], u * u)
		"recover":
			var r := clampf(st / maxf(rec, 0.01), 0.0, 1.0)
			var f0 := _mix(P["S"], P["F"], 0.5)
			if r < 0.35:
				return _mix(f0, P["F"], _ease(r / 0.35))
			return _mix(P["F"], NN, _ease((r - 0.35) / 0.65))
	return {}
