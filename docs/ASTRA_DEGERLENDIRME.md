# Astra önerileri: değerlendirme kuralı ve hükümler

## Kural (Boğaç, 27 Aralık 2026; bundan sonraki her Astra raporunda geçerli)

1. Her öneri uygulanmadan önce oyunun kodunda, karelerde ya da kısa bir denemeyle doğrulanır.
2. Hüküm üçten biridir ve gerekçesiyle buraya yazılır:
   - **Doğru:** Boğaç'a sormadan yapılır.
   - **Kısmen doğru:** Haklı kısım mantıklıysa yapılır, değilse yapılmaz. Karar ve nedeni yazılır.
   - **Yanlış:** Kesinlikle yapılmaz. Neden yanlış olduğu Astra'ya açıklanır; o da ölçme yöntemini düzeltir.
3. Yapılan iş önce/sonra karesi ya da ölçümle doğrulanır.
4. Astra'ya giden her soruya bir önceki turun yanlışları ve aşağıdaki test önlemleri eklenir.

## Astra için test önlemleri

- "Oyunda yok" demeden önce kanıt iste. Karede görünmeyen şey "göremedim" diye yazılır, eksik sayılmaz.
- Botun takıldığı yer, doğru oynayan denemeyle karşılaştırılmadan oyun kusuru sayılmaz.
- Durağan karede sürekli görünen yazı oyunda birkaç saniyelik olabilir; süresi sorulur.
- Öneri "ekle" diyorsa önce var olan sistemlerin listesi istenir.
- Her bulgu şu üç etiketten birini taşır: **karede görüldü**, **istatistikten çıktı**, **tahmin**.

## 27 Aralık 2026 raporu (0.17, genel puan 7,4)

Rapor: `Fix13/work/astra_oyun/ASTRA_OYUN.md`

| # | Öneri | Hüküm | Neden | Yapılan |
| --- | --- | --- | --- | --- |
| 1 | Kahraman her an seçilsin | **Doğru** | İnce kontur vardı ama iri düşmanın arkasında kahraman kayboluyordu. | Düşman arkasında turkuaz siluet (`shaders/hero_xray.gdshader`) ve ayak altı halkası (`hero.gd`). |
| 2 | Beyaz parlama ve hasar sayıları azalsın | **Doğru** (parçacık sınırı hariç, o zaten var) | Her vuruş gövdeyi baştan beyaza boyuyordu; kombo boyunca beyaz kalıyordu. Sayılar üst üste biniyordu. | Parlama tavanı (`room.gd`), vuruş ışığı yarıya indi, aynı hedefteki sayılar toplanıyor (`hit_fx.gd`). |
| 3 | Koç gerçek oyuncularla denensin, oda kaydı tutulsun | **Doğru** | Bot sonucu zorluk kanıtı değildir. | Oda kaydı eklendi: `user://oda_kaydi.jsonl`, yalnız oyuncunun bilgisayarında kalır. Oyuncu bulmak Boğaç'ta. |
| 4 | Öğreticiye yardım | **Kısmen doğru** | Öğretici bozuk değil: doğru oynayan atılma adımını 9 sn'de geçiyor. Ama yanlış oynayana ipucu 22 sn sonra geliyordu. | İki kaçırılan saldırıdan sonra tuşlu ipucu çıkıyor ve uyarı yavaşlıyor (ipucu 11,6 sn'de). Örnek hareket gösterimi yapılmadı, gereksiz. |
| 5 | Her bölgeye mekân kuralı ve başka arena düzeni | **Kısmen doğru** | Mekân kuralı 12 bölgenin hepsinde var (`room_base.gd`, `_tick_hazards`): gelgit, Zenit, ızgara, rüzgâr, çığ... Arena düzeninin hep daire olduğu doğru. | Kural eklenmedi. Arena düzeni yapılmadı: bütün saldırılar daire sınırına göre hesaplanıyor, iş büyük; yeni yol haritasında konuşulmalı. |
| 6 | Boss mekaniğinde yardımcılar beklesin | **Doğru** | Aslan'ın Zenit'inde yardımcılar aynı anda saldırıyordu. | Mekanik başlığından sonra 4 sn ve Zenit, sel, girdap, sürü boyunca yardımcılar yeni saldırı başlatmıyor. |
| 7 | Yetenek paneli küçülsün | **Doğru** | Panel çok yer kaplıyordu. Kontrol yazısı 15 sn'de zaten siliniyor ama her odada yeniden çıkıyordu. | 3. odadan itibaren panel daha alçak ve dar, adlar gizli, bekleme süresi rakamla yazıyor. Kontrol yazısı yalnız ilk odada. |
| 8 | Haritada erken, hissedilen gelişim | **Kısmen doğru** | Zaten var: oynanışı değiştiren ilk büyük yıldıza yaklaşık 200 tozla ulaşılıyor (örn. +1 atılma), 120 toza yeni silah açılıyor. Bot hep en ucuz küçük yıldızı aldığı için görünmedi. | Yapılmadı. Fiyatlar gerçek oyuncu kaydı gelmeden değiştirilmez. |
| 9 | Saldırıyı değiştiren sinerjiler | **Yanlış** | Zaten var: 12 silah evrimi (`evolutions.gd`) ve 12 gök birleşimi (`conjunctions.gd`) saldırının biçimini değiştiriyor. Çekimde bot bunlara ulaşmadığı için görünmedi. | Yapılmadı. |
| 10 | Menüler yeniden düzenlensin | **Kısmen doğru** | Kontrast zayıftı, harita başlığı daireden taşıyordu. Baştan tasarım için kanıt yok; menüler yalnız boş kayıtla görüldü. | Kilitli silah yazıları okunur oldu, başlık daireye sığdı. Baştan tasarım yapılmadı. |

