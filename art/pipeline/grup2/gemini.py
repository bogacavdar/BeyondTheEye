# gemini.py: İkizler (Kastor ve Polluks) ortak modeli. Blender -b -P gemini.py -- <iş klasörü (m_twin)>
# Tek gövde (Hunyuan zırhlı ikiz, aynı yüz); oyunda doku değişir: Kastor mavi (twin_castor), Polluks altın (twin_pollux).
# Elle: zırhlı kollar (ArmL, ArmR), Kastor'un kılıcı (ArmR/Sword), Polluks'un yumrukları (ArmL/FistL, ArmR/FistR),
# sırtta birbirini tamamlayan yarım güneş diskleri (DiscL Kastor'un, DiscR Polluks'un). Oyun gereksizleri gizler.
# Ölçü vis içi (oyunda Kastor 1.35, Polluks 1.55; tepe can çubuğunun 3,6 m altında kalır). Ön +Y (oyunda -Z).
import bpy, sys, math, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup1')
import lib

W = Path(sys.argv[sys.argv.index('--') + 1])
H = 2.2
lib.reset()
lib.mat('TwinSkin', (200, 200, 220), image=str(W / 'twin_castor.png'))
lib.mat('Armor', (190, 200, 225))
lib.mat('Under', (30, 30, 38))
lib.mat('Steel', (215, 222, 235))
lib.mat('Glow', (120, 170, 255), glow=2)
lib.mat('Sun', (255, 214, 120), glow=1.5)
lib.mat('Corona', (255, 240, 200), glow=1)
lib.mat('Ember', (200, 230, 255), glow=4)


def box(o):
    co = np.array([v.co[:] for v in o.data.vertices])
    return co.min(0), co.max(0)


o = lib.load_obj(str(W / 'urn.obj'), 'x,-z,y')
lib.clean(o, .006, 30000, smooth=3)
lib.fit(o, H, axis=2, base=0)
lo, hi = box(o)
Wd = hi[0] - lo[0]
lib.project(o, str(W / 'twin_castor.png'), 0, 2, mname='TwinSkin')
me = o.data
# kollar kesilir (omuz zırhları kalır)
XS = .2 * Wd
b = bmesh.new()
b.from_mesh(me)
bmesh.ops.delete(b, geom=[v for v in b.verts if abs(v.co.x) > XS and .3 * H < v.co.z < .74 * H], context='VERTS')
b.to_mesh(me)
b.free()
me.transform(Matrix.Rotation(math.pi, 4, 'Z'))
me.transform(Matrix.Diagonal((1.12, 1.5, 1, 1)))   # ince Hunyuan gövdesine kütle: oyun kamerasında iri okunsun
lo, hi = box(o)
print('twin', lo.round(2), hi.round(2), 'Wd', round(Wd, 2))
# baş
ZN = .865 * H
b = bmesh.new(); b.from_mesh(me)
b2 = bmesh.new(); b2.from_mesh(me)
bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z <= ZN or abs(v.co.x) > .16 * Wd], context='VERTS')
bmesh.ops.delete(b2, geom=[v for v in b2.verts if v.co.z > ZN + .02 and abs(v.co.x) <= .16 * Wd], context='VERTS')
hm = bpy.data.meshes.new('HeadM'); b.to_mesh(hm); b2.to_mesh(me); b.free(); b2.free()
for m in me.materials:
    hm.materials.append(m)
hmo = bpy.data.objects.new('HeadMesh', hm); bpy.context.collection.objects.link(hmo)
for p in hm.polygons:
    p.use_smooth = True
HC = Vector((0, 0, ZN))
head = lib.join('Head', [hmo], HC)
head.scale = (1.2, 1.2, 1.2)
# göğüste yıldız (m_eye)
gem = lib.blob('Star', Vector((0, hi[1] - .02, .69 * H)), (.06, .03, .06), 'Ember', sub=2)
# kollar
SH = (.46, 0.0, .765 * H)


def arm(name, sd):
    S = Vector((sd * SH[0], SH[1], SH[2]))
    E = S + Vector((sd * .04, 0, -.4))
    Hn = S + Vector((sd * .05, 0, -.74))
    parts = [lib.tube('Up', [S, E], [.11, .1], 'Under', 12),
             lib.blob('Pd', S + Vector((sd * .03, 0, .02)), (.19, .17, .15), 'Armor'),
             lib.blob('Elb', E, (.1, .1, .1), 'Armor'),
             lib.tube('Fore', [E + Vector((0, 0, -.04)), Hn + Vector((0, 0, .06))], [.11, .13], 'Armor', 12),
             lib.blob('Hand', Hn, (.08, .08, .09), 'Under')]
    lib.align_mats(parts)
    return lib.join(name, parts, S), Hn


