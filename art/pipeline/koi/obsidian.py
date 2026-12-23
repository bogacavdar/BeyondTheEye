import bpy, numpy as np, math
from pathlib import Path
root=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(root/'koi_first.blend'))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.select_all(action='SELECT')
if 'Veil' in bpy.data.objects:bpy.data.objects['Veil'].select_set(False)
bpy.context.view_layer.objects.active=bpy.data.objects['Torso']
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(62),island_margin=.004,margin_method='FRACTION',rotate_method='AXIS_ALIGNED_Y')
bpy.ops.object.mode_set(mode='OBJECT')
tris=[]
for ob in bpy.context.scene.objects:
 if ob.name=='Veil':continue
 m=ob.data
 if ob.name=='Orb':continue  # ateş küresi kendi malzemesini taşır
 m.calc_loop_triangles()
 uv=m.uv_layers.active.data
 print(ob.name,len(m.loop_triangles),[x.name for x in m.materials])
 for t in m.loop_triangles:
  k=['Wool','Plate','Horn','Bone','Ember','Talons'].index(m.materials[t.material_index].name)
  tris.append([[*uv[i].uv,*(ob.matrix_world@m.vertices[m.loops[i].vertex_index].co),k] for i in t.loops])
np.save(root/'uvkoi.npy',np.array(tris))
bpy.ops.wm.save_as_mainfile(filepath=str(root/'koi_uv.blend'))
