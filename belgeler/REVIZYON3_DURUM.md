**BİTTİ (20 Aralık 2026).** A ve B oyunda, testler temiz. Aşağısı yeniden başlatma sırasındaki eski durumdur.

# Revizyon 3 durumu (yeniden başlatma öncesi kayıt)

Görev: A bölümünde 4 modelin biçimi, B bölümünde 8,0–8,4 arasındaki 25 modelin Astra eleştirisine göre düzeltilmesi. Ayrıntı yan oturumdaki mesajda.
Önce görselleri: `work/rev3/Dxx-*-before.png` (29 adet, revizyon 2 sonu). Pipeline yedekleri: `Godot/art/pipeline/<ad>/*_before_rev3.py`.
Yarım yazılmış .blend veya GLB yok. Yarıda kalan render klasörleri (wraith/b4, guard/c8) hiç oluşmadı.

## Oyuna konanlar
| Model | Kaynak | Oyunda | Görsel | Test |
|---|---|---|---|---|
| D09 Gülçakıl | work/pebble/b7 | evet | evet | Gülçakıl oda testi temiz (gövde ≥0.07) |
| D20 Kumserap Avcısı | work/stalker/b13 | evet | evet | import 0, smoke, anim, leo oda temiz |
| D34 Yay Mızrakçısı | work/lancer/b20 | evet | evet | sagittarius shade oda temiz |
| D35 Yay Okçusu | work/archer/b10 | evet | evet | sagittarius caster oda temiz |
| D03 Kor Koçu | work/koc/b4 | evet | evet | TEST YOK |
| D06 Ülker Rahibesi | work/priest/b10 | evet | evet | TEST YOK |
| D08 Gültaç Golemi | work/golem/b5 | evet | evet | TEST YOK |

**Açık sorun:** A testinde `models13` "Assertion failed" verdi (satır görülmedi). Büyük olasılıkla D09 (boy sınırı .85) ya da D20/D34/D35 boyut kontrolü. Önce satırı bul:
```
cd "D:/Oyunlarım/Beyond The Eye/Fix13/Godot"; G="$USERPROFILE/Downloads/Godot_v4.7.2-stable_win64.exe/Godot_v4.7.2-stable_win64_console.exe"; timeout 300 "$G" --headless --path . --quit-after 240 res://tests/models13.tscn 2>&1 | grep -E "MODELS|SCRIPT ERROR|models13.gd"
```

## Hazır, render edilmedi (kod düzenlemeleri pipeline'da yapıldı)
- B grup 1 kalan: D10 Aynayüz, D13 Aynakalkan Muhafız
- B grup 2: D14, D15, D17, D19, D22
- B grup 3: D23, D25, D26, D29, D30
- B grup 4: D32, D33, D36, D37, D39
- B grup 5: D40, D42, D44, D46, D48

Metal haritası (yeni): `shaders/ember_obsidian.gdshader` içinde `metal_map` (varsayılan 0, kimseyi değiştirmez). Paketler metalize edildi: muhafiz, arsivci, hakem, golemkarsi, sahin, testi.
Oyundaki `metal_map=1` satırları yeniden başlatma için geri alındı (modeller henüz yeni dokuyla kurulmadı). İlgili model kurulduktan sonra aç:
```
cd "D:/Oyunlarım/Beyond The Eye/Fix13/Godot"; /c/Users/bogac/AppData/Local/Programs/Python/Python312/python.exe ../work/tools/gamemetal.py mirror_guard porcelain_archivist jade_arbiter counterweight_golem hunter_hawk urn_bearer
```
(Yalnız o grubun modellerini ver; models13'te bunlar için ek kontrol yok.)

## Devam (bash, RAM ≥ 5 GB bekler, 8188'e iş göndermez)
1. Grup 1 kalanı: `rev3_g1.txt` içinden D03, D06, D08 satırlarını sil ya da yalnız son iki satırla yeni liste yap:
```
cd "D:/Oyunlarım/Beyond The Eye/Fix13/work/tools"; tail -2 rev3_g1.txt > rev3_g1b.txt; bash rev3b.sh rev3_g1b.txt
```
2. Grup 1 testleri (yalnız biri aynı anda):
```
cd "D:/Oyunlarım/Beyond The Eye/Fix13/Godot"; bash ../work/tools/tests.sh leo leaper pounce 20; bash ../work/tools/rooms.sh "aries leaper ramcharge 1;taurus caster claw 5;taurus brute smash 5;gemini shade claw 10;gemini brute smash 10"
```
3. Sonra sırayla `bash rev3b.sh rev3_g2.txt` … `rev3_g5.txt`; her grup sonrası testler. Oda parametreleri:
   - g2: "cancer shade claw 15;cancer caster claw 15;cancer brute smash,bubbles 15;leo caster sunbeam 20;virgo shade claw,reap 25"
   - g3: "virgo caster seals 25;virgo brute smash,quake 25;libra shade claw,rend 30;libra brute smash,quake 30;scorpio shade claw,rend 35"
   - g4: "scorpio leaper claw,pounce 35;scorpio brute smash,grab 35;sagittarius leaper claw,burrow 40;sagittarius brute smash,ballista 40;capricorn caster icespikes 45"
   - g5: "capricorn leaper ramcharge 45;aquarius shade claw,blink 50;aquarius leaper claw,urn 50;pisces shade claw,ramcharge 55;pisces leaper claw,bubbles 55"
4. Bitince levhalar: `python work/tools/board_rev3a.py`, `board_rev3b.py`, `board.py` (Fix13 kökünden). A levhası (3a) henüz üretilmedi.
5. Durum: PROJECT_STATUS.md ve DUSMAN_SIRASI.md'ye revizyon 3 satırı; notlar ana oturuma (A bitince, B tamamı bitince).
