# taurus.py: Boğa (Sarsılmaz) yeni model. Blender -b -P taurus.py -- <iş klasörü> [nobake]
# Gövde ve baş Hunyuan3D-2 şeklinden (work/g3/hy/bullA.obj, SDXL kavramı bull2): kaslı boyun ve göğüs, dev boynuzlar.
# Deri taş levha (çatlak çizgili, gri-yeşil), sırtta ve omuzlarda yosun; boynuz fildişi. Gül tacı sarmal güllerden (2. evrede
# kızıl dikenler: Thorns). Kızıl Aldebaran gözü sağda büyük, sol sönük. Düğümler: Body, Head (> Roses, Thorns). Ön +Y.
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
SRC = 'D:/Oyunlarım/Beyond The Eye/Fix13/work/g3/hy/bullA.obj'
K = 4.2 / 3.4
HX = .27      # Hunyuan başı gövdeye göre biraz sağda: yüz ekseni
lib.reset()
o = hyb.prep(SRC, 4.2, .17, .018, 90000)
o.name = 'Bull'
rng = np.random.default_rng(11)
SEEDS = [Vector((rng.uniform(-2, 2), rng.uniform(-2.5, 2.5), rng.uniform(0, 4.5))) for _ in range(2600)]
from mathutils.kdtree import KDTree
kd = KDTree(len(SEEDS))
for i, s in enumerate(SEEDS):
    kd.insert(s, i)
kd.balance()


def horn(c):
    return c.z > 2.45 * K and abs(c.x - HX) > .48 * K and c.y > .6 * K


def colfn(c, n):
    if horn(c):
        t = min(max((abs(c.x) - .5 * K) / (.9 * K), 0), 1)
        return tuple(np.array([226, 212, 178]) * (1 - .25 * t) + np.array([80, 70, 55]) * .25 * t)
    # taş levhalar: 3B Voronoi kenarı koyu çatlak
    near = kd.find_n(c, 2)
    edge = near[1][2] - near[0][2]
    pid = near[0][1]
    tone = .85 + .3 * ((pid * 37) % 11) / 10
    stone = np.array([122, 130, 116]) * tone
    nz = hyb.noise3(c, 2.2, pid % 3) * .5 + .5
    moss = (n.z > .35 and hyb.noise3(c, 1.6, 7) > .1) or (n.z > -.2 and hyb.noise3(c, 1.3, 9) > .55)
    if moss and c.z > .9:
        stone = np.array([84, 128, 50]) * (.8 + .3 * nz)
    face = c.y > 1.82 and abs(c.x - HX) < .62 and c.z < 2.75
    if face:   # yüz: çatlaksız, alından buruna koyulaşan düz taş; burun yastığı gül tonu, burun delikleri koyu
        k = min(max((2.6 - c.z) / 1.0, 0), 1)
        stone = np.array([150, 156, 140]) * (1 - k) + np.array([104, 108, 98]) * k
        stone = stone * (.92 + .16 * nz)
        if c.z < 1.95:
            stone = np.array([150, 112, 108]) * (.92 + .1 * nz)
        if c.z < 1.78 and abs(abs(c.x - HX) - .16) < .07 and n.y > .3:
            stone = np.array([40, 30, 30])
        if c.z < .25:
            stone = np.array([70, 72, 66])
        return tuple(stone)
    if c.y > 1.75 * K and c.z < 1.9 * K:
        stone = np.array([150, 118, 112])           # burun yastığı (gül tonu, koyu)
    if c.z < .25:
        stone = np.array([70, 72, 66])              # toynak
    if edge < .028:
        stone = stone * .55                          # çatlak
    return tuple(stone)


hyb.vcolor(o, colfn)
lib.mat('BullSkin', (255, 255, 255))
lib.mat('Horn', (228, 214, 180))
lib.mat('Rose', (240, 120, 170))
lib.mat('RoseDeep', (200, 70, 120))
lib.mat('Leaf', (60, 130, 50))
lib.mat('Thorn', (150, 20, 30))
lib.mat('Ember', (255, 50, 30), glow=5)
lib.mat('EmberDim', (255, 50, 30), glow=1.2)
lib.mat('Gold', (240, 195, 90))
lib.mat('Lid', (34, 36, 32))
NAMES = list(lib.MATS)
me = o.data
me.materials.clear()
for k in NAMES:
    me.materials.append(lib.MATS[k])
for p in me.polygons:
    p.material_index = NAMES.index('Horn' if horn(p.center) else 'BullSkin')

