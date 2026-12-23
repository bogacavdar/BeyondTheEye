# akit.py: grup 4 (Akrep, Yengeç) eklembacaklı yardımcıları. Kabuk parçaları kesitli "loft" ile kurulur:
# süperelips kesit, sırt omurgaları (keel), boğum boyunları; hiçbir parça çıplak küre, boru ya da düz plaka değildir.
# Parçalar düğüm kimliğiyle ('node' yüz özniteliği) işaretlenir; hepsi birleşip tek atlasa pişirilir, sonra düğümlere bölünür.
import bpy, bmesh, math, sys
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup3')
import hyb
from hyb import lib

NODES = []


def section(n, w, h, p=2.6, bottom=1.0, keels=0, keel_amp=0.0, keel_phase=0.0):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        x = w * math.copysign(abs(c) ** (2 / p), c)
        z = h * math.copysign(abs(s) ** (2 / p), s) * (1 if s >= 0 else bottom)
        if keels:
            k = 1 + keel_amp * max(0.0, math.cos(keels * (a - keel_phase))) ** 3
            x, z = x * k, z * k
        out.append((x, z))
    return out


def frame(t, hint, upref=None):
    """Kesit çerçevesi: side (yan), up (sırt). upref verilirse sırt ona bakacak biçimde çevrilir."""
    t = t.normalized()
    side = (hint - t * hint.dot(t))
    if side.length < 1e-4:
        side = Vector((0, 0, 1)) - t * t.z
    side.normalize()
    up = side.cross(t)
    if upref is not None and up.dot(upref) < 0:
        side, up = -side, -up
    return side, up


def onsurf(target, pts, center, lift=.01):
    """pts noktalarını target yüzeyine oturtur: center'dan nokta yönünde dışarıdan içeri ışın."""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromObject(target, bpy.context.evaluated_depsgraph_get())
    out = []
    for p in pts:
        p = Vector(p)
        d = (p - Vector(center)).normalized()
        h = bvh.ray_cast(p + d * 2.0, -d)
        out.append(h[0] + h[1] * lift if h[0] is not None else p)
    return out


def loft(name, pts, secs, k, hint=(1, 0, 0), caps=True, smooth=True, upref=(0, 0, 1)):
    """pts: omurga noktaları; secs: her nokta için [(x, z)] kesit (aynı uzunlukta). upref: sırtın baktığı yön
    (vektör ya da nokta -> vektör işlevi)."""
    pts = [Vector(p) for p in pts]
    hint = Vector(hint)
    n = len(secs[0])
    v, f = [], []
    for i, p in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        ur = upref(p) if callable(upref) else (Vector(upref) if upref is not None else None)
        sd, up = frame(t, hint, ur)
        for (x, z) in secs[i]:
            v.append(p + sd * x + up * z)
    R = len(pts)
    for r in range(R - 1):
        for i in range(n):
            j = (i + 1) % n
            f.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i))
    if caps:
        c0 = len(v); v.append(pts[0] - (pts[1] - pts[0]).normalized() * .002)
        c1 = len(v); v.append(pts[-1] + (pts[-1] - pts[-2]).normalized() * .002)
        for i in range(n):
            j = (i + 1) % n
            f.append((c0, j, i))
            f.append((c1, (R - 1) * n + i, (R - 1) * n + j))
    o = lib.obj(name, v, f, k)
    lib.fix(o)
    for pl in o.data.polygons:
        pl.use_smooth = smooth
    return o


def seg(name, a, b, w0, w1, k, h_ratio=.8, rows=9, neck=.72, p=2.6, keels=0, keel_amp=0.0, bulge=1.08, hint=(1, 0, 0),
        bottom=1.0, n=16, bend=None, upref=(0, 0, 1)):
    """Bir eklem parçası: uçlarda boyun (neck), ortada şişkin, isteğe bağlı sırt omurgaları. bend: orta noktaya ek kayma."""
    a, b = Vector(a), Vector(b)
    pts, secs = [], []
    for i in range(rows):
        t = i / (rows - 1)
        q = a.lerp(b, t)
        if bend is not None:
            q = q + Vector(bend) * math.sin(math.pi * t)
        w = w0 + (w1 - w0) * t
        prof = neck + (bulge - neck) * math.sin(math.pi * min(1.0, t * 1.15)) ** .6
        if t > .85:
            prof = min(prof, neck + (bulge - neck) * (1 - t) / .15)
        pts.append(q)
        secs.append(section(n, w * prof, w * h_ratio * prof, p, bottom, keels, keel_amp))
    return loft(name, pts, secs, k, hint, upref=upref)


