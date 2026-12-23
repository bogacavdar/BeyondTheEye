# Kova boss (Fırtına Efendisi, konsept A). Blender -b -P forge.py: analitik gövde, el yapımı baş, kollar ve testi.
# Eksen: Blender +Y ön (oyunda -Z), +X testi tarafı (önden bakınca ekranın solu), Z yukarı. Ölçü: vis içi metre
# (oyunda vis.scale 0.95 ve süzülme +0.05..+0.45). Tepe yerel 4.0'ı geçmez (oyunda en çok ~4.25 m).
# Parçalar ve dönüş noktaları: Torso (0), Head (baş merkezi), ArmL/ArmR (omuz), Urn (omuz üstü; oyunda rotation.z
# -0.5 dinlenme, -1.9 döküş). Urn altında Cracks (ikinci evre) ve Mouth (su çıkış noktası).
import bpy, bmesh, math
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
NAMES = ['Robe', 'Steel', 'Skin', 'Gold', 'Beard', 'Ember', 'Spark', 'Crack', 'Water']
BASE = 5   # ilk beşi tek dokulu malzemede (Obsidian) birleşir


def mat(name, rgb, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    c = tuple((v / 255) ** 2.2 for v in rgb) + (1,)
    b.inputs['Base Color'].default_value = c
    if glow:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = glow
    return m


MATS = [mat('Robe', (92, 40, 165)), mat('Steel', (58, 62, 76)), mat('Skin', (88, 92, 112)), mat('Gold', (190, 150, 80)),
        mat('Beard', (20, 20, 28)), mat('Ember', (150, 240, 255), 4), mat('Spark', (90, 200, 255), 2),
        mat('Crack', (120, 225, 255), 3), mat('Water', (14, 40, 90), .5)]
K = {n: i for i, n in enumerate(NAMES)}


def obj(name, v, f, k):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(int(i) for i in t) for t in f])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    for m in MATS:
        me.materials.append(m)
    ks = k if hasattr(k, '__len__') else [k] * len(me.polygons)
    for p, kk in zip(me.polygons, ks):
        p.material_index = int(kk)
        p.use_smooth = True
    return o


def fix(o):
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    b.to_mesh(o.data)
    b.free()


def join(name, parts, origin):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    o.data.name = name
    fix(o)
    o.data.transform(Matrix.Translation(-Vector(origin)))
    o.location = Vector(origin)
    return o


def rings(rows, flat=False, cap_top=True):
    """rows: [(merkez (3), u ekseni, v ekseni, [yarıçaplar...] ya da (a,b), k veya k listesi)]; halkalar arası dörtgen."""
    v = []
    f = []
    ks = []
    n = None
    for c, u, w, rad, k in rows:
        if n is None:
            n = len(rad) if len(rad) > 2 else 32
        for i in range(n):
            a = 2 * math.pi * i / n
            if len(rad) == 2:
                p = np.array(c) + np.array(u) * math.cos(a) * rad[0] + np.array(w) * math.sin(a) * rad[1]
            else:
                p = np.array(c) + (np.array(u) * math.cos(a) + np.array(w) * math.sin(a)) * rad[i]
            v.append(p)
    R = len(rows)
    for r in range(R - 1):
        for i in range(n):
            j = (i + 1) % n
            f.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i))
            k = rows[r][4]
            ks.append(k[i] if hasattr(k, '__len__') else k)
    f.append(tuple(range(n))[::-1])
    ks.append(rows[0][4] if not hasattr(rows[0][4], '__len__') else rows[0][4][0])
    if cap_top:
        f.append(tuple((R - 1) * n + i for i in range(n)))
        ks.append(rows[-1][4] if not hasattr(rows[-1][4], '__len__') else rows[-1][4][0])
    return v, f, ks


def blob(name, c, s, k, rot=(0, 0, 0), sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=c)
    o = bpy.context.object
    o.name = name
    o.scale = s
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for m in MATS:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.material_index = k
        p.use_smooth = True
    return o


