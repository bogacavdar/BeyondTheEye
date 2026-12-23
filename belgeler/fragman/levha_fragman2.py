# Fragman levhası (ikinci kurgu): sahne başına iki kare
from PIL import Image, ImageDraw, ImageFont
caps=['1 · 0–5 sn · Yıldızlar yanar, on ikisi kızıla döner','2 · 5–10 · Gözlemevi, pelerindeki göze yaklaşma','3 · 10–16 · Dört bölge, hep aynı yöne koşu','4 · 16–18 · Koç iner (alçak açı)',
'5 · 18–28 · Hızlı dövüş: yakın, atılma, savuşturma, ağır vuruş, kalabalık oda','6 · 28–33 · Lütuf kartı; ateş, su, şimşek','7 · 33–42 · Boss geçidi (7 boss, 1. evre)','8 · 42–45 · Düşüş, kararma, tek yıldız',
'9 · 45–48 · Kalkış, Balık\'a atılış, vuruşta kesme','10 · 48–52 · Başlık']
# sahne başına kare çiftleri (levha2/NN.jpg): 1:00,01 2:02,03 3:04,05 4:06,07 5:08..11 (dört) 6:12,13 7:14,15 8:16,17 9:18,19 10:20,21
pairs=[[0,1],[2,3],[4,5],[6,7],[8,9,10,11],[12,13],[14,15],[16,17],[18,19],[20,21]]
W,H=440,248; pad=12; th=34
f=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21); fb=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',30)
notes=['Fragman ikinci kurgu: Fix13/Fragman/BeyondTheEye_Fragman_TR.mp4 · 51,9 sn · 1920×1080 · 60 kare/sn · H.264 yuv420p + AAC · +faststart · 24,6 MB',
'Ses: awakening, Koç kükremesi, boss müziği (125 BPM; 5–7. sahne kesmeleri vuruşa oturur), 65 oyun sesi (kılıç, vuruş, savuşturma, atılma, kükreme); müzik vuruşlarda geri çekilir',
'Ses tepesi -1,8 dBFS · hasar sayıları, düşman çubukları/etiketleri, arayüz (kartlar dışında) ve yoldaş tüy kapalı · yazılar 1,5 kat, yumuşak koyu bantla',
'Görünmeyenler: 13. burç, gizli kapı, gizli final, arınma anıları, 2. evre (bosslar 1. evrede tutuldu)']
cols=4
rows=[]
for k in range(10):
    rows.append((caps[k],pairs[k]))
# her satıra iki sahne (2+2 kare); 5. sahne tek satır (4 kare)
lay=[[0,1],[2,3],[4],[5,6],[7,8],[9]]
Wt=W*4+pad*5
Ht=80+len(lay)*(H+th+pad)+20+len(notes)*32
out=Image.new('RGB',(Wt,Ht),(14,16,22)); d=ImageDraw.Draw(out)
d.text((pad,20),'Beyond The Eye · fragman ikinci kurgu (TR) · sahne başına iki kare',font=fb,fill=(240,230,200))
y=80
for r in lay:
    x=pad
    for s in r:
        cap,ix=rows[s]
        d.text((x,y+4),cap,font=f,fill=(225,215,185))
        for i in ix:
            out.paste(Image.open('work/fragman/levha2/%02d.jpg'%i).resize((W,H)),(x,y+th)); x+=W+pad
    y+=H+th+pad
y+=10
for n in notes:
    d.text((pad,y),n,font=f,fill=(225,215,185)); y+=32
out.save('Gorseller/LEVHA-fragman.png'); print(out.size)
