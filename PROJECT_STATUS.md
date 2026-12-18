# Proje durumu

- Ana proje bu klasördeki Godot 4.7.2 projesidir. Yerel dal `develop`.
- Fix12. Yolcu modeli ve çalışma sırasında hesaplanan hareketler güncellendi.
- Kaynak model `art/source/Yolcu.blend`, Godot modeli `assets/models3d/yolcu.glb`. Godot, art klasörünü içe aktarmaz.
- Fix12 sırasında Windows açılışı, gözlemevi, eğitim, odalar, yerel iki oyuncu ve hareket testleri yapıldı.
- Çevrim içi oyun, web ve mobil Fix12 kapsamında doğrulanmadı.
- Hızlı kontrol için `./tools/Verify.ps1`, belirli sahne için `./tools/Verify.ps1 -Scene res://scenes/hub.tscn` çalıştır.
- Kapsamlı kontrol `./tools/Verify.ps1 -Full`. Windows paketi `./tools/Export-Windows.ps1` ile hazırlanır.
- [Yol haritası](ROADMAP.md) • 13. adım tamamlandı. Sırada 14. adım, 12 boss modelinin geliştirilmesi var.
- Fix13. Normal düşmanların mevcut gövdelerine scripts/zodiac_mantle.gd üzerinden bölge ve role uygun 3D parçalar eklendi. tests/models13.tscn ile 48 görünüm ve room.tscn açılışı doğrulandı. Tüm saldırı animasyonları tek tek denenmedi.
- Fix13 web yayını için önceki main kaydı backup/pre-fix13-81b5d49 dalında korundu. Masaüstü ve Android paketleri ayrı sürümlerdir.
- 13. adım pilotu • Koç bölgesindeki Kor Cini için yerel ComfyUI SDXL ve Hunyuan3D ile üretilen model Blender’da düzenlendi. Kaynak art/source/KorCini.blend. Oyun modeli assets/models3d/ember_imp.glb. İki omuz hareketli, gövde tek parça. tests/impcheck.tscn karşılaştırması, 48 model ve oda açılışı geçti. Kalabalık oda performansı ölçülmedi. Diğer düşmanlara yayma kararı bekliyor.
- Kor Cini kaplaması • Blender ve GLB içinde üç adet 1024 × 1024 doku var. shaders/ember_obsidian.gdshader lavı saldırı sırasında kısar. impcheck ve savaş sahnesi testleri geçti. Kalabalık oda, mobil ve web performansı ölçülmedi.
- Model devri • art/pipeline/kor/PLAN.md üretim ve kontrol adımlarını, GOREV.md önerilen Mars Kâhini görevini içerir. Kor Cini ham OBJ dosyasından aynı GLB yeniden üretildi. Yeni düşman üzerinde çalışılmadı.
