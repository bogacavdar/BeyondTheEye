# capricorn.py: Oğlak boss'u (Dağın Yaşlısı), deniz keçisi. Blender -b -P capricorn.py -- <iş klasörü (m_goat)>
# Gövde: Hunyuan keçi (arka yarısı kesilir) + konsept yansıtması (gövde arduvaz, baş ve sakal beyaz).
# Elle: geriye uzanan iki dağ zirvesi gibi buzul boynuz (Horn + kırılacak uç HornTip, içte mavi Crystal; 2. evre),
# dört eklemli pullu deniz kuyruğu (Tail1 > Tail2 > Tail3 > Tail4, uçta yüzgeç; oyunda dalgalanır).
# Ölçü vis içi (oyunda 0.9). Ön +Y (oyunda -Z).
import bpy, sys, math, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'grup1'))
import lib

W = Path(sys.argv[sys.argv.index('--') + 1])
lib.reset()
lib.mat('GoatSkin', (120, 130, 140), image=str(W / 'goat_slate.png'))
lib.mat('Snow', (232, 238, 244))
lib.mat('Rock', (78, 88, 102))
lib.mat('Crystal', (40, 80, 255), glow=2)
lib.mat('Scales', (34, 128, 138))
lib.mat('ScaleDark', (18, 74, 88))
lib.mat('Belly', (200, 214, 200))
lib.mat('Fin', (150, 210, 205))
lib.mat('Hoof', (40, 40, 46))
lib.mat('Ember', (120, 255, 230), glow=4)


def cut(o, pred):
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.delete(b, geom=[v for v in b.verts if pred(v.co)], context='VERTS')
    b.to_mesh(o.data)
    b.free()


def largest(o):
    b = bmesh.new()
    b.from_mesh(o.data)
    seen, best = set(), []
    for v in b.verts:
        if v.index in seen:
            continue
        isl, st = [], [v]
        seen.add(v.index)
        while st:
            x = st.pop()
            isl.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index)
                    st.append(y)
        if len(isl) > len(best):
            best = isl
    keep = set(x.index for x in best)
    bmesh.ops.delete(b, geom=[v for v in b.verts if v.index not in keep], context='VERTS')
    b.to_mesh(o.data)
    b.free()


def box(o):
    co = np.array([v.co[:] for v in o.data.vertices])
    return co.min(0), co.max(0)


HG = 3.1
g = lib.load_obj(str(W / 'urn.obj'), 'x,-z,y')
lib.clean(g, .014, 30000, smooth=3)
lib.fit(g, HG, axis=2, base=0)
lo, hi = box(g)
L = hi[0] - lo[0]
lib.project(g, str(W / 'goat_slate.png'), 0, 2, mname='GoatSkin')
# göz (konsept görüntüsünde altın göz)
EU, EV = .068, .73
ex, ez = lo[0] + EU * L, lo[2] + EV * HG
# zemin levhası, küçük altın boynuz ve arka yarı kesilir (yerine kuyruk gelir)
XR = lo[0] + .62 * L
cut(g, lambda c: abs(c.y) > .62 or c.z < .05 or (c.x < lo[0] + .3 * L and c.z > .84 * HG) or c.x > XR - max(0.0, c.z - 1.2) * .45)   # sırt kuyruğa eğimle iner
largest(g)
bvh = BVHTree.FromObject(g, bpy.context.evaluated_depsgraph_get())
eyes = []
for sd in (-1, 1):
    hit = bvh.ray_cast(Vector((ex, sd * 3, ez)), Vector((0, -sd, 0)))
    p = hit[0] if hit[0] is not None else Vector((ex, sd * .25, ez))
    eyes.append(lib.blob('Eye', p + Vector((0, sd * .05, 0)), (.06, .035, .045), 'Ember', sub=2))
# önü +Y
for o in [g] + eyes:
    o.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    o.data.transform(Matrix.Translation((0, 0, 0)))
lo, hi = box(g)
dy = 1.75 - hi[1]                     # burun ucu y = 1.75 (eski baş 1.3'teydi)
for o in [g] + eyes:
    o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, dy, 0)))
