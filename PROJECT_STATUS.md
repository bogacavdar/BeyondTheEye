# Proje durumu

Güncellendi: 23 Aralık 2026. Ayrıntılı eski kayıt (Fix12 ve adım 11–20): [docs/DURUM_GECMISI.md](docs/DURUM_GECMISI.md).

## Genel

- Ana proje bu klasördeki Godot 4.7.2 projesidir. Fix13 klasöründe `.git` yok; GitHub'a gönderim ve paketleme ana oturumda yapılır.
- [Yol haritası](ROADMAP.md): 11–21. adımlar tamamlandı. Sırada 22. adım, gerçek oyuncu testleri ve optimizasyon.
- Hızlı kontrol `./tools/Verify.ps1`, kapsamlı kontrol `./tools/Verify.ps1 -Full`, Windows paketi `./tools/Export-Windows.ps1`.
- Testler doğrulama profillerinde ve kayıt yuvası 3'te çalışır; oyuncunun kaydına dokunmaz. `scripts/aries_boss.gd` değişmez (sha1 `05708498…6bb98`).

## Son adımlar

- Adım 19, silah evrimleri ve gök birleşimleri: 12 silah evrimi (`scripts/evolutions.gd`), 12 birleşim (`scripts/conjunctions.gd`), evrim kartı (`boon_ui.gd`), kayıt, Almanak "Gök Birleşimleri" sayfası ve üç başarım. Ortalama hasar artışı +%19 (bant +%15–25, Kara Dolunay ve Gül Oku +%15–16); yay kılıcın ~%80'i. Ölçüm tablosu `Fix13/work/s19/dps_tablo.txt`, levha `Gorseller/LEVHA-evrim.png`. Adım 18 ekleri: Dolunay zemini yumuşatıldı, boss sırasında evre başlığı bantlı ve büyük. Astra düzeltme turu (6,8): saldırı yayı içi %25 ve normal karışım, 7 altı modeller ve anlar yenilendi, Koç odası kıvılcım karesi giderildi, adlar "Derin Rüya" ve "Ters Akıntı"; önce/sonra levhası `Gorseller/LEVHA-evrim2.png`.
- Adım 21, müzik ve ses: Boğaç'ın 10 parçası `assets/music` içinde (−13,3 LUFS; kaynaklar `audio/KAYNAKLAR.txt`). Lisansı bilinmeyen `awakening.mp3` ve `akash_chamber.mp3` oyundan çıkarıldı (`Fix13/work/muzik_yedek`); yerlerinde `menu.ogg` ve `siginak.ogg`. Yönlendirme `room_base._music_path()`: boss `boss_<bölge> → boss_<element> → boss` (Balık `boss_pisces`), Adsız `boss_void`, sakin gizli odalar `gizli_oda`, iki son `son`.
- Adım 21 ses efektleri: 60 yeni ses (`scripts/sfx_gen.gd` tarifleri, `audio/*.wav`): 12 evrim, evrim kartı ve töreni, 12 birleşim, gizli odalar, altı olay, Adsız. Yalnız projenin kendi sentezi; aynı sesten en fazla 3 kopya (`Sfx.VOICE_CAP`), tepe −1,1 dBFS. Dinleme dosyası `Fix13/Ses_Ornek/BTE_yeni_sesler.wav` (zaman çizelgesiyle).
- Tarama: kullanılmayan eski zombi/neon şehir prototipi (`scenes/game.tscn` ve 13 betik) `Fix13/work/olu_kod_yedek` içine taşındı. Öğretici bağlamına yanlış konan 13 çeviri (evrim kartı, Almanak, "Gizli başarım") genel sözlüğe alındı.

## Testler (23 Aralık 2026)

- `work/s19/chk/evrim.gd` 8 kısım hata=0; `work/s18/chk/odalar.gd` ve `gizli.gd` hata=0 (`ikili` kısmı `BTE_FAKE_PAD=1` ile); `work/s20/chk/hikaye.gd` hata=0.
- `work/s21/chk/muzik.gd` hata=0 (12 boss, 12 bölge, boşluk, dinlenme, gizli odalar, iki son, eski adlar yok); `work/s21/chk/sesler.gd` hata=0 (60 ses dosyadan yükleniyor, tetikleniyor, ses sınırı tutuyor). 60 sesin hepsi testlerin oyun akışında en az bir kez çaldı.
- Duman testi (`tests/scene_smoke.tscn`): main, hub, room, tutorial "SMOKE OK"; tek uyarı room çıkışındaki ObjectDB sızıntısı (test düzeneği). `scripts/aries_boss.gd` değişmedi.

## Açık işler

- Seslerin kulakla değerlendirmesi Boğaç'ta (tını, seviye, boss uyarılarıyla karışma); sesler yalnız ölçümle denetlendi.
- Sürüm etiketi: ana menü `v0.5 · early prototype`, Android ön ayarı `0.6`/kod 1 yazıyor; paketleme sırasında güncellenmeli.
- Ölçümde hedefler sabit tutulduğu için Kara Dolunay'ın çekişi ve Gül Oku'nun yavaşlatması hasar tablosunda görünmez.
- `odalar` testindeki `ruzgar` ve `tutulma` kontrolleri ara sıra düşüyor (eski kodda da); test kararlılığı ayrı iş.
- Çevrim içi oyun, web ve telefon performansı bu adımlarda yeniden ölçülmedi.
