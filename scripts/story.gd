extends RefCounted
## HİKÂYE (Adım 17, docs/HIKAYE.md): burç sözleri, Ay Ana / Satürn / ölüm sözleri, açılış, Balık'ın ad anı, Anılar.
## Metinler almanak düzeninde iki dilde tutulur: [İngilizce, Türkçe]. Türkçeler belgedeki gibidir.
## Yolcu konuşmaz: buradaki her söz başkasınındır.
## GİZLİ AD: on üçüncünün adı yalnız NAME sabitinde durur ve yalnız Balık'ın son evresinde (ad anı) ve
## sonrasında görünür. Başka hiçbir metinde, başarımda, menüde geçmez (work/s17/chk/ad_chk.gd denetler).
##
## Kayıt (GameData.story, "hikaye" bölümü):
##   intro: açılış görüldü · met: burç -> karşılaşma sayısı · lost: burç -> son dövüşte yenildi
##   mem: burç -> anı açıldı (arınma) · deaths: ölüm sayısı · seen: gösterilmiş Ay Ana/Satürn hikâye sözleri
##   named: Balık'ın ad anı görüldü
##   Adım 20: secret_door (gizli kapı görüldü), nameless_beaten, ending ("" | "name" | "nameless"), endings (görülen sonlar)

const SIGNS := ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]

## Karşılaşma (boss girişi): her öğe bir satır. İkizler iki ses gibi, satır satır.
const MEET := {
	"aries": [["I never learned to retreat. Don't you learn it.", "Geri çekilmeyi bilmem. Sen de öğrenme."]],
	"taurus": [["This is mine. It always was. I will not move.", "Burası benim. Hep benimdi. Kımıldamam."]],
	"gemini": [["We are two. You are one.", "İki kişiyiz, sen teksin."], ["Are you sure, brother?", "Emin misin kardeşim?"]],
	"cancer": [["Don't touch my children. I'll never give one up again.", "Çocuklarıma dokunma. Hiçbirini bir daha vermem."]],
	"leo": [["Kneel. Everyone kneels before the Sun.", "Diz çök. Güneşin önünde herkes diz çöker."]],
	"virgo": [["You are flawed. You must be weeded out.", "Kusurlusun. Ayıklanman gerek."]],
	"libra": [["Your crime will be read. Choose your sentence first.", "Suçun okunacak. Önce cezanı seç."]],
	"scorpio": [["Someone once stood on top of me. Now it's my turn.", "Üstümde duran biri vardı. Şimdi sıra bende."]],
	"sagittarius": [["My arrow never misses. Run, I want to see you.", "Okum hiç şaşmaz. Koş, seni görmek istiyorum."]],
	"capricorn": [["There is room for one at the summit.", "Zirvede tek kişilik yer var."]],
	"aquarius": [["I know what is best for everyone. I'll sacrifice you.", "Herkes için en doğrusunu bilirim. Seni feda ederim."]],
	"pisces": [["Don't wake me. If I wake, I'll remember.", "Uyandırma beni. Uyanırsam hatırlarım."]],
}

## Yenilip geri dönünce (karşılaşma sözünün yerine). Koç, Yengeç, Akrep, Oğlak belgeden; ötekiler aynı seste yazıldı.
const RETURN := {
	"aries": [["Again? Good.", "Yine mi? Güzel."]],
	"taurus": [["You came again. I am still here.", "Yine geldin. Ben yine buradayım."]],
	"gemini": [["Back again?", "Yine mi geldi?"], ["Back again.", "Yine geldi."]],
	"cancer": [["I buried you. How did you come back?", "Seni toprağa vermiştim. Nasıl döndün?"]],
	"leo": [["You fell and rose again. The Sun does not forgive that.", "Düştün, yine kalktın. Güneş bunu affetmez."]],
	"virgo": [["You were counted dead. My tally is ruined.", "Ölü sayılmıştın. Hesabım bozuldu."]],
	"libra": [["The verdict was given. Why are you still standing?", "Hüküm verilmişti. Neden hâlâ ayaktasın?"]],
	"scorpio": [["My venom kills. Why won't it take on you?", "Zehrim öldürür. Sende neden tutmuyor?"]],
	"sagittarius": [["My arrow found you. And still you run.", "Okum seni buldu. Yine de koşuyorsun."]],
	"capricorn": [["How many times have you died? I counted.", "Kaç kez öldün? Ben saydım."]],
	"aquarius": [["You were sacrificed. Coming back breaks the rule.", "Feda edilmiştin. Geri dönmek kurala aykırı."]],
	"pisces": [["You've walked into my dream again.", "Yine rüyama girdin."]],
}
## Belgede dönüş sözü olan burçlar (geri kalanı bu adımda yazıldı; nota listelenir)
const RETURN_FROM_DOC := ["aries", "cancer", "scorpio", "capricorn"]

