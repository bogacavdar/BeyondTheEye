extends RefCounted
## SİLAH SETLERİ: her kozmik silahın kombosu, ağır saldırısı (Q) ve 3 yeteneği (1, 2, 3).
## Saldırı alanları: wind = hazırlık, act = vuruş anı, rec = toparlanma (sn); arc = vuruş yayı (derece);
## range = menzil (m); kb = geri itme; step = vuruşta öne adım hızı.
## Yetenek türleri:
##   starfall   : farenin yerine yıldız/meteor düşer (radius, count, dmg, delay, star_r, max_range)
##   wave       : ileri giden, delip geçen ışık (dmg, speed, range, width)
##   path       : nişan yönüne ışınlan/hücum et, yol boyunca hasar (dist, dmg, delay)
##   burst_self : kahramanın etrafında anlık patlama (radius, dmg, kb, stun)
##   burst_aim  : farenin olduğu yerde patlama; düşmanları çekebilir / sersemletebilir (radius, dmg, stun, pull, delay, max_range)
##   leap       : farenin olduğu yere zıplayıp yere çakıl (max_range, radius, dmg)
##   aura       : kahramanın etrafında süreli yakıcı hale (radius, dmg, tick, duration)
##   orbit      : kahramanın etrafında dönen meteorlar (radius, dmg, duration, count)
##   boomerang  : fırlatılıp geri dönen hilal (dmg, range)
##   vortex     : düşmanları içine çeken girdap (radius, dmg, duration, max_range)
##   eclipse    : çevreyi sersemlet + birkaç saniye her vuruş kritik (radius, dmg, stun, buff)
##   cone       : ileriye alev püskürtme + yakma (dmg, reach)
##   charge     : mızrakla ileri atılış, yoldakileri savurur (dist, dmg)
##   line       : ileriye doğru yürüyen patlamalar (dmg, count)
##   hook       : düşmanı yakalayıp yanına çeken zincir (dmg, range)


static func _combo(arc: float, rng: float, dmg: Array, t: Array, step: Array, kb: Array) -> Array:
	var h := deg_to_rad(arc) * 0.5
	return [
		{"wind": t[0], "act": t[1], "rec": t[2], "dmg": dmg[0], "arc": arc, "range": rng, "kb": kb[0], "a0": -h, "a1": h, "step": step[0]},
		{"wind": t[0], "act": t[1], "rec": t[2], "dmg": dmg[1], "arc": arc, "range": rng, "kb": kb[1], "a0": h, "a1": -h, "step": step[1]},
		{"wind": t[0] * 1.8, "act": t[1] * 1.2, "rec": t[2] * 1.6, "dmg": dmg[2], "arc": minf(arc * 1.4, 300.0), "range": rng * 1.15, "kb": kb[2],
			"a0": -minf(h * 1.4, 2.6), "a1": minf(h * 1.4, 2.6), "step": step[2], "finisher": true},
	]


## Yakın dövüş silahları için küçük güçlendirme (atılma 3 sn, can çalma tavanı ve ani düşman saldırılarından sonra denge):
## vuruş hasarı +%15, yetenek hasarı +%10, saldırılar %8 daha seri. Yay (menzilli) hariç.
const MELEE_DMG := 1.15
const MELEE_SKILL_DMG := 1.1
const MELEE_SPEED := 0.92


static func get_kit(id: String) -> Dictionary:
	var k := _raw_kit(id)
	if bool(k.get("ranged", false)):
		_add_moves(k, id)
		return k
	for a in k["combo"]:
		_buff(a)
	_buff(k["heavy"])
	for sk in k["skills"]:
		if sk.has("dmg"):
			sk["dmg"] = float(sk["dmg"]) * MELEE_SKILL_DMG
	_add_moves(k, id)
	return k


## KOMBO ÇEŞİTLİLİĞİ (GDD §7.1): her silahın kendi değerlerinden türetilen 4 ek hamle.
##  dash_atk    : atılırken / atılmadan sonraki 0,25 sn içinde sol tık
##  dash_heavy  : atılırken / hemen sonra sağ tık (ağır bekleme süresine tabi)
##  combo_heavy : kombonun 2. vuruşundan sonra sağ tık (ağır bekleme süresine tabi)
##  counter     : başarılı parry'den sonraki 0,6 sn içinde sol tık (garantili kritik)
## Hasar ölçüsü (çarpanlar silahın kendi ağır saldırısına göre): atılma saldırısı 0,85×, atılma+ağır 1,1×,
## kombo ağırı 1,35×, karşı vuruş 0,9× (kritikle ~1,35×). Bekleme süreleri (atılma 3 sn, ağır 2 sn) sıklığı sınırlar.
const MOVE_K := {"dash_atk": 0.85, "dash_heavy": 1.1, "combo_heavy": 1.35, "counter": 0.9}


