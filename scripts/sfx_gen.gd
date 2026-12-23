extends RefCounted
## Adım 21: yordamsal ses tarifleri. sfx.gd'nin sentez yöntemi (filtreli gürültü + perdesi kayan tonlar + metal/çan tınıları),
## katmanlı ve her biri kendi perde ve zarfıyla. Dosya indirilmez; work/s21/sfx_render.gd tarifleri audio/<ad>.wav olarak
## bir kez yazar, Sfx bunları gerçek kayıt gibi yükler (oyun açılışında hesap yok, telefonda da hızlı).
## Gezegen renkleri: Güneş sıcak majör, Ay boğuk minör, Jüpiter parıltı/elektrik, Venüs yumuşak çekme, Satürn kuru metal,
## Merkür hızlı vınlama, Neptün su, Mars ateş çıtırtısı.

const RATE := 22050
const PEAK := 0.88   # tepe ≈ -1,1 dBFS

# Katman: k = sine | tri | fm | noise | crackle
#   f0/f1 başlangıç ve bitiş perdesi (üstel kayma), t0 başlangıç, len süre, a atak (sn), d sönüm hızı, amp genlik
#   isteğe bağlı: harm [2., 3. harmonik genliği], fm [oran, indeks], lp/lp1 alçak geçiren (0..1, kayabilir), hp yüksek geçiren,
#   vib [hız, derinlik], trem [hız, derinlik], dens çıtırtı yoğunluğu
static func _l(k: String, f0: float, f1: float, t0: float, len: float, a: float, d: float, amp: float, x := {}) -> Dictionary:
	var l := {"k": k, "f0": f0, "f1": f1, "t0": t0, "len": len, "a": a, "d": d, "amp": amp}
	l.merge(x)
	return l