## Arınma (yenildikten sonra): her biri Yolcu hakkında bir anı. Almanak'ın Anılar sayfası da bunları gösterir.
const PURIFY := {
	"aries": [["My rage is spent. I know this hand... it bound my brow once before.", "Öfkem dindi. Bu eli tanıyorum... alnımı daha önce de sarmıştı."]],
	"taurus": [["I rose from my place once. When someone was leaving. I did not follow.", "Yerimden bir kez kalkmıştım. Biri giderken. Peşinden yürümedim."]],
	"gemini": [["One of us had died.", "Birimiz ölmüştü."], ["Someone brought him back.", "Biri geri getirdi."], ["Who was it?", "Kimdi?"],
		["We promised never to tell.", "Söylemeyeceğimize söz verdik."]],
	"cancer": [["I gave one up. I gave it with my silence. Forgive me.", "Birini vermiştim. Susarak verdim. Bağışla beni."]],
	"leo": [["I saw a throne stand empty. I never asked. Kings are afraid too.", "Bir tahtın boş olduğunu gördüm. Sormadım. Krallar da korkar."]],
	"virgo": [["I counted. It always came to twelve. I wrote it down, knowing I'd counted wrong.", "Saydım. Hep on iki çıkıyordu. Yanlış saydığımı bildiğim halde yazdım."]],
	"libra": [["I cast my vote that day. The scales have not hung level since.", "O gün oy verdim. Kefeler o günden beri düz durmuyor."]],
	"scorpio": [["Your foot was on my back, and I never stung you. Do you remember why?", "Ayağın sırtımdaydı ve ben seni hiç sokmadım. Neden, hatırlıyor musun?"]],
	"sagittarius": [["The place beside me is empty. I never shot an arrow there. In case you came back.", "Yanım boş. Oraya hiç ok atmadım. Bir gün dönersin diye."]],
	"capricorn": [["You had a place too. I covered it with snow, so no trace would show.", "Senin yerin de vardı. Karla örttüm. İzin görünmesin diye."]],
	"aquarius": [["\"For the good of all,\" I said. Wasn't one of us part of all?", "\"Herkesin iyiliği için\" dedim. Bir kişi herkesten sayılmaz mıydı?"]],
	"pisces": [["In my dream there were thirteen of us. I woke, and we were twelve. Which was the dream?", "Rüyamda on üç kişiydik. Uyandım, on ikiydik. Hangisi rüyaydı?"]],
}

## Kartta burcun adı (unvan değil): [İngilizce, Türkçe]
const SIGN_NAME := {"aries": ["ARIES", "KOÇ"], "taurus": ["TAURUS", "BOĞA"], "gemini": ["GEMINI", "İKİZLER"], "cancer": ["CANCER", "YENGEÇ"],
	"leo": ["LEO", "ASLAN"], "virgo": ["VIRGO", "BAŞAK"], "libra": ["LIBRA", "TERAZİ"], "scorpio": ["SCORPIO", "AKREP"],
	"sagittarius": ["SAGITTARIUS", "YAY"], "capricorn": ["CAPRICORN", "OĞLAK"], "aquarius": ["AQUARIUS", "KOVA"], "pisces": ["PISCES", "BALIK"]}
const GLYPH := {"aries": "♈", "taurus": "♉", "gemini": "♊", "cancer": "♋", "leo": "♌", "virgo": "♍",
	"libra": "♎", "scorpio": "♏", "sagittarius": "♐", "capricorn": "♑", "aquarius": "♒", "pisces": "♓"}

## Açılış: üç satır
const INTRO := [["The sky bleeds from twelve wounds.", "Gökyüzü on iki yarayla kanıyor."],
	["No one asked whose wounds they were.", "Kimse kimin yarası olduğunu sormadı."],
	["Wake, traveler. You can look for your name later.", "Uyan, yolcu. Adını sonra ararsın."]]