lo, hi = box(g)
print('goat', lo.round(2), hi.round(2))
rear_y = lo[1]
# baş: burundan .95 m geriye kadar, sakal dahil
YN = hi[1] - .95
ZN = .42 * HG
hd = lambda c: c.y > YN and c.z > ZN
b = bmesh.new(); b.from_mesh(g.data)
b2 = bmesh.new(); b2.from_mesh(g.data)
bmesh.ops.delete(b, geom=[v for v in b.verts if not hd(v.co)], context='VERTS')
bmesh.ops.delete(b2, geom=[v for v in b2.verts if hd(v.co) and v.co.y > YN + .03], context='VERTS')
hm = bpy.data.meshes.new('HeadM'); b.to_mesh(hm); b2.to_mesh(g.data); b.free(); b2.free()
for m in g.data.materials:
    hm.materials.append(m)
hmo = bpy.data.objects.new('HeadMesh', hm); bpy.context.collection.objects.link(hmo)
for p in hm.polygons:
    p.use_smooth = True
HP = Vector((0, YN + .1, .72 * HG))   # boyun eklemi
# baş kalkık: burun öne baksın, yüz oyun kamerasından okunsun
RX = Matrix.Translation(HP) @ Matrix.Rotation(.38, 4, 'X') @ Matrix.Translation(-HP)
hm.transform(RX)
for e in eyes:
    e.data.transform(RX)
hco = np.array([v.co[:] for v in hm.vertices])
htop = hco[:, 2].max()


# ---- buzul boynuzlar: kalın kök, geriye ve yukarı, sırtında zirve çıkıntıları; uç kısmı ayrı (2. evrede kırılır) ----
def horn(sd):
    """Az ve iri: kökten yukarı kalkıp geriye uzanan kalın, düz yüzeyli buzul boynuz; sırtında iki alçak zirve.
    Uç (son %40) ayrı parça: 2. evrede kırılır, içindeki mavi kristal görünür."""
    root = Vector((sd * .22, YN + .45, htop - .15))
    pts = [root, root + Vector((sd * .2, -.3, .5)), root + Vector((sd * .42, -.95, .78)),
           root + Vector((sd * .58, -1.7, .78)), root + Vector((sd * .66, -2.35, .55))]
    P = []
    for i in range(len(pts) - 1):
        for t in np.linspace(0, 1, 6, endpoint=False):
            P.append(pts[i].lerp(pts[i + 1], t))
    P.append(pts[-1])
    R = [.3 * (1 - i / len(P)) ** .75 + .025 for i in range(len(P))]
    k = int(len(P) * .6)
    base = [lib.tube('H', P[:k + 1], R[:k + 1], 'Snow', 16)]
    tip = [lib.tube('Ht', P[k:], R[k:], 'Snow', 16)]
    # kaya damarları: iki koyu bant (dağ yamacı gibi)
    for i in (3, 9):
        d = (P[i + 1] - P[i]).normalized()
        base.append(lib.tube('B', [P[i] - d * .06, P[i] + d * .1], [R[i] * 1.06, R[i] * 1.04], 'Rock', 16))
    d = (P[k + 3] - P[k + 2]).normalized()
    tip.append(lib.tube('B', [P[k + 2] - d * .06, P[k + 2] + d * .1], [R[k + 2] * 1.06, R[k + 2] * 1.04], 'Rock', 16))
    # iki alçak zirve (biri kökte, biri uçta)
    for i, dst in ((6, base), (k + 3, tip)):
        dd = (P[i + 1] - P[i]).normalized()
        up = (Vector((0, 0, 1)) - dd * dd.z).normalized()
        dst.append(lib.tube('Pk', [P[i] + up * R[i] * .5 - dd * .15, P[i] + up * (R[i] + .32)], [R[i] * .8, .02], 'Snow', 8, smooth=False))
    cr = []
    for j in range(5):
        i = k - 1 + j
        dd = (P[min(i + 2, len(P) - 1)] - P[i]).normalized()
        rnd = Vector((math.sin(j * 2.1), math.cos(j * 1.7), math.sin(j * 3.3) + .5)) * .35
        cr.append(lib.tube('Cr', [P[i], P[i] + (dd + rnd).normalized() * (.42 - .05 * j)], [R[i] * .8, .01], 'Crystal', 6, smooth=False))
    return base, tip, cr