def tube(name, pts, radii, k, n=10, smooth=True):
    pts = [Vector(p) for p in pts]
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
        s = t.cross(ref).normalized()
        u = t.cross(s)
        rows.append((tuple(p), tuple(s), tuple(u), (radii[i], radii[i]), k))
    v, f, ks = rings(rows)
    o = obj(name, v, f, ks)
    for p in o.data.polygons:
        p.use_smooth = smooth
    return o


def ribbon(name, pts, widths, thick, k, normal):
    """Keskin kırık yıldırım kolu: yassı, köşeli şerit (düz gölgeli)."""
    pts = [Vector(p) for p in pts]
    nrm = Vector(normal).normalized()
    v = []
    f = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = t.cross(nrm).normalized()
        w = widths[i]
        th = thick * (w / widths[0]) ** .5
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(p + s * w * a + nrm * th * b)
    for i in range(len(pts) - 1):
        for e in range(4):
            q = (e + 1) % 4
            f.append((i * 4 + e, i * 4 + q, (i + 1) * 4 + q, (i + 1) * 4 + e))
    f.append((3, 2, 1, 0))
    L = len(pts) - 1
    f.append((L * 4, L * 4 + 1, L * 4 + 2, L * 4 + 3))
    o = obj(name, v, f, k)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def smooth01(a):
    a = min(max(a, 0.0), 1.0)
    return a * a * (3 - 2 * a)


# ------------------------------------------------------------------ cüppe (Torso)
PROF = [(.12, .03, .03), (.3, .12, .09), (.6, .3, .2), (1.0, .52, .32), (1.4, .68, .4), (1.8, .74, .44), (2.1, .68, .43),
        (2.16, .63, .41), (2.42, .62, .41), (2.5, .66, .42), (2.75, .74, .44), (2.92, .66, .4), (3.0, .4, .28),
        (3.06, .19, .16)]
zs = np.array([p[0] for p in PROF])
N = 72
rows = []
Z = np.linspace(.12, 3.06, 150)
for z in Z:
    w = np.interp(z, zs, [p[1] for p in PROF])
    d = np.interp(z, zs, [p[2] for p in PROF])
    tail = max(0.0, (1.15 - z) / 1.03)
    cy = -.28 * tail ** 2          # uç geriye kıvrılır
    cx = .07 * math.sin(tail * 2.2)
    twist = .55 * tail ** 1.6
    amp = .055 * smooth01((2.12 - z) / .9) * (1 - .4 * tail) + .012 * smooth01((z - 2.45) / .2) * smooth01((2.9 - z) / .2)
    rad = []
    kk = []
    for i in range(N):
        a = 2 * math.pi * i / N
        aa = a + twist
        fold = (.5 + .5 * math.cos(13 * aa + .7 * math.sin(3 * aa))) ** 1.5 - .35
        r = 1 + amp * fold / max(w, .2) * 2.2
        rad.append(r)
        # malzeme: kuşak, göğüs açıklığı (V), altın şeritler
        x = math.cos(a)
        y = math.sin(a)          # +y ön
        k = K['Robe']
        if 2.16 <= z <= 2.42:
            k = K['Steel']
            if z < 2.19 or z > 2.39:
                k = K['Gold']
        front = y > 0
        vx = abs(x * w)
        if front and z > 2.42 and vx < (z - 2.42) * .5:
            k = K['Skin']
        elif front and z > 2.42 and vx < (z - 2.42) * .5 + .045:
            k = K['Gold']
        # etek kenarı ve önde altın şerit
        if front and z < 2.16 and abs(vx) < .035 and z > .5:
            k = K['Gold']
        kk.append(k)
    rows.append(((cx, cy, z), (w, 0, 0), (0, d, 0), rad, kk))
v, f, ks = rings(rows)
robe = obj('Robe', v, f, ks)
# omuz pelerini: iki yanda üç kat sert omuzluk (çelik, altın kenar) ve başın arkasında dik yaka
parts = [robe]
for sd in (-1, 1):
    for j in range(3):
        c = (sd * (.66 + j * .14), -.02, 2.98 - j * .13)
        o = blob('Pauldron', c, (.36 - j * .03, .4 - j * .04, .14), K['Steel'], (0, sd * (.35 + j * .12), 0))
        parts.append(o)
        g = tube('PauldronRim', [(c[0] - sd * .02, c[1] + .38 - j * .04, c[2] - .07), (c[0] + sd * .3, c[1] + .1, c[2] - .14),
                                 (c[0] + sd * .3, c[1] - .2, c[2] - .14), (c[0] - sd * .02, c[1] - .38 + j * .04, c[2] - .07)],
                 [.03, .03, .03, .03], K['Gold'], 6)
        parts.append(g)
