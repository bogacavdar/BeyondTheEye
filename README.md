# Beyond The Eye · Gözün Ötesi

Astroloji temalı, Hades tarzı bir aksiyon roguelite. Godot 4.7.2 ile yapılıyor (Steam / PC hedefli).

**Windows için indir (kurulum yok):** https://github.com/bogacavdar/BeyondTheEye/releases/latest/download/BeyondTheEye-Windows.zip

**Android için indir (APK):** https://github.com/bogacavdar/BeyondTheEye/releases/latest/download/BeyondTheEye.apk
(Telefonda APK'yı aç; "bilinmeyen kaynaklardan yükleme" iznini ver.)

**Fragman:** https://github.com/bogacavdar/BeyondTheEye/releases/latest/download/BeyondTheEye_Fragman_TR.mp4

Güncel sürüm: **0.24 test sürümü** (2 Ocak 2027).

## Windows’ta başlangıç

**Kolay yol:** [BeyondTheEye-Kurulum.exe](https://github.com/bogacavdar/BeyondTheEye/releases/latest/download/BeyondTheEye-Kurulum.exe) dosyasını indir, aç, **Kur** düğmesine bas. Masaüstüne simge gelir; simgeye her bastığında yeni sürüm varsa kendiliğinden iner ve en yeni sürüm açılır.

**Kurmadan oynamak için:** ZIP dosyasını bir klasöre çıkar ve **BeyondTheEye-Fix13-0.24.exe** dosyasını aç. Kurulum gerekmez. Windows "bilinmeyen yayıncı" uyarısı verirse Ek bilgi > Yine de çalıştır seçeneğini kullan.

**Altın uyarı gördüğünde** darbe gelmeden hemen önce Shift ile savuştur. **Kızıl uyarıda** Boşluk ile atıl; darbe inmeden tam önce atılırsan **kusursuz kaçış** olur: zaman yavaşlar, atılma hakkın döner, sonraki saldırın güçlenir. **Ağır saldırıyı basılı tut**, silah bembeyaz parladığı an bırak: iki kat vurur. İri bir düşman **dengesini kaybedip diz çökünce** yanındayken ağır saldırıya bas: **bitirici** hamle gelir. Bazı düşmanlar altın ve kızıl vuruşları **peş peşe dizer**: altını savuşturursan dizi kesilir, sonuna kadar dayanırsan düşman soluksuz ve açık kalır. Koşmaya devam etmek için hareket ederken Boşluk tuşunu basılı tut.

## Klavye ve fare

| Eylem | Tuş veya düğme |
|---|---|
| Hareket | W, A, S, D veya yön tuşları |
| Nişan | Fareyi hedefe yönelt |
| Normal saldırı | Sol tık |
| Ağır saldırı | Sağ tık, orta tık veya F (basılı tutup parlayınca bırak: yüklü vuruş) |
| Savuşturma (Parry) | Shift veya farenin iki yan düğmesinden biri |
| Atılma | Boşluk |
| Koşma | Hareket ederken Boşluk tuşunu basılı tut |
| 1., 2. ve 3. yetenek | Sırasıyla Q, E ve R |
| Etkileşim | E veya F |
| Duraklatma | Esc veya P |
| Müziği kapatıp açma | M |
| Tam ekran ile pencere arasında geçiş | Alt + Enter |

**E ve F ne zaman değişir?** Kapının veya Gözlemevi’ndeki bir istasyonun yanında etkileşim istemi göründüğünde E ve F etkileşim için kullanılır. İkinci yeteneği kullanmak için istem kaybolana kadar uzaklaş. Yakındayken ağır saldırı için sağ tık kullan.

Eğitimi atlamak istersen Esc ile duraklatma menüsünü aç ve eğitimi atlama seçeneğini seç.

## Oyun kumandası

| Eylem | Xbox | PlayStation |
|---|---|---|
| Hareket | Sol çubuk veya yön düğmeleri | Sol çubuk veya yön düğmeleri |
| Nişan | Sağ çubuk | Sağ çubuk |
| Normal saldırı ve etkileşim | X | Kare |
| Ağır saldırı | Y | Üçgen |
| Savuşturma | B | Daire |
| Atılma | A | Çarpı |
| Koşma | LT veya sol çubuğa basılı tut | L2 veya L3’ü basılı tut |
| 1., 2. ve 3. yetenek | LB, RB, RT | L1, R1, R2 |
| Duraklatma | Menü / Start | Options |

Yetenek düğmesine kısa basıp bıraktığında oyun yakındaki hedefi seçer. Kendin nişan almak için düğmeyi basılı tut, sağ çubukla hedefi belirle ve düğmeyi bırak. Oyun içindeki kumanda ipuçları Xbox düğme adlarını kullanır.

## Yolculuk

Gözlemevi’nde silahını dene, Doğum Haritası’nı ve Gök Kadranı’nı incele. Yolculuğa başlamak için Kapı’ya yaklaş ve etkileşim düğmesine bas.

Her bölge beş odadan oluşur. Beşinci odada o burcun koruyucusuyla karşılaşırsın.

| Oda | Burç | Oda | Burç |
|---|---|---|---|
| 1–5 | Koç | 31–35 | Terazi |
| 6–10 | Boğa | 36–40 | Akrep |
| 11–15 | İkizler | 41–45 | Yay |
| 16–20 | Yengeç | 46–50 | Oğlak |
| 21–25 | Aslan | 51–55 | Kova |
| 26–30 | Başak | 56–60 | Balık |

Balık’ı yendikten sonra Gözlemevi’ne dönebilir veya yeni döngüye geçebilirsin.

## Geliştirme
Projeyi Godot 4.7.2 ile açın (`project.godot`). Ana sahne: `scenes/main.tscn`.
`main` dalına her gönderimde GitHub Actions oyunu Web için derleyip GitHub Pages'e yayınlar.

Ses ve müzik kaynakları, lisansları: `audio/KAYNAKLAR.txt`.

| Klasör | İçerik |
|---|---|
| `docs/` | Tasarım, hikâye ve metin belgeleri |
| `belgeler/` | Boss, arena, düşman ve müzik dökümleri |
| `Gorseller/` | Karakter, boss, arena ve silah görüntüleri |


## Geliştirme

Güncel durum ve açık işler için [PROJECT_STATUS.md](PROJECT_STATUS.md) dosyasını kullan. Çalışma düzeni [AGENTS.md](AGENTS.md) içinde yer alır.

- Hızlı kontrol `./tools/Verify.ps1`
- Sahne kontrolü `./tools/Verify.ps1 -Scene res://scenes/hub.tscn`
- Kapsamlı kontrol `./tools/Verify.ps1 -Full`
- Windows paketi `./tools/Export-Windows.ps1`

Godot bulunamazsa `GODOT_BIN` ortam değişkenini ayarla veya `-Godot` parametresini kullan. Test günlükleri `.godot/verification` altında tutulur.
