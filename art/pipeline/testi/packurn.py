import bpy,numpy as np
from pathlib import Path
r=Path(__file__).parent
game=r
bpy.ops.wm.open_mainfile(filepath=str(r/'urn_uv.blend'))
bpy.context.preferences.filepaths.save_version=0
mat=bpy.data.materials.new('Obsidian')
mat.use_nodes=True
nt=mat.node_tree
b=nt.nodes.get('Principled BSDF')
b.inputs['Metallic'].default_value=0
b.inputs['Emission Strength'].default_value=2.6
for i,(name,socket) in enumerate([('Rock','Base Color'),('Magma','Emission Color'),('Polish','Roughness')]):
 # Rock alfa kanalı Kova cam maskesini taşır (alfa 0 = cam); oyunda ember_obsidian 'glass' ile okunur.
 im=bpy.data.images.new('Priest'+name,width=1024,height=1024,alpha=(name=='Rock'))
 if name=='Polish':im.colorspace_settings.name='Non-Color'
 im.pixels.foreach_set(np.load(r/(name+'.npy')).ravel())
 im.update()
 im.file_format='PNG'
 im.pack()
 node=nt.nodes.new('ShaderNodeTexImage')
 node.image=im;node.location=(-640,430-i*350)
 if name=='Polish':   # Revizyon 3: metal haritası (B kanalı)
  sp=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(node.outputs[0],sp.inputs[0])
  nt.links.new(sp.outputs[1],b.inputs['Roughness']);nt.links.new(sp.outputs[2],b.inputs['Metallic'])
 else:nt.links.new(node.outputs[0],b.inputs[socket])
for ob in bpy.context.scene.objects:
 m=ob.data
 for f in m.polygons:
  if f.material_index<4:f.material_index=0
 m.materials[0]=mat
 for i in [3,2,1]:m.materials.pop(index=i)
bpy.ops.wm.save_as_mainfile(filepath=str(game/'TestiTasiyici.blend'))
bpy.ops.export_scene.gltf(filepath=str(game/'urn_bearer.glb'),export_format='GLB',export_animations=False,export_yup=True)
