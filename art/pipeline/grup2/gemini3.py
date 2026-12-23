# gemini3.py: İkizler 3. tur. Blender -b -P gemini3.py -- <iş klasörü (m_twin)> <castor|pollux>
# 3. tur: küre omuz ve eldivenler yerine gövdeye oturan katmanlı, kenarı belirgin plakalar; Polluks'ta parmak boğumlu
# iri zırh eldiven; güneş diskinde altın yüzey ve ışın dişleri (beyaz patlama yok).
# Aynı yüz (ortak Hunyuan başı), iki zıt beden; bir bakışta ayrılsınlar:
#   Kastor: uzun, ince, sırtta yere inen pelerin, uzun kılıç; sırtında sol yarım güneş (DiscL).
#   Polluks: geniş, kısa boyunlu, iri omuz, dev yumruk eldivenleri; sırtında sağ yarım güneş (DiscR).
# Yarım diskler omuz üstünden ve yandan taşar, oyun kamerasına doğru hafif yatıktır (tutulma okunur).
# Çıktı: gemini_<ad>.glb. Ölçü vis içi (oyunda Kastor 1.35, Polluks 1.55; tepe 3,6 m can çubuğunun altında).
import bpy, sys, math, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup1')
import lib

a = sys.argv[sys.argv.index('--') + 1:]
W = Path(a[0])
WHO = a[1]
C = WHO == 'castor'
H = 2.2
lib.reset()
lib.mat('TwinSkin', (200, 200, 220), image=str(W / ('twin_castor.png' if C else 'twin_pollux.png')))
lib.mat('Armor', (190, 200, 225))
lib.mat('Under', (30, 30, 38))
lib.mat('Steel', (215, 222, 235))
lib.mat('Glow', (120, 170, 255), glow=2)
lib.mat('Sun', (255, 214, 120), glow=1.5)
lib.mat('Corona', (255, 240, 200), glow=1)
lib.mat('Ember', (200, 230, 255), glow=4)
lib.mat('Cape', (30, 46, 110))
lib.mat('Trim', (200, 160, 70))
NAMES = list(lib.MATS)


def box(o):
    co = np.array([v.co[:] for v in o.data.vertices])
    return co.min(0), co.max(0)


o = lib.load_obj(str(W / 'urn.obj'), 'x,-z,y')
lib.clean(o, .006, 30000, smooth=3)
lib.fit(o, H, axis=2, base=0)
lo, hi = box(o)
Wd = hi[0] - lo[0]
lib.project(o, str(W / ('twin_castor.png' if C else 'twin_pollux.png')), 0, 2, mname='TwinSkin')
me = o.data
XS = .2 * Wd
b = bmesh.new(); b.from_mesh(me)
bmesh.ops.delete(b, geom=[v for v in b.verts if abs(v.co.x) > XS and .3 * H < v.co.z < .74 * H], context='VERTS')
b.to_mesh(me); b.free()
me.transform(Matrix.Rotation(math.pi, 4, 'Z'))
# baş (ortak yüz) gövdeden ayrılır, sonra gövde kişiye göre biçimlenir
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
# beden: Kastor uzun ve ince, Polluks geniş ve tıknaz
SX, SY, SZ = (.92, 1.3, 1.1) if C else (1.45, 1.6, .86)
me.transform(Matrix.Diagonal((SX, SY, SZ, 1)))
NECK = ZN * SZ - (0 if C else .1)          # Polluks: kısa boyun, baş omuzlara gömülü
hm.transform(Matrix.Translation((0, 0, NECK - ZN)))
head = lib.join('Head', [hmo], (0, 0, NECK))
HSC = 1.15 if C else 1.25
head.data.transform(Matrix.Scale(HSC, 4))
lo, hi = box(o)
print(WHO, 'govde', lo.round(2), hi.round(2), 'boyun', round(NECK, 2))
gem = lib.blob('Star', Vector((0, hi[1] - .02, .69 * H * SZ)), (.07, .035, .07), 'Ember', sub=2)
ZS = .765 * H * SZ
SHX = .44 if C else .72


