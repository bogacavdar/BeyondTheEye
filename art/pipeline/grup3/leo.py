# leo.py: Aslan (Güneş Kral) yeni model. Blender -b -P leo.py -- <iş klasörü> [nobake]
# Gövde, yüz ve yele Hunyuan3D-2 şeklinden (work/g3/hy/lionA.obj, SDXL kavramı lion2): kaslı gerçek aslan gövdesi ve yüzü.
# Üstüne: güneş ışını gibi dev yele (m_mane, evreyle parlar; 2. evrede tutulma), altın taç, altın omuzluklar, ön pençe tırnakları.
# Düğümler: Body, Head (yele çekirdeği, yüz, taç, ışınlar), ArmL / ArmR (ön bacaklar, omuzdan döner). Ön +Y (oyunda -Z).
import bpy, sys, math
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup3')
import hyb
from hyb import lib

a = sys.argv[sys.argv.index('--') + 1:]
W = Path(a[0])
NOBAKE = 'nobake' in a
SRC = 'D:/Oyunlarım/Beyond The Eye/Fix13/work/g3/hy/lionA.obj'
lib.reset()
o = hyb.prep(SRC, 3.6, .07, .016, 90000, carve=[((1.25, .5, .6), (.8, 2.4, 1.6))])   # yandaki kopuk parça
o.name = 'Lion'

HC = Vector((0, 1.0, 2.75))      # baş / yele merkezi
_co = [v.co.copy() for v in o.data.vertices if abs(v.co.x) < .1 and v.co.z > 2.0]
NT = max(_co, key=lambda c: c.y)   # burun ucu
print('NOSE', NT)


def region(c, n):
    d = c - HC
    face = c.y > 1.3 and abs(c.x) < .42 and 1.95 < c.z < 3.15
    if face:
        return 'face'
    if d.length < 1.05 and c.z > 1.7 and c.y > -.15:
        return 'mane'
    return 'body'


def colfn(c, n):
    r = region(c, n)
    t = hyb.noise3(c, 4.0, 2) * .5 + .5
    t = t * .7 + .3 * (hyb.noise3(c, 16.0, 5) * .5 + .5)    # ince kürk tutamları
    if r == 'mane':
        k = min(max((Vector((c.x, c.y - HC.y, c.z - HC.z)).length - .3) / .7, 0), 1)   # içten dışa koyudan açığa
        base = np.array([150, 70, 22]) * (1 - k) + np.array([225, 140, 45]) * k
        return tuple(base * (.85 + .3 * t))
    if r == 'face':
        dn = (c - NT).length
        if dn < .1 and c.z > NT.z - .07:
            return (58, 34, 28)                     # burun yastığı
        if dn < .28 and c.z < NT.z - .08:
            return tuple(np.array([214, 184, 140]) * (.95 + .1 * t))   # krem ağız, bıyık yastıkları, çene
        if abs(c.x) < .1 and c.z > NT.z and c.y > NT.y - .45:
            return tuple(np.array([226, 172, 92]) * (.95 + .1 * t))    # burun köprüsü açık
        return tuple(np.array([214, 150, 64]) * (.92 + .16 * t))
    # gövde: sırtta koyu, karında açık altın (yumuşak geçiş); kas gölgesi AO'dan
    k1 = min(max((-n.z - .1) / .6, 0), 1)
    k2 = min(max((n.z - .3) / .5, 0), 1)
    base = np.array([214, 150, 62]) * (1 - k1 - k2) + np.array([236, 200, 132]) * k1 + np.array([176, 116, 44]) * k2
    if c.z < .3:
        base = base * .75                           # pençe altı koyu
    return tuple(base * (.92 + .16 * t))


hyb.vcolor(o, colfn)
lib.mat('LionFur', (255, 255, 255))
lib.mat('LionMane', (255, 255, 255))
lib.mat('Gold', (240, 190, 80))
lib.mat('GoldDark', (170, 110, 30))
lib.mat('ManeRay', (255, 170, 60), glow=1.5)
lib.mat('Ember', (255, 230, 140), glow=5)
lib.mat('Claw', (240, 232, 214))
lib.mat('Gem', (255, 60, 40), glow=2)
lib.mat('Lid', (40, 24, 16))
NAMES = list(lib.MATS)
me = o.data
me.materials.clear()
for k in NAMES:
    me.materials.append(lib.MATS[k])
