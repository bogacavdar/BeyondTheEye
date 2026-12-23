# Mars Kâhini üretimi

Kor Cini akışının (`../kor/PLAN.md`) Mars Kâhini uyarlaması. Komutlar aynı: `python ./run.py <aşama> <boş klasör>`.

- `sd`: `BTE_SD_I=0` ilk prompt, `1` ikinci prompt. Kullanılan girdi `kahin2.png`, `kahin0.png` içindeki sağdaki ana figürün açık gri zemine kırpılmış hâli (`art/source/MarsKahini-Konsept.png`).
- `mesh`, `model`, `texture`: `BTE_SD_I=2` ile çalıştırıldı. Çıktılar `MarsKahini.blend`, `mars_seer.glb`.
- `volume.py`: zemin ve boynuzlar kesilir, göğse inen burun voksel uzayında kısaltılır, açık etek dilim dilim doldurulur.
- `forge.py`: etek genişletilir, kıvrık koç boynuzları, göz korları ve `Orb` düğümü eklenir.
- `compare.py`: Blender'da eski (Godot'tan dışa aktarılmış) ve yeni modeli aynı kamerayla çizer.
