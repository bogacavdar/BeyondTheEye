# Blender -b -P preview.py -- <blend ya da glb> <çıktı.png> [evre 1|2] [testi açısı]: oyun kamerası açısından ön görüntü.
# Oyun kamerası kahramandan (9,11.5,9)*1.15 uzakta, dikey görüş 38°. Boss kahramana bakar; kahraman 4.2 m önünde.
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
src, out = a[0], a[1]
phase = int(a[2]) if len(a) > 2 else 1
tilt = float(a[3]) if len(a) > 3 else -0.5
if src.endswith('.blend'):
    bpy.ops.wm.open_mainfile(filepath=src)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o)
VS = .95
piv = bpy.data.objects.new('Vis', None)
sc.collection.objects.link(piv)
for o in list(sc.objects):
    if o.parent is None and o is not piv:
        o.parent = piv
piv.scale = (VS, VS, VS)
piv.location = (0, 0, .25)
u = bpy.data.objects.get('Urn')
if u:
    u.rotation_euler.y = -tilt          # oyunda rotation.z = tilt (Godot +Z = Blender -Y)
c = bpy.data.objects.get('Cracks')
if c:
    c.hide_render = phase < 2
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.01, 0.012, 0.045, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=11, depth=.05, location=(0, 0, -.03))
fl = bpy.context.object
m = bpy.data.materials.new('Floor'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.012, 0.02, 0.08, 1)
fl.data.materials.append(m)
D = 4.2
hero = Vector((0, D, 0))
off = Vector((9, 11.5, 9)) * 1.15
cam_pos = hero + Vector((0, math.hypot(off.x, off.z), off.y))
bpy.ops.object.camera_add(location=cam_pos)
cam = bpy.context.object
cam.data.sensor_fit = 'VERTICAL'
cam.data.angle = math.radians(38)
cam.rotation_euler = (hero - cam_pos).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam
for name, typ, loc, e, col in (('Key', 'SUN', (5, 8, 12), 2.2, (0.75, 0.8, 1.0)), ('Fill', 'SUN', (-6, -3, 6), .6, (0.5, 0.45, 1.0))):
    L = bpy.data.lights.new(name, typ); L.energy = e; L.color = col
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
L = bpy.data.lights.new('Spark', 'POINT'); L.energy = 250; L.color = (0.65, 0.9, 1.0)
o = bpy.data.objects.new('Spark', L); sc.collection.objects.link(o); o.location = (0, .5, 4.0)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
