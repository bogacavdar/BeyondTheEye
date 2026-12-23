# Arena dökümü (Adım 15 başlangıcı, 22 Aralık 2026)

Bu döküm yalnız ölçüm. Oyun kodu değişmedi. Görsel: `Gorseller/LEVHA-arena-once.png`. Her bölgeden yerel 2. dövüş odası ve boss arenası var. Çekimde gerçek kamera ve ışık kullanıldı (PC, yüksek kalite), düşman yok, arayüz gizli. Çekim betiği `work/s15/cap/arena.gd`.

**Kısaltmalar:** RB = `Godot/scripts/room_base.gd`, GDD = `Godot/docs/GDD.md`. Satır numaraları 22 Aralık sürümüne göre.

## Ortak yapı

- **Platform:** Bütün bölgelerde aynı. 11,6 m yarıçaplı tek silindir (`ARENA_R` 11, RB:42). Kahramanın sınırı 10,6 m.
- **Zeminler:** Her bölgenin kendi prosedürel shader'ı var (`assets/shaders/*_floor.gdshader`). Doku dosyası kullanılmıyor, desen dünya koordinatından hesaplanıyor. Zeminler düşmanla karışmasın diye bilerek koyu ya da zıt tutulmuş.
- **Odalar arası fark:** Beş oda yalnız rastgele tohumla ayrılıyor; dekorun konumu ve yüksekliği az oynuyor. Yerleşim, boyut ve zemin değişmiyor.
  - Terazi ile Aslan'da rastgelelik yok, beş oda birebir aynı.
  - Odaya göre değişen tek arena değeri Koç'taki `heat` (RB:673).
  - Boss odasında kamera 1,15 kat, Boğa'da 1,22 kat geride (RB:319).
- **Kurulum:** Ortam ve ışık tek bir `if zone` zincirinde kuruluyor (RB:281-316).
  - Renk ayarı ve vinyet `GRADE` tablosundan (RB:551-565, 609-635).
  - Glow yedi bölgede kısılıyor (RB:620-622). Pozlama yalnız Koç'ta ayarlı (RB:520).
- **Ölü kod:** `sky_mat` hiçbir yerde atanmıyor (RB:191), bu yüzden `_aim_moon` arenada çalışmıyor. GDD:852 "dolunay her bölümün göğünde" diyor; ay yalnız Yengeç'te, hilal yalnız Başak'ta var.
- **Korunacak boş zemin:** Kızıl uyarılar "kaç", altın uyarılar "parry" demek (`hazards.gd:10-11`). Zemine çizilen tehlikeler: `Blast`, `Line`, `Pool`, `Spokes` ve `Gust`.
  - Düşman doğuş halkası merkezden 3,5 m ile 9,5 m arasında, mor (RB:2341-2361).
  - Oda tehlikeleri Koç'un ilk iki odası dışında her dövüş odasında var (RB:2672-2682).
  - Bu yüzden zeminin iç 10 m'lik dairesi ve platform kenarı sade kalmalı. Yeni dekor 11,6 m'nin dışına ve kameranın karşı tarafına girmeli.
- **Kullanılmayan varlıklar:** Arenaya uygun hazır varlık yok.
  - `assets/city/`'deki 29 gltf ve `assets/models/`'teki zombi modelleri, eski NeonZombie prototipinden kalma ve bu oyuna uymuyor.
  - `assets/models3d`'deki 62 glb'nin hepsi karakter.
  - `cosmic_sky.gdshader` yalnız hub, menü ve öğreticide kullanılıyor; arena göklerinde kullanılabilir.
  - Yeni simge yapılar üretilmesi ya da koddan kurulması gerekecek.

## Kare süresi bütçesi

Ölçüler aynı kameradan, PC yüksek kalitede, düşmansız, tek karede alındı. Değerler "çizim / nesne / üçgen" sırasında; üçgen sayısına gölge geçişleri de dahil.

