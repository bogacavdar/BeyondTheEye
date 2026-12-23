# pisces.py: Balık boss'u tek balığı (oyunda iki kez, mor ve turkuaz doku ile). Blender -b -P pisces.py -- <iş klasörü>
# Gövde: Hunyuan (work/g1/m_fish/urn.obj) + konsept görüntüsünün yan yansıtması. Elle: kuyruktan merkeze ∞ ilmeği yapan
# uzun tül, karın tülleri, sırt incileri, ışıyan gözler (m_eye). Ön +Y (oyunda -Z); balık merkezi orijinde,
# oyunda pivot'tan 2 m uzakta durur, bu yüzden merkez küre yerel y = -2.0'dadır.
import bpy, sys, math
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib

W = Path(sys.argv[sys.argv.index('--') + 1])
LEN = 3.3
lib.reset()
lib.mat('FishSkin', (200, 170, 230), image=str(W / 'fish_a.png'))
lib.mat('Fin', (190, 150, 240), alpha=.55)
lib.mat('Ember', (240, 240, 255), glow=4)
lib.mat('Pearl', (245, 240, 255), glow=.4)

o = lib.load_obj(str(W / 'urn.obj'), 'x,-z,y')
lib.clean(o, .016, 26000, smooth=4)
lib.fit(o, LEN, axis=0)
lib.project(o, str(W / 'fish_a.png'), 0, 2, mname='FishSkin')
co = np.array([v.co[:] for v in o.data.vertices])
lo, hi = co.min(0), co.max(0)
print('fish box', lo.round(2), hi.round(2))

# göz: görüntüdeki koyu göz bebeği (baş bölgesinde en koyu küçük leke)
EYE_UV = (0.81, 0.62)   # göz yeri eye.txt'den (dışarıda PIL ile bulunur)
try:
    EYE_UV = tuple(map(float, open(str(W / 'eye.txt')).read().split()))
except Exception:
    pass
print('eye uv', EYE_UV)
ex = lo[0] + EYE_UV[0] * (hi[0] - lo[0])
ez = lo[2] + EYE_UV[1] * (hi[2] - lo[2])
bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
parts = [o]
for sd in (-1, 1):
    hit = bvh.ray_cast(Vector((ex, sd * 3, ez)), Vector((0, -sd, 0)))
    p = hit[0] if hit[0] is not None else Vector((ex, sd * .3, ez))
    parts.append(lib.blob('Eye', p + Vector((0, sd * .02, 0)), (.085, .05, .085), 'Ember'))
    parts.append(lib.blob('EyeRim', p, (.11, .035, .11), 'Pearl'))
# sırt incileri: üst kenar boyunca
for i, t in enumerate(np.linspace(.3, .7, 6)):
    x = lo[0] + t * (hi[0] - lo[0])
    hit = bvh.ray_cast(Vector((x, 0, 3)), Vector((0, 0, -1)))
    if hit[0] is not None:
        parts.append(lib.blob('Pearl', hit[0] + Vector((0, 0, .02)), (.065,) * 3, 'Pearl', sub=2))
body = lib.join('FishBody', parts)
lib.align_mats([body])
# önü +Y'ye çevir (görüntüde balık sağa, +X, bakar)
body.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Z'))
co = np.array([v.co[:] for v in body.data.vertices])
lo, hi = co.min(0), co.max(0)
tail_y = lo[1]
print('after rot', lo.round(2), hi.round(2))

# kuyruk tülü: kuyruk ucundan çıkar, merkez küreden (y=-2) geçip yana yatay bir ilmek çizer. İki balık
# merkezde birbirinin ters yönünde durduğu için iki ilmek küreyi ortalayan bir ∞ olur. Yatay şerit: yukarıdaki
# oyun kamerası yüzünü görür.
C = Vector((.62, -2.0, 0))
R = .62
path = [Vector((0.0, tail_y + .45, .05)), Vector((0.0, tail_y + .1, .02))]
for a in np.linspace(math.radians(180), math.radians(500), 40):
    path.append(C + Vector((math.cos(a), math.sin(a), 0)) * R)
N = len(path)
rows = []
for i, p in enumerate(path):
    t = i / (N - 1)
    nx = p - path[max(i - 1, 0)] if i else path[1] - path[0]
    side = Vector((-nx.y, nx.x, 0)).normalized() if nx.length > 1e-6 else Vector((1, 0, 0))
    wdt = .2 * (1 - .6 * t) + .035   # 2. grup: daha ince
    tw = .35 * math.sin(t * 9)                      # dalgalanan bükülme
    z0 = .12 * math.sin(t * 5) + .05
    col = []
    for s in np.linspace(-1, 1, 7):
        q = p + side * (s * wdt * math.cos(tw)) + Vector((0, 0, z0 + s * wdt * math.sin(tw) + .03 * math.sin(t * 30 + s * 3)))
        col.append(tuple(q))
    rows.append(col)
veil = lib.sheet('Veil', rows, 'Fin', thick=.018)
# yan tüller: göğüs yüzgecinden gövde boyunca geriye akan iki uzun, yatay tül
vparts = [veil]
for sd in (-1, 1):
    rows = []
    for i, t in enumerate(np.linspace(0, 1, 16)):
        p = Vector((sd * (.55 + .25 * t + .06 * math.sin(t * 7)), .55 - 2.2 * t, -.25 + .15 * t))
        w2 = .12 * (1 - .65 * t) + .02
        rows.append([(p.x + sd * s * w2, p.y, p.z + .05 * math.sin(t * 11 + s)) for s in np.linspace(-1, 1, 5)])
    vparts.append(lib.sheet('Side', rows, 'Fin', thick=.015))
veils = lib.join('Veils', vparts)
lib.align_mats([body, veils])
fish = lib.join('FishMesh', [body, veils])
e = lib.pivot(fish, 'Fish')
lib.report()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(W / 'pisces_fish.blend'))
lib.export(str(W / 'pisces_fish.glb'))
