import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
# Gül Dikeni: hacimlerden sarmaşık gövde ve kollar; yaprak yaprak kurulan gül baş, içinde iki yeşil kor göz,
# omuzlarda küçük güller, göğüste yosunlu taş plaka, eğri diken pençeler, ayak pençeleri ve gövdede dikenler.
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(5)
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
def mat(name,hexcolor,metal=0,glow=0):
 m=bpy.data.materials.new(name)
 m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 color=tuple((i/255)**2.2 for i in bytes.fromhex(hexcolor))+(1,)
 b.inputs['Base Color'].default_value=color
 b.inputs['Metallic'].default_value=metal
 b.inputs['Roughness'].default_value=.6
 if glow:
  b.inputs['Emission Color'].default_value=color
  b.inputs['Emission Strength'].default_value=glow
 return m
NAMES=['Vine','Stone','Petal','Leaf','Ember','Talons']
mats=[mat('Vine','2f6e46'),mat('Stone','807e78'),mat('Petal','ec78a0',0,.3),mat('Leaf','5a963c'),mat('Ember','c0ff70',0,3),mat('Talons','a3345c',0,.3)]
S=1.25
FL=.86
ZC=.2
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
def solo(obj,idx):
 obj.data.materials.clear();allmats(obj)
 for p in obj.data.polygons:p.material_index=idx;p.use_smooth=True
parts=[]
pivots=[Vector()]
for j in (1,2):
 d=np.load(root/('vol%d.npz'%j))['v']
 top=d[d[:,1]>d[:,1].max()-.06].mean(0)
 pivots.append(conv(top)-Vector((0,0,.04)))
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 pts=[conv(v) for v in data['v']]
 obj=mesh(name,[p-pivot for p in pts],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(9000 if not j else 1800)/max(1,len(obj.data.polygons))))
 fix(obj)
 solo(obj,0)
 parts.append(obj)
torso,armL,armR=parts
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(torso,dg)
def blob(name,loc,size,rot,idx,sub=3):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
 a=bpy.context.object;a.name=name;a.scale=size;a.rotation_euler=rot;a.data.materials.append(mats[idx])
 for p in a.data.polygons:p.use_smooth=True
 return a
def tube(name,pts,radii,idx,K=8):
 rings=[]
 for i,p in enumerate(pts):
  q=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
  tan=q.normalized();ref=Vector((1,0,0)) if abs(tan.x)<.9 else Vector((0,0,1))
  side=tan.cross(ref).normalized();up=tan.cross(side)
  rings.append([p+(side*math.cos(a)+up*math.sin(a))*radii[i] for a in [2*math.pi*k/K for k in range(K)]])
 N=len(pts)-1
 v=[w for r in rings for w in r]
 fs=[(i*K+k,i*K+(k+1)%K,(i+1)*K+(k+1)%K,(i+1)*K+k) for i in range(N) for k in range(K)]
 fs.append(tuple(range(K))[::-1]);fs.append(tuple(N*K+k for k in range(K)))
 h=mesh(name,v,fs);fix(h)
 h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def frame(axis):
 e1=axis.cross(Vector((1,0,0)) if abs(axis.x)<.9 else Vector((0,1,0))).normalized()
 return e1,axis.cross(e1)
def petal(C,axis,ang,r0,length,width,tilt,cup,lip,idx,th=.012):
 # Kupa gibi kıvrık yaprak: kenarlar içe, uç dışa kıvrılır; ince kabuk kalınlık kazanır.
 e1,e2=frame(axis)
 rad=e1*math.cos(ang)+e2*math.sin(ang)
 tang=axis.cross(rad)
 d=axis*math.cos(tilt)+rad*math.sin(tilt)
 n=rad*math.cos(tilt)-axis*math.sin(tilt)
 NU,NV=7,7
 v=[]
 for b in range(NV):
  t=b/(NV-1)
  w=width*(.3+.7*math.sin(math.pi*min(t*.78+.12,1)))
  for a in range(NU):
   u=a/(NU-1)*2-1
   v.append(C+rad*r0+d*(length*t)+tang*(w*u)-n*(cup*(1-u*u)*-1+cup*u*u)+n*(lip*t**3))
 fs=[(b*NU+a,b*NU+a+1,(b+1)*NU+a+1,(b+1)*NU+a) for b in range(NV-1) for a in range(NU-1)]
 h=mesh('Petal',v,fs)
 mod(h,'SOLIDIFY',thickness=th,offset=0)
 fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def rose(C,axis,k,eyes=False):
 blob('Bud',C+axis*.05*k,(.055*k,.055*k,.075*k),axis.to_track_quat('Z','Y').to_euler(),2)
 for i,(cnt,r0,ln,wd,tl,cp,lp) in enumerate([(4,.02,.12,.065,.22,.012,0),(5,.04,.16,.09,.5,.018,.01),(6,.06,.19,.115,.85,.02,.025),(7,.08,.2,.13,1.18,.018,.045)]):
  for q in range(cnt):
   petal(C,axis,2*math.pi*q/cnt+i*.9,r0*k,ln*k,wd*k,tl,cp*k,lp*k,2)
 for q in range(5):
  petal(C-axis*.02*k,axis,2*math.pi*q/5+.3,.05*k,.2*k,.05*k,1.95,.008*k,-.02*k,3,th=.01)
 if eyes:
  e1,e2=frame(axis)
  fw=(Vector((0,1,0))-axis*axis.y).normalized()
  side=axis.cross(fw).normalized()
  for s in (-1,1):
   blob('Eye',C+axis*.115+fw*.075+side*s*.05,(.036,.036,.026),axis.to_track_quat('Z','Y').to_euler(),4,2)