| Bölge | Dövüş | Boss |
|---|---|---|
| Koç | 667 / 1227 / 1,47 M | 546 / 1043 / 0,97 M |
| Boğa | 635 / 1197 / 1,64 M | 598 / 1105 / 1,40 M |
| İkizler | 403 / 961 / 0,40 M | 386 / 887 / 0,38 M |
| Yengeç | 363 / 931 / 2,53 M | 342 / 851 / 2,46 M |
| Aslan | 357 / 919 / 1,56 M | 344 / 841 / 1,53 M |
| Başak | 345 / 909 / 2,54 M | 330 / 835 / 2,52 M |
| Terazi | 325 / 883 / 1,74 M | 300 / 809 / 1,71 M |
| Akrep | 367 / 933 / 2,02 M | 346 / 853 / 1,99 M |
| Yay | 341 / 903 / 0,18 M | 316 / 835 / 0,16 M |
| Oğlak | 399 / 967 / **6,87 M** | 362 / 879 / **6,84 M** |
| Kova | 409 / 969 / 0,45 M | 372 / 881 / 0,38 M |
| Balık | 317 / 883 / 3,60 M | 292 / 791 / 3,55 M |

**Kare süresi:** En kalabalık dalgada (7 düşman) p95 7,3 ms, 14 düşmanlık zorlama dalgada 10,7 ms (Adım 16 ölçümü). Bu ölçüm küçük pencerede yapıldı; 1080p ölçülmedi.

**Önerilen bütçe:**
- Bir bölge en çok 700 çizim çağrısına ve 3 M üçgene çıksın. Eklenen dekor en çok yaklaşık 150 çizim olsun.
- Tekrarlanan parçalar MultiMesh ile çizilsin; şu an yalnız Başak'ın başak tarlası böyle (RB:1402).
- Her `_mat` ya da `_glow` çağrısı yeni bir malzeme oluşturuyor (RB:646-660). Malzemeler paylaşılırsa çizim sayısı düşer.
- Oğlak'ın 6,9 M üçgeni ayrıca incelenmeli. Kaynağı uçurum konisi, bulut düzlemi ya da kar parçacıkları olabilir; bunu henüz ölçmedim.
- 2-3 M üçgenli öteki bölgelerde (Yengeç, Başak, Balık, Akrep) muhtemel kaynak gök küreleri, deniz ve zemin düzlemleri. Bu da doğrulanmadı.

## Bölgeler

Her bölgede sırasıyla tema (GDD:50-61, §5 tablosu), zemin, dekor, arka plan, ışık, odalar arası fark ve tehlike yazıyor. **Öneri** satırı tek cümle; düşman ve uyarı okunurluğunu bozmayacak biçimde.

