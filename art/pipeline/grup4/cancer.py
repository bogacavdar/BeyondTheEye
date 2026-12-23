# cancer.py: Yengeç (Gelgitin Anası) yeni model. Blender -b -P cancer.py -- <iş klasörü> [nobake]
# Önü sert turkuaz-sedef zırh (Shell, pişmiş doku): katmanlı kabuk halkaları, ön kenarda diken sırası, alın dişleri.
# Arkası yumuşak ve açık renkli (Soft): kabuğun arkasından taşan boğumlu karın; zayıf nokta bakınca anlaşılır.
# Sırtta dolunay gibi katmanlı Ay incisi (Pearl, ay lekeli doku) ve sedef yuvası; incide ince çatlak çizgileri (Crack, 2. evrede
# gelgit ışığıyla yanar), yuvanın içi (Core). Dokulu iri kıskaçlar (keel, yumru, dişli parmaklar; uçlar Claw), eklemli dört çift bacak,
# göz sapları (Eye) ve ağız (Mouth, ağız plakaları).
# Düğümler: Body, Head (göz sapları, ağız; köken 0), ArmL / ArmR (omuzdan döner), Pearl (inci merkezinde; büyür).
# Eksen: Blender +Y ön (oyunda -Z), Z yukarı; ölçü metre (oyunda vis 1).
import bpy, sys, math, random
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup4')
import akit
from akit import lib, hyb, seg, loft, section, gem, mark, tone

a = sys.argv[sys.argv.index('--') + 1:]
W = Path(a[0])
NOBAKE = 'nobake' in a
lib.reset()
lib.mat('Shell', (60, 170, 170))
lib.mat('Soft', (236, 204, 190))
lib.mat('Claw', (236, 228, 210))
lib.mat('Pearl', (220, 226, 240))
lib.mat('Crack', (190, 205, 225))
lib.mat('Core', (60, 160, 200), glow=.5)
lib.mat('Eye', (60, 220, 240), glow=2)
lib.mat('Mouth', (70, 25, 30))
for m in lib.MATS.values():
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .3
random.seed(11)


def nacre(c, n):
    """Turkuaz sedef: koyu turkuaz zemin, pembe-altın yanardöner lekeler, sırtta açık, oyuklarda koyu."""
    g = hyb.noise3(c, 5.0, 5)
    s = hyb.noise3(c, 11.0, 9)
    up = max(0.0, n.z)
    base = Vector((34, 132, 136)) * (.82 + .3 * up)
    irid = Vector((205, 165, 195)) if s > .45 else (Vector((215, 195, 130)) if s < -.55 else None)
    col = base.lerp(irid, .18) if irid is not None else base
    col = col * (1 + .07 * g)
    return tuple(col)


def soft(c, n):
    g = hyb.noise3(c, 4, 3)
    return (238 + 8 * g, 206 + 10 * g, 192 + 10 * g)


def ivory(c, n):
    g = hyb.noise3(c, 6, 1)
    return (232 + 10 * g, 222 + 10 * g, 200 + 10 * g)


def moon(c, n):
    """Ay incisi: sedef beyaz-mavi, ay denizleri (koyu lekeler) ve katman halkaları."""
    d = (c - PC)
    dn = d.normalized() * 2.0
    m1 = hyb.noise3(dn, 1.3, 2) + .5 * hyb.noise3(dn, 3.0, 8)
    v = Vector((226, 230, 242))
    if m1 > .2:      # ay denizi: mavi-gri koyu leke
        v = Vector((122, 132, 168))
    elif m1 > .05:
        v = Vector((178, 188, 214))
    for cc in CRATERS:   # krater halkaları
        q = (d.normalized() - cc[0]).length
        if abs(q - cc[1]) < .025:
            v = v * .82
        elif q < cc[1]:
            v = v * .94
    return tuple(v)


def flat(rgb):
    return lambda c, n: rgb


parts = []


def add(o, node, fn=nacre, sharp=34):
    akit.sharp(o, sharp)
    tone(o, fn)
    mark(o, node)
    parts.append(o)
    return o


# ---------------- kabuk (carapace): geniş, yassı, önde sert ----------------
ys = [-1.05, -.85, -.5, -.05, .45, .9, 1.2, 1.38]
ws = [.9, 1.25, 1.48, 1.56, 1.52, 1.3, .95, .55]
hs = [.32, .45, .56, .6, .56, .46, .34, .2]
zs = [1.42, 1.45, 1.5, 1.52, 1.5, 1.46, 1.42, 1.38]
car = loft('Car', [(0, y, z) for y, z in zip(ys, zs)], [section(40, w, h, 3.4, .45, 5, .035, math.pi / 2) for w, h in zip(ws, hs)], 'Shell')
add(car, 'Body')
# katmanlı kabuk: iç içe kabarık halkalar (dolunay katmanları gibi), ön yarıda belirgin
for li, (k, lift) in enumerate(((.92, .0), (.72, .03), (.5, .05))):
    rows = []
    for t in [i / 28 for i in range(29)]:
        a_ = math.pi * (.05 + .9 * t)
        x = math.cos(a_) * 1.5 * k
        y = .1 + math.sin(a_) * 1.15 * k
        rows.append((x, y, 3.0))
    rp = akit.onsurf(car, rows, (0, .1, .8), .0)
    add(lib.tube('Lay', rp, [.05 - .01 * li] * len(rp), 'Shell', 8), 'Body')
