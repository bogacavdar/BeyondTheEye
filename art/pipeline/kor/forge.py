import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
game=root
bpy.ops.wm.read_factory_settings(use_empty=True)
import numpy as np
def mesh(name,v,f):
 m=bpy.data.meshes.new(name)
 m.from_pydata(v,[],f)
 m.update()
 obj=bpy.data.objects.new(name,m)
 bpy.context.collection.objects.link(obj)
 bpy.context.view_layer.objects.active=obj
 return obj
def mod(obj,what,**kw):
 bpy.context.view_layer.objects.active=obj
 md=obj.modifiers.new(what,what)
 for k,v in kw.items():setattr(md,k,v)
 bpy.ops.object.modifier_apply(modifier=md.name)
def fix(obj):
 b=bmesh.new()
 b.from_mesh(obj.data)
 bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
 b.to_mesh(obj.data)
 b.free()
def mat(name,hexcolor,metal=.18,glow=0):
 m=bpy.data.materials.new(name)
 m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 color=tuple((i/255)**2.2 for i in bytes.fromhex(hexcolor))+(1,)
 b.inputs['Base Color'].default_value=color
 b.inputs['Metallic'].default_value=metal
 b.inputs['Roughness'].default_value=.48
 if glow:
  b.inputs['Emission Color'].default_value=color
  b.inputs['Emission Strength'].default_value=glow
 return m
mats=[mat('Basalt','30283b'),mat('Iron','554454',.48),mat('Horn','291c24',.42),mat('Copper','b85927',.61),mat('Ember','ff5209',0,3),mat('Talons','d54212',.25,.8)]
def conv(v):
 x,y,z=v
 return Vector((x*.84,(z-.07)*.91,(y+.835)*1.055))
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=conv(([-0,-.46,.46][j],.233,.04)) if j else Vector()
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.52,iterations=9)
 mod(obj,'DECIMATE',ratio=min(1,(5700 if not j else 1800)/max(1,len(obj.data.polygons))))
 fix(obj)
 for m in mats:obj.data.materials.append(m)
 for p in obj.data.polygons:
  v=p.center+pivot
  x=abs(v.x)/.84;y=v.z/1.055-.835;z=v.y/.91+.07
  k=0
  if j:
   if y>.148 or -.37<y<-.19:k=1
   if abs(y-.151)<.017 or abs(y+.36)<.016:k=3
   if y<-.54:k=5
   if .045<y<.094 and z>.086:k=4
  elif y>.427 and x>.164:
   k=2
   if x>.495 and z>.18:k=5
   if x>.607 and z>.20:k=4
   if z>.16 and min(abs(x-i) for i in [.205,.30,.392,.47])<.010:k=3
  elif -.60<y<-.39 or y>.548 or (.095<y<.22 and z<.36):k=1
  elif y<-.74:k=2
  elif -.245<y<-.215 or -.73<y<-.707:k=3
  p.material_index=k
  p.use_smooth=True
 if not j:torso=obj
def gem(name,center,size,rot,idx):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=conv(center))
 a=bpy.context.object;a.name=name;a.scale=size;a.rotation_euler=rot;a.data.materials.append(mats[idx]);a.parent=torso
for s in [-1,1]:
 gem('Socket',(s*.104,.491,.528),(.092,.04,.055),(0,-s*.39,-s*.39),2)
 gem('Eye',(s*.103,.493,.559),(.068,.032,.029),(0,-s*.43,-s*.39),4)
 gem('Brow',(s*.102,.555,.547),(.098,.03,.024),(0,-s*.45,-s*.3),3)
 for i in range(3):
  x=.105-i*.023
  gem('Fissure',(s*x,.066-.103*i,.385-.021*i),(.121-i*.021,.026,.018),(0,-s*.44,-s*.20),4 if i<2 else 5)
 gem('Ear',(s*.235,.444,.325),(.094,.049,.042),(0,s*.54,0),3)
gem('Heart',(0,.057,.39),(.049,.036,.072),(0,0,0),4)
gem('Crown',(0,.644,.493),(.042,.039,.074),(.26,0,0),5)
for side in [-1,1]:
 arm=bpy.data.objects['ArmL' if side<0 else 'ArmR']
 for i in range(3):
  bpy.ops.mesh.primitive_cone_add(vertices=7,radius1=.004,radius2=.049,depth=.213,location=conv((side*(.64+i*.086),-.567+.033*i,.32)))
  claw=bpy.context.object;claw.rotation_euler=(.56,.32*side,0)
  claw.data.materials.append(mats[2])
  claw.parent=arm;claw.matrix_parent_inverse=arm.matrix_world.inverted()
 for i in range(2):
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=conv((side*(.46+i*.034),.292-i*.075,.033)))
  shell=bpy.context.object;shell.scale=(.203,.246,.12);shell.rotation_euler[1]=side*.27
  shell.data.materials.append(mats[2] if i==0 else mats[3])
  shell.parent=arm;shell.matrix_parent_inverse=arm.matrix_world.inverted()
 bpy.ops.object.select_all(action='DESELECT')
 for part in list(arm.children)+[arm]:part.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
for i in range(4):
 gem('Spine',(0,.48-.14*i,-.21-.035*i),(.084,.06,.114),(.26,0,0),2)
 gem('SpineInlay',(0,.48-.14*i,-.255-.035*i),(.022,.026,.062),(.26,0,0),5)
bpy.ops.object.select_all(action='DESELECT')
for part in list(torso.children)+[torso]:part.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(game/'imp_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(game/'imp_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