torso = join('Torso', parts, (0, 0, 0))

# ------------------------------------------------------------------ baş (Head): sert, tehditkâr yüz
HC = Vector((0, .02, 3.36))
hp = []
hp.append(blob('Cranium', HC + Vector((0, -.03, .07)), (.19, .21, .23), K['Skin']))
hp.append(blob('Jaw', HC + Vector((0, .05, -.1)), (.15, .14, .13), K['Skin']))
for sd in (-1, 1):
    hp.append(blob('Cheek', HC + Vector((sd * .1, .1, -.01)), (.06, .05, .05), K['Skin']))
    # çatık kaş: iç uçları aşağıda (V), öne çıkık
    hp.append(blob('Brow', HC + Vector((sd * .08, .17, .085)), (.095, .04, .03), K['Beard'], (0, -sd * .55, sd * -.15)))
    # çekik, ışıyan gözler (kaşın altında)
    hp.append(blob('Eye', HC + Vector((sd * .07, .195, .036)), (.06, .022, .02), K['Ember'], (0, -sd * .38, sd * -.15), 2))
    hp.append(blob('Ear', HC + Vector((sd * .19, -.02, .0)), (.025, .05, .07), K['Skin'], (0, 0, sd * .3), 2))
hp.append(blob('Nose', HC + Vector((0, .2, -.02)), (.03, .05, .065), K['Skin'], (.25, 0, 0)))
# sakal: sivri, koyu; bıyık
hp.append(tube('Beard', [HC + Vector((0, .12, -.15)), HC + Vector((0, .16, -.26)), HC + Vector((0, .19, -.38)),
                         HC + Vector((0, .2, -.47))], [.11, .09, .05, .008], K['Beard'], 12))
for sd in (-1, 1):
    hp.append(tube('Mustache', [HC + Vector((0, .2, -.07)), HC + Vector((sd * .07, .19, -.1)), HC + Vector((sd * .1, .16, -.19))],
                   [.025, .022, .008], K['Beard'], 8))
    hp.append(tube('Jawline', [HC + Vector((sd * .13, .04, -.06)), HC + Vector((sd * .1, .1, -.17)), HC + Vector((0, .14, -.2))],
                   [.035, .04, .045], K['Beard'], 8))
hp.append(tube('Neck', [HC + Vector((0, -.02, -.36)), HC + Vector((0, -.01, -.12))], [.12, .11], K['Skin'], 12))
# yıldırım saç: tepeden ve arkadan dışa, yukarı ve geriye açılan keskin, kırık kollar
BOLTS = [(-1.35, .38, .9), (-.95, .55, .85), (-.5, .7, .72), (0, .78, .62), (.5, .7, .72), (.95, .55, .85), (1.35, .38, .9),
         (-.7, .2, .7), (.7, .2, .7)]
for bi, (ang, up, L) in enumerate(BOLTS):
    d = Vector((math.sin(ang), -.35 - .25 * (bi >= 7), up)).normalized()
    side = d.cross(Vector((0, 1, 0))).normalized() if abs(d.y) < .9 else Vector((1, 0, 0))
    start = HC + Vector((math.sin(ang) * .12, -.06, .14)) + d * .1
    pts = [start]
    seg = L / 4
    for s in range(4):
        zig = (1 if s % 2 == 0 else -1) * (.13 - .02 * s) * (1 if bi % 2 else -1)
        pts.append(pts[-1] + d * seg + side * zig)
    widths = [.075, .065, .05, .035, .006]
    nrm = d.cross(side).normalized()
    hp.append(ribbon('Bolt', pts, widths, .035, K['Spark'], nrm))