# ön-yan kenar dikenleri (her yanda 7), alın dişleri
for sd in (-1, 1):
    for j in range(7):
        a_ = math.radians(15 + 11 * j)
        base = Vector((sd * math.cos(a_) * 1.5, .15 + math.sin(a_) * 1.1, 1.52))
        bp = akit.onsurf(car, [base + Vector((sd * 0.5, .3, 0))], (0, .1, 1.5), .0)[0]
        add(akit.thorn('Ms', bp, (sd * math.cos(a_), math.sin(a_) * .8, .35), .42 - .025 * j, .1, 'Shell'), 'Body')
for j in (-1.5, -.5, .5, 1.5):
    add(akit.thorn('Ro', (j * .11, 1.36, 1.52), (j * .15, 1, .1), .22, .06, 'Shell'), 'Body')
# granül yumrular (ön yarı, sırtta)
gp = []
for i in range(90):
    x = random.uniform(-1.3, 1.3); y = random.uniform(-.2, 1.2)
    if (x / 1.45) ** 2 + ((y - .1) / 1.15) ** 2 < .85:
        gp.append((x, y, 3))
for q in akit.onsurf(car, gp, (0, .1, .8), -.005):
    add(lib.blob('Gr', q, (.05, .05, .035), 'Shell', sub=1), 'Body', sharp=60)

# ---------------- yumuşak arka (karın): açık renkli, boğumlu; zayıf nokta ----------------
for k in range(4):
    y0 = -.85 - .22 * k
    add(seg('Ab', (0, y0, 1.32 - .07 * k), (0, y0 - .3, 1.26 - .07 * k), 1.0 - .15 * k, .92 - .15 * k, 'Soft', h_ratio=.42,
            rows=7, neck=.88, bulge=1.02, p=2.6, n=28), 'Body', soft, sharp=50)
add(seg('Ven', (0, 1.2, 1.15), (0, -1.0, 1.15), 1.3, 1.1, 'Soft', h_ratio=.22, rows=9, neck=.9, bulge=1.0, p=3.0, n=32), 'Body', soft)

# ---------------- Ay incisi ve sedef yuvası ----------------
PC = Vector((0, -.35, 2.45))
PR = .62
CRATERS = []
for i in range(9):
    u = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-.2, 1))).normalized()
    CRATERS.append((u, random.uniform(.08, .2)))
# katmanlı inci: yedi sedef katmanı; her katmanın alt kenarı dudak gibi taşar (keskin basamak), üstü küre eğrisini izler
prow, psec = [], []
L_ = 7
for li in range(L_):
    z0 = -1 + 2 * li / L_
    z1 = -1 + 2 * (li + 1) / L_
    steps = [(z0, 1.04), (z0 + .025, 1.04), (z0 + .06, 1.0)] + [(z0 + .06 + (z1 - .001 - z0 - .06) * q, 1.0) for q in (.25, .5, .75, 1.0)]
    for k_, (zz, lip) in enumerate(steps):
        zc = max(-.995, min(.995, zz))
        rr = math.sqrt(max(1e-4, 1 - zc * zc)) * PR * lip
        prow.append(PC + Vector((0, 0, zc * PR * .97)))
        psec.append([(rr * math.cos(2 * math.pi * i / 48), rr * math.sin(2 * math.pi * i / 48)) for i in range(48)])
pearl = loft('Pearl', prow, psec, 'Pearl', hint=(1, 0, 0), upref=None)
add(pearl, 'Pearl', moon, sharp=30)
# katman kabukları: incinin altını saran yarım ay yaprakları (sedef yuva)
for j in range(8):
    ang = 2 * math.pi * (j + .5) / 8
    dvec = Vector((math.cos(ang), math.sin(ang), 0))
    b0 = PC + dvec * PR * .5 + Vector((0, 0, -PR * .85))
    tip = PC + dvec * PR * 1.06 + Vector((0, 0, PR * .05))
    add(seg('Cr', b0, tip, .34, .1, 'Shell', h_ratio=.3, rows=9, neck=.9, bulge=1.1, upref=tuple(dvec), bend=tuple(dvec * .12)), 'Body')
    add(akit.thorn('Ct', tip, dvec * .4 + Vector((0, 0, 1)), .14, .04, 'Claw'), 'Body', ivory)