for p in me.polygons:
    p.material_index = NAMES.index('LionMane' if region(p.center, p.normal) == 'mane' else 'LionFur')

if not NOBAKE:
    tp = hyb.bake(o, str(W / 'lion_skin.png'))
    for k in ('LionFur', 'LionMane'):
        nt = lib.MATS[k].node_tree
        tx = nt.nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(tp)
        nt.links.new(tx.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
else:   # önizleme: köşe rengi
    for k in ('LionFur', 'LionMane'):
        nt = lib.MATS[k].node_tree
        ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
        nt.links.new(ca.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])

# ---------------- ek parçalar (yüzeye oturtulur) ----------------
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())


def hit(p, d):
    h = bvh.ray_cast(Vector(p), Vector(d).normalized())
    return (h[0], h[1]) if h[0] is not None else (Vector(p), Vector(d) * -1)


head_x, body_x, arm_x = [], [], {-1: [], 1: []}
# gözler: önden ışın, göz çukuruna gömülü ışıyan yarık
for sd in (-1, 1):
    p, n = hit((sd * .165, 3.0, 2.77), (0, -1, 0))
    # badem göz: dış köşesi yukarı çekik, koyu göz kapağı çizgisi ve üstte kaş kıvrımı
    ax = Vector((sd * math.cos(.3), 0, math.sin(.3)))
    head_x.append(lib.tube('Eye', [p - ax * .06, p, p + ax * .06], [.004, .026, .004], 'Ember', 8, flat=.55))
    head_x.append(lib.tube('Lid', [p - ax * .075 + n * .004, p + Vector((0, 0, .028)) + n * .006, p + ax * .08 + Vector((0, 0, .012)) + n * .004], [.008, .012, .006], 'Lid', 6))
    head_x.append(lib.tube('Lid', [p - ax * .07 - Vector((0, 0, .004)), p - Vector((0, 0, .024)) + n * .004, p + ax * .07], [.005, .008, .004], 'Lid', 6))
    head_x.append(lib.tube('Brow', [p - ax * .07 + Vector((0, 0, .07)) + n * .01, p + Vector((0, 0, .095)) + n * .02, p + ax * .09 + Vector((0, 0, .06)) + n * .01], [.012, .022, .01], 'LionFur', 6))
# taç: alnın üstünde, yelenin önünde; altın bant, beş sivri, ortada kızıl taş
top, tn = hit((0, 1.32, 4.5), (0, 0, -1))
CR = top + Vector((0, 0, -.02))
ring = [CR + Vector((math.sin(t) * .3, math.cos(t) * .22 - .02, 0)) for t in np.linspace(-1.9, 1.9, 15)]
head_x.append(lib.tube('Band', ring, [.05] * 15, 'Gold', 10, flat=.6))
for i, t in enumerate(np.linspace(-1.5, 1.5, 5)):
    b = CR + Vector((math.sin(t) * .3, math.cos(t) * .22 - .02, .02))
    L = .42 if i == 2 else (.3 if i in (1, 3) else .22)
    head_x.append(lib.tube('Sp', [b, b + Vector((math.sin(t) * .05, .02, L * .6)), b + Vector((math.sin(t) * .08, .0, L))], [.07, .045, .005], 'Gold', 8, smooth=False, flat=.45))
