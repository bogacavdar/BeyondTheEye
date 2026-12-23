# scorpio.py: Akrep (Zehrin Kraliçesi) yeni model. Blender -b -P scorpio.py -- <iş klasörü> [nobake]
# Parlak obsidyen kabuk (Chitin, pişmiş doku), zehir yeşili damarlar ve eklem zarları (Venom, Membrane), eklemli dört çift bacak,
# iri kıskaçlar (keel'li el, dişli parmaklar), ağız kıskaçları (chelicera) ve gözler, beş boğumlu kuyruk, ucunda kızıl Antares
# yakutu mızrak başı (Ruby). Kabuk ve zehir malzemeleri ayrıdır (Anka'da kabuk kor, damar kehribar olur).
# Düğümler: Body, Head (göz tümseği, gözler, ağız kıskaçları), ArmL / ArmR (kıskaç, omuzdan döner), Tail (kuyruk kökünden döner).
# Eksen: Blender +Y ön (oyunda -Z), Z yukarı; ölçü metre (oyunda vis 0.9 ile bölünür).
import bpy, sys, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup4')
import akit
from akit import lib, hyb, seg, loft, section, gem, mark, tone

a = sys.argv[sys.argv.index('--') + 1:]
W = Path(a[0])
NOBAKE = 'nobake' in a
lib.reset()
lib.mat('Chitin', (40, 36, 52))
lib.mat('Under', (70, 62, 80))
lib.mat('Membrane', (40, 120, 40), glow=.6)
lib.mat('Venom', (120, 255, 80), glow=2.5)
lib.mat('Ruby', (230, 20, 30), glow=3)
lib.mat('Eye', (120, 255, 80), glow=4)
for m in lib.MATS.values():   # obsidyen parlak
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .22
X = Vector((1, 0, 0))


def obsid(c, n):
    """Obsidyen: koyu mor-siyah, sırtta mavi-mor parıltı lekeleri, ince granül."""
    g = hyb.noise3(c, 2.2, 3)
    s = hyb.noise3(c, 9.0, 7)
    up = max(0.0, n.z)
    r, gg, b = 24 + 8 * g, 20 + 6 * g, 34 + 14 * g
    r += 10 * up * (s > .45); gg += 10 * up * (s > .45); b += 16 * up * (s > .45)
    return (r, gg, b)


def under(c, n):
    g = hyb.noise3(c, 3, 2)
    return (62 + 10 * g, 54 + 8 * g, 70 + 10 * g)


def flat(rgb):
    return lambda c, n: rgb


chitin_parts = []


def add(o, node, fn=obsid):
    akit.sharp(o, 34)
    tone(o, fn)
    mark(o, node)
    chitin_parts.append(o)
    return o


# ---------------- prosoma (baş-göğüs kabuğu) ----------------
ys = [.3, .55, .95, 1.35, 1.7, 1.92, 2.05]
ws = [.74, .82, .84, .78, .64, .46, .22]
hs = [.26, .31, .33, .31, .27, .21, .1]
zs = [1.06, 1.08, 1.1, 1.08, 1.03, .98, .94]
pro = loft('Pro', [(0, y, z) for y, z in zip(ys, zs)], [section(32, w, h, 4.2, .7, 3, .1, math.pi / 2) for w, h in zip(ws, hs)], 'Chitin')
add(pro, 'Body')
# kabuk kenarı: yanlarda kalın çerçeve (kenar okunur), sırtta orta oluk iki yanında granüller
for sd in (-1, 1):
    add(lib.tube('Rim', [(sd * w * 1.01, y, z - .03) for w, y, z in zip(ws[:-1], ys[:-1], zs[:-1])], [.05, .06, .06, .055, .05, .04], 'Chitin', 8), 'Body')
for sd in (-1, 1):
    add(akit.thorn('PT', (sd * .74, .4, 1.12), (sd * .7, -.6, .4), .38, .09), 'Body')
    add(akit.thorn('PF', (sd * .44, 1.95, 1.0), (sd * .5, .9, .2), .3, .07), 'Body')
    # kabukta orta olukta zehir çizgisi yanları
    vp = akit.onsurf(pro, [(sd * .3, y, 3) for y in (.5, .85, 1.2)], (sd * .15, .9, .5), .004)
    add(lib.tube('PV', vp, [.016, .024, .016], 'Venom', 6), 'Body', flat((120, 255, 80)))
