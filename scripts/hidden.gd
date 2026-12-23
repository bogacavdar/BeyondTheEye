extends RefCounted
## ADIM 18: GİZLİ ODALAR VE RASTGELE OLAYLAR (docs/ADIM_18_19.md §18). Yalnız kurallar ve metinler; sahne işleri
## hidden_play.gd'de, görünüş arena/arena_hidden.gd'de. 1000 yolculuk benzetimi de bu işlevleri çağırır.
##  Sönük yıldız: bölge başına en çok bir, %35; yolculuğun ilk iki odasında ve boss odasında yok;
##   ilk dört bölgede hiç çıkmadıysa beşincide kesin. Üç vuruşta yanar, oda bitince küçük üçüncü kapı açılır.
##  Gizli oda oda sırasını ilerletmez (run_room aynı kalır); bitince önceki odanın kapıları yeniden sunulur.
##  Olay: oda başına %12, bölge başına en çok bir; ilk üç odada, boss'ta, sığınakta, gizli odada yok; art arda aynısı yok.
## Yolculuk içi durum GameData.run_hid'de (yolculuk kaydına girer); yapraklar kalıcı kayıtta (story["leaves"]).

const KINDS := ["archive", "mirror", "trial", "wish", "garden"]
const ARENA_R := 11.0
const ZONES := ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]
const STAR_P := 0.35
const EVENT_P := 0.12
const BOON_CAP := 2            # §18.4: Adım 18'in tümü yolculuk başına en çok 2 lütuf ekler
const ZONE_K := [1.0, 1.4, 1.8, 2.2, 2.6, 3.0, 3.4, 3.8, 4.2, 4.6, 5.0, 5.5]   # room_base._on_cleared ile aynı
const ROOM_BONUS := [10, 15, 20, 25]
const EVENTS := ["falling", "wind", "eclipse", "stranger", "runaway", "fullmoon"]
const WIND := 1.12             # Merkür Rüzgârı: hareket +%12 (hazırlık süreleri değişmez)
const MOON_HEAL := 2.0         # Dolunay: başarılı savuşturma başına can
const MOON_CAP := 20.0         # oda başına en çok
const GARDEN_HEAL := 0.2
const GARDEN_SHIELD := 20.0
const TRIAL_N := 10
const COL := Color(0.86, 0.9, 1.0)   # gizli odaların ortak gümüş ışığı (Adım 20'nin altın-yeşilinden ayrı)

const NAMES := {
	"archive": ["THE FORGOTTEN ARCHIVE", "UNUTULMUŞ ARŞİV"],
	"mirror": ["THE MIRROR WELL", "AYNA KUYUSU"],
	"trial": ["THE PARRY TRIAL", "SAVUŞTURMA SINAVI"],
	"wish": ["THE WISHING WELL", "DİLEK KUYUSU"],
	"garden": ["THE SILENT GARDEN", "SESSİZ BAHÇE"],
}
const LINES := {
	"archive": ["Fallen shelves. Every chart has the same scratched place.", "Devrik raflar. Her haritada aynı yer kazınmış."],
	"mirror": ["Your reflection has learned your weapon.", "Yansıman silahını öğrenmiş."],
	"trial": ["Ten golden strikes. Meet them; nothing here will wound you.", "On altın vuruş. Karşıla; burada hiçbiri yaralamaz."],
	"wish": ["Every wish asks for something back.", "Her dilek karşılığında bir şey ister."],
	"garden": ["Walk, and the star flowers open. Stand still, and they all do.", "Yürü, yıldız çiçekleri açılsın. Dur, hepsi açılsın."],
}
const GLYPH := {"archive": "✎", "mirror": "◐", "trial": "✦", "wish": "☄", "garden": "✿"}

