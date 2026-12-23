# preview.py -- <blend> <çıktı önek> <vis ölçeği> [y kaldırma]: oyun kamerası (kahraman 4,2 m önde) ve yakın ön görüntü.
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
src, out, VS = a[0], a[1], float(a[2])
lift = float(a[3]) if len(a) > 3 else 0.0
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
piv = bpy.data.objects.new('Vis', None); sc.collection.objects.link(piv)
for o in list(sc.objects):
    if o.parent is None and o is not piv:
        o.parent = piv
for o in sc.objects:
    if o.name in ('Weave', 'Crystal'):
        o.hide_render = True   # 2. evre parçaları
piv.scale = (VS,) * 3; piv.location = (0, 0, lift)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.03, 0.06, 1)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=11, depth=.05, location=(0, 0, -.03))
fl = bpy.context.object; m = bpy.data.materials.new('F'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.02, 0.06, 0.06, 1); fl.data.materials.append(m)
for name, loc, e in (('K', (5, 8, 12), 2.5), ('F', (-6, -3, 6), .8)):
    L = bpy.data.lights.new(name, 'SUN'); L.energy = e; o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
hero = Vector((0, 4.2, 0)); off = Vector((9, 11.5, 9)) * 1.15
for i, (pos, tgt, fov) in enumerate([(hero + Vector((0, math.hypot(off.x, off.z), off.y)), hero, 38), (Vector((2.5, 9, 6)), Vector((0, 0, 2.2)), 40)]):
    bpy.ops.object.camera_add(location=pos); cam = bpy.context.object; cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(fov)
    cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
    sc.render.filepath = out + '%d.png' % i; bpy.ops.render.render(write_still=True)