def bbox(nm, c, size, rot=(0, 0, 0), k='Armor', bev=.025):
    """Kenarı pahlı zırh plakası / parmak boğumu (ham kutu ya da küre değil)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    ob = bpy.context.object
    ob.name = nm
    ob.scale = size
    ob.rotation_euler = rot
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    m = ob.modifiers.new('B', 'BEVEL')
    m.width = bev
    m.segments = 2
    bpy.ops.object.modifier_apply(modifier='B')
    lib._setmats(ob, k)
    return ob


def cap(nm, S, sd, r, th0, th1, ph0, ph1, k='Armor', th=.035, trim=True):
    """Omzun üstüne oturan kubbe ya da lame: kutbu yukarı ve dışa bakan küre kesiti, alt kenarı altın şerit."""
    pole = Vector((sd * .55, 0, 1)).normalized()
    u2 = Vector((0, 1, 0))
    o2 = Vector((sd, 0, 0))
    w2 = (o2 - pole * o2.dot(pole)).normalized()
    rows = []
    for t in np.linspace(th0, th1, 6):
        rows.append([tuple(S + r * (math.cos(t) * pole + math.sin(t) * (math.cos(p) * u2 + math.sin(p) * w2)))
                     for p in np.linspace(ph0, ph1, 17)])
    out = [lib.sheet(nm, rows, k, thick=th)]
    if trim:
        out.append(lib.tube('E', [Vector(p) for p in rows[-1]], [th * .8] * 17, 'Trim', 6))
    return out


def arm(name, sd):
    S = Vector((sd * SHX, 0, ZS))
    L = .82 if C else .66
    E = S + Vector((sd * .04, 0, -L * .52))
    Hn = S + Vector((sd * .05, 0, -L))
    ra = 1.0 if C else 1.45
    parts = [lib.tube('Up', [S, E], [.1 * ra, .09 * ra], 'Under', 12)]
    # omuzluk: üç kat lame, alttan üste küçülür, her birinin kenarı altın şerit
    R0 = (.2 if C else .3)
    P0 = S + Vector((0, 0, -.02))
    parts += cap('Pd', P0, sd, R0, .05, 1.15, 0, 2 * math.pi)                       # kubbe
    parts += cap('L1', P0, sd, R0 * 1.08, 1.1, 1.42, -.35, math.pi + .35)            # 1. lame (dışta)
    parts += cap('L2', P0, sd, R0 * 1.16, 1.38, 1.7, -.2, math.pi + .2)              # 2. lame
    # kol lameleri (üst kol) ve dirsek kanadı
    for t in (.25, .55):
        c = S.lerp(E, t)
        parts.append(lib.tube('Lm', [c + Vector((0, 0, .05)), c - Vector((0, 0, .05))], [.115 * ra, .13 * ra], 'Armor', 14))
        parts.append(lib.tube('Lt', [c - Vector((0, 0, .05)), c - Vector((0, 0, .062))], [.132 * ra, .132 * ra], 'Trim', 14))
    parts += cap('Cp', E + Vector((0, -.03, 0)), sd, .13 * ra, .05, 1.3, -.4, math.pi + .4)   # dirsek kanadı
    # kolluk: koni yerine kenarlı iki plaka ve geniş manşet
    parts.append(lib.tube('Fore', [E + Vector((0, 0, -.06)), Hn + Vector((0, 0, .12))], [.105 * ra, .125 * ra], 'Armor', 12))
    parts.append(lib.tube('Cf', [Hn + Vector((0, 0, .14)), Hn + Vector((0, 0, .06))], [.135 * ra, .16 * ra], 'Armor', 14))
    parts.append(lib.tube('Ct', [Hn + Vector((0, 0, .06)), Hn + Vector((0, 0, .045))], [.162 * ra, .162 * ra], 'Trim', 14))
    parts.append(bbox('Ridge', E.lerp(Hn, .5) + Vector((sd * .1 * ra, .0, 0)), (.03, .12 * ra, .3), k='Trim', bev=.01))
    if C:   # Kastor: ince zırh eldiven (kılıcı tutar)
        parts.append(bbox('Hb', Hn + Vector((0, .02, -.02)), (.12, .14, .12)))
        for j in range(4):
            parts.append(bbox('F', Hn + Vector((-.045 + .03 * j, .1, -.06)), (.028, .05, .07), (.4, 0, 0), bev=.008))
    lib.align_mats(parts)
    return lib.join(name, parts, S), Hn


armL, HL = arm('ArmL', -1)
armR, HR = arm('ArmR', 1)
extra = []
if C:
    F = Vector((0, 1, 0))     # uzun yıldız kılıcı: elden öne
    sw = [lib.tube('Guard', [HR + Vector((-.2, .02, 0)), HR + Vector((.2, .02, 0))], [.04, .04], 'Armor', 8),
          lib.tube('Blade', [HR + F * .05, HR + F * 1.05, HR + F * 1.7], [.085, .07, .005], 'Steel', 4, smooth=False, flat=.25),
          lib.tube('Fuller', [HR + F * .1 + Vector((0, 0, .002)), HR + F * 1.4], [.026, .012], 'Glow', 4, smooth=False, flat=1.6),
          lib.blob('Pom', HR - F * .14, (.055,) * 3, 'Armor')]
    lib.align_mats(sw)
    extra.append(lib.join('Sword', sw, HR))
    # pelerin: omuzlardan yere, arkada geniş ve dalgalı
    rows = []
    for t in np.linspace(0, 1, 12):
        z = ZS + .05 - t * (ZS - .04)
        rx = .5 + .32 * t
        rows.append([(math.sin(az) * rx, lo[1] - .04 + math.cos(az) * (.18 + .25 * t) - .02, z + .03 * math.sin(az * 5) * t)
                     for az in np.linspace(math.radians(110), math.radians(250), 17)])
    cape = lib.sheet('Cape', rows, 'Cape', thick=.04)
    lib.align_mats([cape])
else:
    for nm, Hn in (('FistL', HL), ('FistR', HR)):   # dev zırh eldiven: el sırtı plakası, iki boğumlu dört parmak, başparmak
        sdx = -1 if nm == 'FistL' else 1
        G = Hn + Vector((0, .04, -.12))
        fp = [bbox('Back', G + Vector((0, -.03, .02)), (.44, .32, .38), (-.1, 0, 0))]
        fp.append(bbox('Plate', G + Vector((0, -.06, .25)), (.46, .32, .1), (-.3, 0, 0), k='Trim'))
        for j in range(4):
            x = (-.15 + .1 * j)
            fp.append(bbox('P1', G + Vector((x, .13, .06)), (.09, .14, .13), (0, 0, 0)))           # boğum sırası (önde)
            fp.append(bbox('P2', G + Vector((x, .11, -.1)), (.085, .13, .1), (-.5, 0, 0)))         # içe kıvrık parmak (sıkılı yumruk)
            fp.append(bbox('Kn', G + Vector((x, .205, .08)), (.07, .02, .07), (0, 0, 0), k='Glow', bev=.01))   # boğum ışığı
        fp.append(bbox('Th', G + Vector((-sdx * .23, .12, -.02)), (.09, .16, .1), (.4, 0, -sdx * .5)))
        fp.append(lib.tube('Cuff', [Hn + Vector((0, 0, .3)), Hn + Vector((0, 0, .1))], [.24, .29], 'Armor', 16))
        fp.append(lib.tube('CuT', [Hn + Vector((0, 0, .1)), Hn + Vector((0, 0, .08))], [.295, .295], 'Trim', 16))
        lib.align_mats(fp)
        extra.append(lib.join(nm, fp, Hn))
# yarım güneş: sırtta, omzun üstünden ve dışından taşar; kameraya doğru 25° yatık
sd = -1 if C else 1
DC = Vector((0, lo[1] - .12, 1.5 if C else 1.22))
DR = 1.0 if C else .95
TILT = Matrix.Translation(DC) @ Matrix.Rotation(math.radians(-25), 4, 'X') @ Matrix.Translation(-DC)
angs = np.linspace(math.pi / 2, math.pi * 1.5, 25) if sd < 0 else np.linspace(-math.pi / 2, math.pi / 2, 25)
v, f, ks = [], [], []
for yy in (0.0, -.06):
    for a_ in angs:
        v.append(DC + Vector((math.cos(a_) * DR, yy, math.sin(a_) * DR)))
n = len(angs)
f.append(tuple(range(n))[::-1]); ks.append('Sun')
f.append(tuple(range(n, 2 * n))); ks.append('Sun')
for i in range(n - 1):
    f.append((i, i + 1, n + i + 1, n + i)); ks.append('Corona')
f.append((n - 1, 0, n, 2 * n - 1)); ks.append('Sun')
d = lib.obj('D', v, f, 0)
lib.align_mats([d])
for p, k in zip(d.data.polygons, ks):
    p.material_index = NAMES.index(k)
parts = [d, lib.tube('Rim', [DC + Vector((math.cos(a_) * DR, .02, math.sin(a_) * DR)) for a_ in angs], [.05] * n, 'Corona', 8)]
parts.append(lib.tube('In', [DC + Vector((math.cos(a_) * DR * .62, .03, math.sin(a_) * DR * .62)) for a_ in angs], [.03] * n, 'Trim', 8))
# ışın dişleri: altın, düz üçgen, kenar boyunca sık; tepede kısa (can çubuğu)
for j, a_ in enumerate(np.linspace(angs[0], angs[-1], 19)[1:-1]):
    up = math.sin(a_)
    L = (.32 if j % 2 == 0 else .2) * (1 - .6 * max(0.0, up))
    dirv = Vector((math.cos(a_), 0, math.sin(a_)))
    side = Vector((-math.sin(a_), 0, math.cos(a_)))
    p0 = DC + dirv * (DR + .02)
    tv = [p0 + side * .07, p0 - side * .07, p0 + dirv * L]
    v2 = [p + Vector((0, yy, 0)) for yy in (.03, -.03) for p in tv]
    tri = lib.obj('T', v2, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], NAMES.index('Sun'))
    parts.append(tri)
lib.align_mats(parts)
disc = lib.join('DiscL' if C else 'DiscR', parts, DC)
disc.data.transform(Matrix.Rotation(math.radians(-25), 4, 'X'))
o.name = 'Torso'
body_parts = [o, gem] + ([cape] if C else [])
lib.align_mats(body_parts)
torso = lib.join('Torso', body_parts)
lib.align_mats([torso, head, armL, armR, disc] + extra)
names = ['Head', 'ArmL', 'ArmR', disc.name] + [e.name for e in extra]
for nm in names:
    lib.pivot(bpy.data.objects[nm])
for e in extra:
    ch = bpy.data.objects[e.name.replace('Mesh', '')]
    par = bpy.data.objects['ArmR' if ch.name in ('Sword', 'FistR') else 'ArmL']
    w = ch.location.copy()
    ch.parent = par
    ch.location = w - par.location
lib.report()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / ('gemini_%s.blend' % WHO)))
lib.export(str(W / ('gemini_%s.glb' % WHO)))
