from PIL import Image, ImageDraw, ImageFont
caps=['1 · 0–5 sn · Yıldızlar yanar, kızıla döner','2 · 5–10 · Gözlemevi, pelerindeki göze yaklaşma','3 · 10–16 · Dört bölge, hep aynı yöne koşu','4 · 16–18 · Koç iner','5 · 18–28 · Hızlı dövüş','6 · 28–33 · Lütuf kartı, elementli saldırı','7 · 33–42 · Boss geçidi (7 boss, 1. evre)','8 · 42–45 · Düşüş, kararma','9 · 45–46,8 · Balık\'a atılış, vuruşta kesme','10 · 46,8–50,8 · Başlık']
W,H=760,428; pad=14; th=36
f=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22); fb=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',30)
notes=['Kaba kurgu: Fix13/Fragman/BeyondTheEye_Fragman_TR_kaba.mp4 · 50,8 sn · 1920×1080 · 60 kare/sn · H.264 + AAC',
'Ses: awakening (1–3), Koç kükremesi, boss müziği (5–7), tek çınlama (savuşturma sesi), ağır vuruş, boss müziğinin son notası',
'Görünmeyenler: 13. burç, gizli kapı, gizli final, arınma anıları, 2. evre (bosslar 1. evrede tutuldu)',
'Zayıf yerler: 6. sahnede element renk farkı az ve kart ekranında soluk arayüz; 8. sahnede düşüş uzaktan; 9. sahne 1,8 sn; dövüşte vuruş sesi yok']
out=Image.new('RGB',(W*2+pad*3,80+5*(H+th+pad)+20+len(notes)*34),(14,16,22)); d=ImageDraw.Draw(out)
d.text((pad,20),'Beyond The Eye · fragman kaba kurgu (TR) · sahne başına bir kare',font=fb,fill=(240,230,200))
for k in range(10):
    x=pad+(k%2)*(W+pad); y=80+(k//2)*(H+th+pad)
    d.text((x,y+4),caps[k],font=f,fill=(225,215,185))
    out.paste(Image.open('work/fragman/levha/%02d.jpg'%(k+1)).resize((W,H)),(x,y+th))
y=80+5*(H+th+pad)+10
for n in notes:
    d.text((pad,y),n,font=f,fill=(225,215,185)); y+=34
out.save('Gorseller/LEVHA-fragman.png'); print(out.size)