## Ay Ana ve Satürn: ilerlemeye bağlı hikâye sözleri. Her biri bir kez öne geçer, sonra bağ ve mühür sözlerine dönülür.
## Başlangıç sözleri bugünkü sözlerdir (charms.gd LINES[0], saturn_ui.gd LINES[0]); onlar silinmedi.
## "secret": gizli finalden sonra (Adım 20): bir son seçilince açılır.
const AYANA := [
	{"id": "ayana_death", "when": "first_death", "s": ["You came back. I'm not surprised. I meant to pretend I was.", "Yine döndün. Şaşırmadım. Şaşırmış gibi yapacaktım."]},
	{"id": "ayana_cancer", "when": "cancer", "s": ["Don't ask me anything, child. If you ask, I'll have to lie.", "Bana bir şey sorma, çocuk. Sorarsan yalan söylemem gerekir."]},
	{"id": "ayana_scorpio", "when": "scorpio", "s": ["You paused there a while, didn't you? Your feet knew the place.", "Orada biraz durdun, değil mi? Ayağın yeri tanıdı."]},
	{"id": "ayana_pisces", "when": "pisces", "s": ["I hid your name. To protect me, not you.", "Adını sakladım. Seni değil, beni korusun diye."]},
	{"id": "ayana_secret", "when": "secret", "s": ["Now I can say your name aloud.", "Artık adını yüksek sesle söyleyebilirim."]},
]
const SATURN := [
	{"id": "saturn_three", "when": "three", "s": ["That hand doesn't suit a blade. It was made for other work.", "Elin bıçağa yakışmıyor. Başka bir iş için yapılmış o el."]},
	{"id": "saturn_libra", "when": "libra", "s": ["Cutting is easy. Looking at where you cut is hard.", "Bir şeyi kesmek kolaydır. Kestiğin yere bakmak zordur."]},
	{"id": "saturn_scorpio", "when": "scorpio", "s": ["I forged that blade. It cut a name. I never forged another.", "O bıçağı ben dövdüm. Bir ad kesti. Sonra bir daha dövmedim."]},
	{"id": "saturn_pisces", "when": "pisces", "s": ["I cut it. I would cut it again. But every night I look at that gap.", "Ben kestim. Yine keserdim. Ama her gece o boşluğa bakıyorum."]},
	{"id": "saturn_secret", "when": "secret", "s": ["Time tests every metal. It tested you too.", "Zaman her metali sınar. Seni de sınadı."]},
]

## Ölüm ekranı ("yıldızlar söner" altında tek satır); ölüm sayısına göre sırayla
const DEATH := [["Death knew you, and sent you back.", "Ölüm seni tanıdı ve geri çevirdi."],
	["You did this for others, once.", "Bunu daha önce başkaları için yapmıştın."],
	["One more wound. It will close.", "Bir yara daha. Kapanır."],
	["The stars don't forget. Some only pretend to.", "Yıldızlar unutmaz. Bazıları unutmuş gibi yapar."]]

## Balık'ın son evresi: on bir yankının her biri bir hece ya da söz taşır; on birincide ad çıkar.
## On parça iki cümleyi kurar, on birinci addır.
const ECHO_WORDS := [
	["Twelve", "On"], ["times", "iki"], ["you", "kez"], ["healed", "iyileş-"], ["us.", "tirdin"],
	["All", "bizi."], ["twelve", "On"], ["of us", "ikimiz"], ["kept", "de"], ["silent.", "sustuk."]]
## Tam cümleler (ad anında ve HIKAYE_METIN.md'de)
const ECHO_LINES := [["Twelve times you healed us.", "On iki kez iyileştirdin bizi."], ["All twelve of us kept silent.", "On ikimiz de sustuk."]]
## On üçüncünün adı. Balık'tan önce hiçbir yerde gösterilmez.
const NAME := ["SERPENT BEARER", "YILANCI"]