## Tarifler: ad -> [süre, katmanlar]
static func specs() -> Dictionary:
	var S := {}
	# ---------------------------------------------------------------- evrim kartı ve evrim anı
	S["evo_card"] = [1.5, [   # dört notalı gizemli çan yükselişi (A E A C#) + ince parıltı
		_l("fm", 440.0, 440.0, 0.0, 1.2, 0.01, 3.5, 0.5, {"fm": [2.0, 1.4]}),
		_l("fm", 659.3, 659.3, 0.12, 1.1, 0.01, 3.5, 0.45, {"fm": [2.0, 1.2]}),
		_l("fm", 880.0, 880.0, 0.24, 1.0, 0.01, 3.8, 0.4, {"fm": [2.0, 1.0]}),
		_l("fm", 1108.7, 1108.7, 0.36, 1.1, 0.01, 3.0, 0.42, {"fm": [3.0, 0.8]}),
		_l("noise", 0, 0, 0.0, 1.4, 0.4, 3.0, 0.12, {"lp": 0.9, "hp": 0.6, "trem": [11.0, 0.6]}),
	]]
	S["evo_ascend"] = [1.7, [   # 1,5 sn tören: beşli aralıkla yükselen iki ses, yükselen hışırtı, sonda majör açılış ve tok vuruş
		_l("sine", 220.0, 880.0, 0.0, 1.2, 0.9, 0.0, 0.32, {"harm": [0.3, 0.1]}),
		_l("sine", 330.0, 1318.5, 0.0, 1.2, 0.9, 0.0, 0.22),
		_l("noise", 0, 0, 0.0, 1.2, 1.1, 0.0, 0.18, {"lp": 0.08, "lp1": 0.7, "hp": 0.05}),
		_l("fm", 880.0, 880.0, 1.15, 0.55, 0.005, 4.0, 0.42, {"fm": [2.0, 2.0]}),
		_l("fm", 1108.7, 1108.7, 1.17, 0.53, 0.005, 4.0, 0.34, {"fm": [2.0, 1.5]}),
		_l("fm", 1318.5, 1318.5, 1.19, 0.51, 0.005, 4.0, 0.3, {"fm": [2.0, 1.2]}),
		_l("sine", 90.0, 45.0, 1.15, 0.5, 0.004, 7.0, 0.7),
	]]
	# ---------------------------------------------------------------- Güneş: Şafak Kılıcı
	S["ev_dawn_sun"] = [0.9, [   # güneş doğar: G ve D sıcak kabarış, yavaş nabız
		_l("sine", 392.0, 392.0, 0.0, 0.9, 0.25, 2.5, 0.45, {"harm": [0.35, 0.12], "trem": [6.0, 0.35]}),
		_l("sine", 587.3, 587.3, 0.05, 0.85, 0.25, 2.8, 0.3, {"trem": [6.0, 0.35]}),
	]]
	S["ev_dawn_boom"] = [0.95, [   # güneş patlar: parlak majör çan + kısa ateş hışırtısı + tok alt
		_l("noise", 0, 0, 0.0, 0.5, 0.004, 9.0, 0.45, {"lp": 0.55}),
		_l("fm", 784.0, 784.0, 0.0, 0.9, 0.003, 4.5, 0.4, {"fm": [2.0, 2.5]}),
		_l("fm", 987.8, 987.8, 0.02, 0.88, 0.003, 4.5, 0.3, {"fm": [2.0, 2.0]}),
		_l("sine", 196.0, 98.0, 0.0, 0.5, 0.003, 9.0, 0.6),
	]]
	# ---------------------------------------------------------------- Ay: Gece Yarısı ve Kara Dolunay
	S["ev_midnight"] = [0.55, [   # suret vurur: ters kabaran gölge hışırtısı, boğuk minör metal
		_l("noise", 0, 0, 0.0, 0.4, 0.22, 18.0, 0.4, {"lp": 0.25}),
		_l("sine", 147.0, 110.0, 0.18, 0.37, 0.01, 9.0, 0.55, {"harm": [0.2, 0.0]}),
		_l("fm", 740.0, 698.5, 0.2, 0.35, 0.004, 10.0, 0.22, {"fm": [1.41, 1.5]}),
	]]
	S["ev_moon_hum"] = [1.6, [   # karanlık ay çeker: alçak uğultu, yavaş titreşim, giderek güçlenir
		_l("sine", 55.0, 58.0, 0.0, 1.6, 1.2, 0.5, 0.55, {"harm": [0.5, 0.25], "vib": [0.6, 0.03], "trem": [3.0, 0.4]}),
		_l("sine", 110.0, 116.0, 0.0, 1.6, 1.3, 0.5, 0.25, {"trem": [4.5, 0.5]}),
		_l("noise", 0, 0, 0.0, 1.6, 1.4, 0.0, 0.1, {"lp": 0.03}),
	]]
	S["ev_moon_fall"] = [0.95, [   # çöküş: aşağı kayan ton + tok gümbürtü
		_l("sine", 440.0, 55.0, 0.0, 0.6, 0.004, 3.0, 0.4),
		_l("noise", 0, 0, 0.0, 0.8, 0.004, 5.0, 0.4, {"lp": 0.18}),
		_l("sine", 60.0, 38.0, 0.0, 0.9, 0.004, 4.0, 0.75),
	]]
	# ---------------------------------------------------------------- Jüpiter: Nişancı Takımyıldızı ve Gök Gürültüsü
	S["ev_star_ping"] = [0.35, [   # yıldız iğnesi: tiz, temiz çan
		_l("fm", 1568.0, 1568.0, 0.0, 0.35, 0.002, 14.0, 0.5, {"fm": [3.5, 1.0]}),
		_l("sine", 2093.0, 2093.0, 0.0, 0.3, 0.002, 18.0, 0.25),
	]]
	S["ev_star_burst"] = [0.85, [   # takımyıldız patlar: dört hızlı tiz nota + parıltı çıtırtısı
		_l("fm", 1318.5, 1318.5, 0.0, 0.6, 0.002, 7.0, 0.35, {"fm": [3.0, 1.2]}),
		_l("fm", 1760.0, 1760.0, 0.05, 0.6, 0.002, 7.0, 0.33, {"fm": [3.0, 1.0]}),
		_l("fm", 2093.0, 2093.0, 0.1, 0.6, 0.002, 7.0, 0.3, {"fm": [3.0, 0.9]}),
		_l("fm", 2637.0, 2637.0, 0.15, 0.65, 0.002, 6.0, 0.28, {"fm": [3.0, 0.8]}),
		_l("crackle", 0, 0, 0.0, 0.7, 0.01, 5.0, 0.3, {"dens": 0.06, "lp": 0.8}),
	]]
	S["ev_thunder"] = [0.45, [   # yıldırım zinciri: çıtırtı + yukarıdan inen vızıltı + alçak gümbürtü
		_l("crackle", 0, 0, 0.0, 0.35, 0.001, 10.0, 0.55, {"dens": 0.35, "lp": 0.75}),
		_l("sine", 2400.0, 300.0, 0.0, 0.12, 0.001, 18.0, 0.35, {"harm": [0.4, 0.3]}),
		_l("noise", 0, 0, 0.02, 0.43, 0.01, 6.0, 0.35, {"lp": 0.05}),
	]]
	# ---------------------------------------------------------------- Venüs: Gül Oku
	S["ev_rose"] = [0.45, [   # gül açar: yumuşak iki notalı çekme + nefes
		_l("tri", 659.3, 659.3, 0.0, 0.4, 0.003, 11.0, 0.4),
		_l("tri", 987.8, 987.8, 0.06, 0.38, 0.003, 12.0, 0.3),
		_l("noise", 0, 0, 0.0, 0.3, 0.05, 12.0, 0.12, {"lp": 0.06}),
	]]
	# ---------------------------------------------------------------- Satürn: Hasat Vakti ve Halka
	S["ev_harvest"] = [0.5, [   # biçiş: kuru tırpan hışırtısı, aşağı inen ince ton, tahta tık
		_l("noise", 0, 0, 0.0, 0.45, 0.05, 10.0, 0.45, {"lp": 0.6, "hp": 0.3}),
		_l("sine", 880.0, 440.0, 0.02, 0.35, 0.01, 9.0, 0.2),
		_l("fm", 300.0, 300.0, 0.0, 0.1, 0.001, 60.0, 0.45, {"fm": [1.4, 3.0]}),
	]]
	S["ev_ring_tip"] = [0.45, [   # zincir ucu: kuru, parlak çınlama
		_l("fm", 2349.3, 2349.3, 0.0, 0.45, 0.001, 9.0, 0.45, {"fm": [1.5, 1.2]}),
		_l("sine", 3520.0, 3520.0, 0.0, 0.3, 0.001, 14.0, 0.2),
		_l("noise", 0, 0, 0.0, 0.05, 0.001, 60.0, 0.25, {"lp": 0.9, "hp": 0.5}),
	]]
	# ---------------------------------------------------------------- Güneş: Öğle Güneşi
	S["ev_noon_charge"] = [1.05, [   # dolum: sıcak yükselen ton, hızlanan titreşim
		_l("sine", 196.0, 784.0, 0.0, 1.05, 1.0, 0.0, 0.4, {"harm": [0.3, 0.12], "trem": [9.0, 0.3]}),
		_l("sine", 294.0, 1175.0, 0.0, 1.05, 1.0, 0.0, 0.18),
	]]
	S["ev_noon_ring"] = [0.95, [   # ışık halkası iner: geniş çan + tok vuruş + kısa ışık hışırtısı
		_l("fm", 1046.5, 1046.5, 0.0, 0.9, 0.002, 4.0, 0.45, {"fm": [2.0, 3.0]}),
		_l("fm", 523.3, 523.3, 0.0, 0.9, 0.002, 3.5, 0.35, {"fm": [2.0, 1.5]}),
		_l("sine", 80.0, 50.0, 0.0, 0.5, 0.002, 8.0, 0.7),
		_l("noise", 0, 0, 0.0, 0.3, 0.002, 14.0, 0.3, {"lp": 0.5}),
	]]
	# ---------------------------------------------------------------- Merkür ve Neptün: Günberi ve Derin Akıntı
	S["ev_spear_plant"] = [0.55, [   # mızrak saplanır: tok gömülme + ince metal çınlaması
		_l("sine", 110.0, 70.0, 0.0, 0.3, 0.001, 14.0, 0.75),
		_l("noise", 0, 0, 0.0, 0.12, 0.001, 30.0, 0.4, {"lp": 0.3}),
		_l("fm", 1975.5, 1975.5, 0.01, 0.54, 0.002, 6.0, 0.22, {"fm": [1.5, 0.8]}),
	]]
	S["ev_warp"] = [0.4, [   # ışınlanma: hızla yükselen vınlama + uçta ince tık
		_l("sine", 300.0, 3000.0, 0.0, 0.2, 0.005, 2.0, 0.4, {"harm": [0.2, 0.0]}),
		_l("noise", 0, 0, 0.0, 0.22, 0.02, 6.0, 0.3, {"lp": 0.2, "lp1": 0.9, "hp": 0.2}),
		_l("sine", 3000.0, 3000.0, 0.2, 0.2, 0.001, 22.0, 0.25),
	]]
	S["ev_water"] = [0.9, [   # su yolu: dalgalanan su hışırtısı + guruldayan ton
		_l("noise", 0, 0, 0.0, 0.9, 0.08, 3.2, 0.5, {"lp": 0.09, "trem": [7.0, 0.5]}),
		_l("sine", 300.0, 240.0, 0.0, 0.7, 0.05, 4.0, 0.18, {"vib": [12.0, 0.18]}),
		_l("sine", 520.0, 420.0, 0.1, 0.6, 0.05, 5.0, 0.1, {"vib": [15.0, 0.2]}),
	]]
	# ---------------------------------------------------------------- Mars: Kor Yörünge
	S["ev_ember_spawn"] = [0.25, [   # kor doğar: kısa çıtırtı + tık
		_l("crackle", 0, 0, 0.0, 0.2, 0.001, 14.0, 0.45, {"dens": 0.2, "lp": 0.5}),
		_l("sine", 900.0, 700.0, 0.0, 0.08, 0.001, 35.0, 0.25),
	]]
	S["ev_ember_fly"] = [0.55, [   # kor fırlar: ateşli hışırtı + aşağı inen ton
		_l("noise", 0, 0, 0.0, 0.5, 0.06, 5.0, 0.45, {"lp": 0.3}),
		_l("crackle", 0, 0, 0.0, 0.5, 0.02, 5.0, 0.3, {"dens": 0.12, "lp": 0.6}),
		_l("sine", 180.0, 90.0, 0.0, 0.4, 0.02, 6.0, 0.25),
	]]
	S["ev_ember_boom"] = [0.5, [   # kor patlar: küçük ateş patlaması
		_l("noise", 0, 0, 0.0, 0.45, 0.002, 9.0, 0.5, {"lp": 0.25}),
		_l("crackle", 0, 0, 0.0, 0.4, 0.001, 8.0, 0.35, {"dens": 0.2, "lp": 0.6}),
		_l("sine", 75.0, 45.0, 0.0, 0.35, 0.002, 10.0, 0.6),
	]]
	# ---------------------------------------------------------------- gök birleşimleri
	S["cj_petals"] = [0.5, [   # Tutku: yumuşak yaprak çekmesi
		_l("tri", 784.0, 784.0, 0.0, 0.4, 0.003, 10.0, 0.3),
		_l("tri", 1174.7, 1174.7, 0.08, 0.4, 0.003, 10.0, 0.22),
		_l("noise", 0, 0, 0.0, 0.4, 0.1, 6.0, 0.15, {"lp": 0.05}),
	]]
	S["cj_eclipse_dark"] = [0.6, [   # Tutulma kararır: boğuk, aşağı kayan oyuk ton
		_l("fm", 220.0, 110.0, 0.0, 0.6, 0.05, 4.0, 0.45, {"fm": [0.5, 2.0]}),
		_l("noise", 0, 0, 0.0, 0.5, 0.05, 5.0, 0.2, {"lp": 0.03}),
	]]
	S["cj_eclipse_burst"] = [0.75, [   # Tutulma ışık patlaması: parlak akor çan
		_l("fm", 880.0, 880.0, 0.0, 0.7, 0.002, 5.0, 0.35, {"fm": [2.0, 2.0]}),
		_l("fm", 1108.7, 1108.7, 0.0, 0.7, 0.002, 5.0, 0.3, {"fm": [2.0, 1.6]}),
		_l("fm", 1318.5, 1318.5, 0.0, 0.7, 0.002, 5.0, 0.28, {"fm": [2.0, 1.4]}),
		_l("noise", 0, 0, 0.0, 0.25, 0.002, 14.0, 0.25, {"lp": 0.6}),
	]]
	S["cj_spark"] = [0.3, [   # Gök Gürültüsü atılma şimşeği: kısa vızıltılı çıtırtı
		_l("crackle", 0, 0, 0.0, 0.25, 0.001, 12.0, 0.5, {"dens": 0.3, "lp": 0.8}),
		_l("sine", 3000.0, 800.0, 0.0, 0.1, 0.001, 20.0, 0.25),
	]]
	S["cj_fortress"] = [0.65, [   # Altın Kale halkası: geniş metal çan + tok vuruş
		_l("fm", 659.3, 659.3, 0.0, 0.6, 0.002, 4.5, 0.4, {"fm": [3.0, 2.0]}),
		_l("fm", 1318.5, 1318.5, 0.0, 0.5, 0.002, 6.0, 0.2, {"fm": [3.0, 1.0]}),
		_l("sine", 120.0, 80.0, 0.0, 0.3, 0.002, 12.0, 0.6),
	]]
	S["cj_nova"] = [1.0, [   # Süpernova: yumuşak ama geniş patlama, majör akor kuyruğu
		_l("noise", 0, 0, 0.0, 0.8, 0.003, 4.0, 0.45, {"lp": 0.2}),
		_l("sine", 110.0, 40.0, 0.0, 0.8, 0.003, 4.0, 0.6),
		_l("fm", 523.3, 523.3, 0.05, 0.9, 0.01, 3.5, 0.22, {"fm": [2.0, 1.0]}),
		_l("fm", 659.3, 659.3, 0.07, 0.9, 0.01, 3.5, 0.2, {"fm": [2.0, 1.0]}),
		_l("fm", 784.0, 784.0, 0.09, 0.9, 0.01, 3.5, 0.18, {"fm": [2.0, 1.0]}),
	]]
	S["cj_dream"] = [0.8, [   # Derin Rüya sureti: titreşen, rüya gibi iki ton
		_l("sine", 587.3, 587.3, 0.0, 0.8, 0.25, 3.0, 0.3, {"vib": [5.0, 0.02]}),
		_l("sine", 880.0, 880.0, 0.05, 0.75, 0.25, 3.0, 0.22, {"vib": [5.5, 0.02]}),
	]]
	S["cj_star_fall"] = [0.85, [   # Taç: aşağı süzülen ıslık, sonra çın ve tok iniş
		_l("sine", 2600.0, 900.0, 0.0, 0.5, 0.02, 1.0, 0.25),
		_l("fm", 1760.0, 1760.0, 0.5, 0.35, 0.002, 9.0, 0.35, {"fm": [3.0, 1.2]}),
		_l("sine", 90.0, 55.0, 0.5, 0.35, 0.002, 10.0, 0.55),
	]]
	S["cj_tide"] = [0.6, [   # Akıntı: dalgalanan su ve alçak ton
		_l("noise", 0, 0, 0.0, 0.6, 0.05, 4.0, 0.45, {"lp": 0.1, "trem": [9.0, 0.5]}),
		_l("sine", 220.0, 180.0, 0.0, 0.5, 0.05, 5.0, 0.2),
	]]
	S["cj_echo"] = [0.4, [   # Işık ve Gölge yinelemesi: kısa karanlık yankı
		_l("fm", 330.0, 330.0, 0.0, 0.2, 0.002, 14.0, 0.4, {"fm": [1.01, 2.0]}),
		_l("fm", 330.0, 330.0, 0.09, 0.2, 0.002, 14.0, 0.22, {"fm": [1.01, 2.0]}),
		_l("fm", 330.0, 330.0, 0.18, 0.2, 0.002, 14.0, 0.12, {"fm": [1.01, 2.0]}),
	]]
	S["cj_warcalm"] = [0.4, [   # Savaş ve Sükûn açılışı: davul gibi tok vuruş
		_l("sine", 90.0, 60.0, 0.0, 0.4, 0.002, 10.0, 0.75),
		_l("noise", 0, 0, 0.0, 0.1, 0.001, 25.0, 0.35, {"lp": 0.3}),
	]]
	S["cj_hope"] = [0.65, [   # Umut ve Sınır üçüncü yetenek: yükselen beşli çan
		_l("fm", 392.0, 392.0, 0.0, 0.5, 0.003, 5.0, 0.35, {"fm": [2.0, 1.2]}),
		_l("fm", 587.3, 587.3, 0.08, 0.5, 0.003, 5.0, 0.33, {"fm": [2.0, 1.2]}),
		_l("fm", 784.0, 784.0, 0.16, 0.5, 0.003, 4.5, 0.3, {"fm": [2.0, 1.0]}),
	]]
	S["cj_wake"] = [0.8, [   # Düş ve Uyanış dolum tonu: yavaş yükselen yumuşak ton
		_l("sine", 440.0, 660.0, 0.0, 0.8, 0.6, 2.0, 0.3, {"harm": [0.2, 0.0]}),
	]]
	# ---------------------------------------------------------------- altı olayın duyurusu (kartla birlikte)
	S["hd_ev_falling"] = [1.1, [   # Yıldız Yağmuru: aşağı inen parıltılı dizi
		_l("fm", 2637.0, 2637.0, 0.0, 0.5, 0.002, 6.0, 0.3, {"fm": [3.0, 1.0]}),
		_l("fm", 2093.0, 2093.0, 0.12, 0.5, 0.002, 6.0, 0.3, {"fm": [3.0, 1.0]}),
		_l("fm", 1760.0, 1760.0, 0.24, 0.5, 0.002, 6.0, 0.3, {"fm": [3.0, 1.0]}),
		_l("fm", 1318.5, 1318.5, 0.36, 0.7, 0.002, 4.0, 0.32, {"fm": [3.0, 1.0]}),
		_l("crackle", 0, 0, 0.0, 1.0, 0.05, 3.0, 0.2, {"dens": 0.04, "lp": 0.9}),
	]]
	S["hd_ev_wind"] = [1.2, [   # Rüzgâr: kabarıp sönen hışırtı ve ıslık
		_l("noise", 0, 0, 0.0, 1.2, 0.5, 2.0, 0.55, {"lp": 0.05, "lp1": 0.3, "hp": 0.02}),
		_l("sine", 900.0, 1400.0, 0.1, 1.0, 0.4, 2.5, 0.12, {"vib": [4.0, 0.05]}),
	]]
	S["hd_ev_eclipse"] = [1.3, [   # Kısa Tutulma: derin, oyuk minör kabarış
		_l("fm", 110.0, 98.0, 0.0, 1.3, 0.5, 1.8, 0.5, {"fm": [0.5, 1.5]}),
		_l("sine", 130.8, 116.5, 0.0, 1.3, 0.6, 1.8, 0.3),
		_l("noise", 0, 0, 0.0, 1.2, 0.6, 2.0, 0.15, {"lp": 0.02}),
	]]
	S["hd_ev_stranger"] = [1.2, [   # Yabancı: gizemli artık dörtlü çan
		_l("fm", 587.3, 587.3, 0.0, 1.1, 0.003, 3.0, 0.4, {"fm": [1.41, 2.0]}),
		_l("fm", 830.6, 830.6, 0.25, 0.95, 0.003, 3.0, 0.35, {"fm": [1.41, 1.8]}),
	]]
	S["hd_ev_runaway"] = [0.8, [   # Kaçak Yıldız: hızla yükselen üç vınlama
		_l("sine", 600.0, 1800.0, 0.0, 0.15, 0.005, 3.0, 0.3),
		_l("sine", 700.0, 2100.0, 0.18, 0.15, 0.005, 3.0, 0.3),
		_l("sine", 800.0, 2400.0, 0.36, 0.2, 0.005, 3.0, 0.32),
		_l("fm", 2400.0, 2400.0, 0.56, 0.24, 0.002, 12.0, 0.25, {"fm": [3.0, 1.0]}),
	]]
	S["hd_ev_fullmoon"] = [1.3, [   # Dolunay: gümüş, yumuşak akor ve parıltı
		_l("fm", 523.3, 523.3, 0.0, 1.3, 0.2, 2.2, 0.3, {"fm": [2.0, 0.8]}),
		_l("fm", 622.3, 622.3, 0.05, 1.25, 0.2, 2.2, 0.26, {"fm": [2.0, 0.8]}),
		_l("fm", 784.0, 784.0, 0.1, 1.2, 0.2, 2.2, 0.24, {"fm": [2.0, 0.8]}),
		_l("noise", 0, 0, 0.0, 1.2, 0.5, 2.5, 0.08, {"lp": 0.9, "hp": 0.6, "trem": [8.0, 0.6]}),
	]]
	# ---------------------------------------------------------------- gizli odalar
	S["hd_star_hum"] = [0.5, [   # sönük yıldız: sessiz, ince çınlama
		_l("sine", 1760.0, 1760.0, 0.0, 0.5, 0.05, 6.0, 0.3, {"vib": [6.0, 0.004]}),
		_l("sine", 2637.0, 2637.0, 0.0, 0.4, 0.05, 8.0, 0.12),
	]]
	S["hd_star_light"] = [1.0, [   # yıldız yanar: yükselen parlak çan
		_l("sine", 880.0, 1760.0, 0.0, 0.25, 0.01, 2.0, 0.25),
		_l("fm", 1760.0, 1760.0, 0.22, 0.78, 0.002, 4.0, 0.42, {"fm": [2.0, 2.0]}),
		_l("fm", 2637.0, 2637.0, 0.25, 0.75, 0.002, 4.5, 0.25, {"fm": [2.0, 1.4]}),
	]]
	S["hd_catch"] = [0.6, [   # kaçak yıldız yakalandı: sevinçli üçlü çan
		_l("fm", 1046.5, 1046.5, 0.0, 0.5, 0.002, 6.0, 0.35, {"fm": [2.0, 1.2]}),
		_l("fm", 1318.5, 1318.5, 0.07, 0.5, 0.002, 6.0, 0.33, {"fm": [2.0, 1.2]}),
		_l("fm", 1568.0, 1568.0, 0.14, 0.46, 0.002, 5.0, 0.32, {"fm": [2.0, 1.2]}),
	]]
	S["hd_leaf"] = [0.45, [   # Arşiv yaprağı: kâğıt hışırtısı + yumuşak ton
		_l("noise", 0, 0, 0.0, 0.3, 0.02, 12.0, 0.4, {"lp": 0.7, "hp": 0.4}),
		_l("tri", 523.3, 523.3, 0.05, 0.4, 0.01, 8.0, 0.25),
	]]
	S["hd_wish_pay"] = [0.8, [   # Dilek Kuyusu bedeli: kuyuya düşen sikke ve yankı
		_l("fm", 1975.5, 1975.5, 0.0, 0.2, 0.001, 20.0, 0.35, {"fm": [1.5, 1.0]}),
		_l("sine", 220.0, 180.0, 0.15, 0.65, 0.05, 4.0, 0.3, {"vib": [3.0, 0.02]}),
		_l("fm", 1975.5, 1975.5, 0.3, 0.2, 0.001, 20.0, 0.15, {"fm": [1.5, 1.0]}),
	]]
	S["hd_bloom"] = [0.7, [   # Bahçe çiçeği açar: yumuşak yükselen çekme dizisi
		_l("tri", 523.3, 523.3, 0.0, 0.5, 0.005, 6.0, 0.3),
		_l("tri", 659.3, 659.3, 0.08, 0.5, 0.005, 6.0, 0.28),
		_l("tri", 784.0, 784.0, 0.16, 0.5, 0.005, 5.0, 0.28),
		_l("noise", 0, 0, 0.0, 0.5, 0.1, 5.0, 0.1, {"lp": 0.05}),
	]]
	S["hd_fallstar"] = [0.5, [   # yağmurda yere düşen yıldız: hafif çıtırtılı iniş
		_l("sine", 1800.0, 600.0, 0.0, 0.2, 0.002, 4.0, 0.2),
		_l("noise", 0, 0, 0.18, 0.3, 0.002, 12.0, 0.35, {"lp": 0.3}),
		_l("sine", 90.0, 60.0, 0.18, 0.3, 0.002, 12.0, 0.45),
	]]
	S["hd_dust"] = [0.25, [   # toz zerresi toplanır: minik çın
		_l("fm", 2349.3, 2349.3, 0.0, 0.25, 0.001, 16.0, 0.4, {"fm": [2.0, 0.8]}),
	]]
	S["hd_trial_hit"] = [0.4, [   # Savuşturma Sınavı vuruşu: kuru metal çarpma
		_l("fm", 1200.0, 1200.0, 0.0, 0.35, 0.001, 12.0, 0.4, {"fm": [1.41, 3.0]}),
		_l("noise", 0, 0, 0.0, 0.08, 0.001, 40.0, 0.4, {"lp": 0.7}),
	]]
	S["hd_runaway"] = [0.4, [   # kaçak yıldız sıçrar: kısa vınlama
		_l("sine", 900.0, 2200.0, 0.0, 0.18, 0.005, 3.0, 0.3),
		_l("noise", 0, 0, 0.0, 0.2, 0.02, 10.0, 0.2, {"lp": 0.4, "hp": 0.2}),
	]]
	S["hd_trial_hello"] = [1.0, [   # Savuşturma Sınavı karşılaması: iki tok gong
		_l("fm", 220.0, 220.0, 0.0, 0.6, 0.002, 4.0, 0.45, {"fm": [1.41, 2.5]}),
		_l("fm", 330.0, 330.0, 0.35, 0.65, 0.002, 4.0, 0.45, {"fm": [1.41, 2.5]}),
		_l("sine", 82.0, 70.0, 0.35, 0.6, 0.002, 6.0, 0.4),
	]]
	S["hd_trial_ok"] = [0.4, [   # başarılı savuşturma: kısa altın çın
		_l("fm", 1568.0, 1568.0, 0.0, 0.4, 0.001, 9.0, 0.4, {"fm": [2.0, 1.5]}),
	]]
	S["hd_wish"] = [1.2, [   # dilek: kuyudan yükselen parıltılı ıslık
		_l("sine", 440.0, 1320.0, 0.0, 0.8, 0.2, 1.5, 0.3, {"vib": [6.0, 0.01]}),
		_l("fm", 1760.0, 1760.0, 0.6, 0.6, 0.003, 4.0, 0.3, {"fm": [3.0, 1.0]}),
		_l("noise", 0, 0, 0.0, 1.0, 0.4, 2.5, 0.08, {"lp": 0.9, "hp": 0.6, "trem": [10.0, 0.6]}),
	]]
	S["hd_mirror"] = [0.45, [   # Ayna Kuyusu sureti: cam tınısı, hafif akortsuz çift
		_l("fm", 1975.5, 1975.5, 0.0, 0.45, 0.002, 8.0, 0.3, {"fm": [1.5, 1.2]}),
		_l("fm", 2003.0, 2003.0, 0.0, 0.45, 0.002, 8.0, 0.25, {"fm": [1.5, 1.2]}),
		_l("noise", 0, 0, 0.0, 0.15, 0.002, 20.0, 0.2, {"lp": 0.9, "hp": 0.6}),
	]]
	# ---------------------------------------------------------------- Adsız (Boş On Üçüncü)
	S["ad_staff"] = [0.6, [   # asa darbesi: boğuk, uğuldayan tok vuruş
		_l("sine", 70.0, 45.0, 0.0, 0.5, 0.002, 7.0, 0.75),
		_l("fm", 185.0, 175.0, 0.0, 0.55, 0.003, 6.0, 0.3, {"fm": [0.71, 2.5]}),
		_l("noise", 0, 0, 0.0, 0.2, 0.002, 16.0, 0.3, {"lp": 0.15}),
	]]
	S["ad_fall"] = [1.0, [   # düşüş: uzun inen boşluk tonu ve gümbürtü
		_l("sine", 330.0, 41.0, 0.0, 0.8, 0.01, 2.5, 0.4),
		_l("noise", 0, 0, 0.0, 0.9, 0.005, 3.5, 0.35, {"lp": 0.1}),
		_l("sine", 50.0, 33.0, 0.25, 0.75, 0.003, 4.0, 0.6),
	]]
	S["ad_light"] = [0.6, [   # sönen/yanan ışıklar: soğuk, tek çan
		_l("fm", 466.2, 466.2, 0.0, 0.6, 0.003, 5.0, 0.4, {"fm": [1.5, 1.6]}),
	]]
	S["ad_phase"] = [1.5, [   # evre değişimi: alçak, oyuk kükreme ve boşlukta yükselen beşli
		_l("fm", 55.0, 49.0, 0.0, 1.5, 0.15, 1.6, 0.6, {"fm": [0.5, 3.0], "trem": [5.0, 0.3]}),
		_l("sine", 233.1, 349.2, 0.3, 1.1, 0.4, 2.5, 0.22),
		_l("noise", 0, 0, 0.0, 1.4, 0.3, 2.0, 0.2, {"lp": 0.04}),
	]]
	S["ad_roar"] = [1.0, [   # Adsız'ın sesi: kelimesiz, boğuk inilti
		_l("fm", 98.0, 82.0, 0.0, 1.0, 0.2, 2.5, 0.55, {"fm": [1.5, 2.5], "vib": [5.0, 0.03]}),
		_l("noise", 0, 0, 0.0, 0.9, 0.2, 3.0, 0.25, {"lp": 0.06}),
	]]
	S["ad_release"] = [2.0, [   # bırakış: uzun, sakin, çözülen majör akor
		_l("fm", 261.6, 261.6, 0.0, 2.0, 0.4, 1.4, 0.3, {"fm": [2.0, 0.6]}),
		_l("fm", 329.6, 329.6, 0.2, 1.8, 0.4, 1.4, 0.26, {"fm": [2.0, 0.6]}),
		_l("fm", 392.0, 392.0, 0.4, 1.6, 0.4, 1.4, 0.24, {"fm": [2.0, 0.6]}),
		_l("sine", 523.3, 523.3, 0.6, 1.4, 0.4, 1.6, 0.16),
	]]
	return S


