# capricorn3.py: Oğlak boss'u 3. tur (yalnız yüz). Blender -b -P capricorn3.py -- <iş klasörü>
# 3. tur: burun düz boru değil. Burun köprüsünde kemik hattı, kaş kemiği, burun yastığı ve delikleri, ağız ve dudak çizgisi;
# yüze boyalı kürk dokusu (kıl yönü buruna doğru) ve ton geçişi: koyu yanaklar, açık alın akıtması, koyu burun ucu.
# Gövde, boynuz ve kuyruk 2. turla aynı (capricorn2.py).
# 1. turdaki parçalı Hunyuan gövdesi yerine metaball ile tek akan kas kütlesi: göğüs, omuz, boyun ve ön bacaklar ek yeri
# olmadan birleşir. Baş gerçek dağ keçisi anatomisiyle: uzun burun köprüsü, belirgin çene ve uzun beyaz sakal, yanlarda gözler,
# kulaklar; boynuzlar kafatasından çıkıp yukarı, geriye ve dışa kıvrılır (önden bakınca geniş hilal silüeti).
# Kürk koyu arduvaz (buz zeminden koyulukla ayrılır), sakal ve göğüs yelesi açık; boynuz soluk buzul, koyu kaya bantlı.
# Düğümler 1. turla aynı: Body, Head (> HornTip, Crystal), Tail1 > Tail2 > Tail3 > Tail4.
# Ölçü vis içi (oyunda 0.9). Ön +Y (oyunda -Z).
import bpy, sys, math, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup1')
import lib

W = Path(sys.argv[sys.argv.index('--') + 1])
lib.reset()
lib.mat('Fur', (56, 62, 72))
lib.mat('FurLight', (128, 134, 142))
lib.mat('Beard', (236, 238, 240))
lib.mat('Snow', (214, 230, 240))
lib.mat('Rock', (60, 68, 82))
lib.mat('Crystal', (40, 80, 255), glow=2)
lib.mat('Scales', (34, 128, 138))
lib.mat('ScaleDark', (18, 74, 88))
lib.mat('Belly', (200, 214, 200))
lib.mat('Fin', (150, 210, 205))
lib.mat('Hoof', (26, 26, 30))
lib.mat('Ember', (120, 255, 230), glow=4)
lib.mat('Nose', (22, 22, 26))
NAMES = list(lib.MATS)


def ell(c, sz, rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1, location=c)
    o = bpy.context.object
    o.scale = sz
    if rot is not None:
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = rot
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def cap(a, b, r1, r2=None):
    """Yuvarlak uçlu, uçlara doğru incelen kas/kemik parçası."""
    r2 = r1 if r2 is None else r2
    a, b = Vector(a), Vector(b)
    t = lib.tube('c', [a, a.lerp(b, .5), b], [r1, (r1 + r2) / 2, r2], 'Fur', 16)
    return [t, ell(a, (r1,) * 3), ell(b, (r2,) * 3)]


def fuse(name, parts, voxel, smooth=8):
    """Parçaları tek ek yersiz kütleye çevirir (voksel yeniden örgü + yumuşatma)."""
    for p in parts:
        p.data.materials.clear()
    o = lib.join(name, parts)
    m = o.modifiers.new('R', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    sm = o.modifiers.new('S', 'SMOOTH')
    sm.factor = .6
    sm.iterations = smooth
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='R')
    bpy.ops.object.modifier_apply(modifier='S')
    o.data.materials.clear()
    for mt in lib.MATS.values():
        o.data.materials.append(mt)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def shag(o, k=.05, seed=3):
    """Kürk kenarı: hafif, iri taneli bozma (silüet yumuşak çizgi olmasın)."""
    rng = np.random.default_rng(seed)
    for v in o.data.vertices:
        n = v.normal
        f = math.sin(v.co.x * 9.1 + seed) * math.sin(v.co.y * 7.3) * math.sin(v.co.z * 8.7 + 1.3)
        v.co += n * k * (f + rng.normal() * .25)


def paint(o, fn):
    for p in o.data.polygons:
        p.material_index = NAMES.index(fn(p.center, p.normal))


# ---------------- gövde: göğüs, omuz, sırt, boyun ve ön bacaklar tek kütle ----------------
LEG = [(-.44, .62), (.44, .62)]
bp = [ell((0, .45, 1.62), (.74, .66, .74)),            # göğüs
      ell((0, -.45, 1.62), (.64, .92, .62)),           # gövde
      ell((0, -1.0, 1.52), (.52, .45, .5)),            # kuyruk köküne iniş
      ell((-.42, .28, 1.98), (.42, .5, .48)), ell((.42, .28, 1.98), (.42, .5, .48)),   # omuzlar
      ell((0, .02, 2.2), (.5, .55, .38))]               # sırt tümseği
bp += cap((0, .45, 2.0), (0, .98, 2.62), .42, .34)       # boyun
for x, y in LEG:
    bp += cap((x, y - .05, 1.5), (x * 1.06, y + .05, .85), .3, .2)       # pazı
    bp += cap((x * 1.06, y + .05, .85), (x * 1.06, y + .08, .2), .16, .13)   # incik
