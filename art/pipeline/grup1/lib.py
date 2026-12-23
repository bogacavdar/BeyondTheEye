# lib.py: grup 1 boss'ları (Balık, Başak, Yay) için ortak Blender yardımcıları.
# Hunyuan gövdesi + konsept görüntüsünün doğrudan yansıtıldığı doku; büyük parçalar elle (tube, ribbon, sheet).
# Eksen: Blender +Y ön (oyunda -Z), Z yukarı. Malzeme adları oyunda kodla eşlenir.
import bpy, bmesh, math
from mathutils import Vector, Matrix
import numpy as np

MATS = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


def mat(name, rgb=(200, 200, 200), image=None, glow=0.0, alpha=1.0):
    """Adlı malzeme. image verilirse doku (GLB'ye gömülür, oyunda albedo_texture olarak okunur)."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    c = tuple((v / 255) ** 2.2 for v in rgb) + (1,)
    b.inputs['Base Color'].default_value = c
    if image:
        tx = nt.nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(image)
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    if glow:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = glow
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    MATS[name] = m
    return m


def _setmats(o, k):
    names = list(MATS)
    for m in MATS.values():
        o.data.materials.append(m)
    idx = names.index(k) if isinstance(k, str) else k
    for p in o.data.polygons:
        p.material_index = idx
        p.use_smooth = True


def obj(name, v, f, k):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(int(i) for i in t) for t in f])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    _setmats(o, k)
    return o


def fix(o):
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    b.to_mesh(o.data)
    b.free()


def join(name, parts, origin=(0, 0, 0)):
    """Parçaları birleştirir; malzeme listeleri ad ile hizalanır."""
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    o.data.name = name
    o.data.transform(Matrix.Translation(-Vector(origin)))
    o.location = Vector(origin)
    return o


def rings(rows, cap_top=True):
    v, f, ks = [], [], []
    n = None
    for c, u, w, rad, k in rows:
        if n is None:
            n = len(rad) if len(rad) > 2 else 24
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
            ks.append(rows[r][4])
    f.append(tuple(range(n))[::-1])
    ks.append(rows[0][4])
    if cap_top:
        f.append(tuple((R - 1) * n + i for i in range(n)))
        ks.append(rows[-1][4])
    return v, f, ks


def blob(name, c, s, k, rot=(0, 0, 0), sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=c)
    o = bpy.context.object
    o.name = name
    o.scale = s
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    _setmats(o, k)
    return o


def tube(name, pts, radii, k, n=10, smooth=True, flat=1.0):
    pts = [Vector(p) for p in pts]
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
        s = t.cross(ref).normalized()
        u = t.cross(s)
        rows.append((tuple(p), tuple(s), tuple(u), (radii[i], radii[i] * flat), k))
    names = list(MATS)
    v, f, ks = rings([(c, s, u, r, names.index(k) if isinstance(k, str) else k) for c, s, u, r, k in rows])
    o = obj(name, v, f, 0)
    for p, kk in zip(o.data.polygons, ks):
        p.material_index = kk
        p.use_smooth = smooth
    return o


def sheet(name, rows, k, thick=0.012, smooth=True):
    """Kumaş ya da tül: rows = her biri aynı sayıda noktalı satırlar (ızgara). İnce, iki yüzlü levha."""
    R = len(rows)
    C = len(rows[0])
    v = []
    f = []
    P = [[Vector(p) for p in r] for r in rows]
    for side in (-1, 1):
        for i in range(R):
            for j in range(C):
                a = P[i][min(j + 1, C - 1)] - P[i][max(j - 1, 0)]
                b = P[min(i + 1, R - 1)][j] - P[max(i - 1, 0)][j]
                n = a.cross(b)
                n = n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
                v.append(P[i][j] + n * thick * side * .5)
    off = R * C
    for i in range(R - 1):
        for j in range(C - 1):
            q = (i * C + j, i * C + j + 1, (i + 1) * C + j + 1, (i + 1) * C + j)
            f.append(q)
            f.append(tuple(off + x for x in q[::-1]))
    for i in range(R - 1):   # kenarlar
        for j in (0, C - 1):
            a, b = i * C + j, (i + 1) * C + j
            f.append((a, b, off + b, off + a) if j == 0 else (b, a, off + a, off + b))
    for j in range(C - 1):
        for i in (0, R - 1):
            a, b = i * C + j, i * C + j + 1
            f.append((b, a, off + a, off + b) if i == 0 else (a, b, off + b, off + a))
    o = obj(name, v, f, k)
    o.data.flip_normals()   # iki katın yüzleri içe bakıyordu: oyunda önden kara görünür
    for p in o.data.polygons:
        p.use_smooth = smooth
    return o


def ribbon(name, pts, widths, thick, k, normal):
    pts = [Vector(p) for p in pts]
    nrm = Vector(normal).normalized()
    v, f = [], []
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


def load_obj(path, axes='x,-z,y'):
    """Hunyuan .obj: (x, y yukarı, z) -> Blender. axes ile eksen ve işaret seçilir."""
    vs, fs = [], []
    for l in open(path):
        if l.startswith('v '):
            vs.append(tuple(map(float, l.split()[1:4])))
        elif l.startswith('f '):
            fs.append(tuple(int(t.split('/')[0]) - 1 for t in l.split()[1:]))
    a = np.array(vs)
    cols = []
    for t in axes.split(','):
        s = -1.0 if t.startswith('-') else 1.0
        cols.append(a[:, 'xyz'.index(t[-1])] * s)
    a = np.stack(cols, 1)
    me = bpy.data.meshes.new('H')
    me.from_pydata([tuple(p) for p in a], [], fs)
    me.update()
    o = bpy.data.objects.new('H', me)
    bpy.context.collection.objects.link(o)
    return o


def clean(o, voxel, faces=12000, smooth=6):
    """En büyük parçayı tutar, delikleri voksel ile kapatır, yumuşatır, sadeleştirir."""
    b = bmesh.new()
    b.from_mesh(o.data)
    b.verts.ensure_lookup_table()
    seen = set()
    best = []
    for v0 in b.verts:
        if v0.index in seen:
            continue
        st = [v0]
        comp = []
        seen.add(v0.index)
        while st:
            v = st.pop()
            comp.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen:
                    seen.add(w.index)
                    st.append(w)
        if len(comp) > len(best):
            best = comp
    keep = set(v.index for v in best)
    bmesh.ops.delete(b, geom=[v for v in b.verts if v.index not in keep], context='VERTS')
    b.to_mesh(o.data)
    b.free()
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    m = o.modifiers.new('R', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    bpy.ops.object.modifier_apply(modifier='R')
    m = o.modifiers.new('S', 'SMOOTH')
    m.iterations = smooth
    m.factor = .5
    bpy.ops.object.modifier_apply(modifier='S')
    if len(o.data.polygons) > faces:
        m = o.modifiers.new('D', 'DECIMATE')
        m.ratio = faces / len(o.data.polygons)
        bpy.ops.object.modifier_apply(modifier='D')
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def fit(o, size, axis=2, base=None, center=True):
    """Nesneyi axis boyunca size uzunluğa ölçekler; center ile x,y ortalanır, base ile alt z."""
    co = np.array([v.co[:] for v in o.data.vertices])
    lo, hi = co.min(0), co.max(0)
    s = size / (hi[axis] - lo[axis])
    co = (co - (lo + hi) / 2) * s
    if base is not None:
        co[:, 2] += base - co[:, 2].min()
    o.data.vertices.foreach_set('co', co.ravel())
    o.data.update()
    return s


def project(o, image, h_axis=0, v_axis=2, flip_u=False, box=None, mname=None):
    """Görüntüyü düzlemsel yansıtma ile UV'ye bağlar (u: h_axis, v: v_axis). box = (u0,v0,u1,v1) sınırları,
    yoksa nesnenin kendi sınırları. Malzeme 'mname' (görüntüyle)."""
    me = o.data
    co = np.array([v.co[:] for v in me.vertices])
    lo, hi = co.min(0), co.max(0)
    if box is None:
        box = (lo[h_axis], lo[v_axis], hi[h_axis], hi[v_axis])
    uvl = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            c = co[me.loops[li].vertex_index]
            u = (c[h_axis] - box[0]) / (box[2] - box[0])
            v = (c[v_axis] - box[1]) / (box[3] - box[1])
            if flip_u:
                u = 1 - u
            uvl.data[li].uv = (min(max(u, .002), .998), min(max(v, .002), .998))
    if mname:
        m = mat(mname, image=image)
        me.materials.clear()
        me.materials.append(m)
        for n in MATS:
            if n != mname:
                me.materials.append(MATS[n])
        for p in me.polygons:
            p.material_index = 0
    return o


def align_mats(objs):
    """Tüm nesnelerin malzeme yuvalarını MATS sırasına getirir (join öncesi)."""
    names = list(MATS)
    for o in objs:
        old = [m.name if m else '' for m in o.data.materials]
        idx = [names.index(n) if n in names else 0 for n in old]
        ks = [idx[p.material_index] if p.material_index < len(idx) else 0 for p in o.data.polygons]
        o.data.materials.clear()
        for m in MATS.values():
            o.data.materials.append(m)
        for p, k in zip(o.data.polygons, ks):
            p.material_index = k


def pivot(o, name=None):
    """Nesneyi kendi adlı boş düğümün altına koyar (oyunda düğüm + altında mesh)."""
    nm = name or o.name
    e = bpy.data.objects.new(nm, None)
    bpy.context.collection.objects.link(e)
    o.name = nm + 'Mesh'
    e.name = nm
    e.location = o.location.copy()
    o.parent = e
    o.location = (0, 0, 0)
    return e


def report():
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            ws = np.array([(o.matrix_world @ p.co)[:] for p in o.data.vertices])
            print('P', o.name, len(o.data.polygons), 'z', ws[:, 2].min().round(2), ws[:, 2].max().round(2),
                  'x', ws[:, 0].min().round(2), ws[:, 0].max().round(2), 'y', ws[:, 1].min().round(2), ws[:, 1].max().round(2),
                  [m.name for m in o.data.materials if m])
        else:
            print('P', o.name, 'empty', [round(c, 2) for c in o.matrix_world.translation])


def export(path):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
