extends RefCounted
## DÜŞMAN RİTMİ (docs/DOVUS_PLANI.md, 5. adım). Sıradan düşman ara sıra altın ve kızıl vuruşu tek dizide karıştırır.
## Dizi role bağlıdır, rastgele değildir: oyuncu düşmanı tanıdıkça sırayı ezberler.
##   Gölge: altın, (altın,) kızıl · Sıçrayan ve iri: önce kızıl, sonra altın (kızılı uzaktan atanlarda tersi)
## Altını savuşturan diziyi keser; diziyi atlatan, soluğu kesilmiş düşmanı açık yakalar.
## Boss'lar, öğretici, taşçık ve küçük kopyalar dizi yapmaz. Hasar, menzil ve alan değişmez: yalnız sıra ve süre.

static var on := true         # ölçüm betikleri kapatabilir
static var count := 0        # başlayan diziler (oda kaydı ve ipucu için)

const SHARE := {"learn": 0.45, "cancer": 0.50, "full": 0.55}   # hazır düşmanın hamlelerinin kaçta kaçı dizi olur
const GAP := 7.0               # aynı düşmanın iki dizisi arası (sn)
const GOLD_MIN := 0.44         # dizinin devam vuruşunda en kısa hazırlık (sn): savuşturmaya yeter
const RED_MIN := 0.58          # kızılda atılma ya da yürüyüp çıkma payı
const LEARN := 1.2             # ilk üç bölgede devam vuruşları daha yavaş
const KEEP := 0.75             # uzun vuruşların hazırlığı kendi süresinin bu payına iner
const STEP := 1.5              # iki vuruş arasında en çok bu kadar yaklaşır (m)
const STEP_END := 0.6          # adım hazırlığın bu payında biter; sonra yer ve yön sabit
const OPEN := {"brute": 1.5, "shade": 1.15, "leaper": 1.15}   # biten dizinin ardından açık kalma süresi
const NEAR := ["rend", "quake", "pounce", "butt", "reap", "roar", "grab"]   # kızılı gövdesiyle vuranlar
const FAR := ["ramcharge", "fissure", "tidewave", "ballista"]               # dizinin yalnız sonunda gelir
const GOLD := ["claw", "smash"]


static func _find(e, names: Array) -> Dictionary:
	for a in e.attacks:
		if String(a["name"]) in names:
			return a
	return {}


## Bu düşmanın dizisi (saldırı sözlükleri); dizisi yoksa boş
static func pattern(e) -> Array:
	if e.zone == "tutorial" or e.room_zone == "tutorial" or e.pebble or e.mini or e.kind == "caster":
		return []
	var gold := _find(e, GOLD)
	if gold.is_empty():
		return []
	var near := _find(e, NEAR)
	var far := _find(e, FAR)
	if e.kind == "shade":
		var last: Dictionary = near if not near.is_empty() else far
		if last.is_empty():
			return []
		return [gold, last] if int(e._tier()["chain"]) < 3 else [gold, gold, last]
	if not near.is_empty():
		return [near, gold]
	return [gold, far] if not far.is_empty() else []


static func _share(e) -> float:
	var z: String = e._tier_zone()
	if z == "aries" and int(e.room_local) < 2:
		return 0.0             # ilk iki oda: önce tek vuruşlar öğrenilir
	var s: float = float(SHARE["learn"]) if e._early() else float(SHARE["cancer"] if z == "cancer" else SHARE["full"])
	return s + (0.1 if e.elite else 0.0)


## Seçilen saldırı dizinin ilk vuruşuysa diziye döner. Odada aynı anda tek dizi olur.
static func begin(e) -> void:
	e.seq = []
	if not on or e.seq_cd > 0.0:
		return
	var p := pattern(e)
	if p.is_empty() or randf() >= _share(e):
		return
	# dizi kendi ilk vuruşuyla açılır: o vuruş şu an yapılabiliyor olmalı
	var a: Dictionary = p[0]
	if String(a["name"]) != String(e.atk["name"]):
		var d: Vector3 = e._aim_point - e.global_position
		d.y = 0.0
		if float(e._cd[a["name"]]) > 0.0 or d.length() < float(a["min"]) or d.length() > float(a["max"]) \
				or (not bool(a["parry"]) and e._red_attackers() >= 2):
			return
	for o in e.get_tree().get_nodes_in_group("enemies"):
		if o != e and not o.dead and o.get("seq") is Array and not o.seq.is_empty():
			return
	e.atk = a
	e.seq = p
	e.seq_i = 0
	count += 1
	e.seq_cd = GAP
	e._chain_left = 0


## Sıradaki vuruş. true: sürüyor · false: dizi yok ya da bitti
static func next(e, hero_ok: bool) -> bool:
	if e.seq.is_empty():
		return false
	var left: int = e.seq.size() - 1 - int(e.seq_i)
	var a: Dictionary = e.seq[int(e.seq_i) + 1] if left > 0 else {}
	var to := Vector3.ZERO
	if hero_ok:
		to = e.hero.global_position - e.global_position
		to.y = 0.0
	if left <= 0 or not hero_ok or to.length() > maxf(float(a["reach"]), float(a["max"])) + STEP \
			or (not bool(a["parry"]) and e._red_attackers() >= 2):
		# bitti ya da hedef kaçtı: soluğu kesilir
		for s in e.seq:
			e._cd[s["name"]] = maxf(float(e._cd[s["name"]]), float(s["cd"]))
		e.seq_open = float(OPEN.get(e.kind, 1.15))
		Sfx.play_at(e.global_position, "enemyattack", -9.0, 0.06, 0, 0.62 * e._voice_pitch())
		e.seq = []
		return false
	e.seq_i += 1
	e.atk = a
	e._wscale = scale_of(e, a)
	if to.length() > 0.1:
		e._aim_dir = to.normalized()
	e._aim_point = e.hero.global_position
	e._set_state("windup")
	return true


static func scale_of(e, a: Dictionary) -> float:
	var w := maxf(float(a["windup"]), 0.01)
	var least := (GOLD_MIN if bool(a["parry"]) else RED_MIN) * (LEARN if e._early() else 1.0)
	return maxf(w * KEEP, least) / w


## Devam vuruşunun hazırlığında hedefe kısa bir adım
static func step(e) -> Vector3:
	if e.seq.is_empty() or int(e.seq_i) == 0 or not (String(e.atk["name"]) in GOLD or String(e.atk["name"]) in NEAR) or String(e.atk["name"]) == "pounce":
		return Vector3.ZERO
	var t: float = e._wl() * STEP_END
	if e._st >= t or e.hero == null or not is_instance_valid(e.hero):
		return Vector3.ZERO
	var d: Vector3 = e.hero.global_position - e.global_position
	d.y = 0.0
	if d.length() <= float(e.atk["reach"]) * 0.7:
		return Vector3.ZERO
	return e._aim_dir * (STEP / t)


## Her vuruşta sesi yükselir: dizi kulakla da sayılır
static func pitch(e) -> float:
	return 1.0 if e.seq.is_empty() else 1.0 + 0.16 * float(e.seq_i)


static func stop(e) -> void:
	e.seq = []
	e.seq_open = 0.0
