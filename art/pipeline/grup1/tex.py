# tex.py <kesik.png> <çıktı.png> [hue derece] [void]: yansıtma dokusu. Saydam alan kenar renkleriyle doldurulur
# (oyunda kenarlarda siyah kalmasın). hue: tonu çevirir (mor balıktan turkuaz). void: 2. evre yıldızlı boşluk.
import sys
import numpy as np
from PIL import Image, ImageFilter


def bleed(im):
    a = np.asarray(im).astype(float) / 255
    rgb, al = a[..., :3], (a[..., 3:] > .5).astype(float)
    out = rgb * al
    have = al.copy()
    for r in (2, 4, 8, 16, 32, 64, 128):
        def blur(x):
            return np.stack([np.asarray(Image.fromarray((x[..., i] * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255
                             for i in range(x.shape[2])], 2)
        num = blur(np.concatenate([rgb * al, al], 2))
        c = num[..., :3] / np.maximum(num[..., 3:], 1e-4)
        fill = (have < .5) & (num[..., 3:] > .02)
        out = np.where(fill, c, out)
        have = np.maximum(have, fill.astype(float))
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype('uint8'))


def hue(im, deg):
    h = np.asarray(im.convert('HSV')).copy()
    h[..., 0] = ((h[..., 0].astype(int) + int(deg / 360 * 255)) % 256).astype('uint8')
    return Image.fromarray(h, 'HSV').convert('RGB')


def void(im, seed=3):
    """Pullar yıldızlı boşluğa döner: renk tonu korunur ama koyulaşır; parlak yıldızlar ve ince takımyıldız tozu."""
    a = np.asarray(im).astype(float) / 255
    lum = a.mean(2, keepdims=True)
    tint = a / np.maximum(a.max(2, keepdims=True), .05)
    d = tint * (.10 + .22 * lum) + np.array([.02, .02, .07])
    rng = np.random.default_rng(seed)
    h, w = d.shape[:2]
    st = np.zeros((h, w))
    for _ in range(int(h * w / 900)):
        y, x = rng.integers(0, h), rng.integers(0, w)
        st[y, x] = rng.uniform(.5, 1.0)
    st = np.asarray(Image.fromarray((st * 255).astype('uint8')).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255
    st = np.clip(st * 2.2, 0, 1)[..., None]
    d = d * (1 - st) + st * np.array([.95, .95, 1.0])
    return Image.fromarray((np.clip(d, 0, 1) * 255).astype('uint8'))


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    im = bleed(Image.open(src).convert('RGBA'))
    if len(sys.argv) > 3 and float(sys.argv[3]):
        im = hue(im, float(sys.argv[3]))
    if 'void' in sys.argv[4:]:
        im = void(im)
    s = 1024 / max(im.size)
    im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS).save(dst)
    print('tex', dst, im.size)