## Arşiv yaprakları (belgedeki tablo, birebir)
const LEAVES := [
	["I redrew the chart. The ink always runs in the same place.", "Haritayı yeniden çizdim. Mürekkep hep aynı yerde dağılıyor."],
	["I counted twelve chairs today. There were thirteen cups on the table.", "Bugün on iki sandalye saydım. Masada on üç bardak vardı."],
	["The sick still come to the door. They cannot say who they are looking for.", "Hastalar hâlâ kapıya geliyor. Kimi aradıklarını söyleyemiyorlar."],
	["Saturn put out his forge last night. He says he will never make another blade.", "Satürn dün gece ocağını söndürdü. Bir daha bıçak dövmeyecekmiş."],
	["I asked Mother Moon. She smiled. It was the first time I feared her.", "Ay Ana'ya sordum. Gülümsedi. İlk kez ondan korktum."],
	["If it is you reading this, you have recognised the handwriting.", "Bunu okuyan sensen, el yazını tanımışsındır."],
]
const LEAVES_UI := {
	"title": ["ARCHIVE LEAVES", "ARŞİV YAPRAKLARI"],
	"locked": ["A torn leaf. Its page is still somewhere in the dark.", "Yırtık bir yaprak. Sayfası hâlâ karanlıkta bir yerde."],
	"leaf": ["LEAF %d", "YAPRAK %d"],
}

const EV_INFO := {
	"falling": {"glyph": "✧", "col": Color(0.95, 0.97, 1.0), "name": ["FALLING STARS", "KAYAN YILDIZLAR"],
		"line": ["White-ringed stars fall. They stun your foes and leave a little dust.", "Beyaz halkalı yıldızlar düşer. Düşmanı sersemletir, biraz toz bırakır."]},
	"wind": {"glyph": "☿", "col": Color(0.7, 0.95, 0.9), "name": ["MERCURY WIND", "MERKÜR RÜZGÂRI"],
		"line": ["Everyone moves faster. Attacks still take their time.", "Herkes daha hızlı koşar. Saldırılar yine aynı sürede hazırlanır."]},
	"eclipse": {"glyph": "◑", "col": Color(0.75, 0.8, 1.0), "name": ["BRIEF ECLIPSE", "KISA TUTULMA"],
		"line": ["The arena darkens. Only your light remains. More dust.", "Arena kararır, yalnız senin ışığın kalır. Toz daha bol."]},
	"stranger": {"glyph": "✶", "col": Color(1.0, 0.8, 0.55), "name": ["THE STRANGER", "YABANCI"],
		"line": ["One from another sign walks in the last wave. Beat it for a fourth card.", "Son dalgada başka bir burçtan biri gelir. Yenersen dördüncü kart."]},
	"runaway": {"glyph": "☆", "col": Color(1.0, 0.92, 0.6), "name": ["RUNAWAY STAR", "KAÇAK YILDIZ"],
		"line": ["A small light flees. Catch it within fifteen seconds.", "Küçük bir ışık kaçıyor. On beş saniyede yakala."]},
	"fullmoon": {"glyph": "○", "col": Color(0.85, 0.9, 1.0), "name": ["FULL MOON", "DOLUNAY"],
		"line": ["Every parry restores a little health.", "Her savuşturma biraz can verir."]},
}
const UI := {
	"read": ["READ THE LEAF", "YAPRAĞI OKU"],
	"pay_hp": ["OFFER A QUARTER OF YOUR LIFE", "CANININ DÖRTTE BİRİNİ VER"],
	"pay_dust": ["OFFER HALF YOUR STARDUST", "TOZUNUN YARISINI VER"],
	"wish_for": ["WISH FOR %s", "%s İÇİN DİLE"],
	"no_dust": ["You carry no stardust to give.", "Verecek tozun yok."],
	"trial_score": ["%d / 10 met", "%d / 10 karşılandı"],
	"trial_end": ["THE TRIAL ENDS", "SINAV BİTTİ"],
	"bloom": ["THE GARDEN BLOOMS", "BAHÇE AÇTI"],
	"shield": ["A shield waits for your next fight", "Sonraki dövüşte seni bir kalkan bekliyor"],
	"venus_shield": ["Venus is turned away: the garden's mending becomes a shield", "Venüs geri dönük: bahçenin şifası kalkana döndü"],
	"heal": ["The garden mends you", "Bahçe seni onarır"],
	"leaf_got": ["A leaf for the Almanac", "Almanak'a bir yaprak"],
	"leaf_again": ["You have read this leaf before", "Bu yaprağı daha önce okudun"],
	"caught": ["CAUGHT", "YAKALANDI"],
	"fled": ["It slipped away", "Kaçıp gitti"],
	"stranger_in": ["Someone from another sign is coming", "Başka bir burçtan biri geliyor"],
	"fourth": ["A fourth card waits", "Dördüncü kart seni bekliyor"],
	"mirror_won": ["YOUR REFLECTION BOWS", "YANSIMAN EĞİLİR"],
}


