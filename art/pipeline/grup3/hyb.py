# hyb.py: Grup 3 (Aslan, Boğa) ortak yardımcılar. Hunyuan şeklini içe al, temizle, böl, boya, AO pişir.
import bpy, bmesh, math, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup1')
import lib


def load(path, height, keep=.02):
    """OBJ (y yukarı, ön +z) -> Blender (ön +Y, Z yukarı), en büyük parçalar, yere oturt, boya ölçekle."""
    V, F = [], []
    for l in open(path):
        if l.startswith('v '):
            V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '):
            F.append([int(x.split('/')[0]) - 1 for x in l.split()[1:4]])
    V = np.array(V)
    V = np.stack([-V[:, 0], V[:, 2], V[:, 1]], 1)
    me = bpy.data.meshes.new('hy')
    me.from_pydata(V.tolist(), [], F)
    o = bpy.data.objects.new('hy', me)
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # bağlı parçalar: küçükleri at
    seen, parts = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        st, comp = [f], []
        seen.add(f.index)
        while st:
            g = st.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        st.append(h)
        parts.append(comp)
    big = max(len(p) for p in parts)
    kill = [f for p in parts if len(p) < big * keep for f in p]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(me)
    bm.free()
    co = np.array([v.co[:] for v in me.vertices])
    lo, hi = co.min(0), co.max(0)
    s = height / (hi[2] - lo[2])
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
    return o


def decimate(o, faces):
    n = len(o.data.polygons)
    if n > faces:
        m = o.modifiers.new('D', 'DECIMATE')
        m.ratio = faces / n
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier='D')
    return o


def slices(o, axis=1, n=24):
    co = np.array([v.co[:] for v in o.data.vertices])
    lo, hi = co.min(0), co.max(0)
    print('BOX', lo.round(2), hi.round(2))
    for t in np.linspace(lo[axis], hi[axis], n):
        m = np.abs(co[:, axis] - t) < (hi[axis] - lo[axis]) / n / 2
        if m.sum():
            c = co[m]
            print('S %.2f x[%.2f,%.2f] z[%.2f,%.2f]' % (t, c[:, 0].min(), c[:, 0].max(), c[:, 2].min(), c[:, 2].max()))