bases, tips, crs = [], [], []
for sd in (-1, 1):
    a, t, c = horn(sd)
    bases += a; tips += t; crs += c
lib.align_mats(bases + tips + crs)
hornb = lib.join('Horns', bases)
hornt = lib.join('HornTip', tips)
crys = lib.join('Crystal', crs)
head = lib.join('Head', [hmo] + eyes + [hornb], HP)

# ---- kuyruk ----
T = [Vector((0, rear_y + .55, 1.45)), Vector((0, rear_y - .35, .95)), Vector((0, rear_y - 1.2, .55)),
     Vector((0, rear_y - 1.95, .7)), Vector((0, rear_y - 2.45, 1.25))]
TR = [.6, .48, .37, .27, .17]
segs = []
for i in range(4):
    A, B = T[i], T[i + 1]
    parts = [lib.tube('S', [A, A.lerp(B, .5), B + (B - A).normalized() * .12], [TR[i], (TR[i] + TR[i + 1]) / 2, TR[i + 1] * 1.05], 'Scales', 16)]
    for t in np.linspace(.1, .9, 4):     # pul sıraları
        c = A.lerp(B, t)
        r = TR[i] + (TR[i + 1] - TR[i]) * t
        d = (B - A).normalized()
        parts.append(lib.tube('R', [c - d * .05, c + d * .07], [r * 1.07, r * 1.0], 'ScaleDark', 16))
    # karın şeridi
    parts.append(lib.tube('Bl', [A + Vector((0, 0, -TR[i] * .72)), B + Vector((0, 0, -TR[i + 1] * .72))], [TR[i] * .45, TR[i + 1] * .45], 'Belly', 10))
    # sırt yüzgeci
    rows = []
    for t in np.linspace(0, 1, 6):
        c = A.lerp(B, t)
        r = TR[i] + (TR[i + 1] - TR[i]) * t
        rows.append([tuple(c + Vector((0, 0, r * .9))), tuple(c + Vector((0, -.05, r * .9 + .22 * (1 - .5 * t))))])
    parts.append(lib.sheet('Df', rows, 'Fin', thick=.03))
    if i == 3:
        for sd in (-1, 1):   # kuyruk yüzgeci: iki geniş lob
            pts = []
            for t in np.linspace(0, 1, 10):
                ang = math.radians(20 + 60 * t)
                pts.append([tuple(B + Vector((sd * math.cos(ang) * L2, -math.sin(ang) * .3 * L2, math.sin(ang) * L2 * .9 + .05))) for L2 in np.linspace(.05, 1.25 * (1 - .3 * abs(t - .5)), 4)])
            parts.append(lib.sheet('Fl', pts, 'Fin', thick=.04))
    lib.align_mats(parts)
    segs.append(lib.join('Tail%d' % (i + 1), parts, A))
# toynaklar koyulaşsın
body = lib.join('Body', [g])
for o in [body, head, hornt, crys] + segs:
    lib.align_mats([o])
lib.pivot(head)
for s in segs:
    lib.pivot(s)
# kuyruk zinciri: her eklem bir öncekinin altında
E = [bpy.data.objects['Tail%d' % (i + 1)] for i in range(4)]
WL = [e.location.copy() for e in E]
for i in range(1, 4):
    E[i].parent = E[i - 1]
    E[i].location = WL[i] - WL[i - 1]
# kırılacak uç ve kristal başın altında
H = bpy.data.objects['Head']
for oo in (hornt, crys):
    oo.data.transform(Matrix.Translation(-H.location))
    oo.parent = H
    oo.location = (0, 0, 0)
lib.report()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'capricorn_boss.blend'))
lib.export(str(W / 'capricorn_boss.glb'))
