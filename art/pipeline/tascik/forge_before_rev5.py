import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Gülçakıl: golemden kopan küçük kaya; gövde ve kollar Hunyuan hacminden. Yüzde iri zümrüt kor kristal ve iki göz,
# sırtta kristal kıymık, tepede yosun ve küçük gül, gül kırmızısı taş boğa boynuzları ve el pençeleri
# (ikisi de hazırlıkta uyarı rengine geçer).
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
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
NAMES=['Earth','Stone','Void','Trim','Ember','Talons']
mats=[mat('Earth','6e665c'),mat('Stone','8a8880'),mat('Void','101414'),mat('Trim','ec6c9a',0,.3),mat('Ember','c0ff70',0,3),mat('Talons','a3345c',0,.3)]
S=.88
FL=.58
ZC=.05
# Revizyon 1: D08 Gültaç Golemi'nin küçüğü gibi dik durmasın; gövde boyca uzar, yükseklik basılır (yatay, sürünen çakıl).
LZ,LY,LX=1.45,.72,1.42   # Revizyon 3: yatayda belirgin geniş
# Revizyon 3: gövde yeniden biçimlenir. Sırt kamburu (y>.1) ezilir, ön yarı (z>.05) öne uzar: baş öne çıkar,
# silüet alçak ve uzun bir kaya sırtı olur. conv ve back birbirinin tersi kalır (dikiş, diken ve pençe konumları için).
HY,HK=.1,.45
FZ,FK=.05,1.6
def conv(v):
 x,y,z=v
 if y>HY:y=HY+(y-HY)*HK
 if z>FZ:z=FZ+(z-FZ)*FK
 return Vector((x*S*LX,(z-ZC)*S*LZ,(y+FL)*S*LY))
def back(c):
 x,y,z=c.x/(S*LX),c.z/(S*LY)-FL,c.y/(S*LZ)+ZC
 if y>HY:y=HY+(y-HY)/HK
 if z>FZ:z=FZ+(z-FZ)/FK
 return x,y,z
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
parts=[]
pivots=[Vector(),conv((-.55,.1,.15)),conv((.55,.1,.15))]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(6000 if not j else 1500)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  k=1
  if not j and y<-.3:k=0                 # toprak rengi ayaklar
  p.material_index=k
  p.use_smooth=True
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
def petal(C,axis,ang,r0,length,width,tilt,cup,lip,idx,th=.01):
 e1,e2=frame(axis)
 rad=e1*math.cos(ang)+e2*math.sin(ang)
 tang=axis.cross(rad)
 d=axis*math.cos(tilt)+rad*math.sin(tilt)
 n=rad*math.cos(tilt)-axis*math.sin(tilt)
 NU,NV=6,6
 v=[]
 for b in range(NV):
  t=b/(NV-1)
  w=width*(.3+.7*math.sin(math.pi*min(t*.78+.12,1)))
  for a in range(NU):
   u=a/(NU-1)*2-1
   v.append(C+rad*r0+d*(length*t)+tang*(w*u)-n*(cup*(2*u*u-1))+n*(lip*t**3))
 fs=[(b*NU+a,b*NU+a+1,(b+1)*NU+a+1,(b+1)*NU+a) for b in range(NV-1) for a in range(NU-1)]
 h=mesh('Petal',v,fs)
 mod(h,'SOLIDIFY',thickness=th,offset=0)
 fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def rose(C,axis,k,deep=1.0):
 blob('Bud',C+axis*.06*k,(.06*k,.06*k,.095*k),axis.to_track_quat('Z','Y').to_euler(),3)
 for i,(cnt,r0,ln,wd,tl,cp,lp) in enumerate([(4,.02,.12,.065,.22,.012,0),(5,.04,.16,.09,.5,.018,.01),(6,.06,.19,.115,.85,.02,.025),(7,.08,.2,.13,1.18,.018,.045)]):
  for q in range(cnt):
   petal(C,axis,2*math.pi*q/cnt+i*.9,r0*k,ln*k,wd*k,tl*deep,cp*k,lp*k,3)
def cast(o,d):
 return bvh.ray_cast(Vector(o),Vector(d))
def top(sx,sz):
 return cast(conv((sx,2,sz)),(0,0,-1))
def front(sx,sy):
 return cast(conv((sx,sy,2)),(0,-1,0))
def crystal(C,axis,h,r):
 # Altıgen zümrüt kristal: kökü kabuğa gömülü, ucu dışa doğru.
 q=axis.to_track_quat('Z','Y').to_euler()
 bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r,radius2=r*.35,depth=h,location=C+axis*(h*.35))
 a=bpy.context.object;a.rotation_euler=q;a.data.materials.append(mats[4])
 bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r*.35,radius2=0,depth=h*.35,location=C+axis*(h*1.02))
 b=bpy.context.object;b.rotation_euler=q;b.data.materials.append(mats[4])
# Gül kırmızısı taş boğa boynuzları: başın iki yanından yana ve yukarı kıvrılır.
for s in (-1,1):
 r=conv((s*.3,.52,.1))
 pts=[r-Vector((s*.05,0,0))]+[r+Vector((s*(.05+.28*t),.04*t*t,.03*t+.26*t**2.2)) for t in [i/10 for i in range(1,11)]]
 tube('Horn',pts,[.075*(1-.85*t)+.01 for t in [i/10 for i in range(11)]],5,K=8)
# Yüz: iri altıgen zümrüt kristal, altında iki yeşil göz.
hit=front(0,.36)
assert hit[0] is not None
crystal(hit[0]-Vector((0,.05,0)),Vector((0,1,.35)).normalized(),.34,.14)
for s in (-1,1):
 hit=front(s*.17,.12)
 if hit[0]:blob('Eye',hit[0]+hit[1]*.006,(.05,.03,.035),(0,0,-s*.25),4,2)
# Sırt kıymığı ve tepede yosun üstünde küçük gül (üstten bakan kamerada görünür).
# Revizyon 1: üç küçük kıymık yerine tek büyük asimetrik gül dikeni: sol omuz arkasından çıkar, geriye ve yukarı
# kancalanır; geniş kök, sivri uç. Siluetin ilk bakışta okunan parçası.
hit=top(-.24,-.2)
assert hit[0] is not None
B=hit[0]-Vector((0,0,.04))
pts=[B+Vector((-.36*t,-.5*t-.25*t*t,.58*t-.52*t**3)) for t in [i/14 for i in range(15)]]
tube('Thorn',pts,[.14*(1-t)**1.6+.005 for t in [i/14 for i in range(15)]],2,K=10)
blob('ThornRoot',B+Vector((0,0,.02)),(.2,.2,.08),(0,0,0),1,2)
hit=top(-.12,.12)
if hit[0]:
 blob('MossCap',hit[0],(.16,.14,.05),(0,0,0),1,2)
 rose(hit[0]+Vector((0,0,.03)),Vector((0,.25,1)).normalized(),.46,.8)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Pençeler: elin ucundan aşağı ve öne kıvrılan üç gül kırmızısı taş pençe.
for side,arm in ((-1,armL),(1,armR)):
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 low=vs[vs[:,2]<vs[:,2].min()+.06]
 W=Vector(low.mean(0))
 kids=[]
 for o in (-.07,0,.07):
  b=W+Vector((o,.05,.06))
  kids.append(tube('Claw',[b,b+Vector((o*.3,.1,-.03)),b+Vector((o*.45,.19,-.07)),b+Vector((o*.5,.23,-.12))],[.045,.035,.02,.004],5,K=6))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 fix(arm)
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'pebble_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'pebble_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