## GİZLİ FİNAL (Adım 20, HIKAYE.md §8). Gölge boss'un adı ve sözleri yalnız bu blokta durur; kapı açılmadan hiçbir
## yerde görünmez (work/s20/chk/ad_chk.py denetler). Okuyan yerler: void_boss.gd, secret_end.gd, room_base.gd.
## "core" belgedeki sözdür; "revive", "heavy", "last", "gone" belgeye (yeni) diye eklendi.
const NAMELESS := {
	"title": ["THE NAMELESS", "ADSIZ"],
	"sub": ["SHADOW OF THE HEALER", "ŞİFACININ GÖLGESİ"],
	"core": ["I wanted no one to die. Where is the shadow in that?", "Kimse ölmesin istedim. Bunun neresi gölge?"],
	"revive": ["Get up. Nobody stays down.", "Kalk. Kimse yerde kalmaz."],
	"heavy": ["I am tired of holding on.", "Tutmaktan yoruldum."],
	"last": ["If you let me go, who will hold them?", "Beni bırakırsan onları kim tutacak?"],
	"gone": ["So this is letting go.", "Demek bırakmak buymuş."],
	"phase": [["THE HEALER", "ŞİFACI"], ["LET NO ONE DIE", "KİMSE ÖLMESİN"], ["LET IT GO", "BIRAK GİTSİN"]],
	"phase_hint": [["Gold: parry · Red: get away", "Altın: savuştur · Kırmızı: uzaklaş"],
		["Put out the three healing lights", "Üç şifa ışığını söndür"], ["When it falls, walk up and let it go", "Düşünce yanına git ve bırak"]],
	"hold": ["Hold [%s] to let it go", "Bırakmak için [%s] tuşunu basılı tut"],
	"cut": ["The light went out. It stays down.", "Işık söndü. Yerde kalıyor."],
	"healed": ["The lights healed it.", "Işıklar onu iyileştirdi."],
}
## Seçim ve sonlar: bedel seçimden önce tek satırda yazar; ikisi de iyi ya da kötü diye sunulmaz
const ENDINGS := {
	"name": {"label": ["Take your name", "Adını al"],
		"cost": ["You stay in the sky. You will never walk the earth again.", "Gökte kalırsın. Bir daha yeryüzünde yürüyemezsin."],
		"say": [[["MOON MOTHER", "AY ANA"], ["Welcome.", "Hoş geldin."]]]},
	"nameless": {"label": ["Stay nameless", "Adsız kal"],
		"cost": ["Your light goes to the twelve. No one will ever remember you.", "Işığın on ikiye dağılır. Bir daha kimse seni hatırlamaz."],
		"say": [[["SATURN", "SATÜRN"], ["Who was that?", "Kimdi o?"]], [["MOON MOTHER", "AY ANA"], ["A traveller.", "Bir yolcu."]]]},
}
const CHOICE_TEXT := {
	"ask": ["Choose.", "Seç."],
	"confirm": ["Are you sure? [%s] confirm · [%s] back", "Emin misin? [%s] onayla · [%s] geri"],
	"both": ["Both travellers must confirm.", "İki yolcu da onaylamalı."],
	"waiting": ["Waiting for the other traveller…", "Öteki yolcu bekleniyor…"],
	"host": ["The host is choosing…", "Kurucu seçiyor…"],
	"p": ["Traveller %d", "Yolcu %d"],
}

## Anılar sayfası
const UI_TEXT := {
	"memories": ["MEMORIES", "ANILAR"],
	"memories_sub": ["What each sign remembered when its wound was cleansed.", "Her burcun, yarası temizlenince hatırladığı."],
	"locked": ["This memory is still sealed. Cleanse this sign to hear it.", "Bu anı hâlâ mühürlü. Duymak için bu burcu arındır."],
	"empty": ["An empty place. No one speaks of it.", "Boş bir yer. Kimse ondan söz etmiyor."],
	"skip": ["Press any key to skip", "Geçmek için bir tuşa bas"],
	"skip_touch": ["Tap to skip", "Geçmek için dokun"],
}


static func _gd():
	return load("res://scripts/game_data.gd")


## [İngilizce, Türkçe] çiftini oyunun diline göre seçer
static func t(pair: Array) -> String:
	return String(pair[1]) if String(_gd().lang) == "tr" else String(pair[0])


static func ts(pairs: Array) -> Array:
	var out: Array = []
	for p in pairs:
		out.append(t(p))
	return out


static func st() -> Dictionary:
	return _gd().story


static func _sub(k: String) -> Dictionary:
	var s: Dictionary = st()
	if not s.has(k) or not (s[k] is Dictionary):
		s[k] = {}
	return s[k]


## Burcun anısı açık mı: arınma görüldüyse ya da (eski kayıt) boss'u daha önce yenildiyse
static func memory(sg: String) -> bool:
	return bool(_sub("mem").get(sg, false)) or load("res://scripts/almanac.gd").defeated(sg)


static func memory_count() -> int:
	var n := 0
	for s in SIGNS:
		if memory(s):
			n += 1
	return n


