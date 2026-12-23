# 12 boss'un bugünkü hali (21 Aralık 2026)

Yalnız inceleme. Hiçbir boss dosyası değişmedi. Tasarımı Boğaç onaylamadan model yapılmayacak.

- Levhalar: `Gorseller/LEVHA-boss-once.png` (dururken), `Gorseller/LEVHA-boss-once-hareket.png` (yakın, hazırlık, vuruş, 2. evre)
- Ham kareler ve ölçüler: `work/boss/raw/` (`index.jsonl`). Çekim: `work/tools/bosscap.gd`
- Dosya adları `Godot/scripts/` altındadır. Bölge ve boss fikri: `Godot/docs/GDD.md` §5. Boss canı ve hasarı: `room_base.gd:219`. Portreler ve portre metinleri: `Godot/assets/portraits/`.

## Kısa sonuç

1. **Koç dışında bütün boss'lar kodla, basit şekillerden kurulu.** Yeni düşmanların yanında yarım kalmış görünüyorlar.
2. **Koç'un pilot modeli hareket etmiyor.** Kollar ve baş gizlenen eski modele bağlı (`aries_boss.gd:937`). Bu yüzden kol ve baş hareketi, göz uyarısının parlaması ve vurulma parlaması oyunda görünmüyor. Bütün gövde öne yatınca ayaklar en çok 25 cm yere giriyor (boss testinin ölçümü).
3. **Portre ile model birçok boss'ta farklı.** Oyuncu isim kartında portreyi, hemen ardından başka bir yaratığı görüyor.
4. **Beyaza patlayanlar:** Başak, Kova, Yengeç'in gözleri ve incisi, Oğlak'ın boynuzları.
5. **Can çubuğuna girenler:** Kova'nın başı, Terazi'nin kefeleri ve uzaktayken Yay'ın başı ekranın üstündeki çubuğun altında kalıyor.
6. **2. evre görünüşte neredeyse aynı.** Çoğunda yalnız parçacık sayısı artıyor. Gerçek görünüş değişimi yalnız Akrep'in Anka halinde var.

## Bütün boss'larda ortak yapı

