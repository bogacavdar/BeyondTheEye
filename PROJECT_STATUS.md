# Proje durumu

Güncellendi: 1 Ocak 2027. Yayındaki sürüm **0.23** (1 Ocak 2027). Biten adımlar: [docs/DURUM_GECMISI.md](docs/DURUM_GECMISI.md), yalnız arama için.

## Genel

- Godot 4.7.2. 0.23: https://github.com/bogacavdar/BeyondTheEye/releases/latest (Windows zip, Android APK, fragman, müzik asılları). Paketler `Fix13/windows` ve `Fix13/android` içinde de var. Depo kökü bu klasörün aynısıdır; Fix13 belgeleri depoda `belgeler/`, levhalar `Gorseller/` altındadır.
- **Yön: dövüş ve vuruş hissi.** Sıra [docs/DOVUS_PLANI.md](docs/DOVUS_PLANI.md): 1. adım (kusursuz kaçış) 0.21 ile, 2., 3. ve 4. adım (denge kırma, bitirici, yüklenen ağır) 0.22 ile yayında; 5. adım (düşman ritmi) 0.23 ile yayında. Planın bütün adımları bitti.
- [Yol haritası](ROADMAP.md): 11–21. adımlar tamamlandı, 22. adım (gerçek oyuncu testleri ve optimizasyon) kaldı.
- Kontrol: hızlı `./tools/Verify.ps1`, kapsamlı `./tools/Verify.ps1 -Full`, Windows paketi `./tools/Export-Windows.ps1`.
- Testler doğrulama profillerinde ve kayıt yuvası 3'te çalışır; oyuncunun kaydına dokunmaz. `scripts/aries_boss.gd` değişmez (sha1 `05708498…6bb98`).

## Test notları

- `evrim`, `hikaye`, `gizli`, `odalar`: `BTE_FAKE_PAD=1` ile, `--fixed-fps` OLMADAN (o seçenekle sahte hata verirler).
- `odalar.gd` içindeki `tutulma` ve `ruzgar` ara sıra yanlış alarm verir, yeniden çalıştır.
- Hasar ölçümünde hedefler sabit: Kara Dolunay'ın çekişi ve Gül Oku'nun yavaşlatması tabloda görünmez.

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

- Telefonda, tarayıcıda ve gerçek oyuncu eliyle baştan sona oynanmadı; hız ve kalabalık oda performansı ölçülmedi (22. adım).
- Kalabalık yakın dövüşte hasar sayıları ile düşman adları birbirine yaklaşıyor.
- 7 altı evrim ve birleşimler: Işık ve Gölge 4,9; Tutku 5,1; Gül Oku 5,2; Savaş ve Sükûn 5,3; Gece Yarısı sureti 5,8; Kor Yörünge, Nişancı, Derin Rüya 5,9; Gök Gürültüsü 6,0. Rapor `Fix13/work/s19/ASTRA_ADIM19_son.md`.
- Bekleyen büyük işler: arenaların hep daire olması, ilk odaların süresi.
- Boğaç'ta: iki gizli başarımın Steam "Hidden" işareti ve simgesi; seslerin kulakla değerlendirilmesi.
