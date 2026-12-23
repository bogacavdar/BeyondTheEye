# goatface.py: capricorn3.py içinden exec edilir (skull, ell, cap, lib, W, NAMES hazır). Oğlak 3. tur yüzü:
# boyalı kürk dokusu (FaceFur), burun delikleri ve ağız çizgisi yüzeye oturtulur. face_bits listesini doldurur.
A0, A1 = Vector((0, .95, 2.92)), Vector((0, 1.97, 2.66))
AX = (A1 - A0).normalized()
AL = (A1 - A0).length
UPV = Vector((0, -AX.z, AX.y)).normalized()


def fuv(c):
    d = Vector(c) - A0
    t = d.dot(AX)
    q = d - AX * t
    a = math.atan2(q.x, q.dot(UPV))
    return .5 + a / (2 * math.pi), min(max(t / AL, 0.0), 1.0)


N = 1024
rng = np.random.default_rng(7)
U, V = np.meshgrid(np.linspace(0, 1, N), np.linspace(0, 1, N))
base = np.array([30, 33, 39], float)
light = np.array([176, 178, 180], float)
mid = np.array([66, 70, 78], float)
img = np.ones((N, N, 3)) * base
du = np.abs(U - .5)
# alın akıtması: alından burna inen açık şerit, buruna doğru daralır
w = .1 - .055 * V
bl = np.clip((w - du) / .03, 0, 1) * np.clip((V - .1) / .08, 0, 1) * np.clip((.86 - V) / .06, 0, 1)
for su in (-1, 1):   # kaş üstü açık lekeler
    bl = np.maximum(bl, .75 * np.exp(-(((U - .5 - su * .15) / .04) ** 2 + ((V - .2) / .045) ** 2)))
cheek = np.clip((du - .22) / .2, 0, 1) * .6     # yanak / çene altı: orta tona geçiş
img = img * (1 - cheek[..., None]) + mid * cheek[..., None]
img = img * (1 - bl[..., None]) + light * bl[..., None]
tip = np.clip((V - .86) / .05, 0, 1)            # burun ucu ve dudaklar koyu
img = img * (1 - tip[..., None]) + np.array([26, 26, 29]) * tip[..., None]
# kıl dokusu: buruna doğru uzayan çizgiler
def streak(k, sd):
    n = rng.standard_normal((N, N))
    ker = np.ones(k) / k
    n = np.apply_along_axis(lambda c: np.convolve(c, ker, 'same'), 0, n)
    return n / n.std()
img *= (1 + .18 * streak(41, 1)[..., None] + .08 * streak(9, 2)[..., None])
for sd in (-1, 1):   # göz çevresi koyu halka: ışıyan göz okunsun
    eu, ev = fuv((sd * .285, 1.22, 2.93))
    ring = np.exp(-(((U - eu) / .045) ** 2 + ((V - ev) / .05) ** 2)) * .75
    img = img * (1 - ring[..., None]) + np.array([14, 14, 16]) * ring[..., None]
img = np.clip(img, 0, 255).astype(np.uint8)
bim = bpy.data.images.new('goatface', N, N)
px = np.concatenate([img.astype(np.float32) / 255, np.ones((N, N, 1), np.float32)], 2)   # satır 0 = alt (v=0)
bim.pixels.foreach_set(px.ravel())
bim.filepath_raw = str(W / 'goatface.png')
bim.file_format = 'PNG'
bim.save()
lib.mat('FaceFur', (200, 200, 200), image=str(W / 'goatface.png'))
NAMES[:] = list(lib.MATS)
me = skull.data
me.materials.clear()
for n in lib.MATS:
    me.materials.append(lib.MATS[n])
uvl = me.uv_layers.new(name='UVMap')
for p in me.polygons:
    p.material_index = NAMES.index('FaceFur')
    us = []
    for li in p.loop_indices:
        us.append(list(fuv(me.vertices[me.loops[li].vertex_index].co)))
    if max(u[0] for u in us) - min(u[0] for u in us) > .5:     # dikiş (çene altı): sarmayı düzelt
        for u in us:
            if u[0] < .5:
                u[0] += 1
    for li, u in zip(p.loop_indices, us):
        uvl.data[li].uv = (min(u[0], .999), u[1])
# yüzeye oturtma
bvh = BVHTree.FromObject(skull, bpy.context.evaluated_depsgraph_get())


def on(p, out=.004):
    loc, nrm, _, _ = bvh.find_nearest(Vector(p))
    return loc + nrm * out, nrm


face_bits = []
for sd in (-1, 1):
    # burun delikleri: burun yastığının önünde, dışa ve aşağı kıvrık koyu virgül
    a, n = on((sd * .045, 1.97, 2.75), -.016)
    b, _ = on((sd * .065, 1.96, 2.72), -.016)
    c2, _ = on((sd * .09, 1.93, 2.68), -.014)
    face_bits.append(lib.tube('Ns', [a, b, c2], [.024, .02, .01], 'Nose', 8, flat=.45))
    # ağız çizgisi: önde ortadan yanlara ve geriye, hafif aşağı kıvrılır
    P = [on((sd * x, y, z), .002)[0] for x, y, z in ((0, 1.9, 2.56), (.06, 1.86, 2.53), (.12, 1.75, 2.53), (.16, 1.6, 2.56), (.17, 1.48, 2.6))]
    face_bits.append(lib.tube('Mo', P, [.016, .016, .014, .012, .006], 'Nose', 6))
lib.align_mats(face_bits)