def gem(name, base, tip, w, k, sides=6, waist=.35):
    """Yontulmuş mücevher (düz gölgeli bipiramit): taban -> bel -> uç."""
    base, tip = Vector(base), Vector(tip)
    ax = (tip - base)
    L = ax.length
    t = ax.normalized()
    sd, up = frame(t, Vector((1, 0, 0)))
    v = [base - t * L * .12]
    for i in range(sides):
        a = 2 * math.pi * i / sides + math.pi / sides
        v.append(base + t * L * waist + (sd * math.cos(a) + up * math.sin(a)) * w)
    v.append(tip)
    f = []
    for i in range(sides):
        j = (i + 1) % sides
        f.append((0, 1 + j, 1 + i))
        f.append((sides + 1, 1 + i, 1 + j))
    o = lib.obj(name, v, f, k)
    lib.fix(o)
    for pl in o.data.polygons:
        pl.use_smooth = False
    return o


def sharp(o, deg=36):
    """Kenar keskinliği açıyla: omurgalar ve plaka kenarları sert, yüzeyler yumuşak gölgelenir."""
    try:
        o.data.set_sharp_from_angle(angle=math.radians(deg))
    except Exception:
        pass
    return o


def thorn(name, base, d, L, w, k='Chitin'):
    """Kitin dikeni: dört yüzlü, düz gölgeli, hafif kıvrık."""
    d = Vector(d).normalized()
    return gem(name, base, Vector(base) + d * L, w, k, sides=4, waist=.12)


def mark(o, node):
    """Yüzleri düğüm kimliğiyle işaretler."""
    if node not in NODES:
        NODES.append(node)
    at = o.data.attributes.get('node') or o.data.attributes.new('node', 'INT', 'FACE')
    for i in range(len(o.data.polygons)):
        at.data[i].value = NODES.index(node)
    return o


def tone(o, fn):
    """Köşe rengi (pişirme için): fn(co, normal) -> (r, g, b) 0-255."""
    return hyb.vcolor(o, fn)


def subsurf(o, lv=1):
    m = o.modifiers.new('ss', 'SUBSURF')
    m.levels = lv
    m.render_levels = lv
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier='ss')
    return o


def split_nodes(o, pivots):
    """Pişmiş tek gövdeyi 'node' özniteliğine göre düğümlere böler; pivots[ad] = dönme noktası."""
    out = {}
    for idx, name in enumerate(NODES):
        c = o.copy()
        c.data = o.data.copy()
        bpy.context.collection.objects.link(c)
        bm = bmesh.new()
        bm.from_mesh(c.data)
        lay = bm.faces.layers.int.get('node')
        bmesh.ops.delete(bm, geom=[fc for fc in bm.faces if fc[lay] != idx], context='FACES')
        loose = [vv for vv in bm.verts if not vv.link_faces]
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(c.data)
        bm.free()
        pv = Vector(pivots.get(name, (0, 0, 0)))
        c.data.transform(Matrix.Translation(-pv))
        c.location = pv
        c.name = name
        c.data.name = name
        out[name] = c
    bpy.data.objects.remove(o)
    return out


def bake_all(parts, path, tex_mats, size=2048):
    lib.align_mats(parts)
    o = lib.join('All', parts)
    tp = hyb.bake(o, path, size=size, ao_k=.75, grain=.05)
    for k in tex_mats:
        nt = lib.MATS[k].node_tree
        tx = nt.nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(tp)
        nt.links.new(tx.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    return o