# Boyun: gövde tepesindeki kesik yüzün ortası; gül öne ve yukarı bakar, oyun kamerasından içi görünür.
tv=np.array([v.co[:] for v in torso.data.vertices])
neck=Vector(tv[tv[:,2]>tv[:,2].max()-.05].mean(0))
axis=Vector((0,math.sin(.55),math.cos(.55)))
# Gül sırttaki tümseğin üstüne çıkar; boyunda yeşil sap ve çanak yapraklar onu gövdeye bağlar.
blob('Stem',neck+Vector((0,.02,.07)),(.11,.11,.11),(0,0,0),3)
rose(neck+axis*.15,axis,1.45,True)
# Omuz gülleri ve göğüste yosunlu taş plaka.
for j,s in ((1,-1),(2,1)):
 p=pivots[j]
 hit=bvh.ray_cast(p+Vector((0,0,.5)),Vector((0,0,-1)))
 base=hit[0] if hit[0] else p
 rose(base+Vector((0,0,.0)),Vector((s*.45,.35,.82)).normalized(),.55)
hit=bvh.ray_cast(conv((0,.25,0))+Vector((0,3,0)),Vector((0,-1,0)))
if hit[0]:blob('Plate',hit[0]+Vector((0,-.01,0)),(.16,.05,.13),(0,0,0),1)
for s in (-1,1):
 hit=bvh.ray_cast(conv((s*.2,.42,0))+Vector((0,3,0)),Vector((0,-1,0)))
 if hit[0]:blob('Plate',hit[0]+Vector((0,-.012,0)),(.1,.04,.08),(0,0,s*.4),1)
def thorns(obj,count,seed,lo=.12):
 # Yüzeye gömülü kökten dışa bakan küçük eğri dikenler.
 rnd=random.Random(seed)
 polys=[p for p in obj.data.polygons if (obj.matrix_world@p.center).z>lo]
 out=[]
 for p in rnd.sample(polys,min(count,len(polys))):
  c=obj.matrix_world@p.center;nr=(obj.matrix_world.to_3x3()@p.normal).normalized()
  up=Vector((0,0,1))
  tip=c+nr*.075+up*.025
  out.append(tube('Thorn',[c-nr*.015,c+nr*.035+up*.006,tip],[.02,.011,.002],5,K=6))
 return out
for t in thorns(torso,46,1):pass
# Ayaklar: her bacak ucundan öne ve yanlara yayılan üç pençe.
for f in np.load(root/'vol0.npz')['feet']:
 F=conv(f);F.z=.05
 for a in (-.55,0,.55):
  d=Vector((math.sin(a),math.cos(a),0))
  tube('Toe',[F+d*.02+Vector((0,0,.05)),F+d*.14+Vector((0,0,.035)),F+d*.24+Vector((0,0,.008))],[.04,.026,.004],5)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Eller: bileğin ucundan öne ve içe kıvrılan üç diken pençe; kökleri kolun içine gömülüdür.
for side,arm in ((-1,armL),(1,armR)):
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 W=Vector(vs[vs[:,2]<vs[:,2].min()+.03].mean(0))
 kids=thorns(arm,12,7+side,arm.matrix_world.translation.z-1)
 for o in (-.055,0,.055):
  sd=Vector((o,0,0))
  pts=[W+Vector((0,0,.05))+sd*.6]
  for i in range(1,7):
   t=i/6;a=t*1.7
   pts.append(W+sd*(1+.6*t)+Vector((-side*.02*t,.17*(1-math.cos(a)),-.17*math.sin(a))))
  kids.append(tube('Claw',pts,[.04*(1-t)+.004 for t in [i/6 for i in range(7)]],5))
 kids.append(blob('Wrist',W+Vector((0,.0,.02)),(.07,.07,.06),(0,0,0),3,2))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 fix(arm)
for ob in (torso,armL,armR):
 for m in mats:
  if m.name not in ob.data.materials:ob.data.materials.append(m)
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'thorn_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'thorn_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
