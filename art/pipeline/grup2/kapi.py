# kapi.py -- <çıktı önek> <glb|ölçek|x|kaldırma> ...: silüet kapısı. Oyun kamerası (kahraman 4,2 m önde, fov 38, 1920x1080)
# ile (a) normal, (b) düz siyah silüet çizer; boss'un ekrandaki kutusunu <önek>.json'a yazar. Birleştirme kapi_levha.py ile.
import bpy, sys, math, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a = sys.argv[sys.argv.index('--') + 1:]
out = a[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
objs = []
for spec in a[1:]:
    glb, s, x, lift = spec.split('|')
    before = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    new = [o for o in sc.objects if o not in before]
    piv = bpy.data.objects.new('Vis', None); sc.collection.objects.link(piv)
    for o in new:
        if o.parent is None:
            o.parent = piv
    piv.scale = (float(s),) * 3; piv.location = (float(x), 0, float(lift) * float(s))
    objs += [o for o in new if o.type == 'MESH']
bpy.context.view_layer.update()
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.05, 0.07, 0.1, 1)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=14, depth=.05, location=(0, 0, -.03))
fl = bpy.context.object; m = bpy.data.materials.new('F'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.12, 0.16, 0.2, 1); fl.data.materials.append(m)
Ls = []
for name, loc, e in (('K', (5, 8, 12), 3.0), ('F', (-6, -3, 6), 1.0)):
    L = bpy.data.lights.new(name, 'SUN'); L.energy = e; o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); Ls.append(o)
hero = Vector((0, 4.2, 0)); off = Vector((9, 11.5, 9)) * 1.15
pos = hero + Vector((0, math.hypot(off.x, off.z), off.y))
bpy.ops.object.camera_add(location=pos); cam = bpy.context.object; cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(38)
cam.rotation_euler = (hero - pos).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
bpy.context.view_layer.update()
xs, ys = [], []
for o in objs:
    for v in list(o.data.vertices)[::7]:
        p = world_to_camera_view(sc, cam, o.matrix_world @ v.co)
        xs.append(p.x * 1920); ys.append((1 - p.y) * 1080)
json.dump({'box': [min(xs), min(ys), max(xs), max(ys)]}, open(out + '.json', 'w'))
sc.render.filepath = out + '_a.png'; bpy.ops.render.render(write_still=True)
# silüet: zemin beyaz, model düz siyah
blk = bpy.data.materials.new('Blk'); blk.use_nodes = True
nt = blk.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (0, 0, 0, 1)
oo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], oo.inputs[0])
wt = bpy.data.materials.new('Wht'); wt.use_nodes = True
nt = wt.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 1, 1, 1)
oo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], oo.inputs[0])
for o in objs:
    for i in range(len(o.material_slots)):
        o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = blk
fl.data.materials[0] = wt
bg.inputs[0].default_value = (1, 1, 1, 1)
sc.render.filepath = out + '_b.png'; bpy.ops.render.render(write_still=True)