static func _arc(deg: float) -> Array:
	if deg >= 359.0:
		return [0.0, TAU]
	var h := deg_to_rad(deg) * 0.5
	return [-h, h]


static func _mv(name: String, dmg: float, arc: float, rng: float, t: Array, step: float, kb: float, extra := {}) -> Dictionary:
	var ar := _arc(arc)
	var d := {"move": name, "wind": t[0], "act": t[1], "rec": t[2], "dmg": dmg, "arc": arc, "range": rng, "kb": kb,
		"a0": ar[0], "a1": ar[1], "step": step, "finisher": true}
	d.merge(extra, true)
	return d


static func _add_moves(k: Dictionary, id: String) -> void:
	var h: Dictionary = k["heavy"]
	var c0: Dictionary = k["combo"][0]
	var hd := float(h["dmg"])
	var rng := float(c0["range"])
	var da := hd * float(MOVE_K["dash_atk"])
	var dh := hd * float(MOVE_K["dash_heavy"])
	var ct := hd * float(MOVE_K["counter"])
	# kombo ağırı: silahın ağır saldırısının daha güçlü, biraz daha geniş hâli
	var ch := h.duplicate()
	ch["move"] = "combo_heavy"
	ch["dmg"] = hd * float(MOVE_K["combo_heavy"])
	ch["kb"] = float(h["kb"]) * 1.3
	ch["wind"] = float(h["wind"]) * 1.1
	if bool(k.get("ranged", false)):
		ch["pierce"] = int(h.get("pierce", 0)) + 2
		ch["big"] = true
	else:
		ch["range"] = float(h["range"]) * 1.15
	k["combo_heavy"] = ch
	match id:
		"MOON SCYTHE":
			# geniş yay / dönen biçiş
			k["dash_atk"] = _mv("dash_atk", da, 270.0, rng * 1.15, [0.06, 0.12, 0.3], 7.0, 9.0)
			k["dash_heavy"] = _mv("dash_heavy", dh, 360.0, rng * 1.35, [0.14, 0.22, 0.38], 2.0, 12.0)
		"SUN MACE":
			# sıçrayıp yere vuruş / yere çakılma
			k["dash_atk"] = _mv("dash_atk", da, 360.0, 2.8, [0.22, 0.1, 0.35], 7.0, 12.0, {"hop": 1.3})
			k["dash_heavy"] = _mv("dash_heavy", dh, 360.0, 3.6, [0.3, 0.12, 0.45], 4.0, 15.0, {"hop": 2.0})
		"COMET SPEAR":
			# uzun saplama / sırıkla sıçrayıp çakılma
			k["dash_atk"] = _mv("dash_atk", da, 26.0, rng * 1.5, [0.05, 0.12, 0.28], 13.0, 10.0)
			k["dash_heavy"] = _mv("dash_heavy", dh, 360.0, 3.4, [0.24, 0.12, 0.4], 6.0, 12.0, {"hop": 1.6})
		"METEOR CHAIN":
			# zincir savurma / dönen kasırga
			k["dash_atk"] = _mv("dash_atk", da, 320.0, rng * 1.2, [0.05, 0.14, 0.28], 5.0, 8.0)
			k["dash_heavy"] = _mv("dash_heavy", dh, 360.0, rng * 1.4, [0.12, 0.26, 0.35], 1.0, 11.0)
		"CENTAUR BOW":
			# geriye sıçrayıp ok yelpazesi / geriye sıçrayıp üç delici ok
			var c0d := float(c0["dmg"])
			k["dash_atk"] = {"move": "dash_atk", "wind": 0.12, "act": 0.04, "rec": 0.3, "dmg": c0d * 0.75, "arrows": 5, "spread": 12.0,
				"pierce": 0, "speed": 36.0, "range": 12.0, "kb": 2.0, "a0": 0.0, "a1": 0.0, "arc": 0.0, "step": -10.0, "finisher": true}
			k["dash_heavy"] = {"move": "dash_heavy", "wind": 0.22, "act": 0.05, "rec": 0.35, "dmg": hd * 0.45, "arrows": 3, "spread": 8.0,
				"pierce": 3, "speed": 44.0, "range": 15.0, "kb": 3.0, "a0": 0.0, "a1": 0.0, "arc": 0.0, "step": -8.0, "finisher": true}
			k["counter"] = {"move": "counter", "wind": 0.05, "act": 0.04, "rec": 0.3, "dmg": ct, "arrows": 1, "spread": 0.0,
				"pierce": 2, "speed": 50.0, "range": 15.0, "kb": 4.0, "a0": 0.0, "a1": 0.0, "arc": 0.0, "step": 0.0, "finisher": true}
			return
		_:
			# STAR SWORD: ileri delici kesik / dönen kesik
			k["dash_atk"] = _mv("dash_atk", da, 70.0, rng * 1.3, [0.05, 0.1, 0.25], 9.0, 8.0)
			k["dash_heavy"] = _mv("dash_heavy", dh, 360.0, rng * 1.3, [0.12, 0.2, 0.35], 2.0, 12.0)
	k["counter"] = _mv("counter", ct, 140.0, rng * 1.2, [0.03, 0.1, 0.25], 6.0, 10.0)