body = fuse('Body', bp, .05)
shag(body, .02)


def body_col(c, n):
    if c.z < .3:
        return 'Hoof'
    # göğüs yelesi: önde, boyun altından göğse açık kürk
    if c.y > .7 and 1.2 < c.z < 2.4 and n.y > .45 and abs(c.x) < .38:
        return 'FurLight'
    return 'Fur'


paint(body, body_col)
# göğüs yelesi: birkaç iri tutam; toynak üstü kürk
fr = []
for x in (-.3, 0, .3):
    fr.append(lib.tube('Fr', [(x, 1.0 - abs(x) * .3, 1.75), (x * 1.1, 1.1 - abs(x) * .3, 1.35), (x * 1.15, 1.05, 1.05)], [.2, .15, .02], 'FurLight', 10))
for x, y in LEG:
    fr.append(lib.tube('Fh', [(x * 1.06, y + .08, .5), (x * 1.06, y + .1, .22)], [.17, .22], 'Fur', 12))
    fr.append(lib.tube('Hf', [(x * 1.05, y + .1, .24), (x * 1.05, y + .14, .0)], [.2, .18], 'Hoof', 12))
lib.align_mats(fr)
body = lib.join('Body', [body] + fr)

# ---------------- baş: uzun burun köprüsü, çene, sakal, yan gözler, kulaklar ----------------
HP = Vector((0, 1.0, 2.6))       # boyun eklemi (oyunda baş eğme / kaldırma)
hel = [ell((0, 1.06, 2.9), (.3, .34, .3))]                # kafatası
hel += cap((0, 1.18, 2.96), (0, 1.8, 2.72), .21, .15)       # burun köprüsü
hel += cap((0, 1.16, 2.76), (0, 1.74, 2.58), .19, .14)      # ağız
hel += cap((0, 1.1, 2.62), (0, 1.62, 2.5), .14, .1)         # çene
hel += [ell((-.2, 1.14, 2.86), (.17, .2, .16)), ell((.2, 1.14, 2.86), (.17, .2, .16))]   # elmacık
hel += cap((0, 1.2, 3.15), (0, 1.74, 2.9), .07, .045)        # burun köprüsü kemik hattı
for sd in (-1, 1):
    hel.append(ell((sd * .2, 1.13, 3.07), (.14, .1, .07)))   # kaş kemiği (gözün üstünde çıkıntı)
    hel.append(ell((sd * .075, 1.84, 2.6), (.085, .07, .07)))  # üst dudak yastıkları
    hel += cap((sd * .2, 1.26, 2.86), (sd * .1, 1.62, 2.74), .05, .03)   # burun yan çizgisi (yanakla burun arası)
hel.append(ell((0, 1.9, 2.73), (.13, .06, .1)))               # burun yastığı
hel.append(ell((0, 1.7, 2.47), (.1, .07, .05)))               # alt dudak ve çene ucu
skull = fuse('HeadMesh', hel, .02, 5)
shag(skull, .008, 5)
exec(open('D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup2/goatface.py', encoding='utf-8').read())
hp = [skull] + face_bits
# sakal: çeneden göğse uzun beyaz kama (önden ve profilden okunur) + iki yan tutam
hp.append(lib.tube('Bd', [(0, 1.52, 2.5), (0, 1.5, 2.1), (0, 1.4, 1.7)], [.2, .16, .02], 'Beard', 12, flat=.7))
for sd in (-1, 1):
    hp.append(lib.tube('Bs', [(sd * .1, 1.38, 2.52), (sd * .14, 1.34, 2.15), (sd * .12, 1.26, 1.9)], [.09, .07, .01], 'Beard', 8))
# gözler yanlarda (kırmızı değil: oyunun göz rengi m_eye)
for sd in (-1, 1):
    hp.append(lib.blob('Eye', Vector((sd * .285, 1.22, 2.93)), (.04, .075, .05), 'Ember', sub=2))
    hp.append(lib.tube('Br', [(sd * .22, 1.14, 3.0), (sd * .3, 1.3, 2.99)], [.05, .03], 'Fur', 6))   # kaş çıkıntısı
# kulaklar: yana ve hafif geriye, yaprak biçimi
for sd in (-1, 1):
    hp.append(lib.tube('Ear', [(sd * .26, 1.0, 2.98), (sd * .5, .92, 3.0), (sd * .66, .86, 2.96)], [.07, .09, .01], 'FurLight', 8, flat=.35))
lib.align_mats(hp)