head = join('Head', hp, HC)
head.data.transform(Matrix.Scale(1.12, 4))
head.data.transform(Matrix.Rotation(.3, 4, 'X'))   # çene yukarı: yüz yukarıdaki oyun kamerasına döner
# tepe sınırı: saç kolları yerel 4.0'ı geçmesin
top = max(p.co.z for p in head.data.vertices) + HC.z
if top > 3.98:
    s = (3.98 - HC.z - .1) / (top - HC.z - .1)
    for p in head.data.vertices:
        if p.co.z > .1:
            p.co.z = .1 + (p.co.z - .1) * s
print('head top', round(max(p.co.z for p in head.data.vertices) + HC.z, 3))


# ------------------------------------------------------------------ kollar: geniş yenli
def arm(name, sd, pts, cuff, hand_dir, open_hand=True):
    S = Vector(pts[0])
    kids = [tube('Upper', pts, [.13, .12, .11], K['Robe'], 14)]
    # çan yen: dirsekten bileğe genişleyen kumaş
    E = Vector(pts[1])
    W = Vector(pts[2])
    ax = (W - E).normalized()
    sl = [E - ax * .05, E.lerp(W, .4), E.lerp(W, .8), W + ax * .02]
    kids.append(tube('Sleeve', sl, [.16, .2, .29, .33], K['Robe'], 20))
    kids.append(tube('Cuff', [W - ax * .03, W + ax * .04], [.34, .34], K['Gold'], 20))
    kids.append(tube('SleeveTop', [S, S.lerp(E, .5), E], [.2, .19, .17], K['Robe'], 16))
    H = W + ax * .18
    kids.append(blob('Hand', H, (.12, .1, .13), K['Skin']))
    hd = Vector(hand_dir).normalized()
    sideh = hd.cross(Vector((0, 1, 0))).normalized()
    for j in range(4):
        q = H + sideh * (j - 1.5) * .06
        spread = sideh * (j - 1.5) * (.05 if open_hand else .01)
        kids.append(tube('Finger', [q, q + hd * .13 + spread, q + hd * .23 + spread * 1.6], [.035, .03, .016], K['Skin'], 6))
    kids.append(tube('Thumb', [H + sideh * .1, H + sideh * .19 + hd * .06], [.035, .02], K['Skin'], 6))
    return join(name, kids, S)


armL = arm('ArmL', -1, [(-.8, 0, 2.86), (-1.12, .06, 2.38), (-1.22, .2, 1.95)], None, (-.1, .3, -1))
armR = arm('ArmR', 1, [(.8, 0, 2.86), (1.2, .1, 2.78), (1.1, .2, 3.05)], None, (-.2, -.1, 1), False)

# ------------------------------------------------------------------ testi (Urn): dinlenmede ağız dışa ve 30° yukarı
UP = Vector((.95, -.05, 2.9))     # dönüş noktası: omuz ve el
A0 = math.radians(58.6)           # yerel eksen (oyunda rotation.z = -0.5 ile 30°'ye iner)
AX = Vector((math.cos(A0), 0, math.sin(A0)))
N1 = Vector((-math.sin(A0), 0, math.cos(A0)))
N2 = Vector((0, 1, 0))
UPROF = [(-.4, .05), (-.38, .26), (-.3, .42), (-.15, .53), (.05, .57), (.25, .53), (.42, .42), (.55, .29), (.64, .23),
         (.78, .22), (.88, .27), (.94, .33)]
OFF = .1                           # gövde merkezi dönüş noktasının biraz dışında


def upt(t, phi, dr=0.0):
    r = np.interp(t, [p[0] for p in UPROF], [p[1] for p in UPROF]) + dr
    return UP + AX * (t + OFF) + (N1 * math.cos(phi) + N2 * math.sin(phi)) * r


urows = []
for t in np.linspace(-.4, .94, 60):
    r = np.interp(t, [p[0] for p in UPROF], [p[1] for p in UPROF])
    # kabartma bantlar (altın)
    k = K['Gold'] if (abs(t - .02) < .025 or abs(t - .5) < .02 or t > .9) else K['Steel']
    urows.append((tuple(UP + AX * (t + OFF)), tuple(N1), tuple(N2), (r, r), k))