def cut_below(o, z0, keep=.02):
    """Zemin plakasını at: z0 altındaki köşeleri sil, kalan küçük parçaları temizle, yeniden yere oturt."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < z0], context='VERTS')
    seen, parts = set(), []
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        if f.index in seen:
            continue
        st, comp = [f], []
        seen.add(f.index)
        while st:
            g = st.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        st.append(h)
        parts.append(comp)
    big = max(len(p) for p in parts)
    bmesh.ops.delete(bm, geom=[f for p in parts if len(p) < big * keep for f in p], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    co = np.array([v.co[:] for v in o.data.vertices])
    o.data.transform(Matrix.Translation(Vector((0, 0, -co[:, 2].min()))))
    return o


def remesh(o, voxel, faces):
    m = o.modifiers.new('R', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='R')
    sm = o.modifiers.new('S', 'SMOOTH')
    sm.factor = .5
    sm.iterations = 3
    bpy.ops.object.modifier_apply(modifier='S')
    return decimate(o, faces)


def vcolor(o, fn):
    """Köşe rengi (0-255) fn(co, normal) -> (r,g,b); 'Col' adlı nokta öznitelik."""
    me = o.data
    at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for v in me.vertices:
        c = fn(v.co, v.normal)
        at.data[v.index].color = ((c[0] / 255) ** 2.2, (c[1] / 255) ** 2.2, (c[2] / 255) ** 2.2, 1)
    return at


def noise3(p, f=3.0, seed=0):
    """Ucuz 3B değer gürültüsü (sin toplamı), -1..1."""
    x, y, z = p.x * f, p.y * f, p.z * f
    s = seed * 1.7
    return (math.sin(x * 1.7 + s + math.sin(y * 2.3)) + math.sin(y * 1.9 - s + math.sin(z * 2.9)) +
            math.sin(z * 2.1 + s * .5 + math.sin(x * 2.7))) / 3


def bake(o, path, size=2048, ao_k=.7, grain=.06, seed=1):
    """Akıllı UV + Cycles ile köşe rengi ve AO pişirir; doku = renk * AO * ince gren. path'e PNG yazar."""
    sc = bpy.context.scene
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 24
    imgs = {}
    bm = bpy.data.materials.new('BakeTmp')
    bm.use_nodes = True
    nt = bm.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    ca = nt.nodes.new('ShaderNodeVertexColor')
    ca.layer_name = 'Col'
    nt.links.new(ca.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    tx = nt.nodes.new('ShaderNodeTexImage')
    saved = [s.material for s in o.material_slots]
    mi_saved = [p.material_index for p in me.polygons]   # materials.clear() yüz malzeme sırasını sıfırlar: sakla
    me.materials.clear()
    me.materials.append(bm)
    for kind in ('EMIT', 'AO'):
        im = bpy.data.images.new('bk' + kind, size, size, float_buffer=True)
        tx.image = im
        nt.nodes.active = tx
        sc.render.bake.margin = 6
        bpy.ops.object.bake(type=kind)
        imgs[kind] = np.array(im.pixels[:], np.float32).reshape(size, size, 4)
    me.materials.clear()
    for m in saved:
        me.materials.append(m)
    for p, k in zip(me.polygons, mi_saved):
        p.material_index = k
    col = imgs['EMIT'][..., :3]
    ao = imgs['AO'][..., :1]
    rng = np.random.default_rng(seed)
    g = rng.standard_normal((size, size, 1)).astype(np.float32)
    g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 0)) / 4
    lin = col * ((1 - ao_k) + ao_k * ao) * (1 + grain * g)
    # boş texel (UV dışı, boolean kapakları (0,0)) gövde ortalamasıyla
    mask = imgs['EMIT'][..., 3:] > .5
    avg = (lin * mask).sum((0, 1)) / max(mask.sum(), 1)
    lin = np.where(mask, lin, avg)
    lin[:8, :8] = avg
    srgb = np.clip(lin, 0, 1) ** (1 / 2.2)
    im = bpy.data.images.new(Path_stem(path), size, size)
    im.pixels.foreach_set(np.concatenate([srgb, np.ones((size, size, 1))], 2).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    return path


def Path_stem(p):
    return p.replace('\\', '/').split('/')[-1].split('.')[0]


def box(c, size, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot)
    b = bpy.context.object
    b.scale = size
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return b


def split(o, cutter, name):
    """o'dan cutter içindeki kısmı ayırır (EXACT boolean): yeni nesne döner, o'dan çıkarılır."""
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.duplicate()
    p = bpy.context.object
    p.name = name
    for tgt, op in ((p, 'INTERSECT'), (o, 'DIFFERENCE')):
        m = tgt.modifiers.new('B', 'BOOLEAN')
        m.operation = op
        m.object = cutter
        m.solver = 'EXACT'
        bpy.context.view_layer.objects.active = tgt
        bpy.ops.object.modifier_apply(modifier='B')
    return p


def tex_mat(name, path, rgb=(255, 255, 255), glow=0.0):
    m = lib.mat(name, rgb, image=path, glow=glow)
    return m


def surf(o, p, d):
    """o yüzeyine p'den d yönünde ışın; (nokta, normal) ya da None."""
    bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    hit = bvh.ray_cast(Vector(p), Vector(d).normalized())
    return (hit[0], hit[1]) if hit[0] is not None else None


def prep(path, height, z_cut, voxel, faces, carve=()):
    """Yükle, voksel ile kapalı kabuk yap, zemini düzlemle kes (alt kapaklı), küçük parçaları at,
    carve kutularını (merkez, boyut) çıkar, seyrelt."""
    o = load(path, height)
    m = o.modifiers.new('R', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='R')
    for c, s in carve:
        b = box(c, s)
        mm = o.modifiers.new('B', 'BOOLEAN')
        mm.operation = 'DIFFERENCE'
        mm.object = b
        mm.solver = 'EXACT'
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier='B')
        bpy.data.objects.remove(b)
    b = box((0, 0, z_cut - 5), (20, 20, 10))
    mm = o.modifiers.new('B', 'BOOLEAN')
    mm.operation = 'DIFFERENCE'
    mm.object = b
    mm.solver = 'EXACT'
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='B')
    bpy.data.objects.remove(b)
    cut_below(o, -1.0)      # yalnız küçük parçaları atar ve yere oturtur
    sm = o.modifiers.new('S', 'SMOOTH')
    sm.factor = .5
    sm.iterations = 2
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='S')
    return decimate(o, faces)


def rose(name, c, r, nrm, k='Rose', turns=2.6, n=60):
    """Sarmal taç yapraklı gül: merkezden dışa kıvrılan, kenarı dışa açılan duvar (ham küre değil)."""
    nrm = Vector(nrm).normalized()
    ref = Vector((1, 0, 0)) if abs(nrm.x) < .9 else Vector((0, 1, 0))
    e1 = nrm.cross(ref).normalized()
    e2 = nrm.cross(e1)
    rows = [[], [], []]
    for i in range(n):
        t = i / (n - 1)
        a = t * turns * 2 * math.pi
        rr = r * (.12 + .88 * t)
        h = r * (.62 - .22 * t)
        d = e1 * math.cos(a) + e2 * math.sin(a)
        rows[0].append(tuple(c + d * rr * .85))
        rows[1].append(tuple(c + d * rr + nrm * h * .6))
        rows[2].append(tuple(c + d * (rr + r * .22 * t) + nrm * h))
    return lib.sheet(name, rows, k, thick=r * .05)


def leaf(name, base, tip, w, nrm, k='Leaf'):
    base, tip = Vector(base), Vector(tip)
    d = tip - base
    s = d.cross(Vector(nrm)).normalized()
    rows = []
    for t in np.linspace(0, 1, 6):
        ww = w * math.sin(math.pi * min(t * 1.1, 1)) + .002
        p = base + d * t + Vector(nrm).normalized() * (.15 * w * math.sin(math.pi * t))
        rows.append([tuple(p - s * ww), tuple(p + Vector(nrm).normalized() * ww * .15), tuple(p + s * ww)])
    return lib.sheet(name, rows, k, thick=.01)