- `aries_boss.gd` temel sınıftır; İkizler dışında hepsi ondan türer.
- `_build()` parçaları kurar, `_animate()` oynatır. Düğümler: `body_root` (yön), `vis` (görünen gövde), `head`, `arm_l`, `arm_r`, `mane` (parçacık), `tele` (yer işareti).
- Çarpışma şekli yok; vuruşlar merkeze uzaklık ve `radius` ile hesaplanır. **Model büyüse bile vuruş alanı değişmez.** Bu yüzden yeni model bugünkü boy ve ayak izinde kalmalı.
- Uyarı üç yerden okunur: yerdeki işaret (altın: parry'lenir, kırmızı: kaç), gözün hazırlıkta 5'ten 17–20'ye çıkan parlaması ve gövdenin duruşu.
- Her boss'ta altın uyarılı bir yakın saldırı var; parry'lenince sersemler ve iki kat hasar alır.
- Her evre en az 6 saniye sürer. Evre geçişinde kükrer ve yardımcı çağırır.

Ölçüler oyundaki duruştan: boy × en geniş yer. Yarıçap, vuruş hesabındaki değerdir.

## Boss boss döküm

### 1. Koç — Koç'un Öfkesi (`aries_boss.gd`)
- **Tema:** Mars, ateş, sabırsızlık (dosya başı, satır 2–8).
- **Model:** pilot GLB (`assets/models3d/aries_boss.glb`, bağlantı satır 935–958). Altındaki kod modeli (143–261) kurulup gizleniyor.
- **Ölçü:** 4,3 m × 3,0 m; yarıçap 1,1. Can 1400.
- **Saldırılar:** boynuz savuruşu (altın), hücum (kırmızı çizgi), yere vurma (kırmızı daire). %60: ateş halkası, ikili hücum. %25: alev yağmuru, üçlü hücum. Tam Tutulma lanetinde %12'de 4. evre.
- **Hareketli parçalar:** kodda kollar, baş ve gövde; ekranda yalnız gövdenin yatması.
- **Bozulmaması gerekenler:** göz rengi evreyi anlatır (turuncu, kırmızı, beyaz; satır 705). Hücum çizgisi ayak altından başlar.
- **Düşmanlarından farkı:** Kor Cini ve Mars Şampiyonu temiz, çizgili ve parlak okunurken Koç gerçekçi dokulu, koyu ve koyu zeminde kayboluyor.

### 2. Boğa — Sarsılmaz (`taurus_boss.gd`)
- **Tema:** toprak, Venüs, Aldebaran ve Ülker yıldızları (2–11).
- **Model:** kodla, `_build` 37–163, 66 parça. Dört ayaklı.
- **Ölçü:** 4,8 m × 5,9 m; yarıçap 1,6. Can 1800.
- **Saldırılar:** boynuz (altın), üç halkalı toynak depremi, kaya fırlatma. %65: Aldebaran ışını, iyileştiren üç gül. %30: hayalet sürü, üç kaya.
- **Hareketli parçalar:** gövdenin şahlanması, baş, dönen yedi yıldız. Kol düğümleri boş.
- **Bozulmaması gerekenler:** büyük kırmızı göz ışının habercisidir. Işın boss'un merkezinden, 1 m yükseklikten çıkar; göz o hatta durmalı. Elde tutulan kaya 3,6 m yükseklikte ve önde belirir (367). Deprem halkalarının arası görünmeli. Hayalet sürü ayrı modeldir (834).
- **Düşmanlarından farkı:** Gültaç Golemi taş, yosun ve gül dokusu taşırken Boğa düz yeşil, oyuncak gibi bir küre gövde.

### 3. İkizler — Kastor ve Polluks (`gemini_boss.gd`, `gemini_twin.gd`)
- **Tema:** hava, ikiz bağı (`gemini_boss.gd` 2–8).
- **Model:** kodla, `gemini_twin.gd` 125–255; ikiz başına 25 parça. Kastor mavi ve kılıçlı, Polluks altın ve yumruklu.
- **Ölçü:** 3,4 m boy; yarıçap 0,9. Ortak can 2200; her ikizin kendi can çubuğu da var.
- **Saldırılar:** Kastor kılıç serisi (altın) ve atılma; Polluks yumruk serisi (altın) ve yıldız yağmuru. %60: kılıç yelpazesi, nova. %30: çapraz ışın. Yer değiştirirler.
- **Hareketli parçalar:** kollar, gövde; düşen ikiz öne eğilip çöker (782).
- **Bozulmaması gerekenler:** mavi ve altın ayrımı, öfke kırmızısı (850), düşme halkası, 3,6 m yükseklikteki can çubukları. Ayrı dosya oldukları için temel sınıftaki model bağlantısı onlara gelmez.
- **Düşmanlarından farkı:** Aynakalkan Muhafız işlenmiş zırh ve ayna yüzey taşırken ikizler silindir kollu, yüzü okunmayan kuklalar.

### 4. Yengeç — Gelgitin Anası (`cancer_boss.gd`)
- **Tema:** su, Ay, annelik (2–12).
- **Model:** kodla, `_build` 37–146, 38 parça.
- **Ölçü:** 2,9 m × 6,1 m; yarıçap 1,7. Can 2500.
- **Saldırılar:** çift kıskaç (altın), yan koşu (kırmızı şerit), kabuğa çekilme ve su halkası. %65: gelgit, köpük. %30: girdap.
- **Hareketli parçalar:** kıskaçlar iki eksende, çömelme, göz sapları, büyüyen inci. Bacaklar sabit.
- **Bozulmaması gerekenler:** **zayıf nokta arkadır:** önden %60, arkadan %140 hasar (431–448). Ön sert, arka yumuşak okunmalı. İnci büyümesi su halkasının habercisidir (315). Gelgitte boss'un çevresi güvenli bölgedir; model onu örtmemeli.
- **Düşmanlarından farkı:** Sarmalkabuk Yengeci desenli sedef kabuk taşırken boss düz somon rengi. Portresi turkuaz.

### 5. Aslan — Güneş Kral (`leo_boss.gd`)
- **Tema:** ateş, güneş, gurur (2–11).
- **Model:** kodla, `_build` 36–143, 55 parça. Dört ayaklı.
- **Ölçü:** 3,9 m × 5,2 m; yarıçap 1,5. Can 2900.
- **Saldırılar:** üç pençe (altın), sıçrayış (kırmızı daire), kükreme. %65: Zenit, yavrular. %30: taç alevi.
- **Hareketli parçalar:** ön ayaklar sırayla kalkar, baş, gövde; sıçrayışta 3,5 m yükselir (295).
- **Bozulmaması gerekenler:** pençe sırası (sol, sağ, sol) ritmi okutur. Yele parlaklığı evreyle artar (413). Yavru başına %15 güçlenir.
- **Düşmanlarından farkı:** Nemea Aslanı heybetli ve ayrıntılıyken Güneş Kral bir oyuncak ayıya benziyor; bölgenin kralı askerinden zayıf görünüyor.

### 6. Başak — Hasat Bakiresi (`virgo_boss.gd`)
- **Tema:** toprak, düzen, hasat (2–9).
- **Model:** kodla, `_build` 37–129, 33 parça.
- **Ölçü:** 4,3 m × 5,0 m (kanat); yarıçap 1,1. Can 3300.
- **Saldırılar:** çift orak savuruşu (altın), demet atışı, izini patlatan çözümleme. %65: saflık ızgarası. %30: hasat ayı.
- **Hareketli parçalar:** orak kolu iki eksende, sol kol, kanatlar, havaya yükselme.
- **Bozulmaması gerekenler:** orağın geriye çekilmesi altın yelpazenin habercisidir. Izgaranın camgöbeği ve mor renkleri boss renginden ayrı kalmalı.
- **Düşmanlarından farkı:** Orakçı'nın porselen yüzü ve orağı bir bakışta okunurken boss'un yüzü ışıkta yok oluyor, orağı başının üstünde gri bir diske dönüyor.

### 7. Terazi — Dengenin Hakemi (`libra_boss.gd`)
- **Tema:** hava, adalet, denge (2–9).
- **Model:** kodla, `_build` 38–127, 22 parça.
- **Ölçü:** 4,3 m gövde, 4,7 m terazi; yarıçap 1,1. Can 3600.
- **Saldırılar:** adalet kılıcı (altın), inen kefeler, denge bozulunca ezme. %65: hüküm. %30: dönen iki ışın.
- **Hareketli parçalar:** kılıç kolu yana döner, sol kol kalkar, **terazi kolu gerçek dengeyi gösterir** (397–400).
- **Bozulmaması gerekenler:** terazi kolu ve iki kefe ayrı parça kalmalı, kefeler dik asılmalı. Yeşim ve gül renkleri hangi yarının ezileceğini anlatır.
- **Düşmanlarından farkı:** Terazi Bekçisi'nin cübbesi, yüzü ve altın terazisi okunurken hakem üst üste konmuş üç koniden ibaret.

### 8. Akrep — Zehrin Kraliçesi (`scorpio_boss.gd`)
- **Tema:** su, ölüm ve yeniden doğuş, Antares (2–10).
- **Model:** kodla, `_build` 39–129, 33 parça.
- **Ölçü:** 4,2 m × 6,0 m; yarıçap 1,6. Can 3700 ve Anka'da %35.
- **Saldırılar:** kıskaç (altın), üçlü iğne (yeşil şerit), zehir bulutu. %50: kum altı. Ölünce Anka: alev halkası, alev dalışı.
- **Hareketli parçalar:** kıskaçlar ve tek parça dönen kuyruk. Bacaklar sabit.
- **Bozulmaması gerekenler:** Anka'da kabuk ve zehir malzemesi alev rengine döner (394–399); yeni model iki malzemeyi ayrı tutmalı. Kum altındayken gizlenir ve hasar almaz. Kuyruk ucu iğnenin yönünü gösterir.
- **Düşmanlarından farkı:** Kıskaçlı Titan parlak kitin ve eklem taşırken kraliçe yan yana dizilmiş yeşil küreler; obsidyen siyahı oyunda yeşile dönmüş.

### 9. Yay — Okçu Kral (`sagittarius_boss.gd`)
- **Tema:** ateş, avcı kentaur (2–9).
- **Model:** kodla, `_build` 35–123, 26 parça.
- **Ölçü:** 4,2 m × 4,4 m; yarıçap 1,3. Can 4300.
- **Saldırılar:** ok yağmuru, delici ok (kırmızı çizgi), çifte tekme (altın). %65: dörtnala, üçlü ok. %30: galaksi merkezi.
- **Hareketli parçalar:** iki kol yayı kaldırır, gövde şahlanır. At bacakları sabit; koşarken kayıyor.
- **Bozulmaması gerekenler:** yay kaldırma, okun habercisidir. Tekme kentaurun arkası değil, baktığı yöndür.
- **Düşmanlarından farkı:** Yay Okçusu'nun yayı ve zırhı okunurken kralın yayı bütün bir halka, yüzü boş bir küre.

### 10. Oğlak — Dağın Yaşlısı (`capricorn_boss.gd`)
- **Tema:** toprak, sabır, deniz keçisi (2–9).
- **Model:** kodla, `_build` 38–116, 26 parça.
- **Ölçü:** 3,7 m × 5,7 m; yarıçap 1,5. Can 4900.
- **Saldırılar:** iki tos (altın), çığ şeritleri, tek boşluklu buz çemberi. %65: dondurucu ayaz. %30: gelgit dalgaları.
- **Hareketli parçalar:** baş ve gövde. Kollar boş, **kuyruk sabit**; oysa son evrede dalgayı kuyruğun yaptığı söyleniyor.
- **Bozulmaması gerekenler:** baş eğme tosun, baş kaldırma büyünün habercisidir. Buz rengi parçalar buz çemberiyle karışmamalı.
- **Düşmanlarından farkı:** Dağ Keçisi'nin boynuzu ve kürkü okunurken yaşlının boynuzları tek sıra parlak topa dönüşüyor ve deniz ayısına benziyor.

### 11. Kova — Suyun Taşıyıcısı (`aquarius_boss.gd`)
- **Tema:** hava, su ve şimşek (2–10).
- **Model:** kodla, `_build` 38–133, 25 parça.
- **Ölçü:** tepesi 5,3 m, havada durur; genişlik 2,6 m; yarıçap 1,3. Can 5400.
- **Saldırılar:** testi darbesi (altın), su döküşü, fırtına, kovalayan küreler. %65: sel. %30: dönen beş şimşek kolu.
- **Hareketli parçalar:** testi eğilir, sol kol kalkar, gövde süzülür.
- **Bozulmaması gerekenler:** testinin eğilmesi iki saldırının habercisidir, ayrı parça kalmalı. Parçacıklar testinin ağzından akar.
- **Düşmanlarından farkı:** Şimşek Bilgesi ve Testi Taşıyıcı'nın yüzü ve testisi okunurken efendileri ters bir koni ve beyaz bir ışık topu.

### 12. Balık — Rüya Gören (`pisces_boss.gd`)
- **Tema:** su, rüya, burçların sonu (2–10).
- **Model:** kodla, `_build` 63–140, 16 parça: iki balık ve gümüş bağ.
- **Ölçü:** 2,5 m boy, 6,6 m çap; yarıçap 1,8. Can 6000.
- **Saldırılar:** kuyruk (altın), gümüş bağ, çifte atılış, rüya köpükleri. %65: girdap. %30: on bir burcun yankısı.
- **Hareketli parçalar:** iki balık birlikte döner; tek tek yüzgeç ve kuyruk oynamaz.
- **Bozulmaması gerekenler:** mor ve turkuaz ayrımı iki şeridin rengidir. Bağ ve merkez küre vuruş merkezini gösterir. Boss hep döndüğü için ön yüzü belli değil.
- **Düşmanlarından farkı:** Rüya Balığı'nın pulları ve tül yüzgeçleri varken boss iki düz kapsül; son boss oyunun en sade modeli.

## Portre ile model uyuşmazlığı

| Boss | Portre | Oyundaki model |
|---|---|---|
| Boğa | iki ayaklı taş dev, gül taçlı | dört ayaklı yeşil boğa |
| İkizler | biri gümüş, biri lacivert | biri mavi, biri altın |
| Yengeç | turkuaz, sedefli | somon rengi |
| Aslan | iki ayaklı, altın zırhlı kral | dört ayaklı aslan |
| Yay | iki ayaklı okçu, at gövdesi yok | kentaur |
| Oğlak | dik duran, uzun sakallı bilge | yerde duran deniz keçisi |
| Balık | üç balık çizilmiş | iki balık |

## Öneri: sıra ve tasarım yönü

Sıra, oyuncunun ne kadar erken gördüğüne, bugünkü kusurun büyüklüğüne ve yapım riskine göre.

| Sıra | Boss | Tasarım yönü | Risk |
|---|---|---|---|
| 1 | Koç | Portredeki ateş savaşçısı; yeni düşmanlarla aynı çizgide, oynayan kol ve baş | Düşük |
| 2 | Terazi | Gözü bağlı hakem, yeşim cübbe, gerçek kılıç, ayrı altın terazi | Düşük |
| 3 | Başak | Porselen maske, nane yeşili kanat, büyük ve düz okunan orak | Düşük |
| 4 | Kova | Mor cübbeli fırtına büyücüsü, şimşek saç, metal testi; ışık kısılacak | Düşük |
| 5 | İkizler | Aynı yüz, iki zıt zırh; oyundaki mavi ve altın korunacak | Orta |
| 6 | Aslan | Dört ayaklı kalsın; portrenin yelesi, tacı ve altın omuzlukları | Orta |
| 7 | Boğa | Dört ayaklı kalsın; portrenin taş derisi, yosunu ve gül tacı | Orta |
| 8 | Balık | Pullu, tül yüzgeçli iki balık; mor ve turkuaz | Orta |
| 9 | Akrep | Parlak obsidyen, yeşil damar, kızıl Antares; Anka için ikinci görünüş | Yüksek |
| 10 | Yengeç | Turkuaz sedef ön, yumuşak ve açık renkli sırt, Ay incisi | Yüksek |
| 11 | Oğlak | Keçi ön gövde, pullu ve oynayan kuyruk, beyaz sakal, kıvrık buz boynuz | Yüksek |
| 12 | Yay | Gerçek kentaur: mor ve altın zırh, açık gerilmiş yay | En yüksek |

Boğa ve Aslan'ı dört ayaklı tutmayı öneriyorum: sıçrayış, pençe, şahlanma ve sürü saldırıları bu duruşa göre yazılmış. Yay'da D34'ün kentaur denemesi tutmamıştı; iki gövdeyi ayrı üretip birleştirmek gerekecek.

**Boğaç'ın karar vereceği tek ana konu:** modeller portreye mi benzesin, oyundaki duruşlarını mı korusun? Önerim: **duruş oyundan, malzeme ve renk portreden.** Uymayan portreler sonra ayrıca yenilenebilir.

## Bir boss'u yenileme adımları

1. Bir önden görünüş tasarımı hazırla, Boğaç'a onaylat.
2. Gövde, baş, kollar ve gereken özel parçayı (terazi, testi, kuyruk) ayrı modele çevir.
3. Temizle, küçült, oyunun boyuna ve ayak izine getir; parça dönüş noktalarını eski düğümlerin yerine koy.
4. Düşmanlarda kullanılan gölgelendirici ve kontur ile renkleri ayarla; gözleri uyarı için ayrı tut.
5. `_build` içinde yalnız görünen parçaları değiştir; düğüm adları aynı kalsın.
6. `_animate` içindeki açıları gerekiyorsa yalnız görünüş için ayarla.
7. 2. ve 3. evre için küçük bir görünüş değişimi ekle.
8. İçe aktarma, bütün saldırıları gezen oda testi ve oyun içi önce-sonra çekimi yap.

İlk boss'ta 4. ve 8. adımın araçları da kurulacak; sonrakiler bunları kullanır.

## Oyun kodunda riskli yerler

- **Koç temel sınıf:** `aries_boss.gd` değişikliği on boss'u daha etkiler. Yeni model kodu her boss'un kendi dosyasında kalmalı.
- **Uyarı bağları:** `_animate` her karede `m_eye`, `m_body`, `arm_l`, `arm_r` ve `head` ister. Biri boş kalırsa oyun hata verir; gizli kalırsa Koç'taki gibi uyarı görünmez.
- **Vurulma parlaması** `m_body` üzerinden verilir. Yeni gölgelendiriciye ayrıca bağlanmalı.
- **Özel düğümler:** `_beam` ve `_pans` (Terazi), `urn` (Kova), `_tail` (Akrep), `_pearl` (Yengeç), `_wings` (Başak), `_pleiades` ve `_held` (Boğa), `pivot` (Balık), `m_mane` (Aslan).
- **Can çubuğu örtmesi:** 4,3 m'den uzun modeller ekranın üstüne giriyor. Boyu büyütmek yerine Kova ve Terazi'de tepe alçaltılmalı.
- **Çevrim içi kopya:** `_puppet_tick` aynı düğümlerle oynar; iki oyunculu görünüm de denenmeli.
- **Giriş ve ölüm:** giriş `vis`'i 4 m aşağıdan kaldırır, ölüm onu yassıltır. Ayrı eklenen parçalar `vis` altında olmalı.
- **Takılma:** büyük GLB boss anında takılma yapabilir; bugün yalnız Koç önceden yükleniyor. Her yeni boss için ön yükleme gerekir.
- **Boss testi yok:** `Godot/tests` içinde boss'ları deneyen test bulunmuyor. İlk işte yazılmalı.

## İnceleme sırasında görülen, model dışı not

- Can çubuğundaki evre çizgileri Akrep'te %60 ve %25'te duruyor; gerçek eşik %50 (`combat_hud_base.gd:550` ve `scorpio_boss.gd:29`). Düzeltilmedi.
