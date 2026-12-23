# libra.py: Terazi boss'u (Dengenin Hakemi). Blender -b -P libra.py -- <iş klasörü (m_judge)>
# Gövde: Hunyuan hakem (yeşim cüppe, krem iç elbise, başlık) + konsept yansıtması; baş ayrı ve iri, gözde beyaz bağ.
# Elle: geniş yenli kollar (ArmL, ArmR), sağ elde gerçek kılıç, sırttaki sütundan omuzların üstüne çıkan anıtsal
# altın terazi: kol (Beam) ve iki ayrı kefe (PanL yeşim, PanR gül); kefeler zincirle dik asılır.
# Ölçü vis içi (oyunda 0.85). Ön +Y (oyunda -Z).
import bpy, sys, math, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup1')
import lib

W = Path(sys.argv[sys.argv.index('--') + 1])
H = 4.1
lib.reset()
lib.mat('JudgeSkin', (200, 220, 210), image=str(W / 'judge_jade.png'))
lib.mat('Jade', (70, 170, 140))
lib.mat('Cream', (236, 228, 208))
lib.mat('Skin', (226, 190, 160))
lib.mat('Gold', (222, 178, 80))
lib.mat('PanL', (222, 178, 80))
lib.mat('PanR', (222, 178, 80))
lib.mat('JadeGem', (90, 255, 200), glow=1.2)
lib.mat('RoseGem', (255, 150, 190), glow=1.2)
lib.mat('Steel', (210, 216, 226))
lib.mat('Leather', (70, 46, 36))
lib.mat('Cloth', (246, 244, 238))
lib.mat('Ember', (255, 236, 190), glow=4)


def box(o):
    co = np.array([v.co[:] for v in o.data.vertices])
    return co.min(0), co.max(0)


o = lib.load_obj(str(W / 'urn.obj'), 'x,-z,y')
lib.clean(o, .012, 30000, smooth=3)
lib.fit(o, H, axis=2, base=0)
lo, hi = box(o)
Wd = hi[0] - lo[0]
lib.project(o, str(W / 'judge_jade.png'), 0, 2, mname='JudgeSkin')
me = o.data
# başlığın arkası: yüz yerine beyaz başlık (görüntüde başlık bölgesi)
HOOD = (.44, .9, .47, .93)
ZN = .835 * H
uvl = me.uv_layers[0]
for p in me.polygons:
    if p.center.z > ZN - .1 and p.normal.y > .2:
        for li in p.loop_indices:
            uvl.data[li].uv = (HOOD[0] + (HOOD[2] - HOOD[0]) * .5, HOOD[1])
# kollar (yenler ve eller) kesilir
XS = .165 * Wd
b = bmesh.new()
b.from_mesh(me)
bmesh.ops.delete(b, geom=[v for v in b.verts if abs(v.co.x) > XS and .42 * H < v.co.z < .82 * H], context='VERTS')
b.to_mesh(me)
b.free()
me.transform(Matrix.Rotation(math.pi, 4, 'Z'))
lo, hi = box(o)
print('judge', lo.round(2), hi.round(2))
# baş
b = bmesh.new(); b.from_mesh(me)
b2 = bmesh.new(); b2.from_mesh(me)
bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z <= ZN], context='VERTS')
bmesh.ops.delete(b2, geom=[v for v in b2.verts if v.co.z > ZN + .03], context='VERTS')
hm = bpy.data.meshes.new('HeadM'); b.to_mesh(hm); b2.to_mesh(me); b.free(); b2.free()
for m in me.materials:
    hm.materials.append(m)
hmo = bpy.data.objects.new('HeadMesh', hm); bpy.context.collection.objects.link(hmo)
for p in hm.polygons:
    p.use_smooth = True
hco = np.array([v.co[:] for v in hm.vertices])
hlo, hhi = hco.min(0), hco.max(0)
HC = Vector((0, 0, ZN))
# göz bağı: göz hizasında beyaz bant, arkada iki uç; ortada küçük ışık (m_eye)
ez = .888 * H
from mathutils.bvhtree import BVHTree
_bv = BVHTree.FromObject(hmo, bpy.context.evaluated_depsgraph_get())
_h = _bv.ray_cast(Vector((0, 5, ez)), Vector((0, -1, 0)))
fy = (_h[0].y if _h[0] is not None else hhi[1] - .2) + .03   # yüzün ön yüzeyi
print('face y', round(fy, 2))
band = []
ring = []
for a in np.linspace(-math.pi * .42, math.pi * .42, 13):     # yüzün önünden geçen yay
    ring.append(Vector((math.sin(a) * .17, fy - .14 + math.cos(a) * .14, ez)))
band.append(lib.tube('Bf', ring, [.055] * len(ring), 'Cloth', 10))
for sd in (-1, 1):
    st = Vector((sd * .16, fy - .12, ez))
    band.append(lib.tube('Bt', [st, st + Vector((sd * .08, -.18, -.25)), st + Vector((sd * .12, -.25, -.55))], [.05, .04, .02], 'Cloth', 6, flat=.4))
gem = lib.blob('Gem', Vector((0, fy + .01, ez + .01)), (.035, .02, .035), 'Ember', sub=2)
head = lib.join('Head', [hmo, gem] + band, HC)
head.scale = (1.22, 1.22, 1.22)