if not NOBAKE:
    tp = hyb.bake(o, str(W / 'bull_skin.png'), ao_k=.75, grain=.08)
    for k in ('BullSkin', 'Horn'):
        nt = lib.MATS[k].node_tree
        tx = nt.nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(tp)
        nt.links.new(tx.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
else:
    for k in ('BullSkin', 'Horn'):
        nt = lib.MATS[k].node_tree
        ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
        nt.links.new(ca.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])

from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())


def hit(p, d):
    h = bvh.ray_cast(Vector(p), Vector(d).normalized())
    return (h[0], h[1]) if h[0] is not None else (None, None)


co = np.array([v.co[:] for v in me.vertices])
print('BOX', co.min(0).round(2), co.max(0).round(2))
head_x, roses, thorns = [], [], []
# gözler: önden ışın; sağ (oyunda +x) Aldebaran büyük ve kızıl, sol sönük
for sd in (-1, 1):
    p, n = hit((HX + sd * .34, 4 * K, 2.38), (0, -1, 0))
    if p is None:
        p, n = Vector((HX + sd * .34, 2.0, 2.38)), Vector((0, 1, 0))
    big = sd > 0
    ax = Vector((sd * math.cos(.25), 0, math.sin(.25)))
    w = .1 if big else .065
    # badem göz (sağ Aldebaran iri), koyu göz çukuru halkası ve ağır kaş kemiği
    head_x.append(lib.tube('Eye', [p - ax * w, p + n * .01, p + ax * w], [.006, w * .5, .006], 'Ember' if big else 'EmberDim', 8, flat=.6))
    ring = [p + n * .012 + (ax * math.cos(t) * (w + .03) + Vector((0, 0, 1)) * math.sin(t) * (w * .55 + .03)) for t in np.linspace(0, 2 * math.pi, 17)]
    head_x.append(lib.tube('Lid', ring, [.016] * 17, 'Lid', 6))
    head_x.append(lib.tube('Brow', [p - ax * (w + .05) + Vector((0, 0, w * .7)) + n * .02, p + Vector((0, 0, w * .95)) + n * .05,
                                    p + ax * (w + .07) + Vector((0, 0, w * .55)) + n * .02], [.03, .05, .02], 'Horn', 8, flat=.7))
# gül tacı: alnın üstünde, iki boynuz kökü arasında yay
crown = []
for t in np.linspace(-1, 1, 7):
    x = HX + t * .55 * K
    p, n = hit((x, 1.25 * K, 5 * K), (0, -.15, -1))
    if p is not None and not horn(p):
        crown.append((p, n, t))
for i, (p, n, t) in enumerate(crown):
    r = .17 if i % 2 == 0 else .13
    nn = (n + Vector((0, .5, .3))).normalized()
    roses.append(hyb.rose('R', p + n * .05, r * K, nn, 'Rose' if i % 2 == 0 else 'RoseDeep'))
    for j in range(2):
        ang = (j * 2 - 1) * .9 + t
        d = Vector((math.sin(ang), -.3, math.cos(ang) * .3)).normalized()
        roses.append(hyb.leaf('L', p + n * .03, p + n * .03 + d * .26 * K, .07 * K, nn))
    # 2. evre: aynı yerde kızıl dikenler (oyunda büyür)
    for j in range(3):
        ang = j * 2.1 + i
        d = (nn * 1.2 + Vector((math.sin(ang), math.cos(ang), 0)) * .6).normalized()
        base = p + n * .02
        thorns.append(lib.tube('T', [base, base + d * .2 * K + Vector((0, 0, .02)), base + d * .38 * K + Vector((0, .05, 0))],
                               [.06 * K, .03 * K, .002], 'Thorn', 7))
lib.align_mats(head_x + roses + thorns)
# baş: boyun önünden eğik düzlemle ayrılır
nrm = Vector((0, .75, .35)).normalized()
P0 = Vector((0, .95 * K, 1.9 * K))
cut = hyb.box(P0 + nrm * 3, (8, 8, 6))
cut.data.transform(Matrix.Translation(P0 + nrm * 3) @ (nrm.to_track_quat('Z', 'Y').to_matrix().to_4x4()) @ Matrix.Translation(-(P0 + nrm * 3)))
headm = hyb.split(o, cut, 'HeadM')
bpy.data.objects.remove(cut)
HP = Vector((0, .9 * K, 2.05 * K))
rs = lib.join('Roses', roses, HP)
th = lib.join('Thorns', thorns, HP)
head = lib.join('Head', [headm] + head_x, HP)
for ch in (rs, th):
    ch.parent = head
    ch.matrix_parent_inverse = Matrix.Identity(4)
    ch.location = (0, 0, 0)      # ikisi de HP kökenli: baş içinde yerel sıfır
body = lib.join('Body', [o])
lib.report()
lib.export(str(W / 'taurus_boss.glb'))
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'taurus_boss.blend'))