static func _buff(a: Dictionary) -> void:
	a["dmg"] = float(a["dmg"]) * MELEE_DMG
	for key in ["wind", "rec"]:
		if a.has(key):
			a[key] = float(a[key]) * MELEE_SPEED


static func _raw_kit(id: String) -> Dictionary:
	match id:
		"MOON SCYTHE":
			return {
				"color": Color(0.75, 0.82, 1.0),
				"combo": _combo(210.0, 3.1, [11.0, 11.0, 22.0], [0.1, 0.09, 0.28], [2.0, 2.0, 3.5], [5.0, 5.0, 10.0]),
				"heavy": {"wind": 0.35, "act": 0.16, "rec": 0.45, "dmg": 22.0, "arc": 360.0, "range": 3.7, "kb": 11.0, "a0": 0.0, "a1": TAU, "step": 0.0, "finisher": true},
				"heavy_cd": 2.0,
				"skills": [
					{"name": "CRESCENT REAP", "cd": 6.0, "type": "boomerang", "dmg": 14.0, "range": 9.0},
					{"name": "LUNAR TIDE", "cd": 10.0, "type": "vortex", "radius": 4.0, "dmg": 4.0, "duration": 2.5, "max_range": 8.0},
					{"name": "ECLIPSE", "cd": 16.0, "type": "eclipse", "radius": 4.0, "dmg": 6.0, "stun": 2.0, "buff": 4.0},
				],
			}
		"SUN MACE":
			return {
				"color": Color(1.0, 0.75, 0.3),
				"combo": _combo(130.0, 2.5, [17.0, 17.0, 32.0], [0.16, 0.1, 0.38], [2.0, 2.0, 3.0], [7.0, 7.0, 14.0]),
				"heavy": {"wind": 0.45, "act": 0.14, "rec": 0.5, "dmg": 30.0, "arc": 360.0, "range": 3.2, "kb": 14.0, "a0": 0.0, "a1": TAU, "step": 0.0, "finisher": true},
				"heavy_cd": 2.0,
				"skills": [
					{"name": "SOLAR FLARE", "cd": 8.0, "type": "cone", "dmg": 18.0, "reach": 5.5},
					{"name": "ZENITH SLAM", "cd": 10.0, "type": "leap", "max_range": 7.0, "radius": 2.8, "dmg": 26.0},
					{"name": "CORONA", "cd": 15.0, "type": "aura", "radius": 2.8, "dmg": 5.0, "tick": 0.45, "duration": 5.0},
				],
			}
		"COMET SPEAR":
			return {
				"color": Color(0.6, 0.85, 1.0),
				"combo": _combo(50.0, 3.8, [10.0, 10.0, 20.0], [0.07, 0.08, 0.2], [4.0, 4.0, 7.0], [4.0, 4.0, 9.0]),
				"heavy": {"wind": 0.3, "act": 0.12, "rec": 0.4, "dmg": 26.0, "arc": 40.0, "range": 5.0, "kb": 10.0, "a0": -0.35, "a1": 0.35, "step": 11.0, "finisher": true},
				"heavy_cd": 2.0,
				"skills": [
					{"name": "COMET THROW", "cd": 6.0, "type": "wave", "dmg": 22.0, "speed": 26.0, "range": 15.0, "width": 0.35},
					{"name": "PERIHELION CHARGE", "cd": 8.0, "type": "charge", "dist": 8.0, "dmg": 18.0},
					{"name": "TAIL SWEEP", "cd": 9.0, "type": "line", "dmg": 14.0, "count": 6},
				],
			}
		"METEOR CHAIN":
			return {
				"color": Color(1.0, 0.55, 0.35),
				"combo": _combo(170.0, 3.3, [7.0, 7.0, 14.0], [0.05, 0.07, 0.15], [2.0, 2.0, 3.0], [3.0, 3.0, 8.0]),
				"heavy": {"wind": 0.2, "act": 0.18, "rec": 0.35, "dmg": 16.0, "arc": 360.0, "range": 3.4, "kb": 9.0, "a0": 0.0, "a1": TAU, "step": 0.0, "finisher": true},
				"heavy_cd": 2.0,
				"skills": [
					{"name": "IMPACT", "cd": 8.0, "type": "starfall", "radius": 2.4, "count": 1, "dmg": 30.0, "delay": 0.6, "star_r": 0.55, "max_range": 8.0},
					{"name": "ORBIT", "cd": 14.0, "type": "orbit", "radius": 2.2, "dmg": 6.0, "duration": 5.0, "count": 2},
					{"name": "CHAIN HOOK", "cd": 7.0, "type": "hook", "dmg": 16.0, "range": 9.0},
				],
			}
		"CENTAUR BOW":
			# menzilli: saldırılar ok fırlatır (arrows: ok sayısı, spread: yelpaze açısı, pierce: kaç düşmanı deler)
			return {
				"color": Color(0.78, 0.65, 1.0),
				"ranged": true,
				"combo": [
					{"wind": 0.16, "act": 0.04, "rec": 0.3, "dmg": 12.0, "arrows": 1, "spread": 0.0, "pierce": 0, "speed": 34.0, "range": 12.0, "kb": 0.0, "a0": 0.0, "a1": 0.0, "arc": 0.0, "step": 0.0},
					{"wind": 0.16, "act": 0.04, "rec": 0.3, "dmg": 12.0, "arrows": 1, "spread": 0.0, "pierce": 0, "speed": 34.0, "range": 12.0, "kb": 0.0, "a0": 0.0, "a1": 0.0, "arc": 0.0, "step": 0.0},
					{"wind": 0.22, "act": 0.05, "rec": 0.48, "dmg": 8.0, "arrows": 3, "spread": 26.0, "pierce": 0, "speed": 34.0, "range": 12.0, "kb": 0.0, "a0": 0.0, "a1": 0.0, "arc": 0.0, "step": -2.0, "finisher": true},
				],
				"heavy_cd": 1.5,
				"heavy": {"wind": 0.55, "act": 0.05, "rec": 0.4, "dmg": 50.0, "arrows": 1, "spread": 0.0, "pierce": 2, "speed": 44.0, "range": 15.0, "kb": 0.0, "a0": 0.0, "a1": 0.0, "arc": 0.0, "step": 0.0, "finisher": true},
				"skills": [
					{"name": "ARROW RAIN", "cd": 10.0, "type": "starfall", "radius": 2.6, "count": 10, "dmg": 7.5, "delay": 0.55, "star_r": 0.07, "max_range": 10.0},
					{"name": "PIERCING STAR", "cd": 7.0, "type": "wave", "dmg": 22.0, "speed": 30.0, "range": 16.0, "width": 0.25},
					{"name": "CENTAUR LEAP", "cd": 11.0, "type": "disengage", "dist": 4.5, "radius": 2.4, "dmg": 15.0, "stun": 0.8},
				],
			}
	# STAR SWORD (varsayılan)
	return {
		"color": Color(0.95, 0.9, 0.7),
		"combo": _combo(150.0, 2.5, [9.0, 9.0, 18.0], [0.06, 0.08, 0.2], [3.0, 3.0, 5.0], [4.0, 4.0, 10.0]),
		"heavy": {"wind": 0.28, "act": 0.14, "rec": 0.42, "dmg": 20.0, "arc": 360.0, "range": 3.1, "kb": 12.0, "a0": 0.0, "a1": TAU, "step": 0.0, "finisher": true},
		"heavy_cd": 2.0,
		"skills": [
			{"name": "STARFALL", "cd": 9.0, "type": "starfall", "radius": 1.8, "count": 5, "dmg": 13.0, "delay": 0.5, "star_r": 0.16, "max_range": 8.0},
			{"name": "LIGHT WAVE", "cd": 6.0, "type": "wave", "dmg": 13.0, "speed": 17.0, "range": 11.0, "width": 1.0},
			{"name": "CONSTELLATION STEP", "cd": 11.0, "type": "path", "dist": 6.0, "dmg": 16.0, "delay": 0.4},
		],
	}