# göz tümseği ve gözler (Head)
tub = seg('Tub', (0, 1.25, 1.33), (0, 1.75, 1.3), .22, .16, 'Chitin', h_ratio=.55, neck=.55, rows=8, p=3.4)
add(tub, 'Head')
for sd in (-1, 1):
    e = lib.blob('EyeM', (sd * .1, 1.6, 1.41), (.05, .06, .04), 'Eye', rot=(-.4, 0, sd * .3), sub=2)
    add(e, 'Head', flat((120, 255, 80)))
    # kaş kemiği (göz üstü çıkıntısı)
    add(lib.tube('Brow', [(sd * .02, 1.52, 1.46), (sd * .1, 1.56, 1.48), (sd * .17, 1.66, 1.43)], [.025, .035, .02], 'Chitin', 8), 'Head')
    for j in range(3):   # yan gözler: ön köşede üçlü sıra
        e = lib.blob('EyeL', (sd * (.42 - .06 * j), 1.86 - .07 * j, 1.1 + .02 * j), (.04, .04, .03), 'Eye', sub=2)
        add(e, 'Head', flat((120, 255, 80)))
# ağız kıskaçları (chelicera): kısa güçlü sap, iki dişli parmak
for sd in (-1, 1):
    b0 = Vector((sd * .17, 1.98, 1.0))
    tip = b0 + Vector((sd * .04, .5, -.04))
    add(seg('Che', b0, tip, .15, .13, 'Chitin', h_ratio=.8, keels=4, keel_amp=.2, p=4.5, neck=.88, bulge=1.0), 'Head')
    add(seg('CheF', tip, tip + Vector((-sd * .08, .28, -.08)), .1, .025, 'Chitin', neck=.95, rows=8, p=3.0, bend=(-sd * .04, 0, 0)), 'Head')
    add(seg('CheM', tip + Vector((sd * .07, -.02, 0)), tip + Vector((sd * .02, .25, -.13)), .08, .02, 'Chitin', neck=.95, rows=8, p=3.0), 'Head')
    for t in (.3, .55):
        q = tip.lerp(tip + Vector((-sd * .08, .28, -.08)), t)
        add(lib.tube('CheT', [q, q + Vector((sd * .05, 0, -.03))], [.02, .003], 'Chitin', 5, smooth=False), 'Head')
    add(lib.tube('CheV', [tip + Vector((-sd * .08, .28, -.08)), tip + Vector((-sd * .09, .34, -.11))], [.024, .004], 'Venom', 6), 'Head',
        flat((120, 255, 80)))
# ağız: koyu yeşil ışıyan yarık (iki ağız kıskacı arasında)
add(seg('Mouth', (0, 1.9, .86), (0, 2.08, .84), .09, .05, 'Membrane', h_ratio=.5, neck=.6), 'Head', flat((40, 120, 40)))

# ---------------- mesosoma: üst üste binen yedi sırt plakası (tergit) ----------------
TER = []
cy = .32
for k in range(7):
    L = .46
    w = [.84, .9, .92, .9, .84, .76, .66][k]
    h = [.42, .44, .45, .44, .42, .38, .34][k]
    z = 1.04 - .015 * k
    rows = [(0, cy - t * L, z + .02 * t) for t in (0, .15, .4, .7, .9, 1.0)]
    sc = [.9, .97, 1.0, 1.02, 1.05, .98]
    o = loft('Ter', rows, [section(28, w * s, h * s, 3.8, .5, 3, .08, math.pi / 2) for s in sc], 'Chitin')
    add(o, 'Body')
    TER.append(o)
    yb = cy - L * .93
    arc = [(w * 1.02 * math.cos(t), yb, z + .02 + h * 1.04 * math.sin(t) ** .5) for t in [math.pi * i / 12 for i in range(13)]]
    add(lib.tube('TRim', arc, [.035] * 13, 'Chitin', 8), 'Body')
    for sdd in (-1, 1):
        add(akit.thorn('TT', (sdd * w * .98, cy - L * .85, z + .05), (sdd * .8, -.6, .25), .45, .09), 'Body')
    for off in (-.42, .42):
        vp = akit.onsurf(o, [(off * w, cy - L * t, 3) for t in (.15, .4, .65, .85)], (off * w * .5, cy - L / 2, .4), .004)
        add(lib.tube('TV', vp, [.016, .024, .024, .014], 'Venom', 6), 'Body', flat((120, 255, 80)))
    cy -= .36