head_x.append(lib.blob('Gm', CR + Vector((0, .22, .1)), (.06, .04, .07), 'Gem', sub=2))
# güneş ışını yele: yelenin kenarından çıkan, yüze bakan alev bıçakları; alt yay (göğüs) boş, tepede kısa
RC = HC + Vector((0, -.3, .1))
for i in range(26):
    t = -2.15 + 4.3 * i / 25
    up = math.cos(t)
    L = (.85 if i % 2 == 0 else .55) * (1 - .45 * max(up, 0) ** 2)
    dvec = Vector((math.sin(t), 0, math.cos(t)))
    side = Vector((math.cos(t), 0, -math.sin(t)))
    p0 = RC + dvec * .7
    pts = [p0, p0 + dvec * L * .35 + side * .05, p0 + dvec * L * .7 - side * .03, p0 + dvec * L + side * .04 + Vector((0, -.12, 0))]
    head_x.append(lib.ribbon('Ray', pts, [.14, .12, .07, .006], .03, 'ManeRay', (0, 1, 0)))
# omuzluklar: gövde yüzeyine oturan (yüzeyden ışınla alınan) üç kat altın lame; üstte kubbe, kenarları koyu altın şerit
AXC = 1.55      # omuz ekseni yüksekliği (boyuna eksen çevresinde açılım)
for sd in (-1, 1):
    bands = ((math.radians(78), math.radians(52), .07), (math.radians(56), math.radians(30), .09), (math.radians(34), math.radians(8), .11))
    for j, (a0, a1, off) in enumerate(bands):
        rows = []
        for ang in np.linspace(a0, a1, 6):
            row = []
            for yy in np.linspace(.15 - .05 * j, .95 + .03 * j, 11):
                d = Vector((sd * math.cos(ang), 0, math.sin(ang)))
                p, n = hit(Vector((0, yy, AXC)) + d * 2.0, -d)
                row.append(tuple(p + d * off))
            rows.append(row)
        body_x.append(lib.sheet('Pd', rows, 'Gold', thick=.035))
        body_x.append(lib.tube('Pe', [Vector(q) for q in rows[-1]], [.028] * 11, 'GoldDark', 6))
    top = rows  # son lame
    p, n = hit(Vector((0, .55, AXC)) + Vector((sd * math.cos(1.2), 0, math.sin(1.2))) * 2, -Vector((sd * math.cos(1.2), 0, math.sin(1.2))))
    body_x.append(lib.blob('Rv', p + n * .09, (.06, .06, .045), 'GoldDark', sub=2))
# ön pençe tırnakları
for sd in (-1, 1):
    for k in range(4):
        x = sd * (.12 + .085 * k) if sd > 0 else sd * (.12 + .085 * k)
        p, n = hit((sd * (.13 + .075 * k), 2.5, .12), (0, -1, 0))
        arm_x[sd].append(lib.tube('Cl', [p - Vector((0, .04, 0)), p + Vector((0, .07, -.03)), p + Vector((0, .1, -.1))], [.035, .022, .004], 'Claw', 6))
lib.align_mats(head_x + body_x + arm_x[-1] + arm_x[1])

# ---------------- bölme: ön bacaklar, baş ----------------
legs = {}
for sd in (-1, 1):
    cutter = hyb.box((sd * .4, .85, .55), (.8, 1.2, 1.3))
    legs[sd] = hyb.split(o, cutter, 'Leg%d' % sd)
    bpy.data.objects.remove(cutter)
nrm = Vector((0, .6, .8)).normalized()
P0 = Vector((0, .7, 2.0))
cut = hyb.box(P0 + nrm * 2.5, (6, 6, 5))
cut.data.transform(Matrix.Translation(P0 + nrm * 2.5) @ (nrm.to_track_quat('Z', 'Y').to_matrix().to_4x4()) @ Matrix.Translation(-(P0 + nrm * 2.5)))
headm = hyb.split(o, cut, 'HeadM')
bpy.data.objects.remove(cut)

HP = Vector((0, .6, 2.4))
head = lib.join('Head', [headm] + head_x, HP)
arms = {}
for sd in (-1, 1):
    arms[sd] = lib.join('ArmL' if sd < 0 else 'ArmR', [legs[sd]] + arm_x[sd], (sd * .3, .78, 1.55))
body = lib.join('Body', [o] + body_x)
lib.report()
lib.export(str(W / 'leo_boss.glb'))
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'leo_boss.blend'))