# kollar: geniş yeşim yen, krem astar, ten el
SH = (XS * .98, 0.0, .8 * H)


def arm(name, sd):
    S = Vector((sd * SH[0], SH[1], SH[2]))
    E = S + Vector((sd * .14, .05, -.8))
    Wr = E + Vector((0, .12, -.7))
    ax = (Wr - E).normalized()
    parts = [lib.tube('Up', [S, E], [.2, .2], 'Jade', 14),
             lib.tube('Bell', [E - ax * .1, E.lerp(Wr, .5), Wr + ax * .05], [.2, .26, .36], 'Jade', 22),
             lib.tube('In', [E.lerp(Wr, .6), Wr + ax * .03], [.22, .34], 'Cream', 22),
             lib.tube('Hem', [Wr + ax * .03, Wr + ax * .08], [.37, .37], 'Gold', 22)]
    Hd = Wr + ax * .2
    parts.append(lib.blob('Hand', Hd, (.09, .08, .12), 'Skin'))
    lib.align_mats(parts)
    return lib.join(name, parts, S), Hd


armL, _ = arm('ArmL', -1)
armR, HR = arm('ArmR', 1)
# kılıç: elden öne ve aşağı; geniş, düz çelik ağız, altın balçak
D = Vector((0, .72, -.7)).normalized()
SW = [lib.tube('Grip', [HR - D * .22, HR + D * .1], [.045, .045], 'Leather', 8),
      lib.blob('Pommel', HR - D * .26, (.07, .07, .07), 'Gold'),
      lib.tube('Guard', [HR + D * .12 + Vector((-.32, 0, 0)), HR + D * .12 + Vector((.32, 0, 0))], [.05, .05], 'Gold', 8),
      lib.tube('Blade', [HR + D * .15, HR + D * 1.1, HR + D * 1.85], [.1, .085, .005], 'Steel', 4, smooth=False, flat=.22)]
lib.align_mats(SW)
sword = lib.join('Sword', SW)
# anıtsal terazi: sırttaki sütun, omuzların üstünde kol; kefeler ayrı
ZB = H + .32   # oyunda tepe eski Terazi'yi (4,31 m) aşmasın: kefeler can çubuğuna yaklaşmaz
col = [lib.tube('Col', [Vector((0, -.42, .55 * H)), Vector((0, -.42, ZB - .05))], [.1, .085], 'Gold', 12),
       lib.blob('Knot', Vector((0, -.42, .82 * H)), (.17, .12, .17), 'Gold')]
lib.align_mats(col)
column = lib.join('Column', col)
BW = 2.35
bm = [lib.tube('Bar', [Vector((-BW, -.42, ZB)), Vector((0, -.42, ZB + .12)), Vector((BW, -.42, ZB))], [.075, .11, .075], 'Gold', 12),
      lib.blob('Crest', Vector((0, -.42, ZB + .2)), (.24, .07, .24), 'Gold'),
      lib.tube('Spire', [Vector((0, -.42, ZB + .3)), Vector((0, -.42, ZB + .55))], [.07, .005], 'Gold', 8)]
for sd in (-1, 1):
    bm.append(lib.blob('Fin', Vector((sd * BW, -.42, ZB)), (.12, .12, .12), 'Gold'))
lib.align_mats(bm)
beam = lib.join('Beam', bm, (0, -.42, ZB))
pans = []
for sd, gm, nm in ((-1, 'JadeGem', 'PanL'), (1, 'RoseGem', 'PanR')):
    top = Vector((sd * BW, -.42, ZB - .08))
    rim = top - Vector((0, 0, 1.2))
    parts = []
    for k in range(3):
        a = k * 2 * math.pi / 3
        q = rim + Vector((math.cos(a) * .55, math.sin(a) * .55, 0))
        parts.append(lib.tube('Ch', [top, q], [.02, .02], nm, 4))
    prof = []
    for t in np.linspace(0, 1, 7):
        r = .6 * math.sin(math.pi / 2 * (1 - t)) + .02
        prof.append(rim - Vector((0, 0, .28 * (1 - math.cos(math.pi / 2 * t)) ** .6 * 1.0 + 0)))
    rr = [.62, .6, .55, .46, .34, .2, .03]
    parts.append(lib.tube('Bowl', prof, rr, nm, 22))
    parts.append(lib.tube('Inlay', [rim + Vector((0, 0, -.03)), rim + Vector((0, 0, .01))], [.5, .5], gm, 22))
    lib.align_mats(parts)
    pans.append(lib.join(nm, parts, top))
for oo in [o, head, armL, armR, sword, column, beam] + pans:
    lib.align_mats([oo])
o.name = 'Torso'
for nm in ('Head', 'ArmL', 'ArmR', 'Beam', 'PanL', 'PanR'):
    lib.pivot(bpy.data.objects[nm])
ar = bpy.data.objects['ArmR']
sword.data.transform(Matrix.Translation(-ar.location)); sword.parent = ar; sword.location = (0, 0, 0)
Bm = bpy.data.objects['Beam']
for nm in ('PanL', 'PanR'):
    e = bpy.data.objects[nm]
    w = e.location.copy()
    e.parent = Bm
    e.location = w - Bm.location
lib.report()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'libra_boss.blend'))
lib.export(str(W / 'libra_boss.glb'))