# altta yumuşak zar (zehir yeşili; plakaların arasından damar gibi seçilir) ve karın plakaları
mem = seg('Mem', (0, .5, .98), (0, -2.35, .96), .76, .56, 'Membrane', h_ratio=.42, neck=.85, rows=12, bulge=1.0)
add(mem, 'Body', flat((40, 120, 40)))
for k in range(6):
    y = .15 - .38 * k
    add(seg('Ste', (0, y, .66), (0, y - .3, .66), .6 - .03 * k, .58 - .03 * k, 'Under', h_ratio=.18, neck=.9, p=3.5, rows=6), 'Body',
        under)

# ---------------- bacaklar: dört çift, eklemli ----------------
LEGS = [(1.45, (.42, .7, .82)), (1.1, (.14, .24, .3)), (.75, (-.12, -.26, -.32)), (.42, (-.4, -.72, -.86))]
for sd in (-1, 1):
    for y, (d1, d2, d3) in LEGS:
        A = Vector((sd * .66, y, .9))
        K = Vector((sd * 1.6, y + d1, 1.62))
        M = Vector((sd * 2.15, y + (d1 + d2) / 2, 1.25))
        Q = Vector((sd * 2.55, y + d2, .62))
        F = Vector((sd * 2.85, y + d3, .02))
        add(seg('Fe', A, K, .17, .14, 'Chitin', h_ratio=.78, keels=4, keel_amp=.22, p=4.5, neck=.84, bulge=1.0, hint=(0, 1, 0)), 'Body')
        add(seg('Pa', K, M, .15, .13, 'Chitin', h_ratio=.8, keels=4, keel_amp=.22, p=4.5, neck=.84, bulge=1.0, hint=(0, 1, 0)), 'Body')
        add(seg('Ti', M, Q, .13, .1, 'Chitin', h_ratio=.8, keels=4, keel_amp=.22, p=4.5, neck=.84, bulge=1.0, hint=(0, 1, 0)), 'Body')
        add(seg('Ta', Q, F, .085, .035, 'Chitin', h_ratio=.85, neck=.85, hint=(0, 1, 0)), 'Body')
        # dış yüzde zehir şeridi ve sırt dikenleri (her parça)
        for (u0, u1, rr) in ((A, K, .15), (K, M, .13), (M, Q, .11)):
            ctr = [u0.lerp(u1, t) for t in (.22, .5, .78)]
            out = Vector((sd, 0, .7)).normalized()
            dd = (u1 - u0).normalized()
            for t in (.35, .7):
                c = u0.lerp(u1, t)
                add(akit.thorn('LT', c + Vector((0, 0, rr * .7)), (dd * .5 + Vector((0, 0, 1))), rr * 1.8, rr * .4), 'Body')
            sdv = Vector((0, 0, 1)).cross(dd).normalized() * (1 if sd > 0 else -1)
            if sdv.x * sd < 0:
                sdv = -sdv
            pts = [u0.lerp(u1, t) + sdv * rr * 1.02 + Vector((0, 0, rr * .15)) for t in (.2, .5, .8)]
            add(lib.tube('LV', pts, [.014, .022, .014], 'Venom', 6), 'Body', flat((120, 255, 80)))
        for J in (K, M, Q):   # eklem zarı halkası
            d = (M - K).normalized() if J is K else ((Q - M).normalized() if J is M else (F - Q).normalized())
            add(lib.tube('Jm', [J - d * .05, J + d * .05], [.1, .1], 'Membrane', 12), 'Body', flat((40, 120, 40)))
        for t in (.3, .55, .8):   # kaval dikenleri
            p = M.lerp(Q, t)
            add(lib.tube('Sp', [p, p + Vector((0, -.08, -.1)) + Vector((sd * .04, 0, 0))], [.025, .003], 'Chitin', 5), 'Body')