### Astra'nın yanıtı

Hükümlerin tamamını kabul etti (`Fix13/work/astra_oyun/ASTRA_YANIT.md`). Bulguları etiketleyecek, bot takılmasını doğru oynayan denemesiz kusur saymayacak, "ekle" demeden önce sistem listesini isteyecek. Dövüş okunabilirliği 6,6 → 7,8 (Boğa ve Aslan kareleri). 7,4 genel puanının yeniden verilmesi gerektiğini söyledi.

Kendi bildirdiği kalan sorunlar için hüküm: **Kısmen doğru.** İri boss kahramanı örtüyor ama siluet artık yerini gösteriyor. Üst üste binen uyarılar ve ışık yoğunluğu gerçek; nasıl azaltılacağı hareketli görüntüyle karara bağlanmalı.

### Bir sonraki Astra testinde verilecekler

1. 12 bölgenin düzeltme sonrası oda ve boss kareleri.
2. Kalabalık dövüşten ardışık kare dizileri (Astra video izleyemiyorsa 0,2 sn arayla).
3. Var olan sistemlerin listesi ve evrim ile birleşimlerin etkin hâli.
4. Doğru oynayan öğretici denemesi ve adım süreleri.
5. Erken, orta ve ileri kayıttan menüler.
6. Bot kararları, ölüm nedenleri ve varsa gerçek oyuncu kaydı.

## 27 Aralık 2026, ikinci rapor (0.18, genel puan 8,0)

Rapor: `Fix13/work/astra_oyun/ASTRA_OYUN_018.md`. Düzeltmeler 0.19 ile yayımlandı (29 Aralık).

| # | Öneri | Hüküm | Neden | Yapılan |
| --- | --- | --- | --- | --- |
| 1 | Kahraman kalabalıkta kayboluyor | **Doğru** | Kova'da iri düşmanın arkasında siluet zayıf kalıyordu. | Siluet güçlendi; iri düşman kamerayla kahramanın arasına girince başında ok çıkıyor (`hero.gd`). |
| 2 | Yeteneklerde beyaz örtü | **Doğru** | Yer izi parlak bir diskti; açık zeminde bembeyaz oluyordu. | İz çember oldu (`shaders/scorch.gdshader`), ışık sütunu, halka ve Tutulma ışığı kısıldı. |
| 3 | Hasar sayısı, ad ve can çubuğu çakışıyor | **Doğru** | Sayılar adın tam üstünde açılıyordu. | Sayı hedefin yanındaki boş yere açılıyor (`hit_fx.gd`). |
| 4 | Uyarı dili kalabalık, beyaz şeritler | **Kısmen doğru** | Çift çizgi = savuştur, kesik = kaç dili zaten var. Yanlış olan şeritlerin 1,8 m yüksek opak kutuya dönüşmesiydi. | Şeritler alçak ve saydam (`hazards.gd`), açık renkler doygunlaştı, hasarsız rüzgâr okları soluk (`cues.gd`). |
| 5 | Kırmızı vurulma kenarı sert | **Doğru** | Dört düz dikdörtgendi ve arayüzü boyuyordu. | Yumuşak kenar (`shaders/hurt_edge.gdshader`), arayüzün altında, vuruşun geldiği yönde güçlü. |
| 6 | Bilgi kartı sayaçla çakışıyor | **Doğru** | İkisi aynı yükseklikteydi. | Sayaç yukarı alındı ve koyu zemin aldı; kart 21 punto düz yazı. |
| 7 | Boss duyurusu okunmuyor | **Doğru** | Zemin %62 saydamdı. | Koyu zemin, düz beyaz yönerge. |
| 8 | Menülerde süslü yazı | **Kısmen doğru** | Menülerin çoğu zaten düz yazıydı. | Silah Sunağı, Gök Kadranı ve harita açıklamaları düz ve en az 20-22 punto. |
| 9 | Küçük bilgiler | **Kısmen doğru** | Element satırı zaten 21 punto. | Lütuflar gezegen başına tek simge ve adet. |
| 10 | Emoji gibi burç simgeleri | **Doğru** | Yazı tipi renkli emojiye düşüyordu. | Almanak ve Demirci düz çizgi simge kullanıyor (`ui_style.gd`). |
| 11 | İlk odalar hedef süreyi aşıyor | **Ölçülmeden değişmez** | Kanıt yalnız bot. Astra da hasar azaltma demedi. | Yapılmadı, gerçek oyuncu kaydı bekleniyor. |
| 12 | Arenalar hep daire | **Kısmen doğru** | Doğru ama bütün saldırılar daire sınırına göre. | Yeni yol haritasına bırakıldı. |