add(seg('Cup', PC + Vector((0, 0, -PR * 1.05)), PC + Vector((0, 0, -PR * .62)), .58, .5, 'Core', h_ratio=1, rows=5, neck=.95,
        hint=(1, 0, 0), upref=(0, 1, 0)), 'Body', flat((60, 160, 200)))
# çatlaklar: incinin üstünde zikzak çizgiler (ince; 1. evrede inci rengi)
for c in range(5):
    ang = random.uniform(0, 2 * math.pi)
    pts = []
    th = .1
    for s_ in range(7):
        th += .16 + random.uniform(-.03, .03)
        ang += random.uniform(-.4, .4)
        pts.append(PC + Vector((math.cos(ang) * math.sin(th), math.sin(ang) * math.sin(th), math.cos(th))) * PR * 1.6)
    cp = akit.onsurf(pearl, pts, PC, -.004)
    add(lib.tube('Ck', cp, [.008, .014, .018, .016, .012, .01, .004], 'Crack', 5, smooth=False), 'Pearl', flat((190, 205, 225)))

# ---------------- göz sapları ve ağız (Head, köken 0) ----------------
for sd in (-1, 1):
    b = Vector((sd * .3, 1.3, 1.62))
    m_ = Vector((sd * .36, 1.45, 1.98))
    t_ = Vector((sd * .42, 1.5, 2.28))
    add(seg('St', b, m_, .09, .08, 'Shell', h_ratio=1, rows=7, keels=4, keel_amp=.12, p=3), 'Head')
    add(seg('St2', m_, t_, .08, .065, 'Shell', h_ratio=1, rows=7, keels=4, keel_amp=.12, p=3), 'Head')
    add(lib.tube('Sj', [m_ - (m_ - b).normalized() * .03, m_ + (t_ - m_).normalized() * .03], [.07, .07], 'Soft', 10), 'Head', soft)
    eye = lib.blob('Eye', t_ + Vector((0, .04, .1)), (.11, .12, .13), 'Eye', sub=2)
    add(eye, 'Head', flat((60, 220, 240)), sharp=20)
    add(lib.tube('Lid', [t_ + Vector((sd * .1, -.05, .05)), t_ + Vector((0, .04, .2)), t_ + Vector((-sd * .1, -.05, .05))],
                 [.03, .04, .03], 'Shell', 8), 'Head')
# ağız: koyu yarık ve iki kat ağız plakası (maksilliped), kenarında küçük kıllar
add(seg('Mo', (0, 1.3, 1.2), (0, 1.47, 1.2), .36, .3, 'Mouth', h_ratio=.5, rows=5, neck=.9), 'Head', flat((70, 25, 30)))
for sd in (-1, 1):
    # ağız plakaları: yarığın iki yanında öne bakan geniş, kenarlı kapaklar
    add(seg('Mx', (sd * .17, 1.44, 1.3), (sd * .17, 1.5, 1.08), .2, .16, 'Shell', h_ratio=.3, rows=7, neck=.92, bulge=1.0, p=4,
            keels=2, keel_amp=.08, hint=(1, 0, 0), upref=(0, 1, 0)), 'Head')
    for j in range(5):   # plaka kenarında kısa fildişi kıllar
        q = Vector((sd * (.03 + .06 * j), 1.53, 1.08))
        add(lib.tube('Mh', [q, q + Vector((0, .02, -.08))], [.014, .003], 'Claw', 4), 'Head', ivory)

