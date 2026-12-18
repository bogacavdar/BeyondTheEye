# Kor Cini üretim planı

Amaç, bir normal düşmanı konseptten oynanabilir Godot modeline dönüştürmek. İlk örnek Koç bölgesindeki Kor Cini (`aries / shade`). Kaynak sürüm `a131c13`. İşlem yerelde yapılır. Bu çalışma 13. adımın pilotudur. 14. adım boss modellerine ayrılmıştır.

## En az maliyetli başlangıcı seç

| İhtiyaç | Nereden başla |
| --- | --- |
| Mevcut Kor Cini'ni kullanmak | Projede hazır GLB ve Blender kaynağı var. Üretimi atla. |
| Aynı sonucu doğrulamak | Paketteki ham `kor.obj` ile aşağıdaki `replay` komutunu çalıştır. |
| Sadece doku değiştirmek | İlk model `imp_first.blend` ile `texture` aşamasını kullan. |
| Başka düşman yapmak | Yeni bir klasörde betikleri uyarlayarak tek konseptle başla. |

## Kor Cini'ni tekrar üret

ZIP'i aç. PowerShell'de açılan paket klasöründe çalış. Ana projedeki betikler `art/pipeline/kor` altındadır. Girdi klasörünü ZIP'ten al. Yerel test ortamı Python 3.12, NumPy, SciPy ve Blender 5.3.1 kullanıyor. Blender farklı konumdaysa `BTE_BLENDER` ortam değişkenine exe yolunu ver.

```powershell
$d = Join-Path $env:TEMP ("kor-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $d | Out-Null
Copy-Item ./girdi/kor.obj $d
python ./run.py replay $d
Get-FileHash (Join-Path $d 'ember_imp.glb')
```

Beklenen son satır `GLB OK`. Aynı bilgisayardaki testte üretilen GLB ile oyun dosyasının SHA-256 özeti birebir eşleşti.

```text
FCC932E8AA28DD3504D8B1BAC7A297CDA3C7725BA546635C99920500732B3725
```

Çıktılar `KorCini.blend` ve `ember_imp.glb`. Ara dosyalar ve günlükler aynı geçici klasörde kalır. Farklı Blender sürümlerinde dosya özeti değişebilir. Mevcut çıktıları korumak için yeni denemede boş klasör seç. Betikler oyuna otomatik kopyalama yapmaz.

## Üretim sırası

Sıfırdan üretimde her komut aynı boş çalışma klasöründe önceki aşamanın çıktısını kullanır. Yukarıdaki örnekteki gibi yeni bir `$d` oluştur, bu sefer OBJ kopyalama. Komutları tek tek çalıştır. `replay` son iki komutu birlikte yürütür.

| Komut | Yapılan iş | Geçiş kontrolü |
| --- | --- | --- |
| `python ./run.py sd $d` | ComfyUI düğümleriyle SDXL, 768×896, 22 adım, seed 13037. Prompt `pilot.py` içinde. | `kor0.png` tek karakter, tam boy, eller ve ayaklar görünür. |
| `python ./run.py mesh $d` | Hunyuan3D v2, 22 adım, seed 1344, 144 çözünürlük. | `kor.obj` içinde baş, eller ve ayaklar seçiliyor. |
| `python ./run.py model $d` | `volume.py` zemini temizler, gövdeyi ve kolları ayırır. `forge.py` Blender'da yüzeyi düzeltir, üçgenleri azaltır ve detay ekler. | `imp_first.blend` içinde omuz merkezlerini ve kol dönüşünü kontrol et. |
| `python ./run.py texture $d` | `obsidian.py` UV açar. `lava.py` yüzey, ışıma ve pürüzlülük verisi üretir. `packimp.py` üç adet 1024² dokuyu modele gömer. | `Torso`, `ArmL`, `ArmR` düğümleri ile `Obsidian`, `Ember`, `Talons` malzemeleri doğrulanır. |

