# kapi_levha.py <çıktı.png> <başlık|önek|yay_önek> ...: silüet kapısı levhası. Her satır: boss normal, boss silüet, Yay normal, Yay silüet.
# Kareler gerçek ekran boyunda (1920x1080 içinden 1:1 kırpma, büyütme yok); hepsi aynı kutu boyunda.
import sys, json
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
rows = [r.split('|') for r in sys.argv[2:]]
CW, CH = 520, 400
B = Image.new('RGB', (4 * CW + 50, len(rows) * (CH + 40) + 50), (20, 20, 28))
d = ImageDraw.Draw(B)
d.text((10, 10), "Silüet kapısı · oyun kamerası, gerçek ekran boyu (1080p'den 1:1) · sağda 7,5 alan Yay aynı boyda", font=F, fill=(235, 235, 245))
y = 50
for lab, pre, yay in rows:
    for i, (p, cap) in enumerate(((pre, lab), (yay, 'Yay (7,5)'))):
        bx = json.load(open(p + '.json'))['box']
        cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
        box = (int(cx - CW / 2), int(cy - CH / 2), int(cx + CW / 2), int(cy + CH / 2))
        for j, suf in enumerate(('_a', '_b')):
            B.paste(Image.open(p + suf + '.png').convert('RGB').crop(box), (10 + (2 * i + j) * (CW + 10), y))
        d.text((14 + 2 * i * (CW + 10), y + CH + 4), cap + ' · normal / silüet', font=F, fill=(255, 210, 120))
    y += CH + 40
B.save(sys.argv[1]); print(B.size)