v, f, ks = rings(urows, cap_top=False)
up = [obj('UrnBody', v, f, ks)]
# ağız: iç boşluk ve koyu su
up.append(tube('Lip', [UP + AX * (.9 + OFF), UP + AX * (.97 + OFF)], [.35, .35], K['Gold'], 28))
up.append(tube('Inner', [UP + AX * (.96 + OFF), UP + AX * (.62 + OFF)], [.29, .2], K['Beard'], 24))
up.append(blob('WaterIn', UP + AX * (.8 + OFF), (.2, .2, .04), K['Water'], (0, -A0 + math.pi / 2, 0), 3))
# tek büyük kulp: üst yanda
hpts = [upt(.55, 0, .02), upt(.6, 0, .22), upt(.35, 0, .38), upt(.05, 0, .32), upt(-.05, 0, .02)]
up.append(tube('Handle', hpts, [.055] * 5, K['Steel'], 10))
up.append(tube('HandleRim', [upt(.6, .25, .22), upt(.35, .2, .38), upt(.05, .25, .32)], [.02] * 3, K['Gold'], 6))
urn = join('Urn', up, UP)
mouth = bpy.data.objects.new('Mouth', None)
bpy.context.collection.objects.link(mouth)
mouth.parent = urn
mouth.location = AX * (1.0 + OFF)
# ikinci evre çatlakları: gövde yüzeyinde kırık çizgiler, uçlarında dışa sıçrayan kısa yıldırımlar
rng = np.random.default_rng(7)
cr = []
SEEDS = [(.1, -.4), (.0, .9), (.3, 2.2), (-.1, 3.0), (.2, 4.1), (.15, 5.2)]
for ci, (t0, p0) in enumerate(SEEDS):
    pts = []
    t, ph = t0, p0
    dt, dp = rng.choice([-1, 1]) * .09, rng.choice([-1, 1]) * .32
    for s in range(6):
        pts.append(upt(t, ph, .012))
        t += dt * (1 if s % 2 else .4)
        ph += dp * (.4 if s % 2 else 1)
        t = min(max(t, -.32), .5)
    cr.append(tube('Crack', pts, [.026, .024, .02, .016, .012, .006], K['Crack'], 6, False))
    if ci % 2 == 0:        # sıçrayan yıldırım
        base = pts[2]
        nrm = (base - (UP + AX * (OFF + float((base - UP).dot(AX)) - OFF))).normalized()
        q = [base]
        for s in range(3):
            q.append(q[-1] + nrm * .12 + Vector(rng.normal(size=3)) * .06)
        cr.append(tube('Spill', q, [.03, .022, .012, .003], K['Crack'], 5, False))
cracks = join('Cracks', cr, UP)
cracks.parent = urn
cracks.location = (0, 0, 0)

for o in (torso, head, armL, armR, urn, cracks):
    assert [m.name for m in o.data.materials] == NAMES, o.name
# her parça boş bir dönüş düğümünün altında (oyunda head/arm/urn düğümü + altında mesh, eski yapı gibi)
def pivot(o):
    e = bpy.data.objects.new(o.name, None)
    bpy.context.collection.objects.link(e)
    nm = o.name
    o.name = nm + 'Mesh'
    e.name = nm
    e.location = o.location.copy()
    o.parent = e
    o.location = (0, 0, 0)
    return e


for o in (head, armL, armR):
    pivot(o)
ue = pivot(urn)
mouth.parent = ue
cracks.parent = ue
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(Path.cwd() / 'aquarius_boss.glb'), export_format='GLB', use_selection=True,
                          export_apply=True, export_yup=True, export_extras=False)
bpy.ops.wm.save_as_mainfile(filepath=str(root / 'kova_first.blend'))
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        bpy.context.view_layer.update()
        ws = [o.matrix_world @ p.co for p in o.data.vertices]
        print(o.name, len(o.data.polygons), [round(c, 2) for c in o.location],
              'z', round(min(w.z for w in ws), 2), round(max(w.z for w in ws), 2),
              'x', round(min(w.x for w in ws), 2), round(max(w.x for w in ws), 2))
    else:
        print(o.name, 'empty', [round(c, 2) for c in o.matrix_world.translation])
