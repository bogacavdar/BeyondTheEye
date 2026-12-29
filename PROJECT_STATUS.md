# Proje durumu

Güncellendi: 29 Aralık 2026. Yayındaki sürüm **0.20** (29 Aralık 2026). Ayrıntılı eski kayıt (Fix12 ve adım 11–20): [docs/DURUM_GECMISI.md](docs/DURUM_GECMISI.md).

## Genel

- Ana proje bu klasördeki Godot 4.7.2 projesidir. Fix13 klasöründe `.git` yok; GitHub'a gönderim ve paketleme ana oturumda yapılır.
- 0.20 yayında: https://github.com/bogacavdar/BeyondTheEye/releases/latest (Windows zip, Android APK, fragman, müzik asılları). Paketler `Fix13/windows` ve `Fix13/android` içinde de var. Depo kökü bu klasörün aynısıdır; Fix13 belgeleri depoda `belgeler/`, levhalar `Gorseller/` altındadır.
- [Yol haritası](ROADMAP.md): 11–21. adımlar tamamlandı. Sırada 22. adım, gerçek oyuncu testleri ve optimizasyon.
- Hızlı kontrol `./tools/Verify.ps1`, kapsamlı kontrol `./tools/Verify.ps1 -Full`, Windows paketi `./tools/Export-Windows.ps1`.
- Testler doğrulama profillerinde ve kayıt yuvası 3'te çalışır; oyuncunun kaydına dokunmaz. `scripts/aries_boss.gd` değişmez (sha1 `05708498…6bb98`).

## Son adımlar

- Astra 0.19 değerlendirmesi (29 Aralık): genel **8,2**; düzeltmelerle tahmini 8,5 (güven %70). Dokuz öneriden altısı uygulandı (silahlı siluet, sıradaki uyarı öne çıkıyor, vuruşta beyaz gövde yok, etiket ve sayı çakışması, sunakta fiyat sütunu), biri yanlıştı, ikisi bekliyor. Ayrıca Akrep'in Kum Altı ve ateş halkası saldırıları üst üste üç patlama yerine tek patlama koyuyor. **0.20 ile yayımlandı.** Son düzeltmeleri (Akrep patlaması) Astra görmedi. Hükümler [docs/ASTRA_DEGERLENDIRME.md](docs/ASTRA_DEGERLENDIRME.md). Test notu: `odalar.gd` içindeki `yildiz` ve `tutulma` parçaları ara sıra yanlış alarm verir (test zar atıyor / tozu erken sayıyor), yeniden çalıştır.
- Astra 0.18 değerlendirmesi (27 Aralık, düzeltmeleri 0.19 ile yayında): genel 8,0; düzeltmelerden sonra karelerde 8,5. On iki öneriden onu uygulandı, ikisi (ilk odaların süresi, daire arenalar) bekliyor. Hükümler [docs/ASTRA_DEGERLENDIRME.md](docs/ASTRA_DEGERLENDIRME.md). Testler: evrim, gizli, odalar, hikaye hata=0; dört sahne açılıyor; telefon ve tarayıcı görüntü modları bilgisayarda doğru çiziyor.
- Astra oyun değerlendirmesi (27 Aralık): genel puan 7,4. On öneri doğrulandı, hükümler ve kural [docs/ASTRA_DEGERLENDIRME.md](docs/ASTRA_DEGERLENDIRME.md). Yapılanlar: düşman arkasında kahraman silueti ve ayak halkası, vuruş parlaması tavanı, toplanan hasar sayıları, boss mekaniğinde bekleyen yardımcılar, 3. odadan sonra dar panel, öğreticide erken ipucu, `user://oda_kaydi.jsonl` oda kaydı (yalnız yerel). Dövüş okunabilirliği 6,6'dan 7,8'e çıktı (Astra, yalnız Boğa ve Aslan kareleriyle).
- Adım 19, silah evrimleri ve gök birleşimleri: 12 silah evrimi (`scripts/evolutions.gd`), 12 birleşim (`scripts/conjunctions.gd`), evrim kartı (`boon_ui.gd`), kayıt, Almanak "Gök Birleşimleri" sayfası ve üç başarım. Ortalama hasar artışı +%19 (bant +%15–25, Kara Dolunay ve Gül Oku +%15–16); yay kılıcın ~%80'i. Ölçüm tablosu `Fix13/work/s19/dps_tablo.txt`, levha `Gorseller/LEVHA-evrim.png`. Adım 18 ekleri: Dolunay zemini yumuşatıldı, boss sırasında evre başlığı bantlı ve büyük. Astra düzeltme turu (6,8): saldırı yayı içi %25 ve normal karışım, 7 altı modeller ve anlar yenilendi, Koç odası kıvılcım karesi giderildi, adlar "Derin Rüya" ve "Ters Akıntı"; önce/sonra levhası `Gorseller/LEVHA-evrim2.png`.
- Adım 21, müzik ve ses: Boğaç'ın 10 parçası `assets/music` içinde (−13,3 LUFS; kaynaklar `audio/KAYNAKLAR.txt`). Lisansı bilinmeyen `awakening.mp3` ve `akash_chamber.mp3` oyundan çıkarıldı (`Fix13/work/muzik_yedek`); yerlerinde `menu.ogg` ve `siginak.ogg`. Yönlendirme `room_base._music_path()`: boss `boss_<bölge> → boss_<element> → boss` (Balık `boss_pisces`), Adsız `boss_void`, sakin gizli odalar `gizli_oda`, iki son `son`.
- Adım 21 ses efektleri: 60 yeni ses (`scripts/sfx_gen.gd` tarifleri, `audio/*.wav`): 12 evrim, evrim kartı ve töreni, 12 birleşim, gizli odalar, altı olay, Adsız. Yalnız projenin kendi sentezi; aynı sesten en fazla 3 kopya (`Sfx.VOICE_CAP`), tepe −1,1 dBFS. Dinleme dosyası `Fix13/Ses_Ornek/BTE_yeni_sesler.wav` (zaman çizelgesiyle).
- Tarama: kullanılmayan eski zombi/neon şehir prototipi (`scenes/game.tscn` ve 13 betik) `Fix13/work/olu_kod_yedek` içine taşındı. Öğretici bağlamına yanlış konan 13 çeviri (evrim kartı, Almanak, "Gizli başarım") genel sözlüğe alındı.