# ---------------- kıskaçlar (pedipalp): ArmL / ArmR ----------------
PIV = {}
for sd in (-1, 1):
    nm = 'ArmL' if sd < 0 else 'ArmR'
    P = Vector((sd * .5, 1.95, .98))
    PIV[nm] = P
    E = Vector((sd * 1.25, 2.3, 1.3))
    Wr = Vector((sd * 1.38, 2.95, 1.25))
    Hd = Vector((sd * 1.2, 3.9, 1.12))
    add(seg('Hu', P, E, .21, .18, 'Chitin', h_ratio=.8, keels=4, keel_amp=.22, p=4.5, neck=.84, bulge=1.0), nm)
    add(seg('Fo', E, Wr, .22, .27, 'Chitin', h_ratio=.82, keels=6, keel_amp=.2, p=4.5, neck=.84, bulge=1.0), nm)
    for (u0, u1) in ((P, E), (E, Wr)):
        for t in (.3, .65):
            add(akit.thorn('AT', u0.lerp(u1, t) + Vector((0, 0, .17)), ((u1 - u0).normalized() * .4 + Vector((sd * .3, 0, 1))), .26, .06), nm)
    add(lib.tube('Jm', [E - (E - P).normalized() * .05, E + (Wr - E).normalized() * .05], [.15, .15], 'Membrane', 12), nm,
        flat((40, 120, 40)))
    # el (manus): iri, keel'li, granüllü
    man = add(seg('Ma', Wr, Hd, .42, .44, 'Chitin', h_ratio=.6, rows=14, neck=.62, bulge=1.06, keels=8, keel_amp=.09, n=40, p=3.8), nm)
    for t in (.2, .4, .6, .8):
        c = Wr.lerp(Hd, t)
        add(akit.thorn('MT', c + Vector((sd * .05, 0, .27 * math.sin(math.pi * min(1, t * 1.1)) + .02)), (sd * .5, .3, 1), .3, .07), nm)
        add(akit.thorn('MS', c + Vector((sd * .44, 0, 0)), (sd, .2, .2), .24, .06), nm)
    # sabit parmak (dış) ve oynar parmak (iç): içe kıvrık, iç kenarda dişler
    base_o = Hd + Vector((sd * .13, -.05, -.02))
    base_i = Hd + Vector((-sd * .12, -.05, .02))
    to = Hd + Vector((-sd * .12, .92, -.06))
    ti = Hd + Vector((sd * .02, .86, .04))
    add(seg('Ff', base_o, to, .26, .05, 'Chitin', h_ratio=.78, neck=.95, rows=12, bend=(sd * .12, 0, 0), keels=4, keel_amp=.1, p=3.2), nm)
    add(seg('Fm', base_i, ti, .23, .045, 'Chitin', h_ratio=.78, neck=.95, rows=12, bend=(-sd * .1, 0, .03), keels=4, keel_amp=.1, p=3.2), nm)
    for k in range(6):
        t = .15 + .12 * k
        po = base_o.lerp(to, t) + Vector((sd * .12, 0, 0)) * math.sin(math.pi * t)
        pi = base_i.lerp(ti, t) + Vector((-sd * .1, 0, .03)) * math.sin(math.pi * t)
        mid = (po + pi) / 2
        add(lib.tube('To', [po, po.lerp(mid, .6)], [.05 - .004 * k, .005], 'Chitin', 5, smooth=False), nm)
        add(lib.tube('To', [pi, pi.lerp(mid, .6)], [.045 - .004 * k, .005], 'Chitin', 5, smooth=False), nm)
    # elin sırtında zehir damarları
    for off in (-.16, .16):
        pts = akit.onsurf(man, [Wr.lerp(Hd, t) + Vector((off, 0, 1.0)) for t in (.12, .35, .6, .85)], Wr.lerp(Hd, .5) + Vector((off * .5, 0, -.3)), .004)
        add(lib.tube('Vv', pts, [.016, .026, .026, .012], 'Venom', 6), nm, flat((120, 255, 80)))