static func _gd():
	return load("res://scripts/game_data.gd")


static func t(pair: Array) -> String:
	return String(pair[1]) if String(_gd().lang) == "tr" else String(pair[0])


static func zone_i(room_i: int) -> int:
	return clampi(room_i / 5, 0, 11)


static func local_of(room_i: int) -> int:
	return room_i % 5


static func zkey(room_i: int) -> String:
	return "%d:%d" % [int(_gd().run_cycle), zone_i(room_i)]


static func rkey(room_i: int) -> String:
	return "%d:%d" % [int(_gd().run_cycle), room_i]


static func st() -> Dictionary:
	var GD = _gd()
	if not (GD.run_hid is Dictionary):
		GD.run_hid = {}
	return GD.run_hid


## Odanın taban tozu (room_base._on_cleared'deki oda payı, retro çarpanı hariç)
static func unit(room_i: int) -> float:
	return float(ROOM_BONUS[mini(local_of(room_i), 3)]) * float(ZONE_K[zone_i(room_i)])


static func combat_reward(reward: String) -> bool:
	return not (reward == "rest" or reward == "boss" or reward == "secret" or reward == "secret_choice" or reward.begins_with("hidden:"))


# ---------------------------------------------------------------- sönük yıldız

## Bu dövüş odasında sönük yıldız var mı (ilk girişte karar verilir; yarım kalan kayıttan dönünce aynı karar)
static func star_here(room_i: int, reward: String, is_boss: bool, tutorial := false) -> bool:
	if is_boss or tutorial or room_i < 2 or local_of(room_i) > 3 or not combat_reward(reward):
		return false
	var s := st()
	var rooms: Dictionary = s.get("star_rooms", {})
	var rk := rkey(room_i)
	if rooms.has(rk):
		return bool(rooms[rk])
	var plan: Dictionary = s.get("plan", {})
	var zk := zkey(room_i)
	var loc := local_of(room_i)
	if not plan.has(zk):
		var shown := int(s.get("shown", 0))
		var force := zone_i(room_i) >= 4 and shown == 0   # ilk dört bölgede hiç çıkmadıysa
		if force:
			plan[zk] = loc   # beşinci bölge: ilk uygun odada
		elif randf() < STAR_P:
			plan[zk] = randi_range(loc, 3)
		else:
			plan[zk] = -1
		s["plan"] = plan
	var want := int(plan[zk])
	var yes := want >= 0 and loc >= want
	if yes:
		plan[zk] = -2   # bu bölgede kullanıldı
		s["shown"] = int(s.get("shown", 0)) + 1
	rooms[rk] = yes
	s["star_rooms"] = rooms
	return yes


static func star_lit(room_i: int) -> bool:
	return String(st().get("lit", "")) == rkey(room_i)


static func light_star(room_i: int) -> void:
	st()["lit"] = rkey(room_i)