# ---------------- kıskaçlar: ArmL / ArmR ----------------
PIV = {}
for sd in (-1, 1):
    nm = 'ArmL' if sd < 0 else 'ArmR'
    P = Vector((sd * 1.2, 1.0, 1.5))
    PIV[nm] = P
    E = Vector((sd * 1.85, 1.6, 1.75))
    C = Vector((sd * 1.75, 2.15, 1.7))
    H0 = C
    H1 = Vector((sd * 1.35, 3.0, 1.62))
    add(seg('Me', P, E, .28, .25, 'Shell', h_ratio=.8, keels=5, keel_amp=.16, p=4, neck=.82, bulge=1.0, n=24), nm)
    add(seg('Ca', E, C, .27, .3, 'Shell', h_ratio=.85, keels=6, keel_amp=.16, p=3.6, neck=.8, bulge=1.05, n=24), nm)
    for J in (E, C):
        add(lib.tube('Cj', [J - Vector((0, .05, 0)), J + Vector((0, .05, 0))], [.2, .2], 'Soft', 12), nm, soft)
    hand = add(seg('Pr', H0, H1, .5, .5, 'Shell', h_ratio=.72, keels=8, keel_amp=.09, p=3.4, neck=.7, bulge=1.08, rows=12, n=36), nm)
    # elin yumruları (dokulu) ve üst kenar dikenleri
    hp = []
    for i in range(40):
        t = random.uniform(.15, .85); ang = random.uniform(-.2, math.pi + .2)
        q = H0.lerp(H1, t)
        hp.append(q + Vector((math.cos(ang) * 1.2, 0, math.sin(ang) * 1.2)))
    for q in akit.onsurf(hand, hp, H0.lerp(H1, .5), -.006):
        add(lib.blob('Hb', q, (.045, .045, .035), 'Shell', sub=1), nm, sharp=60)
    for t in (.25, .5, .75):
        q = H0.lerp(H1, t) + Vector((0, 0, .42))
        add(akit.thorn('Ht', q, (sd * .2, .4, 1), .2, .06, 'Shell'), nm)
    # sabit parmak (alt-dış) ve oynar parmak (üst), dişli; uçlar fildişi
    FB = H1 + Vector((sd * .12, -.05, -.12))
    FT = FB + Vector((-sd * .2, .95, -.05))
    DB = H1 + Vector((-sd * .02, -.1, .16))
    DT = DB + Vector((-sd * .25, .9, -.12))
    add(seg('Fx', FB, FT, .3, .07, 'Shell', h_ratio=.75, rows=11, neck=.95, bend=(sd * .1, 0, -.04), keels=4, keel_amp=.1, p=3.4), nm)
    add(seg('Dc', DB, DT, .27, .06, 'Shell', h_ratio=.75, rows=11, neck=.95, bend=(sd * .08, 0, .1), keels=4, keel_amp=.1, p=3.4), nm)
    for tip, base in ((FT, FB), (DT, DB)):
        d = (tip - base).normalized()
        add(lib.tube('Tip', [tip - d * .22, tip + d * .06], [.055, .006], 'Claw', 8), nm, ivory)
    for k in range(6):
        t = .15 + .12 * k
        pf = FB.lerp(FT, t) + Vector((sd * .1, 0, -.04)) * math.sin(math.pi * t)
        pd = DB.lerp(DT, t) + Vector((sd * .08, 0, .1)) * math.sin(math.pi * t)
        mid = (pf + pd) / 2
        add(lib.tube('Th', [pf, pf.lerp(mid, .55)], [.055 - .005 * k, .006], 'Claw', 5, smooth=False), nm, ivory)
        add(lib.tube('Th', [pd, pd.lerp(mid, .55)], [.05 - .005 * k, .006], 'Claw', 5, smooth=False), nm, ivory)

# ---------------- bacaklar: dört çift, eklemli ----------------
LEGS = [(.55, (.45, .7, .8)), (.1, (.15, .25, .3)), (-.35, (-.15, -.3, -.35)), (-.8, (-.45, -.75, -.9))]
for sd in (-1, 1):
    for y, (d1, d2, d3) in LEGS:
        A = Vector((sd * 1.25, y, 1.28))
        K = Vector((sd * 2.2, y + d1, 1.95))
        M = Vector((sd * 2.7, y + (d1 + d2) / 2, 1.3))
        Q = Vector((sd * 2.95, y + d2, .62))
        F = Vector((sd * 3.05, y + d3, .02))
        for (u0, u1, w0, w1) in ((A, K, .2, .17), (K, M, .17, .15), (M, Q, .15, .12)):
            add(seg('Lg', u0, u1, w0, w1, 'Shell', h_ratio=.62, keels=4, keel_amp=.16, p=4.2, neck=.84, bulge=1.0, hint=(0, 1, 0)), 'Body')
            dd = (u1 - u0).normalized()
            for t in (.3, .65):
                add(akit.thorn('Lt', u0.lerp(u1, t) + Vector((0, 0, w0 * .5)), dd * .3 + Vector((0, 0, 1)), w0 * 1.3, w0 * .3, 'Shell'), 'Body')
        add(seg('Dy', Q, F, .1, .03, 'Claw', h_ratio=.8, neck=.9, hint=(0, 1, 0)), 'Body', ivory)
        for J, nx in ((K, M), (M, Q), (Q, F)):
            d = (nx - J).normalized()
            add(lib.tube('Lj', [J - d * .05, J + d * .05], [.12, .12], 'Soft', 12), 'Body', soft)

# ---------------- pişirme ve bölme ----------------
if not NOBAKE:
    allm = akit.bake_all(parts, str(W / 'cancer_tex.png'), ['Shell', 'Soft', 'Claw', 'Pearl'])
else:
    lib.align_mats(parts)
    allm = lib.join('All', parts)
nodes = akit.split_nodes(allm, {'Head': (0, 0, 0), 'Pearl': tuple(PC), **PIV})
lib.report()
lib.export(str(W / 'cancer_boss.glb'))
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'cancer_boss.blend'))
