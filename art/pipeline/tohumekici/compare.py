# Blender -b -P compare.py -- old.glb new.glb outdir
# Eski ve yeni Mars Kâhini'ni aynı ışık ve kamerayla yan yana çizer (pencere açmaz).
import bpy, sys, math
from pathlib import Path
from mathutils import Vector
old, new, out = sys.argv[sys.argv.index('--')+1:][:3]
out = Path(out).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.012, 0.014, 0.03, 1); bg.inputs[1].default_value = 1.0
amb = bpy.data.lights.new('Amb', 'SUN'); amb.energy = 0
roots = []
for i, path in enumerate([old, new]):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    piv = bpy.data.objects.new('Pivot%d' % i, None); sc.collection.objects.link(piv)
    for ob in set(bpy.data.objects) - before - {piv}:
        if ob.parent is None:
            ob.parent = piv
    piv.location = (1.45 - i * 2.9, 0, 0)  # Godot x=+1.45 ekranın solunda
    roots.append(piv)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.2, depth=.08, location=(piv.location.x, 0, -.044))
    base = bpy.context.object
    m = bpy.data.materials.new('Base%d' % i); m.diffuse_color = (0.03, 0.035, 0.09, 1)
    m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.03, 0.035, 0.09, 1)
    base.data.materials.append(m)
# Tohum Ekici kanat camı (glass_col sıcak beyaz): ember_obsidian 'glass' taklidi. Renk dokusunun alfası 0 olan yerde pürüzsüz yüzey ve kenarda fresnel ışığı.
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].links: continue
    tex = b.inputs['Base Color'].links[0].from_node
    if tex.type != 'TEX_IMAGE' or tex.image is None or tex.image.channels < 4: continue
    tex.image.alpha_mode = 'CHANNEL_PACKED'
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'MULTIPLY_ADD'; inv.inputs[1].default_value = -2; inv.inputs[2].default_value = 2; inv.use_clamp = True
    nt.links.new(tex.outputs['Alpha'], inv.inputs[0])
    lw = nt.nodes.new('ShaderNodeFresnel'); lw.inputs['IOR'].default_value = 1.45
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'MULTIPLY'; nt.links.new(lw.outputs['Fac'], fr.inputs[0]); nt.links.new(inv.outputs[0], fr.inputs[1])
    col = nt.nodes.new('ShaderNodeMix'); col.data_type = 'RGBA'; col.blend_type = 'ADD'; col.inputs['Factor'].default_value = 1
    em = b.inputs['Emission Color']
    if em.links: nt.links.new(em.links[0].from_socket, col.inputs['A'])
    sc_ = nt.nodes.new('ShaderNodeMix'); sc_.data_type = 'RGBA'; sc_.inputs['A'].default_value = (0, 0, 0, 1); sc_.inputs['B'].default_value = (.6, .62, .5, 1)
    nt.links.new(fr.outputs[0], sc_.inputs['Factor']); nt.links.new(sc_.outputs['Result'], col.inputs['B'])
    nt.links.new(col.outputs['Result'], em)
    rmix = nt.nodes.new('ShaderNodeMix'); rmix.data_type = 'FLOAT'; rmix.inputs['B'].default_value = .16
    if b.inputs['Roughness'].links: nt.links.new(b.inputs['Roughness'].links[0].from_socket, rmix.inputs['A'])
    else: rmix.inputs['A'].default_value = b.inputs['Roughness'].default_value
    nt.links.new(inv.outputs[0], rmix.inputs['Factor']); nt.links.new(rmix.outputs['Result'], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = .5
    if b.inputs['Alpha'].links: nt.links.remove(b.inputs['Alpha'].links[0])
# Yeni model oyundaki boş duruşla çizilir: kollar Godot'taki gibi (x=.25, z=±.25, YXZ) açık.
from mathutils import Matrix
for ob in bpy.data.objects:
    if ob.name in ('ArmL', 'ArmR'):
        sz = .25 if ob.name == 'ArmR' else -.25
        ob.rotation_mode = 'QUATERNION'
        ob.rotation_quaternion = (Matrix.Rotation(.25, 3, 'X') @ Matrix.Rotation(sz, 3, Vector((0, -1, 0)))).to_quaternion()
if 'Staff' in bpy.data.objects:
    for r in roots: r.location.z += .35  # oyundaki gibi: caster .35 süzülür
# Ateş küresi: oyundaki seer_fireball.gdshader gibi bakan yüzde sıcak çekirdek, kenarda kırmızı kor.
for ob in [o for o in bpy.data.objects if o.name.startswith('Orb')]:
    m = bpy.data.materials.new('FireballPreview'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .3
    ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.08, (1, .86, .45, 1); e[1].position, e[1].color = .85, (.6, .05, .01, 1)
    mid = e.new(.32); mid.color = (1, .4, .04, 1)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value = 5
    mo = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(lw.outputs['Facing'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], mo.inputs[0])
    ob.data.materials.clear(); ob.data.materials.append(m)
for i, (rz, col, e) in enumerate([((-44, 145), (1, .89, .8), 3.0), ((-44, -40), (.67, .73, 1), 2.4)]):
    L = bpy.data.lights.new('Sun%d' % i, 'SUN'); L.energy = e; L.color = col
    o = bpy.data.objects.new('Sun%d' % i, L); sc.collection.objects.link(o)
    # Godot yönü: -Z ileri; Blender'da +Y ön
    o.rotation_euler = (math.radians(90 + rz[0]), 0, math.radians(rz[1] + 180))
cam = bpy.data.cameras.new('Cam'); cam.type = 'ORTHO'; cam.ortho_scale = 3.75 * 16 / 9
co = bpy.data.objects.new('Cam', cam); sc.collection.objects.link(co); sc.camera = co
focus = Vector((0, 0, 1.2))
for shot, height, rz in [('front', 1.65, .13), ('angle', 8.75, .785), ('back', 8.75, 3.4)]:
    for piv in roots:
        piv.rotation_euler = (0, 0, rz)
    co.location = focus + Vector((0, 8, height))
    co.rotation_euler = (focus - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(out / ('raw-' + shot + '.png'))
    bpy.ops.render.render(write_still=True)
print('COMPARE OK')