### 1. Koç: Koç Geçidi (Ateş)
- **Zemin:** `aries_floor.gdshader`. Bazalt plakalar ve sönük lav çatlakları; ortada boynuz sarmalı var.
- **Dekor:** 16 yuva (RB:699-715): 4 mangal (her biri bir OmniLight) ve 12 kaya sivrisi. Arkada iki dev boynuz var (34'er küre, RB:716-720).
- **Arka plan:** 240 m lav düzlemi, 11 volkan, kor parçacıkları (RB:693-735). Gök RB:503-512.
- **Işık:** RB:516-547. Ortam 0,75, güneş 1,05.
- **Gözlem:** Levhada en karanlık iki bölgeden biri. Zemin kızıl-kahve ve düşük kontrastlı; kenar ve arka plan da aynı tonda olduğu için birbirine karışıyor.
- **Odalar ve tehlike:** Odalar yalnız `heat` değeriyle ayrılıyor. Tehlike: yanan iz bırakan `Blast`, yarıçap 1,6 (RB:2685).
- **Öneri:** Arkaya tek dev koç kafası kayası koyup içinden lav şelalesi akıtmak. Kenara bazalt sütun dişleri dizmek. Zeminin plaka aralarındaki ince lavı hafifçe aydınlatıp genel ortamı bir kademe açmak.

### 2. Boğa: Boğa Otlakları (Toprak)
- **Zemin:** `taurus_floor.gdshader`. Çimen lekeleri, çiçek noktaları ve toprak yol halkası.
- **Dekor:** 14 yuva (RB:1979-1997): 7 menhir, 7 gül çalısı ve 4 fener. Arkada taş boynuz kemeri (RB:1998).
- **Arka plan:** Çayır düzlemi, 9 tepe, 8 çiçekli ağaç, Ülker (RB:1940-1972).
- **Işık:** RB:1912-1939. Ortam 0,8, güneş 1,15.
- **Gözlem:** En dolu ve en sıcak bölge. Ağaçlar yuvarlak "pamuk" biçiminde, kenar çıplak.
- **Odalar ve tehlike:** Odalar yalnız tohumla ayrılıyor. Tehlike: yavaşlatan `Blast` ve diken tarlası; Golem `Fissure` açıyor.
- **Öneri:** Arkaya yıkık bir boğa tapınağı koymak. Kenarı alçak taş duvar ve çit ile çevirmek. Uzağa ikinci bir tepe katmanı eklemek. Zemindeki çimen lekelerini irileştirip tekrarı kırmak.

### 3. İkizler: İkiz Gökler (Hava)
- **Zemin:** `gemini_floor.gdshader`. İki yarım mermer; aralarında dalgalı altın sınır var.
- **Dekor:** 6 noktada ikişer sütun (RB:1816-1833). Arkada iki 34 m'lik kule (RB:1834-1856).
- **Arka plan:** Bulut denizi ve 10 uçan kaya (RB:1800-1863).
- **Işık:** RB:1761-1783. Ortam 0,85, güneş 1,1.
- **Gözlem:** Gök neredeyse beyaz ve aşırı parlak. Zemin geniş, düz, tek tonlu mavi. Sütunlar her yanda aynı.
- **Odalar ve tehlike:** Odalar tohumla ayrılıyor. Tehlike `Gust` (yönlü itme), rüzgârın gücü `local_i` ile artıyor.
- **Öneri:** Arkaya ikiz kuleleri bağlayan bir köprü kemeri eklemek. Kenara kırık korkuluk ve bayrak dizmek. Göğün beyazını bir kademe maviye çekip bulut katmanı eklemek. Mermere damar deseni vermek.

### 4. Yengeç: Ay Işıklı Kıyı (Su)
- **Zemin:** `cancer_floor.gdshader`. Islak kum, dalgacıklar ve gelgit gölcükleri.
- **Dekor:** 9 deniz kayası, 3 inci feneri, 9 kabuk (RB:1697-1708).
- **Arka plan:** Ay ve hâlesi, 70 yıldız, ay denizi, 10 deniz sütunu (RB:1655-1692).
- **Işık:** RB:1632-1654. Ortam 0,9, ay 1,05; yüksek kalitede SSR açık.
- **Gözlem:** Lacivert zemin denizle aynı tonda, kenar zor seçiliyor. Kayalar siyah topak gibi görünüyor.
- **Odalar ve tehlike:** Odalar tohumla ayrılıyor. Tehlike `Flood`: güvenli iç yarıçap 5,8 m, bu yüzden iç daire sade kalmalı.
- **Öneri:** Arkaya dev bir yengeç kabuğu kayası ya da batık deniz feneri koymak. Kenara kum ve köpük şeridi eklemek. Kayaları ay ışığıyla kenar aydınlatmalı yapmak. Kumu bir ton sıcaklaştırıp denizden ayırmak.

### 5. Aslan: Güneş Sarayı (Ateş)
- **Zemin:** `leo_floor.gdshader`. 16 dilimli beyaz-mor güneş ışını.
- **Dekor:** 12 yuvalı revak (3'ü boş), 9 sütun, 5 sancak. Arkada iki kule ve kemer (RB:1552-1590).
- **Arka plan:** Mor gök, güneş küresi, bulut denizi (RB:1486-1551).
- **Işık:** RB:1498-1520. Ortam 0,85, güneş 1,1.
- **Gözlem:** Zemin deseni çok yüksek kontrastlı; kızıl ve altın uyarıları bastırabilir. Beş oda aynı.
- **Odalar ve tehlike:** Odalar arasında hiç fark yok. Tehlike `Zenith` (güvenli yarıçap 2,3 m) ve `SunBeam`.
- **Öneri:** Arkaya altın bir taht kapısı koymak. Kenara merdivenli teras ve basamak eklemek. Gökte güneş diski ile bulut katmanı kurmak. Işın dilimlerinin kontrastını yarıya indirmek.

### 6. Başak: Sessiz Hasat (Toprak)
- **Zemin:** `virgo_floor.gdshader`. Koyu yeşil-camgöbeği karolar ve gümüş derzler.
- **Dekor:** 6 kemerli çardak ve 900 örnekli başak tarlası (MultiMesh, RB:1402-1440).
- **Arka plan:** Hilal, Spika, toprak düzlemi (RB:1370-1399).
- **Işık:** RB:1347-1369. Ortam 0,9, ay 1,1.
- **Gözlem:** Karo ızgarası maket gibi duruyor. Kameradan başak tarlası pek seçilmiyor, arka plan karanlık.
- **Odalar ve tehlike:** Odalar tohumla ayrılıyor. Tehlike dama ızgarasının bütün arenada patlaması; zemin ızgarası tehlikeyle aynı düzende olduğu için ipucu işi görüyor, korunmalı.
- **Öneri:** Arkaya bir ambar ya da harman yeri yapısı koymak. Kenara başak demetleri yığmak. Uzağa ay ışığında tarla tepeleri eklemek. Karolara ahşap ve taş dokusu vermek.

### 7. Terazi: Şafak Terazisi (Hava)
- **Zemin:** `libra_floor.gdshader`. Pembe-arduvaz baklava karolar ve denge çizgisi.
- **Dekor:** 8 alçak sütun ve x = ±14,5 m'de iki kefe sütunu (RB:1306-1327).
- **Arka plan:** Pembe gök ve bulut denizi (RB:1243-1305).
- **Işık:** RB:1255-1277. Ortam 0,9, güneş 1,05.
- **Gözlem:** Dama tahtası gibi duran, en "maket" görünen zemin. Arka plan düz pembe, kameraya giren tek kefe çubuğu kahverengi bir sopa gibi.
- **Odalar ve tehlike:** Beş oda aynı. Tehlike arenanın yarısına inen `Blast` ızgarası.
- **Öneri:** Arkaya iki kefeli dev bir terazi heykeli koymak. Kenara mermer korkuluk eklemek. Şafak bulut katmanları kurmak. Karoları büyütüp desaturize etmek ve araya mermer damar vermek.

### 8. Akrep: Zehir Mağaraları (Su)
- **Zemin:** `scorpio_floor.gdshader`. Bazalt ve mor ışıklı çatlaklar.
- **Dekor:** 22 kaya sütunu (kameraya yakın olanlar alçak) ve 8 kristal (RB:1214-1235).
- **Arka plan:** Gök yok, düz siyaha yakın renk (RB:1171).
- **Işık:** RB:1173-1194. Ortam 0,85, tek tepe ışığı 0,9, sis 0,02 (en yoğun).
- **Gözlem:** Levhanın en zayıfı. Ekranın yarısı siyah. Sütunlar sisten görünmüyor, yalnız mor kenar ve iki kristal ucu seçiliyor.
- **Odalar ve tehlike:** Odalar tohumla ayrılıyor. Tehlike zehir gölcüğü; yeşil gölcüğün okunması için zemin koyu kalmalı.
- **Öneri:** Arkaya ışıklı dev bir akrep kuyruğu fosili ya da kristal mağara ağzı koymak. Kenarı sarkıt ve dikitlerle çevirmek. Uzak duvara soluk mor ışık katmanı vermek. Ortamı açıp sisi azaltmak.

### 9. Yay: Kentaur Bozkırı (Ateş)
- **Zemin:** `sag_floor.gdshader`. Rüzgâr yönünde uzamış ot ve düz taşlar.
- **Dekor:** 7 yuvalı dikilitaş halkası (RB:1151-1162).
- **Arka plan:** Yeşil düzlem ve 9 karlı dağ (RB:1126-1150).
- **Işık:** RB:1091-1113. Ortam 0,85, güneş 1,1.
- **Gözlem:** Gri-yeşil, sisli ve soluk. Zemin lekeleri bulanık, dikilitaşlar seyrek. Arka plan kameradan hiç görünmüyor. Ateş temasından iz yok.
- **Odalar ve tehlike:** Odalar tohumla ayrılıyor. Tehlike ok yağmuru `Blast` (4 adet, yarıçap 1,3).
- **Öneri:** Arkaya bir kentaur kampı ve okçu kulesi koymak. Kenara çadır kazıkları ve sancaklar dizmek. Ufka gün batımı turuncusu vermek. Zemine kuru ot, toprak yol ve ok izleri eklemek.

### 10. Oğlak: Donmuş Zirve (Toprak)
- **Zemin:** `cap_floor.gdshader`. Kar ve camgöbeği buz levhaları.
- **Dekor:** 10 kar örtülü kaya bloğu ve buz kristalleri (RB:1030-1050).
- **Arka plan:** Uçurum konisi, bulut, 8 zirve, kar yağışı (RB:998-1072).
- **Işık:** RB:962-984. Ortam 0,6 (en düşük), güneş 0,85.
- **Gözlem:** Kaya blokları düz küp gibi duruyor. Zemin soluk, üçgen sayısı çok yüksek.
- **Odalar ve tehlike:** Odalar tohumla ayrılıyor. Tehlike çığ `Line`: 3,4 m genişlikte, arenayı boydan boya geçiyor.
- **Öneri:** Arkaya dev bir dağ keçisi boynuzu kaya kemeri koymak. Küpleri yontulmuş buzlu kayayla değiştirmek. Uzağa zirve ve sis katmanları eklemek. Karda ayak izi ve sastrugi dalgası vermek.

### 11. Kova: Fırtına Gözlemevi (Hava)
- **Zemin:** `aq_floor.gdshader`. Halka levhalar ve şimşek damarları.
- **Dekor:** 8 bobin kulesi (RB:907-925).
- **Arka plan:** Asılı platform, bulut, 10 kaya, şimşek flaşı (RB:891-942).
- **Işık:** RB:856-878. Ortam 0,9, güneş 0,8.
- **Gözlem:** Lacivert ve boş bir arka plan; bobinler ince çubuk gibi görünüyor. Boss zemininde şimşek damarları kalabalık ve uyarıyla yarışıyor.
- **Odalar ve tehlike:** Odalar tohumla ayrılıyor. Tehlike yavaşlatan `Blast`; boss suyu `Pool` ile döküyor.
- **Öneri:** Arkaya kubbeli bir gözlemevi ve teleskop koymak. Kenara bakır korkuluk ve bobin eklemek. Gökte şimşekli bulut duvarı kurmak. Zemindeki şimşek damarlarını yalnız tehlike anında yakmak.

### 12. Balık: Rüyalar Denizi (Su)
- **Zemin:** `pi_floor.gdshader`. Çivit cam ve kayan ışık ağları.
- **Dekor:** 9 yuvalı inci sütun halkası (RB:800-813).
- **Arka plan:** Ayna deniz, iki dev kuyruk silueti, kabarcıklar (RB:790-837).
- **Işık:** RB:755-777. Ortam 0,9, güneş 0,75.
- **Gözlem:** Koyu, boş ve Kova'ya çok benziyor (lacivert, sütun ve küre). Kuyruk siluetleri kareye girmiyor.
- **Odalar ve tehlike:** Odalar tohumla ayrılıyor. Tehlike 8 yuvalı halka, biri boş.
- **Öneri:** Arkaya kareye giren iki dev balık siluetini sarmal halinde koymak. Kenara mercan ve inci kabuklar dizmek. Gökte aurora gibi bir rüya katmanı kurmak. Zemin camına derinlik ve dalga yansıması vermek.

## En zayıf dört bölge (kendi gözümle)

1. **Akrep:** Ekranın yarısı siyah ve sütunlar sisten görünmüyor. Mağara hissi yok, boşluk var.
2. **Yay:** Soluk ve renksiz. Seyrek dikilitaşlar dışında arka plan yok, ateş teması hiç görünmüyor.
3. **Terazi:** Dama tahtası zemin, düz pembe gök ve sopaya benzeyen kefe; en çok "maket" duran oda.
4. **Balık:** Koyu ve boş, Kova ile neredeyse aynı dil. Asıl simgeleri (dev balıklar) kareye girmiyor.

Yakın takipte Kova ve Oğlak var. En güçlüler Boğa, Aslan ve Koç; Koç'ta yalnız ışık sorunu var.
