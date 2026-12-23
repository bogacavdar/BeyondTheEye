# virgo.py: Başak boss'u (Hasat Bakiresi). Blender -b -P virgo.py -- <iş klasörü>
# Gövde: Hunyuan (m_virgo/urn.obj) + konsept görüntüsünün önden yansıtması; baş boyundan ayrı düğüm.
# Elle: iki geniş yenli kol (ArmL, ArmR), sağ elde büyük ve düz hasat orağı (2. evre zümrüt kristal: Crystal),
# nane yeşili katmanlı kanatlar (WingL, WingR), maskede ışıyan göz yarıkları (m_eye).
# Ölçü: vis içi (oyunda vis.scale 0.8). Ön +Y (oyunda -Z).
import bpy, sys, math
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib

W = Path(sys.argv[sys.argv.index('--') + 1])
H = 4.7   # 2. grup: tepe alçaldı (duruş karesinde baş can çubuğuna değiyordu)
lib.reset()
lib.mat('VirgoSkin', (230, 235, 225), image=str(W / 'virgo_tex2.png'))
lib.mat('Porcelain', (238, 236, 230))
lib.mat('Sleeve', (226, 228, 218))
lib.mat('Lining', (120, 196, 170))
lib.mat('Feather', (168, 222, 200))
lib.mat('FeatherTip', (226, 244, 236))
lib.mat('Blade', (205, 214, 226))
lib.mat('Shaft', (92, 70, 52))
lib.mat('Gold', (214, 172, 80))
lib.mat('Ember', (120, 255, 230), glow=4)
lib.mat('Crystal', (40, 220, 130), glow=2)

o = lib.load_obj(str(W / 'urn.obj'), 'x,-z,y')
lib.clean(o, .012, 30000, smooth=3)
lib.fit(o, H, axis=2, base=0)
co = np.array([v.co[:] for v in o.data.vertices])
lo, hi = co.min(0), co.max(0)
Wd = hi[0] - lo[0]
lib.project(o, str(W / 'virgo_tex2.png'), 0, 2, mname='VirgoSkin')
# başın arkası: yüz yerine saç (görüntüde saç bölgesi)
HAIR = (.40, .80, .46, .88)   # u0 v0 u1 v1
me = o.data
uvl = me.uv_layers[0]
zneck = lo[2] + .775 * H
for p in me.polygons:
    c = p.center
    if c.z > zneck - .15 and p.normal.y > .15:      # yüz -Y'de; +Y'ye bakan baş yüzeyleri arka
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uu = HAIR[0] + (HAIR[2] - HAIR[0]) * ((v.x - lo[0]) / Wd)
            vv = HAIR[1] + (HAIR[3] - HAIR[1]) * ((v.z - zneck) / (hi[2] - zneck + 1e-6))
            uvl.data[li].uv = (uu, min(max(vv, .01), .99))
# kollar: omuzdan dışarıdaki yatay kol ve eller kesilir; aşağı sarkan yen parçaları kalır
XS = .19 * Wd
ZA = lo[2] + .47 * H
import bmesh
b = bmesh.new()
b.from_mesh(me)
cut = [v for v in b.verts if abs(v.co.x) > XS and v.co.z > ZA]
bmesh.ops.delete(b, geom=cut, context='VERTS')
b.to_mesh(me)
b.free()
# yüz -Y'den +Y'ye
me.transform(Matrix.Rotation(math.pi, 4, 'Z'))
co = np.array([v.co[:] for v in me.vertices])
lo, hi = co.min(0), co.max(0)
print('body', lo.round(2), hi.round(2))
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
# maske göz yarıkları: görüntüde gözler v ~ .885, u ~ .5 -+ .035
eyes = []
for sd in (-1, 1):
    x = sd * .035 * Wd
    z = lo[2] + .885 * H
    hit = bvh.ray_cast(Vector((x, 3, z)), Vector((0, -1, 0)))
    p = hit[0] if hit[0] is not None else Vector((x, .3, z))
    eyes.append(lib.blob('Eye', p + Vector((0, .01, 0)), (.07, .025, .022), 'Ember', (0, -sd * .25, 0), 2))
# baş ve gövde ayrımı (boyun)
b = bmesh.new()
b.from_mesh(me)
hv = [v for v in b.verts if v.co.z <= zneck]
b2 = bmesh.new()
b2.from_mesh(me)
bmesh.ops.delete(b2, geom=[v for v in b2.verts if v.co.z > zneck + .02], context='VERTS')
bmesh.ops.delete(b, geom=hv, context='VERTS')
headm = bpy.data.meshes.new('HeadM')
b.to_mesh(headm)
b2.to_mesh(me)
b.free()
b2.free()
for m in me.materials:
    headm.materials.append(m)
head = bpy.data.objects.new('HeadMesh', headm)
bpy.context.collection.objects.link(head)
for p in headm.polygons:
    p.use_smooth = True
head = lib.join('Head', [head] + eyes, (0, 0, zneck))
lib.align_mats([head])
torso = o
torso.name = 'Torso'
lib.align_mats([torso])

