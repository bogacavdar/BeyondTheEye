# sagittarius.py: Yay boss'u (Okçu Kral), gerçek kentaur. Blender -b -P sagittarius.py -- <iş klasörü (m_horse ve m_archer içerir)>
# At gövdesi ve insan gövdesi ayrı Hunyuan ağlarıdır (m_horse/urn.obj, m_archer/urn.obj); başı ve boynu kesilen atın
# önüne beli kesilen kral oturtulur. Kollar elle zırhlı; sol elde boyunu aşan altın takımyıldız yayı (yıldızlı kiriş),
# 2. evrede yayın kolları yıldız enerjisiyle örülür (Weave). Baş ayrı düğüm ve iri. Ölçü vis içi (oyunda 0.9).
# Ön +Y (oyunda -Z).
import bpy, sys, math, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib

W = Path(sys.argv[sys.argv.index('--') + 1])
lib.reset()
lib.mat('HorseSkin', (150, 110, 200), image=str(W / 'm_horse' / 'horse_tex.png'))
lib.mat('ArcherSkin', (200, 170, 220), image=str(W / 'm_archer' / 'archer_tex.png'))
lib.mat('Armor', (96, 52, 170))
lib.mat('Gold', (222, 176, 76))
lib.mat('Leather', (70, 44, 40))
lib.mat('Ember', (255, 214, 120), glow=4)
lib.mat('String', (255, 236, 180), glow=3)
lib.mat('Weave', (190, 160, 255), glow=3)


def bake_cut(o, pred):
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.delete(b, geom=[v for v in b.verts if pred(v.co)], context='VERTS')
    b.to_mesh(o.data)
    b.free()


def box(o):
    co = np.array([v.co[:] for v in o.data.vertices])
    return co.min(0), co.max(0)


# ---- at ----
horse = lib.load_obj(str(W / 'm_horse' / 'urn.obj'), 'x,-z,y')
lib.clean(horse, .014, 26000, smooth=3)
HH = 3.4
lib.fit(horse, HH, axis=2, base=0)
lib.project(horse, str(W / 'm_horse' / 'horse_tex.png'), 0, 2, mname='HorseSkin')
lo, hi = box(horse)
L = hi[0] - lo[0]
# baş ve boyun (görüntüde solda, üstte) kesilir
XC = lo[0] + float(sys.argv[-1]) * L if sys.argv[-1].replace('.', '', 1).isdigit() else lo[0] + .27 * L
ZC = .56 * HH
bake_cut(horse, lambda c: c.x < XC and c.z > ZC)
# önü +Y: görüntüde at sola (-X) bakar
horse.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'Z'))
lo, hi = box(horse)
# at gövdesinin merkezi y = -0.5'e
horse.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -.5 - (lo[1] + hi[1]) / 2 + .35, 0)))
lo, hi = box(horse)
print('horse', lo.round(2), hi.round(2))
front_y = hi[1]
bvh_h = BVHTree.FromObject(horse, bpy.context.evaluated_depsgraph_get())
hit = bvh_h.ray_cast(Vector((0, front_y - 1.3, 6)), Vector((0, 0, -1)))
withers = 2.3   # bel: eyer oturağının biraz üstü (ışın eyerin kaşına çarpıyor, sabit ölçü)
print('withers', round(withers, 2))

# ---- kral ----
man = lib.load_obj(str(W / 'm_archer' / 'urn.obj'), 'x,-z,y')
lib.clean(man, .011, 30000, smooth=3)
MH = 4.6
lib.fit(man, MH, axis=2, base=0)
lo, hi = box(man)
Wd = hi[0] - lo[0]
lib.project(man, str(W / 'm_archer' / 'archer_tex.png'), 0, 2, mname='ArcherSkin')
me = man.data
uvl = me.uv_layers[0]
ZN = .815 * MH          # boyun
HAIR = (.36, .70, .43, .84)
for p in me.polygons:
    if p.center.z > ZN - .5 and p.normal.y > .2:     # yüz -Y'de; arka yüzler saça
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uu = HAIR[0] + (HAIR[2] - HAIR[0]) * ((v.x - lo[0]) / Wd)
            vv = HAIR[1] + (HAIR[3] - HAIR[1]) * min(max((v.z - (ZN - .5)) / (hi[2] - ZN + .5), 0), 1)
            uvl.data[li].uv = (uu, vv)
ZW = .50 * MH           # bel
XS = .2 * Wd            # kol kesimi
ZS = .735 * MH
bake_cut(man, lambda c: c.z < ZW or (abs(c.x) > XS and c.z < ZS) or c.y > .45)
me.transform(Matrix.Rotation(math.pi, 4, 'Z'))
# bel, atın göğsünün üstüne
MY = front_y - .75
me.transform(Matrix.Translation((0, MY, withers - ZW - .15)))
lo, hi = box(man)
print('man', lo.round(2), hi.round(2))
zneck = ZN + withers - ZW - .15
# baş
b = bmesh.new()
b.from_mesh(me)
b2 = bmesh.new()
b2.from_mesh(me)
HX = .17 * Wd
hd = lambda c: c.z > zneck and abs(c.x) < HX
bmesh.ops.delete(b, geom=[v for v in b.verts if not hd(v.co)], context='VERTS')
bmesh.ops.delete(b2, geom=[v for v in b2.verts if v.co.z > zneck + .03], context='VERTS')   # boyun üstü gövdede kalmaz (arkadaki pelerin artığı)
hm = bpy.data.meshes.new('HeadM')
b.to_mesh(hm)
b2.to_mesh(me)
b.free()
b2.free()
for m in me.materials:
    hm.materials.append(m)