# ---------------- boynuzlar: kafatasından yukarı, geriye ve dışa kıvrılan kalın hilal ----------------
def horn(sd):
    root = Vector((sd * .16, 1.0, 3.08))
    pts = [root, root + Vector((sd * .1, -.05, .35)), root + Vector((sd * .32, -.3, .62)),
           root + Vector((sd * .62, -.7, .72)), root + Vector((sd * .88, -1.1, .55)), root + Vector((sd * 1.02, -1.38, .22))]
    P = []
    for i in range(len(pts) - 1):
        for t in np.linspace(0, 1, 6, endpoint=False):
            P.append(pts[i].lerp(pts[i + 1], t))
    P.append(pts[-1])
    R = [.2 * (1 - i / len(P)) ** .7 + .025 for i in range(len(P))]
    k = int(len(P) * .58)
    base = [lib.tube('H', P[:k + 1], R[:k + 1], 'Snow', 16)]
    tip = [lib.tube('Ht', P[k:], R[k:], 'Snow', 16)]
    for i in (5, 12, 21):     # üç koyu kaya halkası (boğum): az ve iri
        d = (P[i + 1] - P[i]).normalized()
        ring = lib.tube('B', [P[i] - d * .03, P[i] + d * .05], [R[i] * 1.1, R[i] * 1.06], 'Rock', 16)
        (base if i < k else tip).append(ring)
    cr = []
    for j in range(5):
        i = k - 1 + j
        dd = (P[min(i + 2, len(P) - 1)] - P[i]).normalized()
        rnd = Vector((math.sin(j * 2.1), math.cos(j * 1.7), math.sin(j * 3.3) + .5)) * .35
        cr.append(lib.tube('Cr', [P[i], P[i] + (dd + rnd).normalized() * (.4 - .05 * j)], [R[i] * .8, .01], 'Crystal', 6, smooth=False))
    return base, tip, cr


bases, tips, crs = [], [], []
for sd in (-1, 1):
    a, t, c = horn(sd)
    bases += a; tips += t; crs += c
lib.align_mats(bases + tips + crs)
hornb = lib.join('Horns', bases)
hornt = lib.join('HornTip', tips)
crys = lib.join('Crystal', crs)
head = lib.join('Head', hp + [hornb], HP)
HS = 1.2   # oyun kamerasında baş okunsun: baş, boynuz, uç ve kristal birlikte büyür
head.data.transform(Matrix.Scale(HS, 4))
for oo in (hornt, crys):
    oo.data.transform(Matrix.Translation(HP) @ Matrix.Scale(HS, 4) @ Matrix.Translation(-HP))

# ---------------- kuyruk (1. turdaki pullu deniz kuyruğu, gövdeye oturtuldu) ----------------
rear_y = -1.0
T = [Vector((0, rear_y - .1, 1.5)), Vector((0, rear_y - .95, 1.0)), Vector((0, rear_y - 1.8, .6)),
     Vector((0, rear_y - 2.55, .72)), Vector((0, rear_y - 3.05, 1.25))]
TR = [.55, .46, .36, .27, .17]
segs = []
for i in range(4):
    A, B = T[i], T[i + 1]
    parts = [lib.tube('S', [A, A.lerp(B, .5), B + (B - A).normalized() * .12], [TR[i], (TR[i] + TR[i + 1]) / 2, TR[i + 1] * 1.05], 'Scales', 16)]
    for t in np.linspace(.1, .9, 4):
        c = A.lerp(B, t)
        r = TR[i] + (TR[i + 1] - TR[i]) * t
        d = (B - A).normalized()
        parts.append(lib.tube('R', [c - d * .05, c + d * .07], [r * 1.07, r * 1.0], 'ScaleDark', 16))
    parts.append(lib.tube('Bl', [A + Vector((0, 0, -TR[i] * .72)), B + Vector((0, 0, -TR[i + 1] * .72))], [TR[i] * .45, TR[i + 1] * .45], 'Belly', 10))
    rows = []
    for t in np.linspace(0, 1, 6):
        c = A.lerp(B, t)
        r = TR[i] + (TR[i + 1] - TR[i]) * t
        rows.append([tuple(c + Vector((0, 0, r * .9))), tuple(c + Vector((0, -.05, r * .9 + .22 * (1 - .5 * t))))])
    parts.append(lib.sheet('Df', rows, 'Fin', thick=.03))
    if i == 3:
        for sd in (-1, 1):
            pts = []
            for t in np.linspace(0, 1, 10):
                ang = math.radians(20 + 60 * t)
                pts.append([tuple(B + Vector((sd * math.cos(ang) * L2, -math.sin(ang) * .9 * L2, math.sin(ang) * L2 * .25 + .05))) for L2 in np.linspace(.05, 1.0 * (1 - .3 * abs(t - .5)), 4)])
            parts.append(lib.sheet('Fl', pts, 'Fin', thick=.04))
    lib.align_mats(parts)
    segs.append(lib.join('Tail%d' % (i + 1), parts, A))
for o in [body, head, hornt, crys] + segs:
    lib.align_mats([o])
lib.pivot(head)
for s in segs:
    lib.pivot(s)
E = [bpy.data.objects['Tail%d' % (i + 1)] for i in range(4)]
WL = [e.location.copy() for e in E]
for i in range(1, 4):
    E[i].parent = E[i - 1]
    E[i].location = WL[i] - WL[i - 1]
Hn = bpy.data.objects['Head']
for oo in (hornt, crys):
    oo.data.transform(Matrix.Translation(-Hn.location))
    oo.parent = Hn
    oo.location = (0, 0, 0)
lib.report()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'capricorn_boss.blend'))
lib.export(str(W / 'capricorn_boss.glb'))