# ---------------- kuyruk (metasoma) ve Antares ----------------
TP = Vector((0, -2.15, 1.08))
C = [Vector(p) for p in [(0, -2.3, 1.12), (0, -2.85, 1.62), (0, -3.12, 2.32), (0, -2.98, 3.08), (0, -2.48, 3.68), (0, -1.78, 3.98)]]
TW = [.38, .35, .33, .31, .3]
CC = Vector((0, -2.15, 2.55))   # kuyruk kıvrımının merkezi: sırt omurgaları dışa bakar
for k in range(5):
    a_, b_ = C[k], C[k + 1]
    bend = (b_ - a_).cross(X).normalized() * -.06
    ts = add(seg('Ts', a_, b_, TW[k], TW[k] * .92, 'Chitin', h_ratio=.88, keels=6, keel_amp=.2, rows=10, n=30, bend=bend, p=4,
                 neck=.78, bulge=1.02, upref=lambda q: q - CC), 'Tail')
    d = (b_ - a_).normalized()
    add(lib.tube('Jm', [b_ - d * .06, b_ + d * .06], [TW[k] * .68, TW[k] * .68], 'Membrane', 14), 'Tail', flat((40, 120, 40)))
    sd_, up = akit.frame(d, X, (a_ + b_) / 2 - CC)
    for sgn in (-1, 1):
        add(akit.thorn('KT', b_ - d * .1 + sd_ * sgn * TW[k] * .85 + up * TW[k] * .4, sd_ * sgn + up * .5 - d * .4, .34, .08), 'Tail')
    for off in (-.13, .13):   # sırt damarları (omurgalar arasındaki olukta)
        pts = akit.onsurf(ts, [a_.lerp(b_, t) + up * 1.5 + sd_ * off for t in (.15, .5, .85)], a_.lerp(b_, .5), .004)
        add(lib.tube('Tv', pts, [.016, .024, .016], 'Venom', 6), 'Tail', flat((120, 255, 80)))
# zehir kesesi (telson): şişkin, damarlı
V0 = C[5]
V1 = V0 + Vector((0, .75, -.12))
ves = add(seg('Ves', V0, V1, .36, .26, 'Chitin', h_ratio=.95, rows=12, neck=.7, bulge=1.25, n=28, keels=6, keel_amp=.06, p=2.8,
              upref=(0, -.3, 1)), 'Tail')
for k in range(5):
    ang = -1.2 + .6 * k
    pts = []
    for t in (.1, .35, .6, .85):
        q = V0.lerp(V1, t)
        r = .36 * (.7 + .55 * math.sin(math.pi * t))
        pts.append(q + Vector((math.sin(ang) * r, 0, math.cos(ang) * r * .95)) * 1.0)
    pts = akit.onsurf(ves, [p_ + (p_ - V0.lerp(V1, .5)).normalized() * .5 for p_ in pts], V0.lerp(V1, .5), .004)
    add(lib.tube('Vs', pts, [.015, .03, .03, .012], 'Venom', 6), 'Tail', flat((120, 255, 80)))
# Antares: mızrak başı gibi dev kızıl yakut, öne-aşağı bakar; iki yan diken
R0 = V1 + Vector((0, .02, -.02))
R1 = R0 + Vector((0, .85, -.62))
add(gem('Ruby', R0, R1, .26, 'Ruby', sides=6, waist=.32), 'Tail', flat((230, 20, 30)))
for sd in (-1, 1):
    add(gem('Barb', R0 + (R1 - R0) * .3, R0 + (R1 - R0) * .3 + Vector((sd * .32, -.12, .1)), .07, 'Ruby', sides=4, waist=.3), 'Tail',
        flat((230, 20, 30)))

# ---------------- pişirme ve bölme ----------------
if not NOBAKE:
    allm = akit.bake_all(chitin_parts, str(W / 'scorpio_chitin.png'), ['Chitin', 'Under'])
else:
    lib.align_mats(chitin_parts)
    allm = lib.join('All', chitin_parts)
nodes = akit.split_nodes(allm, {'Head': (0, 1.6, 1.2), 'Tail': TP, **PIV})
lib.report()
lib.export(str(W / 'scorpio_boss.glb'))
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'scorpio_boss.blend'))