## Testler (23 Aralık 2026)

- `work/s19/chk/evrim.gd` 8 kısım hata=0; `work/s18/chk/odalar.gd` ve `gizli.gd` hata=0 (`ikili` kısmı `BTE_FAKE_PAD=1` ile); `work/s20/chk/hikaye.gd` hata=0.
- `work/s21/chk/muzik.gd` hata=0 (12 boss, 12 bölge, boşluk, dinlenme, gizli odalar, iki son, eski adlar yok); `work/s21/chk/sesler.gd` hata=0 (60 ses dosyadan yükleniyor, tetikleniyor, ses sınırı tutuyor). 60 sesin hepsi testlerin oyun akışında en az bir kez çaldı.
- Duman testi (`tests/scene_smoke.tscn`): main, hub, room, tutorial "SMOKE OK"; tek uyarı room çıkışındaki ObjectDB sızıntısı (test düzeneği). `scripts/aries_boss.gd` değişmedi.

## Son puanlar (Astra, 10 üzerinden)

| Alan | Puan |
| --- | --- |
| Normal düşmanlar (oyun içi) | 8,7 |
| Savaş hissi | vuruş ve ölüm 7,8; işaretler ve pozlar 8,3 |
| Hikâye sunumu | 7,9 |
| Arenalar | 7,6 |
| Gizli final | 7,6 |
| Gizli odalar ve olaylar | 7,5 |
| Boss'lar | 7,4 |
| Silah evrimleri ve gök birleşimleri | 7,1 |

Puanlar durağan görüntülerden ve kısa çekimlerden verildi; oyunun oynanışını ölçmez. Taban 7, hedef 9.

## Açık işler

- Bu düzeltmeler telefonda ve gerçek oyuncuyla denenmedi. Siluet bilgisayarda telefon ve tarayıcı görüntü modlarında doğru çiziliyor; telefondaki hız maliyeti ölçülmedi.
- 27 Aralık testleri: evrim, hikaye, gizli, odalar hata=0 (`BTE_FAKE_PAD=1`, `--fixed-fps` OLMADAN; o seçenekle sahte hata verirler), dört sahne duman testi tamam.
- Kalan görünürlük sorunu (Astra): kalabalık yakın dövüşte hasar sayıları ile düşman adları birbirine yaklaşıyor.
- Arenaların hep daire olması: büyük iş, yeni yol haritasında konuşulacak.
- 22. adım: 0.20 ekranda, telefonda ve tarayıcıda baştan sona oynanmadı; yalnız otomatik testlerden geçti. Oyuncu geri bildirimi, kalabalık oda ve telefon performansı ölçümü bekliyor.
- 7 altı kalan evrim ve birleşimler: Işık ve Gölge 4,9; Tutku 5,1; Gül Oku 5,2; Savaş ve Sükûn 5,3; Gece Yarısı sureti 5,8; Kor Yörünge, Nişancı, Derin Rüya 5,9; Gök Gürültüsü 6,0. Rapor `Fix13/work/s19/ASTRA_ADIM19_son.md`.
- Steam: iki gizli başarımın "Hidden" işareti ve simgeleri Boğaç'ta.
- Seslerin kulakla değerlendirmesi Boğaç'ta (tını, seviye, boss uyarılarıyla karışma); sesler yalnız ölçümle denetlendi.
- Ölçümde hedefler sabit tutulduğu için Kara Dolunay'ın çekişi ve Gül Oku'nun yavaşlatması hasar tablosunda görünmez.
- `odalar` testindeki `ruzgar` ve `tutulma` kontrolleri ara sıra düşüyor (eski kodda da); test kararlılığı ayrı iş.
- Çevrim içi oyun, web ve telefon performansı bu adımlarda yeniden ölçülmedi.