armL, HL = arm('ArmL', -1)
armR, HR = arm('ArmR', 1)
# Kastor'un kılıcı: elden öne (eski modeldeki gibi), çelik ağız, mavi ışık oluğu
F = Vector((0, 1, 0))
sw = [lib.tube('Guard', [HR + Vector((-.17, .02, 0)), HR + Vector((.17, .02, 0))], [.035, .035], 'Armor', 8),
      lib.tube('Blade', [HR + F * .05, HR + F * .85, HR + F * 1.4], [.075, .065, .005], 'Steel', 4, smooth=False, flat=.25),
      lib.tube('Fuller', [HR + F * .1 + Vector((0, 0, .002)), HR + F * 1.15], [.022, .012], 'Glow', 4, smooth=False, flat=1.6),
      lib.blob('Pom', HR - F * .12, (.05, .05, .05), 'Armor')]
lib.align_mats(sw)
sword = lib.join('Sword', sw, HR)
# Polluks'un yumrukları: iri zırh eldiven, parlayan boğum bandı
fists = []
for nm, Hn in (('FistL', HL), ('FistR', HR)):
    fp = [lib.blob('G', Hn + Vector((0, .02, -.02)), (.17, .17, .17), 'Armor'),
          lib.tube('K', [Hn + Vector((-.15, .12, -.04)), Hn + Vector((.15, .12, -.04))], [.06, .06], 'Glow', 10),
          lib.tube('Cuff', [Hn + Vector((0, 0, .2)), Hn + Vector((0, 0, .1))], [.15, .17], 'Armor', 14)]
    lib.align_mats(fp)
    fists.append(lib.join(nm, fp, Hn))
# yarım güneş diskleri: sırtta omuz hizasında; Kastor solu, Polluks sağı taşır, yan yana tam güneş olur
DC = Vector((0, lo[1] - .1, 1.48))
DR = .55
names = list(lib.MATS)


def half_disc(nm, sd):
    angs = np.linspace(math.pi / 2, math.pi * 1.5, 19) if sd < 0 else np.linspace(-math.pi / 2, math.pi / 2, 19)
    v, f, ks = [], [], []
    for yy in (0.0, -.06):
        for a in angs:
            v.append(DC + Vector((math.cos(a) * DR, yy, math.sin(a) * DR)))
    n = len(angs)
    f.append(tuple(range(n))[::-1]); ks.append('Sun')
    f.append(tuple(range(n, 2 * n))); ks.append('Sun')
    for i in range(n - 1):
        f.append((i, i + 1, n + i + 1, n + i)); ks.append('Corona')
    f.append((n - 1, 0, n, 2 * n - 1)); ks.append('Sun')
    d = lib.obj('D', v, f, 0)
    lib.align_mats([d])
    for p, k in zip(d.data.polygons, ks):
        p.material_index = names.index(k)
    parts = [d]
    # kenar halkası ve ışınlar (üç uzun, iki kısa: uzaktan güneş okunsun)
    parts.append(lib.tube('Rim', [DC + Vector((math.cos(a) * DR, -.03, math.sin(a) * DR)) for a in angs], [.045] * n, 'Corona', 8))
    for j, a in enumerate(angs[2:-1:3]):
        L = .24 if j % 2 == 0 else .15
        p0 = DC + Vector((math.cos(a) * (DR + .02), -.03, math.sin(a) * (DR + .02)))
        parts.append(lib.tube('Ray', [p0, p0 + Vector((math.cos(a), 0, math.sin(a))) * L], [.07, .005], 'Corona', 4, smooth=False, flat=.35))
    lib.align_mats(parts)
    return lib.join(nm, parts, DC)


discs = [half_disc('DiscL', -1), half_disc('DiscR', 1)]
o.name = 'Torso'
lib.align_mats([o, head, gem, armL, armR, sword] + fists + discs)
gem.parent = None
for nm in ('Head', 'ArmL', 'ArmR', 'Sword', 'FistL', 'FistR', 'DiscL', 'DiscR'):
    lib.pivot(bpy.data.objects[nm])
for ch, par in (('Sword', 'ArmR'), ('FistL', 'ArmL'), ('FistR', 'ArmR')):
    e = bpy.data.objects[ch]
    p = bpy.data.objects[par]
    w = e.location.copy()
    e.parent = p
    e.location = w - p.location
lib.report()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'gemini_twin.blend'))
lib.export(str(W / 'gemini_twin.glb'))