İlk iki aşama ComfyUI Desktop'ın yerel Python ortamını kullanır. Varsayılan ana dizin `%USERPROFILE%/AppData/Local/Comfy-Desktop`. `BTE_COMFY_ROOT` bu dizini, `BTE_COMFY_HOME` ise .venv içeren ComfyUI klasörünü değiştirir. Betik `purpleLightPixelArt` kurulumuna ve paylaşılan checkpoints altındaki `sd_xl_base_1.0.safetensors` ile `hunyuan3d-dit-v2_fp16.safetensors` dosyalarına göre hazırlandı. Model ağırlıkları pakete dahil değil. RTX 4060 8 GB üzerinde SDXL ve Hunyuan3D aynı anda çalışınca bellek yetmedi. İlk işlem kapandıktan sonra ikinciye geç.

## Yeni düşmana uyarlama

1. Önce hedefi seç. Önerilen ilk deneme Koç bölgesindeki Mars Kâhini (`aries / caster`, `_build_seer`). Yalnız hedefin yapım ve saldırı kodlarını incele. Kâhinin boynuzlu maskesi, uzun cüppesi ve ateş küresi uzaktan ayırt edilebilmeli.
2. Betikleri ayrı klasöre kopyala. `pilot.py` içindeki promptu değiştir. İlk görsel uygunsa ikinciyi üretme. Uygun konsept zaten varsa onu `kor0.png` adıyla geçici klasöre koyarak mesh aşamasından başla.
3. **Koordinatlar Kor Cini'ne özeldir.** `volume.py` içindeki zemin kesimi, ölçek, kol sınırları ve parça sayısını yeni OBJ'ye göre belirle. `forge.py` içindeki omuzlar, gözler, boynuzlar ve pençeler elle yerleştirildi. Yeni anatomiye uymayan parçaları çıkar. Dört ayaklı ve kanatlı modeller farklı bağlantılar gerektirir.
4. `lava.py` içindeki malzeme ve bölge maskelerini düzenle. Işımayı karakterin temasına uyarla. Düğüm ve malzeme isimleri değişirse `obsidian.py`, `packimp.py` ve `run.py` doğrulamasını birlikte güncelle. Yeni dosya adları kullan. Kor Cini'nin üzerine yazma.
5. Ana projede düzenlenebilir modeli `art/source`, GLB'yi `assets/models3d` altına koy. Godot içe aktarımında çıkan dokuları, .import ve .uid dosyalarını kontrol et. `scripts/enemy.gd` içinde yalnız hedef bölge ve rolü bağla. `_build_ember_imp` örneğindeki kol bağlantılarını ve düşmana özel malzeme kullanımını incele. Hasar, süre, çarpışma ve yapay zekâyı koru.
6. `shaders/ember_obsidian.gdshader` gövdede lavı saldırı sırasında kısar, darbe ve yanma geri bildirimini korur. Yeni malzemede savunma uyarısını kapatma. Godot çiziminde göz ve pençe renklerini kontrol et.

## Teslim kontrolü

- `tests/impcheck.gd` örneğini yeni hedefe uyarla. Aynı ışık ve kamera altında eski ve yeni hâli önden, oyun açısından ve saldırı sırasında karşılaştır. Ayaklar zeminde, kollar gövdeye bağlı, uyarı renkleri okunur olmalı.
- `tests/models13.gd` içinde yeni modele özel doğrulama ekle. Diğer modellerin kontrollerini koru. Godot 4.7.2 ile `--headless --import`, ardından `--headless --quit-after 240 res://tests/models13.tscn` çalıştır. `MODELS OK 48` mesajını ara. Görsel testi grafik modunda çalıştır. Oyuncunun kayıtlarını korumak için ayrı test profili kullan.
- Proje kökünde `./tools/Verify.ps1 -Scene res://scenes/room.tscn` çalıştır. Sahnenin açılması kalabalık oda performansını kanıtlamaz. Bu ölçüm, mobil ve web kontrolü açık iş olarak kalıyor.
- Yalnız ilgili dosyaları yerel Git'e kaydet. PROJECT_STATUS.md dosyasını güncelle. ROADMAP.md içindeki 11–22 sırasını koru. Kısa rapor ve bir karşılaştırma görseli yeterli. Kullanıcı istemedikçe toplu üretim veya yayın yapma.