## Boss girişi: gösterilecek satırlar ve ilk karşılaşma mı. Çağrı karşılaşmayı sayar.
static func meet(sg: String) -> Dictionary:
	var met := _sub("met")
	var first := int(met.get(sg, 0)) == 0
	var lost := bool(_sub("lost").get(sg, false))
	met[sg] = int(met.get(sg, 0)) + 1
	var src: Dictionary = RETURN if (lost and not first) else MEET
	return {"lines": ts(src.get(sg, [])), "first": first, "ret": lost and not first}


## Boss dövüşünde ölünce: bir sonraki karşılaşmada dönüş sözü
static func lost_to(sg: String) -> void:
	if SIGNS.has(sg):
		_sub("lost")[sg] = true


## Arınma: anı açılır, dönüş sözü sıfırlanır; satırları döner
static func purify(sg: String) -> Array:
	_sub("mem")[sg] = true
	_sub("lost").erase(sg)
	return ts(PURIFY.get(sg, []))


## Ölüm: sayaç artar, ölüm ekranının satırını döner
static func died() -> String:
	var s := st()
	var n := int(s.get("deaths", 0))
	s["deaths"] = n + 1
	return t(DEATH[n % DEATH.size()])


static func _cond(when: String) -> bool:
	match when:
		"first_death":
			return int(st().get("deaths", 0)) >= 1
		"three":
			return memory_count() >= 3
		"secret":
			return String(st().get("ending", "")) != ""   # Adım 20: gizli final bitince
	return SIGNS.has(when) and memory(when)


## Bekleyen ilk hikâye sözünü verir ve görüldü işaretler (bir kez öne geçer); yoksa ""
static func take_npc(who: String) -> String:
	var list: Array = AYANA if who == "ayana" else SATURN
	var s := st()
	var seen: Array = s.get("seen", [])
	for e in list:
		if seen.has(String(e["id"])) or not _cond(String(e["when"])):
			continue
		seen.append(String(e["id"]))
		s["seen"] = seen
		return t(e["s"])
	return ""


## Yeni kayıtta bir kez
static func want_intro() -> bool:
	return not bool(st().get("intro", false))


static func mark(k: String) -> void:
	st()[k] = true


## Eski kayıt yüklenince: ilerleme varsa açılış görülmüş sayılır; Adım 20 alanları hazır durur
static func migrate(s: Dictionary, had_key: bool, has_progress: bool) -> Dictionary:
	if not had_key and has_progress:
		s["intro"] = true
	for k in ["met", "lost", "mem"]:
		if not s.has(k):
			s[k] = {}
	if not s.has("seen"):
		s["seen"] = []
	if not s.has("deaths"):
		s["deaths"] = 0
	if not s.has("named"):
		s["named"] = false
	if not s.has("secret_door"):
		s["secret_door"] = false
	if not s.has("nameless_beaten"):
		s["nameless_beaten"] = false
	if not s.has("ending"):
		s["ending"] = ""
	if not s.has("endings"):
		s["endings"] = [] if String(s["ending"]) == "" else [String(s["ending"])]
	if not s.has("leaves"):
		s["leaves"] = []   # Adım 18: Arşiv yaprakları (0..5)
	return s


## Adım 20: gizli kapı. On iki anının hepsi toplanınca, Akrep yenildikten sonra üçüncü kapı çıkar (çevrim içinde host'un kaydı).
static func door_open() -> bool:
	return memory_count() >= 12


## Gölge boss'a giriş: ilk karşılaşmada ve ölüp dönünce aynı söz (yalnız bu söz; belgedeki gibi)
static func meet_nameless() -> Dictionary:
	var met := _sub("met")
	var first := int(met.get("void", 0)) == 0
	met["void"] = int(met.get("void", 0)) + 1
	return {"lines": [t(NAMELESS["core"])], "first": first}


## Seçilen son: kayda yazılır (ikisi de görülebilir; son seçilen "ending")
static func choose_ending(e: String) -> void:
	var s := st()
	s["ending"] = e
	s["nameless_beaten"] = true
	var seen: Array = s.get("endings", [])
	if not seen.has(e):
		seen.append(e)
	s["endings"] = seen


static func ending_seen(e: String) -> bool:
	return (st().get("endings", []) as Array).has(e)


## Geçme ipucu: dokunmatikte tuş yerine dokunuş yazılır (telefon)
static func skip_line() -> String:
	var touch: bool = String(load("res://scripts/game_data.gd").input_mode) == "touch"
	return t(UI_TEXT["skip_touch" if touch else "skip"])
