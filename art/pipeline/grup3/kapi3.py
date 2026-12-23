# kapi3.py <çıktı.png> <başlık|önek|yay_önek|yüz1[,yüz2]> ...: grup 3 silüet kapısı. Her satır: boss normal, boss silüet,
# Yay normal, Yay silüet (1080p'den 1:1 kırpma) ve yüzün iri karesi (ham şekil denetimi için önden yakın çekim).
import sys, json
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
rows = [r.split('|') for r in sys.argv[2:]]
CW, CH = 520, 400
B = Image.new('RGB', (4 * CW + CH + 60, len(rows) * (CH + 40) + 50), (20, 20, 28))
d = ImageDraw.Draw(B)
d.text((10, 10), "Silüet kapısı · oyun kamerası, gerçek ekran boyu (1080p'den 1:1) · sağda 7,5 alan Yay aynı boyda · en sağda yüz (iri)", font=F, fill=(235, 235, 245))
y = 50
for lab, pre, yay, faces in rows:
    for i, (p, cap) in enumerate(((pre, lab), (yay, 'Yay (7,5)'))):
        bx = json.load(open(p + '.json'))['box']
        cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
        box = (int(cx - CW / 2), int(cy - CH / 2), int(cx + CW / 2), int(cy + CH / 2))
        for j, suf in enumerate(('_a', '_b')):
            B.paste(Image.open(p + suf + '.png').convert('RGB').crop(box), (10 + (2 * i + j) * (CW + 10), y))
        d.text((14 + 2 * i * (CW + 10), y + CH + 4), cap + ' · normal / silüet', font=F, fill=(255, 210, 120))
    fl = faces.split(',')
    w = CH // len(fl)
    for k, f in enumerate(fl):
        im = Image.open(f).convert('RGB')
        if len(fl) > 1:
            im = im.crop((im.width // 4, 0, im.width * 3 // 4, im.height))
        im = im.resize((w, CH))
        B.paste(im, (10 + 4 * (CW + 10) + k * w, y))
    d.text((14 + 4 * (CW + 10), y + CH + 4), 'yüz (önden, iri)', font=F, fill=(255, 210, 120))
    y += CH + 40
B.save(sys.argv[1]); print(B.size)
