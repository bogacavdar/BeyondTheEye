# Düşman modeli akışı: kalıcı dersler

Sıra ve durum `../../../DUSMAN_SIRASI.md` dosyasında. Her düşman bitince PROJECT_STATUS.md'ye bir satır eklenir.

## Akış (bir düşman)
1. En yakın bitmiş düşmanın klasörünü kopyala: `art/pipeline/<yeni>/`. Dosya adlarını sed ile değiştir (ad, glb adı, pack betiği).
   - `pilot.py`: istem (`pos=cond('…')`), olumsuz istem ve tohum (`common_ksampler(model,<tohum>+i*<adım>`).
   - `run.py`: `range(1)` hacim; düğüm kontrolü `{ArmL,ArmR,Torso}`.
2. Eski modeli dışa aktar: `godot --headless -s ../work/pebble/export_old.gd -- <mutlak out.glb> <kind> <zone>`.
3. SDXL: `BTE_SD_I=<i> python run.py sd s<i>` (taze klasör). 4 deneme, `sheet.png` ile bak, birini seç.
4. Hunyuan: taze klasöre `<ad><i>.png` kopyala, `BTE_SD_I=<i> python run.py mesh m<i>`. Çıktı `<ad>.obj`.
5. Dilim analizi (y adımlarıyla x/z aralıkları), sonra `volume.py` ile kes; `forge.py` ile parçaları kur.
   - S/FL/ZC: `conv(v)`: X=x*S, Y=(z-ZC)*S, Z=(y+FL)*S. Ayak tabanı oyunda 0'a gelsin: FL = -y_min.
6. `run.py replay b<n>` (taze klasör, `<ad>.obj` içine kopyalanır), `compare.py -- ../<eski>.glb <yeni>.glb cmp`, `zoom.png` ile bak.
7. Oyuna bağla: `legacy_<eski>` değişkeni, `_build_<yeni>()`, `modeled` koşuluna rol ekle, models13 kontrolü.
8. Testler: import iki kez (ikincisi 0 hata), models13 `MODELS OK 48`, room `SMOKE OK`, animcheck, bölge oda testi (`work/<x>/*_room.gd`).
9. `Gorseller/Dxx-<Ad>-front|angle|back.png` (Segoe UI 28, renk 255,203,136, y=670, x=360/920). Durum satırı, sıra satırı.

## Kaynak
- Ağır adımdan önce boş RAM ve GPU ≥ 5 GB. Yoksa `run_in_background` ile 60 sn'lik bekleme döngüsü, döngü SD/mesh'i kendisi başlatır.
- Paylaşılan ComfyUI (8188, pid 22092) ve Gözün Ötesi işlerine dokunma. Hiçbir işlemi kapatma.
- Godot yalnız `--headless`. Pencere açma. Git yok.

## Tuzaklar
- `run.py mesh` girdi adı `<ad><i>.png` olmalı (`<ad>.png` değil).
- Join yaparken etkin nesne dönüşsüz bir boru olsun (`kids[0]`); döndürülmüş blob etkin olursa kol ters döner.
- Blender Python'da scipy yok; numpy ile bulanıklaştır.
- `BVHTree.FromObject` nesne yerel uzayında; kola uygularken kaydırma ver.
- Hunyuan'daki ince uzantılar (dokunaç, parmak, pençe, tüy) voksele dönünce kopuk ve sivri kalır: hacimden kes, borularla yeniden kur.
- Malzeme sınırları tırtıklı kalırsa komşu yüz çoğunluğuyla 3–4 tur düzelt.
- Derin Hunyuan kıvrımları koyu çizgi yapar: SMOOTH faktör .6, 16 tur.
- `_animate` içindeki kol açıları (örn. `pulse` için `arm_rx = 2.6*e`) uzuv olmayan kolları (dokunaç vb.) savurur; gerekirse modele özel ölçek (Ay Denizanası: `arm_k`).
- Yere girme: oda testinde `body_low` ve kol/pençe alt noktası ≥ ~-0.1 olmalı; gerekirse `py = maxf(py, 0) + k*|lean|`.
- Uyarı rengi kuralı: saldıran uzuv m_claw (Talons) olsun; gövdede yalnız m_eye (Ember) ışısın. models13 lit sayımı: m_eye 1, m_claw 10.
- Kimlik parçası oyun kamerasından (yukarıdan, açılı) görünmeli: tepeye veya öne koy.