hmo = bpy.data.objects.new('HeadMesh', hm)
bpy.context.collection.objects.link(hmo)
for p in hm.polygons:
    p.use_smooth = True
hc = Vector((0, MY, zneck))
gem = lib.blob('Gem', hc + Vector((0, .25, .55)), (.06, .04, .08), 'Ember', sub=2)
head = lib.join('Head', [hmo, gem], hc)
head.scale = (1.25, 1.25, 1.25)       # baş iri: oyun kamerasında yüz okunsun

# ---- kollar ----
SH = Vector((XS * .95, MY, ZS - .05 + withers - ZW - .15))


def arm(name, sd):
    S = Vector((sd * SH.x, SH.y, SH.z))
    E = S + Vector((sd * .26, .2, -.72))
    R = E + Vector((sd * .02, .4, -.5))
    parts = [lib.tube('Up', [S, E], [.2, .17], 'Armor', 14),
             lib.blob('Elbow', E, (.17, .17, .17), 'Gold'),
             lib.tube('Gaunt', [E + (R - E) * .1, R], [.16, .19], 'Gold', 14),
             lib.blob('Fist', R + (R - E).normalized() * .12, (.13, .12, .15), 'Leather')]
    lib.align_mats(parts)
    return lib.join(name, parts, S), R + (R - E).normalized() * .12


armL, HL = arm('ArmL', -1)
armR, HR = arm('ArmR', 1)
# ---- yay: elden geçen, 45 derece öne eğik (dururken ve gerilince ikisinde de eğik okunur), karnı dışa dönük ----
A = Vector((0, .57, .82)).normalized()
belly = Vector((-1, .25, 0)).normalized()
belly = (belly - A * belly.dot(A)).normalized()
SPAN = 4.7
pts, rad = [], []
for t in np.linspace(-1, 1, 41):
    bend = .7 * (1 - t * t) - .15 * (abs(t) ** 6)          # uçlarda geri kıvrım (recurve)
    pts.append(HL + A * (t * SPAN / 2 + .25) + belly * bend)   # kabza ortanın biraz altında: alt uç yere değmez
    rad.append(.095 * (1 - .55 * abs(t)) + .025 + (.04 if abs(t) < .08 else 0))
bow = [lib.tube('Bow', pts, rad, 'Gold', 10)]
bow.append(lib.tube('Grip', [HL - A * .05, HL + A * .5], [.11, .11], 'Leather', 12))
tipA, tipB = pts[0], pts[-1]
bow.append(lib.tube('String', [tipA, tipB], [.022, .022], 'String', 6))
for i in range(7):
    q = tipA.lerp(tipB, (i + .5) / 7)
    bow.append(lib.blob('Star', q, (.07, .07, .07), 'String', sub=1))
for tp in (tipA, tipB):
    bow.append(lib.blob('Tip', tp, (.13, .13, .13), 'Ember', sub=2))
lib.align_mats(bow)
bowo = lib.join('BowMesh', bow)
# 2. evre: yay kollarını saran üç yıldız enerjisi sarmalı
side = A.cross(belly).normalized()
wv = []
for k in range(3):
    sp = []
    for j, t in enumerate(np.linspace(-.97, .97, 120)):
        bend = .7 * (1 - t * t) - .15 * (abs(t) ** 6)
        c = HL + A * (t * SPAN / 2 + .25) + belly * bend
        a = t * 26 + k * 2.094
        r = .17 * (1 - .4 * abs(t)) + .05
        sp.append(c + side * math.cos(a) * r + belly * math.sin(a) * r)
    wv.append(lib.tube('W', sp, [.03] * len(sp), 'Weave', 5))
lib.align_mats(wv)
weave = lib.join('Weave', wv)
# ---- birleşme ----
torso = lib.join('Torso', [man])
body = lib.join('Horse', [horse])
for o in (body, torso, head, armL, armR, bowo, weave):
    lib.align_mats([o])
for nm in ('Head', 'ArmL', 'ArmR'):
    lib.pivot(bpy.data.objects[nm])
al = bpy.data.objects['ArmL']
for oo in (bowo, weave):
    oo.data.transform(Matrix.Translation(-al.location))
    oo.parent = al
    oo.location = (0, 0, 0)
bowo.name = 'Bow'
lib.report()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'sagittarius_boss.blend'))
lib.export(str(W / 'sagittarius_boss.glb'))