# kollar: omuzdan sarkan geniş yenler (dış beyaz, iç nane astar), porselen el
SH = (XS * .92, -.02, lo[2] + .66 * H)
def arm(name, sd, hand_dir=(0, .25, -1)):
    S = Vector((sd * SH[0], SH[1], SH[2]))
    E = S + Vector((sd * .12, .05, -.85))
    Wr = E + Vector((sd * .02, .12, -.75))
    parts = [lib.tube('Upper', [S, S.lerp(E, .5), E], [.2, .19, .18], 'Sleeve', 14)]
    ax = (Wr - E).normalized()
    parts.append(lib.tube('Bell', [E - ax * .1, E.lerp(Wr, .4), E.lerp(Wr, .85), Wr + ax * .05], [.2, .3, .46, .52], 'Sleeve', 22))
    parts.append(lib.tube('BellIn', [E.lerp(Wr, .5), Wr + ax * .02], [.3, .47], 'Lining', 22))
    parts.append(lib.tube('Hem', [Wr + ax * .02, Wr + ax * .08], [.53, .53], 'Lining', 22))
    Hd = Wr + ax * .2
    parts.append(lib.blob('Hand', Hd, (.1, .08, .13), 'Porcelain'))
    for j in range(4):
        q = Hd + Vector((sd * (j - 1.5) * .045, .04, -.06))
        parts.append(lib.tube('Finger', [q, q + Vector((0, .05, -.14))], [.025, .015], 'Porcelain', 6))
    lib.align_mats(parts)
    o = lib.join(name, parts, S)
    return o, Hd
armL, _ = arm('ArmL', -1)
armR, HR = arm('ArmR', 1)
# orak: elden geçen sap, tepede başın üstüne kıvrılan büyük düz ağız (ön düzlemde: kameraya yüzünü verir)
top = Vector((HR.x + .05, HR.y + .02, H + .15))
bot = Vector((HR.x, HR.y, .35))
sc = [lib.tube('Shaft', [bot, HR, top], [.06, .06, .055], 'Shaft', 10)]
sc.append(lib.tube('Ferrule', [top - Vector((0, 0, .25)), top + Vector((0, 0, .05))], [.085, .085], 'Gold', 12))
sc.append(lib.tube('Grip', [HR - Vector((0, 0, .2)), HR + Vector((0, 0, .2))], [.075, .075], 'Gold', 12))
# ağız: dış kenar büyük yay, iç kenar küçük yay; uç başın sol üstünde
outer, inner = [], []
CX, CZ = top.x - 1.15, top.z - .95
for t in np.linspace(0, 1, 26):
    a = math.radians(12 + 118 * t)
    ro = 1.55 * (1 - .05 * t)
    ri = 1.55 - .5 * (1 - t) ** .8 - .02
    outer.append(Vector((CX + math.cos(a) * ro, top.y + .02, CZ + math.sin(a) * ro * .78)))
    inner.append(Vector((CX + math.cos(a) * ri, top.y + .02, CZ + math.sin(a) * ri * .78 - .02)))
rows = [[tuple(outer[i].lerp(inner[i], s)) for s in np.linspace(0, 1, 5)] for i in range(len(outer))]
blade = lib.sheet('Blade', rows, 'Blade', thick=.05)
sc.append(blade)
# 2. evre: ağzın iç kenarına dizilen zümrüt kristaller
cr = []
for i in range(2, len(inner) - 1, 2):
    p = inner[i]
    q = outer[i]
    n = (p - q).normalized()
    L = .18 + .08 * math.sin(i)
    cr.append(lib.tube('Cr', [p - n * .05, p + n * L * .6, p + n * L], [.07, .05, .005], 'Crystal', 6, smooth=False))
crystal = lib.join('Crystal', cr)
lib.align_mats(sc + [crystal])
scythe = lib.join('ScytheMesh', sc)
# kanatlar: sırttan yukarı ve dışa açılan üç katlı tüy yelpazesi
def feather(base, d, n, L, w, k):
    """Yuvarlak uçlu, hafif kıvrık tüy levhası: d yönünde L boy, n düzlem normali."""
    side = d.cross(n).normalized()
    rows = []
    for t in np.linspace(0, 1, 9):
        wt = w * (math.sin(math.pi * min(t * 1.15, 1.0)) ** .55 * (1 - .25 * t) + .08)
        c = base + d * L * t + n * (.06 * math.sin(t * math.pi))
        rows.append([tuple(c + side * wt * s - n * .03 * s * s) for s in np.linspace(-1, 1, 4)])
    return lib.sheet('F', rows, k, thick=.025)


def wing(name, sd):
    """Sırttan yukarı ve dışa açılan üç katlı kanat: uzun birincil tüyler, orta ikinciller, kısa örtü tüyleri."""
    R = Vector((sd * .35, -.4, lo[2] + .7 * H))
    n = Vector((0, -1, .15)).normalized()
    fs = []
    for row, (cnt, L, w, k) in enumerate([(9, 1.95, .26, 'Feather'), (8, 1.35, .27, 'Feather'), (7, .75, .26, 'FeatherTip')]):
        for j in range(cnt):
            t = j / (cnt - 1)
            ang = math.radians(-25 + 115 * t)
            d = Vector((sd * math.cos(ang), -.12, math.sin(ang))).normalized()
            base = R + Vector((sd * (.15 + .5 * t), -.05 - .04 * row, .25 * t)) + n * (-.03 * row)
            fs.append(feather(base, d, n, L * (1 - .3 * t), w, k))
    lib.align_mats(fs)
    return lib.join(name, fs, R)


wl = wing('WingL', -1)
wr = wing('WingR', 1)
for o2 in (torso, head, armL, armR, wl, wr):
    lib.align_mats([o2])
for nm in ('Head', 'ArmL', 'ArmR', 'WingL', 'WingR'):
    lib.pivot(bpy.data.objects[nm])
# orak ve kristal sağ kolun altında
ar = bpy.data.objects['ArmR']
for oo in (scythe, crystal):
    oo.data.transform(Matrix.Translation(-ar.location))
    oo.parent = ar
    oo.location = (0, 0, 0)
scythe.name = 'Scythe'
lib.report()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'virgo_boss.blend'))
lib.export(str(W / 'virgo_boss.glb'))