## Yardımcı betikler (`work/tools/`)
- `sd4.sh <pipeline> <work> <ad>`: bekle + 4 SDXL + `sheet.png` (arka planda çalıştır).
- `meshlook.sh <pipeline> <work> <ad> <i>`: bekle + Hunyuan + dilim analizi + `look/all.png` (arka planda).
- `replay.sh <pipeline> <work> <ad> <m> <b> <glb>`: replay + karşılaştırma + `cmp/zoom.png`.
- `tests.sh <zone> <kind> <saldırılar,> <ilk oda>`: tüm Godot testleri. Oda testinde `spawn:` satırı yerden doğuş animasyonu, yok say.

## Çalışma kuralı (Boğaç: "hepsi bitene kadar durma")
- Tur biterken arkada uyandıracak bir iş (üretim ya da bekleme döngüsü) mutlaka çalışsın; yoksa turu bitirme, sıradaki adıma geç.
- Ana oturuma yalnız bölge sonlarında tek satır ve en sonda (49 + levha) yaz.
- Çalışma klasörü adını seçmeden önce `work/<ad>` var mı bak (work/priest eski Rahibe klasörüydü).

## Kalite çıtası (ana oturum geri bildirimi, D19 sonrası)
- Her düşmanda sor: "Mars Kâhini v3 yanında durabilir mi?" Hayırsa sıradakine geçmeden düzelt.
- Bölge paleti tam uygulanmalı: kumaş gri/lekeli kalmasın; kenarlar şeritli, dikey kıvrımlı, lekesiz.
- Baş/maske asil ve sert olsun; yuvarlak "oyuncak" baş olmasın.
- Hale, yele uçları gibi kimlik parçaları gerçekten ışısın (Ember ya da lava glow). Sönük bronz olmasın.
- El ve eldiven yenden çıksın, kopuk top gibi durmasın.
- D17 kabuğu (boyalı kubbe) ve D18 yelesi (ışımıyor) son turda düzeltilecek.
- Ölçü Mars Kâhini v3 (Gorseller/MarsKahini-angle.png): koyu zemin üstünde bölge renginde ışıyan damar/desen (lava.py glow), zengin yüzey. Düz tek renk yüzey yetmez: her düşmanda bölge renginde ışıyan bir desen (çatlak, filigran, damar) ver.

- Karşılaştırma render'ı AgX kullanır: doygun altın krem gibi görünür. Rengi `work/tools/unlit.py` ile ışıksız kontrol et. Gölge mi doku mu ayırt etmek için `work/tools/plain.py` kullan (KEEP=1 dokuyu korur, CY kamera yönü).
- Hunyuan cüppesindeki derin oluklar yandan ışıkta kara leke yapar: SMOOTH, ardından VOXEL REMESH (.014), ardından SMOOTH ×30 uygula. Açık kumaşa .16 öz ışık ver.
- Eski modelde oyuncuya bilgi veren her renk ya da ışık değişimi yeni modelde de görünmeli: öfke, iyileşme, kalkan, zayıflık. Gerekirse `ember_obsidian.gdshader` içine parametre ekle; `burn` öfke, `heal` ile `heal_col` iyileşme içindir. Yeni modeli bağlamadan önce düşmanın `_tick_*` fonksiyonlarında `m_body`, `m_cloth` ve `m_eye` değişimlerini ara. Görünürlük (`vis.visible`) ve ayrı düğümle eklenen ipuçları, örneğin taç, modelden bağımsızdır.
- Bölge yüzeyi: aynı ışıyan çatlak ağını (crack + seam) her bölgede kullanma. Bölgeler birbirine benziyor. Her bölgenin kendi malzemesi olsun ve ışıma o malzemenin diliyle verilsin:
  - Yay: deri, tüy, bronz (dikiş, perçin, tüy telleri).
  - Oğlak: buz ve kar (yarı saydam mavi buz, kar örtüsü, kırağı).
  - Kova: cam, su, elektrik (cam parlaklığı, su dalgası, şimşek damarı).
  - Balık: pul ve sedef (üst üste pullar, sedef yanardönerliği).
