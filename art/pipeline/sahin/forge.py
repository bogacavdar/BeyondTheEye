import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Avcı Şahin (Yay sıçrayanı): mor tüylü, altın tüy uçlu yırtıcı; lacivert göğüs, tunç gaga ve kaş siperi, tunç
# bacaklar; iki altın göz m_eye. Göğüste tunç plaka. Kanatlar (ArmL/ArmR) tek tek tüylerden kurulur; birincil tüy
# uçları ve pençeler m_claw (dalışta uyarı rengine geçer).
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
NAMES=['Silver','Night','Void','Trim','Ember','Talons']
mats=[mat('Silver','6e40b4',.2),mat('Night','24347a',.3),mat('Void','121624'),mat('Trim','b06e23',.6),mat('Ember','ffd98a',0,3),mat('Talons','e0b050',.6,.3)]
S=1.1
FL=.72
ZC=-.05
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S+ZC
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
parts=[]
parts=[]
for j,name in enumerate(['Torso','Head']):
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v) for v in data['v']],data['f'].tolist())
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(7000 if not j else 2500)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center)
  k=0
  if not j:
   if z>.0 and (x/.3)**2+((y+.02)/.4)**2<1:k=1   # lacivert göğüs
   if y<-.42:k=3                       # tunç bacaklar
  else:
   if z>.24 and y<.8:k=3               # tunç gaga
  p.material_index=k
  p.use_smooth=True
 parts.append(obj)
torso,headm=parts
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(torso,dg)
hb=BVHTree.FromObject(headm,dg)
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
# Gözler: başın iki yanında altın ışık; üstünde tunç kaş siperi.
dz=[]
for sd in (-1,1):
 h=hb.ray_cast(conv((-.1+sd*1.0,.76,.14)),Vector((-sd,0,0)))
 assert h[0] is not None
 blob('Eye',h[0]+h[1]*.002,(.022,.05,.04),(0,0,0),4,2);dz.append(tuple(h[0]))
 blob('Brow',h[0]+h[1]*.01+Vector((0,.02,.045)),(.03,.07,.022),(math.radians(-15),0,0),3,2)
np.save(root/'face.npy',np.array(dz+[tuple(conv((-.1,.76,.14)))]))
# Pençeler: iki bacağın ucunda öne üç, arkaya bir kıvrık pençe (m_claw); dalışta en alttaki parça.
for sd in (-1,1):
 F=conv((sd*.14,-.63,-.12))
 blob('Thigh',conv((sd*.13,-.36,-.08)),(.1,.12,.12),(0,0,0),0,3)
 tube('Leg',[conv((sd*.13,-.4,-.08)),conv((sd*.14,-.58,-.1)),F+Vector((0,0,.03))],[.055,.045,.04],3,K=10)
 blob('Foot',F+Vector((0,0,.02)),(.07,.07,.045),(0,0,0),3,2)
 for o,dirv in ((-.06,Vector((-.35,1,0))),(0,Vector((0,1,0))),(.06,Vector((.35,1,0))),(0,Vector((0,-1,0)))):
  d=dirv.normalized();b=F+Vector((o,0,0))
  tube('Talon',[b,b+d*.08+Vector((0,0,-.01)),b+d*.15+Vector((0,0,-.05)),b+d*.18+Vector((0,0,-.1))],[.03,.025,.014,.003],5,K=6)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kanatlar: gerçek kartal kanadı gibi ince ve yassı. Önde kısa örtü tüyleri, ortada üst üste binen ikincil tüyler,
# uçta aralarında boşluk kalan yedi uzun ayrık birincil tüy. Tüyler gece mavisi, uçları gümüş (m_claw: uyarıda yanan kısım).
# Oyunda kol düğümü kanadı çırpar.
def feather(name,B,d,L,W,tip=.72,lift=0.0,m=1):
 d=d.normalized();sd=Vector((0,0,1)).cross(d).normalized()
 v=[];NV=7
 for i in range(NV):
  t=i/(NV-1)
  w=W*(.45+.55*math.sin(math.pi*min(t*.8+.2,1)))*(1 if t<.95 else .4)
  c=B+d*(L*t)+Vector((0,0,lift*t))
  v+= [c-sd*w, c+Vector((0,0,.03)), c+sd*w]
 f=[(i*3+a,i*3+a+1,(i+1)*3+a+1,(i+1)*3+a) for i in range(NV-1) for a in range(2)]
 h=mesh(name,v,f)
 h.data.materials.append(mats[m]);h.data.materials.append(mats[5])
 for p in h.data.polygons:
  p.material_index=1 if (p.index//2)/(NV-1)>=tip else 0
  p.use_smooth=True
 mod(h,'SOLIDIFY',thickness=.03,offset=0)
 fix(h)
 return h
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 P=conv((sd*.28,.36,-.12))
 Lw=1.0
 def at(t):return P+Vector((sd*Lw*t,-.08*t,.38*t-.1*t*t))
 kids=[tube('WingBone',[at(t) for t in [i/8 for i in range(9)]],[.062*(1-.6*t)+.014 for t in [i/8 for i in range(9)]],0,K=10)]
 # İkincil tüyler: kolun iç üçte ikisi boyunca arkaya, üst üste binerek.
 for i in range(8):
  t=.03+.66*i/7
  kids.append(feather('Secondary',at(t)+Vector((0,0,-.012-.022*(i%2))),Vector((sd*(.06+.3*t),-1,.62)),.66+.12*t,.115,tip=.95,m=i%2))
 # Birincil tüyler: uçta yelpaze gibi açılan, aralarında boşluk kalan uzun tüyler.
 for j_ in range(7):
  i=j_;u=i/6
  ang=math.radians(-75+70*u)                      # arkadan dışa doğru yelpaze
  d=Vector((sd*math.cos(math.radians(90)+ang*-1)*0+sd*math.sin(math.radians(15+70*u)),-math.cos(math.radians(15+70*u)),0))
  kids.append(feather('Primary',at(.7+.3*u)+Vector((0,0,-.01)),d+Vector((0,0,.5*(1-.6*u))),.82+.16*math.sin(math.pi*u),.088,tip=.8,lift=.04*u,m=j_%2))
 # Örtü tüyleri: önde kısa, iki sıra.
 for row,(off,Lc) in enumerate(((.0,.2),(.06,.13))):
  for i in range(12):
   t=.02+.92*i/11
   kids.append(feather('Covert',at(t)+Vector((0,-off,.02+.01*row)),Vector((sd*.15,-1,.55)),Lc*1.35,.08,tip=1.1,m=0))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 bpy.context.view_layer.objects.active=kids[0]
 bpy.ops.object.join()
 w=bpy.context.object;w.name=name
 fix(w)
 idx=[NAMES.index(m.name) for m in w.data.materials]
 new=[idx[p.material_index] for p in w.data.polygons]
 w.data.materials.clear();allmats(w)
 for p,k in zip(w.data.polygons,new):p.material_index=k
 w.data.transform(Matrix.Translation(-P));w.location=P
 arms.append(w)
for ob in [torso]+arms:
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'hawk_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'hawk_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