## Tarifi örneklere çevirir (tekrarlanabilir: her ses kendi tohumuyla)
static func render(name: String, spec: Array) -> PackedFloat32Array:
	seed(hash(name))
	var dur: float = float(spec[0])
	var n := int(dur * RATE)
	var out := PackedFloat32Array()
	out.resize(n)
	for l in spec[1]:
		_layer(out, l)
	# DC'yi sil, uçları yumuşat, tepeyi PEAK'e getir
	var mean := 0.0
	for v in out:
		mean += v
	mean /= maxf(float(n), 1.0)
	var pk := 0.0
	for i in n:
		var v := out[i] - mean
		v *= minf(float(i) / (0.002 * RATE), 1.0) * minf(float(n - 1 - i) / (0.01 * RATE), 1.0)
		out[i] = v
		pk = maxf(pk, absf(v))
	if pk > 0.0:
		for i in n:
			out[i] = out[i] / pk * PEAK
	return out


static func _layer(out: PackedFloat32Array, l: Dictionary) -> void:
	var i0 := int(float(l["t0"]) * RATE)
	var len: float = float(l["len"])
	var cnt := mini(int(len * RATE), out.size() - i0)
	var k: String = l["k"]
	var f0: float = l["f0"]
	var f1: float = l["f1"]
	var a: float = maxf(float(l["a"]), 0.0005)
	var d: float = l["d"]
	var amp: float = l["amp"]
	var harm: Array = l.get("harm", [])
	var fmv: Array = l.get("fm", [])
	var vib: Array = l.get("vib", [])
	var trem: Array = l.get("trem", [])
	var lp0: float = l.get("lp", 1.0)
	var lp1: float = l.get("lp1", lp0)
	var hpc: float = l.get("hp", 0.0)
	var dens: float = l.get("dens", 0.1)
	var ph := 0.0
	var mph := 0.0
	var lpv := 0.0
	var hpv := 0.0
	for j in cnt:
		var t := float(j) / RATE
		var u := t / len
		var f := f0
		if f0 > 0.0 and f1 > 0.0 and f0 != f1:
			f = f0 * pow(f1 / f0, u)
		if not vib.is_empty():
			f *= 1.0 + float(vib[1]) * sin(TAU * float(vib[0]) * t)
		var env := t / a if t < a else exp(-d * (t - a))
		env *= minf((len - t) / 0.01, 1.0)
		if not trem.is_empty():
			env *= 1.0 - float(trem[1]) * 0.5 * (1.0 + sin(TAU * float(trem[0]) * t))
		var v := 0.0
		match k:
			"sine":
				ph += TAU * f / RATE
				v = sin(ph)
				for h in harm.size():
					v += sin(ph * float(h + 2)) * float(harm[h])
			"tri":
				ph += f / RATE
				var x := fposmod(ph, 1.0)
				v = 4.0 * absf(x - 0.5) - 1.0
			"fm":
				ph += TAU * f / RATE
				mph += TAU * f * float(fmv[0]) / RATE
				v = sin(ph + float(fmv[1]) * env * sin(mph))
			"noise", "crackle":
				var nz := randf_range(-1.0, 1.0)
				if k == "crackle":
					nz = randf_range(-1.0, 1.0) if randf() < dens else 0.0
				var lpc := lerpf(lp0, lp1, u)
				lpv += (nz - lpv) * lpc
				hpv += (lpv - hpv) * hpc
				v = lpv - hpv if hpc > 0.0 else lpv
		out[i0 + j] += v * env * amp


## Tarif adları (Sfx bunları audio/ altından yükler)
static func keys() -> Array:
	return specs().keys()