## Kapıdan girerken hangi gizli oda: bu yolculukta görülmemiş olanlardan biri (beşi de görüldüyse baştan)
static func pick_kind() -> String:
	var s := st()
	var seen: Array = s.get("seen", [])
	var allowed: Array = KINDS if boon_ok() else ["archive", "garden"]   # lütuf sınırı dolduysa lütuf veren odalar gelmez
	var pool: Array = []
	for k in allowed:
		if not seen.has(k):
			pool.append(k)
	if pool.is_empty():
		for k in allowed:
			seen.erase(k)
		pool = allowed.duplicate()
	var k: String = pool[randi() % pool.size()]
	seen.append(k)
	s["seen"] = seen
	return k


# ---------------------------------------------------------------- olaylar

static func event_here(room_i: int, reward: String, is_boss: bool, tutorial := false) -> String:
	if is_boss or tutorial or room_i < 3 or local_of(room_i) > 3 or not combat_reward(reward):
		return ""
	var s := st()
	var rolled: Dictionary = s.get("ev_rooms", {})
	var rk := rkey(room_i)
	if rolled.has(rk):
		return String(rolled[rk])
	var zones: Array = s.get("ev_zones", [])
	var ev := ""
	if not zones.has(zkey(room_i)) and randf() < EVENT_P:
		var pool: Array = EVENTS.duplicate()
		pool.erase(String(s.get("ev_last", "")))
		ev = String(pool[randi() % pool.size()])
		zones.append(zkey(room_i))
		s["ev_zones"] = zones
		s["ev_last"] = ev
	rolled[rk] = ev
	s["ev_rooms"] = rolled
	return ev


# ---------------------------------------------------------------- ödüller

## Lütuf veren ödül sınırı: ikiden sonra lütuf yerine toz
static func boon_ok() -> bool:
	return int(st().get("boons", 0)) < BOON_CAP


static func count_boon() -> void:
	st()["boons"] = int(st().get("boons", 0)) + 1


## Gizli odalar ve olayların yolculuk başına ek toz bütçesi (Adım 18 sınırı: toz en çok +%10).
## Taban, 48 dövüş odasının yalnız oda payıdır (toz kapısı, düşman ve boss tozu sayılmaz), yani gerçek
## yolculuğa göre ek toz her zaman %9'un altında kalır. Sonsuz Gökyüzü'nde her döngü yeni bir bütçe açar.
const DUST_BUDGET := 0.09


static func dust_left() -> int:
	var sum := 0.0
	for z in ZONE_K.size():
		for l in 4:
			sum += float(ROOM_BONUS[l]) * float(ZONE_K[z])
	var cap := int(sum * DUST_BUDGET) * (int(_gd().run_cycle) + 1)
	return maxi(cap - int(st().get("dust", 0)), 0)


## Ek tozu verir (bütçeyle sınırlı); verilen miktarı döndürür
static func add_dust(n: int) -> int:
	n = mini(n, dust_left())
	if n <= 0:
		return 0
	var GD = _gd()
	GD.stardust += n
	GD.run_dust += n
	st()["dust"] = int(st().get("dust", 0)) + n
	return n


static func archive_dust(room_i: int) -> int:
	return int(round(unit(room_i) * 0.5))


## Sınav: 6+ toz, 8+ lütuf, 10 lütuf + Ay Taşı. Lütuf sınırı dolduysa lütuf yerine toz.
static func trial_reward(score: int) -> Dictionary:
	if score >= 10:
		return {"boon": true, "moonstone": true}
	if score >= 8:
		return {"boon": true}
	if score >= 6:
		return {"dust": 0.8}
	return {}


static func fallback_dust(room_i: int) -> int:
	return int(round(unit(room_i) * 0.8))


# ---------------------------------------------------------------- yapraklar (kalıcı kayıt)

static func leaves() -> Array:
	var s: Dictionary = _gd().story
	if not s.has("leaves"):
		s["leaves"] = []
	return s["leaves"]


## Sıradaki okunmamış yaprak (yoksa -1)
static func next_leaf() -> int:
	var have := leaves()
	for i in LEAVES.size():
		if not have.has(i):
			return i
	return -1


static func take_leaf(i: int) -> void:
	var have := leaves()
	if i >= 0 and not have.has(i):
		have.append(i)