- Siluet: en belirgin özellik (kıskaç, yay, boynuz) oyun kamerasından ilk bakışta okunmalı. Kıskaç iki ayrık çene olarak açık durmalı; top ve dil gibi görünmemeli.
- Ders: SDXL "centaur" istemine dört denemede de atlı süvari ya da ayakta savaşçı verdi. Melez gövdeler (kentaur, deniz kızı) için ya hazır bir melez konsept bul ya da baştan tek gövdeli tasarım seç; iki Hunyuan ağını birleştirmek küçük ve okunmaz sonuç verdi.
- Görsel kontrol: her karşılaştırma görselinde "Mars Kâhini v3 yanına koysam utanır mıyım?" diye sor. Malzeme bölgesini y/x eşikleriyle boyamak yırtık kâğıt gibi lekeler bırakıyor; plakaları procedural, düzgün kenarlı parçalar olarak kur. Silah gövdeden uzun ve ince olmalı, baş omuzdan ayrık okunmalı.
- Hunyuan kabuk gövde: kanat ya da kol kesimi kesitteki halkayı açarsa binary_fill_holes dolduramaz, erozyon gövdeyi yok eder. Önce tüm ağı doldur, kesimi vokselde yap; düz kesim kutu bırakır, elips sınırla kes.
- SDXL istemlerinde "hermit" kelimesi buz/deniz paletiyle yengeç üretir; insansı keşiş için "bipedal goat-man shaman" gibi gövdeyi açıkça yaz, negatife crab/shell ekle.
- replay.sh karşılaştırması `../<ad>_old.glb` arar; ad eski düşmanın akışından geldiyse (koc) eski modeli o adla da kopyala.
- Yeni düşmanın work klasörü adını seçmeden önce `ls work/` ile bak: D39 için `work/hermit` seçildi ama orası D17 Sarmalkabuk klasörüydü (m1 ve look üzerine yazıldı; D17 m2 kullanıyordu, sağlam). Ad çakışırsa farklı ad (icehermit) kullan.

- Kova camı (D43+): cam maskesi Rock dokusunun alfasında 0.5 (0 değil; içe aktarmada renk bozulabilir). Shader `glass=1` ile açılır. Cam kısımda taban ışıma (Magma) 0 olmalı, yoksa karşılaştırmada camı soluk kil gibi gösterir. Şimşekleri rastgele noise ile değil, belirlenimli zikzakla çiz (noise çağrı sırası değişince desen kayboluyor).

- Kopyalanan forge.py içinde eski düşmandan kalan parça olabilir (D43/D44te okçunun göz bloğu fazladan göz çifti yaptı). Kopyadan sonra `grep -n "Eye" forge.py` ile yalnız bu düşmanın gözleri mi bak.

- Hunyuan basit bir hayvanı (balık) çapraz ve zemine yapışık verirse, onunla uğraşma: gövdeyi volume.py içinde analitik şekil olarak kur (D46). Tül yüzgeçleri yassı levha yap, gölgelemeyi düz bırak, yoksa uçları kararıyor.

- Bir Kova düşmanını sonradan cama çevirirken üç parça birlikte değişmeli: lava.py glassm (alfa 0.5), compare.py cam bloğu (bilge/compare.py 33-56) ve oyunda _obsidian.set_shader_parameter("glass", 1.0). Işık verecek şimşek parçası, cam parçayla aynı k değerini paylaşmasın (D42 kanatlar k3 olduğu için k0 yapıldı).

- Revizyon 1 (Astra < 8): çoğu kusur tek parçanın fazla küçük ya da yanlış yerde olmasıydı. Önce tek değişkeni büyüt/taşı, sonra deseni değiştir. Kimlik parçası (diken, sorguç, yelpaze) en az iki kat büyütülünce okunuyor; %25-35 kat yetmeyebilir.
- Kamera açılı görünüşü önden-soldan bakar: başın yanına taşınan bir parça (küre) model +x tarafındaysa yine yüzün önüne düşer. Yüzü açmak için parçayı -x tarafına ve biraz geriye al (D43).
- Cam sistemi (glass + glass_col) Kova dışında da çalışır; denendi ama Revizyon 1'de istenmediği için geri alındı (D20).
- Revizyonda yalnız istenen maddeyi uygula: ek not (kendi gözlemin) ayrı onay ister. Kapsam dışı değişiklik geri alınmak zorunda kalabilir.
- Ölçü değişince (yatay basma, büyük burun) oda testinde gövde 0'ın altına iner; aynı turda kaldırma satırı ekle.