### Astra'nın yanıtı

On iki hükme de itiraz etmedi (`Fix13/work/astra_oyun/ASTRA_YANIT_018.md`). Görsel puan **8,5** (güven %85): okunabilirlik 7,1 → 8,4; efekt 7,5 → 8,7; arayüz 6,9 → 8,3; menüler 7,6 → 8,6. Yalnız kare gördü; oyunun akışını ve dengesini ölçmedi.

Kalan üç notu: boss adı ve lütuf simgeleri açık zeminde silik (**Doğru**, arkalarına koyu şerit konuldu); parlak vuruşta ok zayıflıyor (**Kısmen doğru**, siluet ve halka yeri gösteriyor, dokunulmadı); kalabalık yakın dövüşte sayılar ile adlar hâlâ yaklaşıyor (**Doğru**, açık iş).

## 29 Aralık 2026, üçüncü rapor (0.19, genel puan 8,2)

Rapor: `Fix13/work/astra_oyun/ASTRA_OYUN_019.md`. 12 bölge, 12 boss, 12 evrim ve bütün menüler 0.19 ile baştan çekildi. Güven %79. Düzeltmeler kaynakta, henüz sürüm olarak yayımlanmadı.

| # | Öneri | Hüküm | Neden | Yapılan |
| --- | --- | --- | --- | --- |
| 1 | Siluette duruş ve silah okunmuyor | **Kısmen doğru** | Yalnız giysi siluete giriyordu. Düşmanı saydamlaştırmak siluetin kullandığı derinlik bilgisini bozar. | Silah da siluete eklendi (`hero.gd`). |
| 2 | Uyarılar üst üste biniyor | **Kısmen doğru** | Oklar "kaç" işaretinin kendisi, seyrekleştirilmez. | 3 ya da daha çok alan saldırısı beklerken geç düşecek olan soluklaşıyor (`cues.gd`). |
| 3 | Vuruşta gövde bembeyaz | **Doğru** | Tek karelik parlama, vuruştaki ağır çekimde ekranda asılı kalıyordu. | Parlama tavanı 0,24; düşmanda değerin kendisinde (`enemy.gd`), boss'ta çizimden önce (`room.gd`). |
| 4 | Ad etiketleri çakışıyor | **Doğru** | Eşik 70 pikseldi, etiket yaklaşık 200 piksel. | Gerçek etiket kutusu ölçülüyor; hasar sayısı etiketin üstüne açılmıyor (`enemy.gd`, `hit_fx.gd`). |
| 5 | Arenalar benzer | **Ertelendi** | Biliniyor. | Yeni yol haritasında. |
| 6 | Hasar sayısı parlak zeminde silik | **Doğru** (gruplama hariç, zaten var) | Koyu kontur efektlerin altında çiziliyordu. | Kontur efektlerin üstüne alındı (`hit_fx.gd`). |
| 7 | Bilgi kartı daralsın | **Yanlış** | Kart kayıt başına bir kez, 6-7 sn çıkar. Botun kaydı her çekimde sıfırlandığı için her karede göründü. | Yapılmadı. Astra eleştirisini geri çekti. |
| 8 | Menü hiyerarşisi | **Kısmen doğru** | Gök Kadranı'nda sütunlar zaten vardı. | Silah Sunağı'nda durum ve fiyat sağda ayrı sütun (`altar_ui.gd`). |
| 9 | Erken oda süreleri | **Ölçülmeden değişmez** | Kanıt yalnız bot. | Yapılmadı. |

### Astra'nın yanıtı

Düzeltmelerle genel tahmini **8,5** (güven %70; `ASTRA_YANIT_019.md`). Akrep'te beyaz bir alan kaldığını söyledi: **Doğru.** Kum Altı saldırısı tek patlama yerine üst üste üç patlama koyuyordu; aynı hata ateş halkasında da vardı. İkisi de teke indi (`scorpio_boss.gd`). Hasar zaten tek sayılıyordu. Bu son düzeltmeyi Astra görmedi.

Ekranın beyaz kalan payı, en kötü karede: Aslan odası %4,6 → %1,1; Akrep %4,9 → %1,7; Kova odasında %2'yi aşan kareler %25 → %4.

Astra için yeni önlem: tekrar eden bir ipucunu kusur saymadan önce kaydın yeni olup olmadığını sor.

Kalan: yoğun kalabalıkta iri düşman, sayılar ve efektler aynı noktada sıkışıyor; çok sayıda yeşil alan üst üste gelince sınırları zor ayrılıyor.
