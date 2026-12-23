# Fragman yazıları: oyunun yazı tipi (Cinzel), tek satır, Türkçe büyük harf, telefonda okunur boy (kaba kurgunun ~1,5 katı),
# arkasında yumuşak koyu bant. Saydam PNG 1920x1080. 10. sahne başlık kartı (siyah zemin).
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
G = 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/'
O = 'D:/Oyunlarım/Beyond The Eye/Fix13/work/fragman/yazi/'
os.makedirs(O, exist_ok=True)
FONT = G + 'assets/fonts/Cinzel.ttf'
GOLD = (240, 210, 145)
SIZE = 88          # kaba kurguda 58
MAXW = 1780
# anahtar: (yazı, dikey konum oranı, yatay: 'c' orta / 'l' sol)
T = {
    'y1': ('Gökyüzü on iki yarayla kanıyor.', 0.10, 'c'),   # takımyıldızın üstünde, boş gök
    'y2': ('Uyan, yolcu.', 0.13, 'l'),                        # sol üstte, pelerinin dışında
    'y4': ('Geri çekilmeyi bilmem.', 0.86, 'c'),
    'y6': ('Gezegenler seninle.', 0.10, 'c'),                 # kartların üstünde
    'y7': ('On iki burç.', 0.86, 'c'),
    'y8': ('Her düşüş seni geri getirir.', 0.60, 'c'),        # karartmada, yıldızın altında
}


def tr_upper(s):
    return s.replace('i', 'İ').replace('ı', 'I').upper()


def line(key, text, y, align):
    text = tr_upper(text)
    size = SIZE
    while True:
        f = ImageFont.truetype(FONT, size)
        w = ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f)
        if w <= MAXW or size <= 50:
            break
        size -= 2
    asc, desc = f.getmetrics()
    th = asc + desc
    x = (1920 - w) / 2 if align == 'c' else 120
    yy = int(1080 * y - th / 2)
    im = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0))
    # yumuşak bant: yazının arkasında, kenarları bulanık
    band = Image.new('L', (1920, 1080), 0)
    bx0 = x - 110 if align == 'c' else 0
    bx1 = x + w + 110
    ImageDraw.Draw(band).rounded_rectangle((bx0, yy - 26, bx1, yy + th + 22), radius=40, fill=150)
    band = band.filter(ImageFilter.GaussianBlur(34))
    dark = Image.new('RGBA', (1920, 1080), (4, 4, 10, 255))
    dark.putalpha(band)
    im = Image.alpha_composite(im, dark)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x, yy + 4), text, font=f, fill=(0, 0, 0, 230))
    sh = sh.filter(ImageFilter.GaussianBlur(5))
    im = Image.alpha_composite(im, sh)
    ImageDraw.Draw(im).text((x, yy), text, font=f, fill=GOLD + (255,))
    im.save(O + key + '.png')
    return size


for k, (t, y, al) in T.items():
    print(k, line(k, t, y, al))

# 8. sahnenin karartmasında kalan tek yıldız (oyunun dört köşeli yıldız biçimi)
st = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0))
cx, cy = 960, 470
glow = Image.new('L', (1920, 1080), 0)
ImageDraw.Draw(glow).ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=120)
glow = glow.filter(ImageFilter.GaussianBlur(30))
g = Image.new('RGBA', st.size, (255, 236, 190, 255))
g.putalpha(glow)
st = Image.alpha_composite(st, g)
d = ImageDraw.Draw(st)
L, s = 54, 9
d.polygon([(cx, cy - L), (cx + s, cy - s), (cx + L, cy), (cx + s, cy + s), (cx, cy + L), (cx - s, cy + s), (cx - L, cy), (cx - s, cy - s)], fill=(255, 246, 220, 255))
st.save(O + 'yildiz.png')

# başlık kartı: tam siyah zeminde göz amblemi ve ad
card = Image.new('RGB', (1920, 1080), (0, 0, 0))
em = Image.open(G + 'assets/ui/amblem.png').convert('RGBA')
sc = 560 / max(em.size)
em = em.resize((int(em.size[0] * sc), int(em.size[1] * sc)), Image.LANCZOS)
glow = em.copy().filter(ImageFilter.GaussianBlur(28))
glow.putalpha(glow.getchannel('A').point(lambda v: int(v * 0.5)))
cx0, cy0 = (1920 - em.size[0]) // 2, 300 - em.size[1] // 2 + 10
card.paste(glow, (cx0, cy0), glow)
em2 = em.copy()
em2.putalpha(em.getchannel('A').point(lambda v: int(v * 0.45)))
card.paste(em2, (cx0, cy0), em2)
f = ImageFont.truetype(FONT, 132)
d = ImageDraw.Draw(card)
t = 'BEYOND THE EYE'
w = d.textlength(t, font=f)
d.text(((1920 - w) / 2, 640), t, font=f, fill=GOLD)
card.save(O + 'baslik.png')
print('ok')
