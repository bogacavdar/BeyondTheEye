import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector
import numpy as np
# Mars Kâhini: hacimlerden gövde ve kollar, elle yerleştirilmiş koç boynuzları, gözler ve kor küresi.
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
def mat(name,hexcolor,metal=.18,glow=0):
 m=bpy.data.materials.new(name)
 m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 color=tuple((i/255)**2.2 for i in bytes.fromhex(hexcolor))+(1,)
 b.inputs['Base Color'].default_value=color
 b.inputs['Metallic'].default_value=metal
 b.inputs['Roughness'].default_value=.5
 if glow:
  b.inputs['Emission Color'].default_value=color
  b.inputs['Emission Strength'].default_value=glow
 return m
NAMES=['Robe','Bone','Horn','Trim','Ember','Talons']
mats=[mat('Robe','17141b'),mat('Bone','c4b096',.1),mat('Horn','291c24',.42),mat('Trim','b85927',.61),mat('Ember','ff5209',0,3),mat('Talons','d54212',.25,.8)]
S=1.42
K=1.35      # etek uzama oranı (bel altı)
F=.25+.68*K # zemin: kaynakta y=-.93
NARROW=.035 # omuz daralması
def smooth(a):
 a=min(max(a,0),1);return a*a*(3-2*a)
def conv(v,stretch=True):
 x,y,z=v
 if stretch and y<-.25:y=-.25+(y+.25)*K
 return Vector((x*S,(z-.02)*S,(y+F)*S))
def back(c,stretch=True):
 y=c.z/S-F
 if stretch and y<-.25:y=-.25+(y+.25)/K
 return c.x/S,y,c.y/S+.02
def shoulder(y):
 # Omuz ve göğüs hafifçe daralır, baş ve etek etkilenmez.
 return 1-.14*smooth((y+.3)/.15)*smooth((.32-y)/.12)
pivots=[Vector(),conv((-.25+NARROW,.04,.05),False),conv((.25-NARROW,.04,.05),False)]
def drape(obj):
 # Etek kenarı düzgün bir elipse çekilir, sonra omuzdan eteğe inen kumaş kıvrımları açılır.
 n=len(obj.data.vertices);co=np.zeros(n*3);obj.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)
 low=co[:,2]<.5;cx,cy=co[low,0].mean(),co[low,1].mean()
 dx,dy=co[:,0]-cx,co[:,1]-cy;ang=np.arctan2(dx,dy);r=np.hypot(dx,dy)
 B=48;bi=((ang+np.pi)/(2*np.pi)*B).astype(int)%B
 band=(co[:,2]>.22)&(co[:,2]<.36)
 ref=np.array([r[band&(bi==b)].max() if (band&(bi==b)).any() else np.nan for b in range(B)])
 ref=np.where(np.isnan(ref),np.nanmedian(ref),ref)
 ref=np.convolve(np.r_[ref[-3:],ref,ref[:3]],np.ones(7)/7,'valid')
 hz=(co[:,2]/.04).astype(int)
 for h in range(int(.32/.04)+1):
  sel=(hz==h)&(co[:,2]<.32)
  for b in range(B):
   s2=sel&(bi==b)
   if not s2.any():continue
   z=co[s2,2].mean();target=ref[b]*(1+.34*((.32-z)/.32)**1.3)
   w=smooth_np((.34-co[s2,2])/.14)
   r[s2]*=1+(target/r[s2].max()-1)*w
 co[:,0]=cx+np.sin(ang)*r;co[:,1]=cy+np.cos(ang)*r
 obj.data.vertices.foreach_set('co',co.ravel());obj.data.update()
 # Etek bölgesi yumuşatılır; açısal kademeler ve erimiş görünüm kalkar.
 vg=obj.vertex_groups.new(name='Hem')
 for i,z in enumerate(co[:,2]):
  w=float(smooth_np((.45-z)/.3))
  if w>0:vg.add([i],w,'REPLACE')
 mod(obj,'SMOOTH',factor=.9,iterations=24,vertex_group='Hem')
 co=np.zeros(n*3);obj.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)
 dx,dy=co[:,0]-cx,co[:,1]-cy;ang=np.arctan2(dx,dy);r=np.hypot(dx,dy)
 a=ang+.45*np.sin(3*ang)
 depth=np.clip((1.75-co[:,2])/1.75,0,1)
 amp=(.014+.06*depth)*smooth_np((1.78-co[:,2])/.5)
 r+=amp*((.5+.5*np.cos(16*a))**1.6-.35)
 co[:,0]=cx+np.sin(ang)*r;co[:,1]=cy+np.cos(ang)*r
 co[:,2]=np.where(co[:,2]<.05,co[:,2]*.3,co[:,2])
 obj.data.vertices.foreach_set('co',co.ravel());obj.data.update()
def smooth_np(a):
 a=np.clip(a,0,1);return a*a*(3-2*a)
WRIST=None
def trim_hand(obj):
 # Voksel el kesilir, yen ağzı kapatılır; eller aşağıda yeniden kurulur.
 wz=conv((0,-.43,0),False).z-obj.location.z
 b=bmesh.new();b.from_mesh(obj.data)
 bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z<wz],context='VERTS')
 edges=[e for e in b.edges if e.is_boundary]
 bmesh.ops.holes_fill(b,edges=edges,sides=0)
 b.to_mesh(obj.data);b.free();obj.data.update()
parts=[]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 if j:
  pts=[conv(v,False)+Vector((-(1 if j==2 else -1)*NARROW*S,0,0)) for v in data['v']]
  # Yenler omuz ekseni çevresinde inceltilir.
  c0=conv((-.25 if j==1 else .25,.04,.05),False)
  pts=[Vector((c0.x+(p.x-c0.x)*.84,c0.y+(p.y-c0.y)*.88,p.z)) for p in pts]
 else:
  pts=[conv((v[0]*shoulder(v[1]),v[1],v[2])) for v in data['v']]
  # Cüppe aşağı uzar ve etek yere dökülür gibi genişler.
  for p in pts:
   y=p.z/S-F
   if y<-.25:
    t=min((-.25-y)/(F-.25),1)
    g=1+.55*t**1.4+.38*smooth((t-.72)/.28);p.x*=g;p.y*=g
 obj=mesh(name,[p-pivot for p in pts],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 if not j:drape(obj)
 if j:trim_hand(obj)
 mod(obj,'DECIMATE',ratio=min(1,(9000 if not j else 1500)/max(1,len(obj.data.polygons))))
 fix(obj)
 for m in mats:obj.data.materials.append(m)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot,not j)
  ax=abs(x)
  k=0
  if j:
   if -.42<y<-.36:k=3          # yen ağzı
   if y<-.43:k=2               # kemikli el
   if y<-.515:k=5              # pençe uçları
  else:
   if z>.235 and y>-.06:k=1    # koç kafatası burnu
   if y>.39 and z>.13:k=1      # maske yüzü
   if y>.42 and ax>.21:k=2     # kulak boynuzları
   if .325<y<.352 and z<.2:k=3 # ince yaka
   # Etek kenarı ışıması lava.py'de yükseklikle verilir; kenar dişli görünmez.
  p.material_index=k
  p.use_smooth=True
 parts.append(obj)
torso=parts[0]
def gem(name,center,size,rot,idx,parent=None):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=conv(center))
 a=bpy.context.object;a.name=name;a.scale=size;a.rotation_euler=rot;a.data.materials.append(mats[idx])
 if parent:a.parent=parent;a.matrix_parent_inverse=parent.matrix_world.inverted()
 return a
def tube(name,pts,radii,idx,K=10):
 # Noktalar boyunca daralan kapalı boru (boynuz, parmak).
 rings=[]
 for i,p in enumerate(pts):
  q=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
  tan=q.normalized();ref=Vector((1,0,0)) if abs(tan.x)<.9 else Vector((0,0,1))
  side=tan.cross(ref).normalized();up=tan.cross(side)
  rings.append([p+(side*math.cos(a)+up*math.sin(a))*radii[i] for a in [2*math.pi*k/K for k in range(K)]])
 N=len(pts)-1
 v=[w for ring in rings for w in ring]
 fs=[(i*K+k,i*K+(k+1)%K,(i+1)*K+(k+1)%K,(i+1)*K+k) for i in range(N) for k in range(K)]
 fs.append(tuple(range(K))[::-1]);fs.append(tuple(N*K+k for k in range(K)))
 h=mesh(name,v,fs);fix(h)
 h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def horn(s):
 # Kıvrık koç boynuzu: başın yanında arkaya, aşağı ve öne dönen daralan sarmal.
 N=56
 c=conv((s*.17,.43,.17))
 d=Vector((s*math.sin(.95),-math.cos(.95),0))  # sarmal düzlemi yana açılır, önden halka görünür
 def at(t):
  th=t*1.75*math.pi;R=.27*(1-.52*t)
  return c+Vector((s*(.03+.16*t),.04,0))+d*(R*math.sin(th))+Vector((0,0,R*math.cos(th)))
 pts=[at(i/N) for i in range(N+1)]
 tube('Horn',pts,[(.11*(1-.8*t)+.017)*(1+.12*max(0,math.sin(t*80))) for t in [i/N for i in range(N+1)]],2)
 return pts[0],(pts[2]-pts[0]).normalized()
def blob(name,loc,size,rot,idx):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1,location=loc)
 a=bpy.context.object;a.name=name;a.scale=size;a.rotation_euler=rot;a.data.materials.append(mats[idx])
 for p in a.data.polygons:p.use_smooth=True
 return a
for s in [-1,1]:
 hroot,tan=horn(s)
 # Boynuz kemik bir kaideden çıkar; maskeye gömülü görünmez.
 # Boynuz kökü kafatasına kemik bir kaideyle oturur.
 blob('HornBase',hroot+Vector((-s*.08,.01,-.11)),(.085,.085,.06),(0,s*.6,0),1)
 gem('Socket',(s*.072,.465,.335),(.07,.04,.05),(0,0,-s*.25),2)
 gem('Eye',(s*.072,.465,.352),(.05,.03,.026),(0,0,-s*.25),4)
 gem('Brow',(s*.08,.51,.33),(.09,.03,.025),(0,s*.25,-s*.2),1)
# Kafatası tepesi: üstten bakınca kemik form okunur.
blob('Cranium',conv((0,.53,.22)),(.21,.2,.085),(.22,0,0),1)
blob('Ridge',conv((0,.545,.27)),(.035,.17,.05),(.3,0,0),1)
def finger(arm,pts,r0,r1):
 n=len(pts)
 t=tube('Finger',pts,[r0+(r1-r0)*i/(n-1) for i in range(n)],2,K=8)
 d=(pts[-1]-pts[-2]).normalized()
 nail=blob('Nail',pts[-1]+d*r1*.4,(r1*.85,r1*.85,r1*1.5),d.to_track_quat('Z','Y').to_euler(),5)
 for o in (t,nail):o.parent=arm;o.matrix_parent_inverse=arm.matrix_world.inverted()
ORB=None
for side,arm in [(-1,parts[1]),(1,parts[2])]:
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 W=Vector(vs[vs[:,2]<vs[:,2].min()+.025].mean(0))
 inward=Vector((-side,0,0))
 if side>0:
  # Sağ el ateş küresini alttan ve arkadan kavrar.
  R=.13;P=W+Vector((0,.01,-.075))
  O=P+Vector((0,.87,.5))*(R+.03)+inward*.015
  palm=blob('Palm',P,(.055,.05,.06),(0,0,0),2)
  for xo,end in zip([-.05,-.017,.017,.05],[128,116,120,140]):
   rr=math.sqrt(max(R*R-xo*xo,.001))+.026
   pts=[P+Vector((xo*.8,0,-.025))]
   for th in range(235,end-1,-9):
    a=math.radians(th);pts.append(O+Vector((xo,rr*math.sin(a),rr*math.cos(a))))
   finger(arm,pts,.031,.018)
  pts=[P+inward*.04+Vector((0,.02,.01))]
  for ph in range(160,79,-16):
   a=math.radians(ph);pts.append(O+Vector((0,-.03,0))+inward*(R+.02)*math.sin(a)+Vector((0,0,(R+.02)*math.cos(a))))
  finger(arm,pts,.033,.019)
  ORB=O
 else:
  # Sol el gevşek, parmaklar hafifçe içe kıvrılır.
  P=W+Vector((0,.01,-.07))
  palm=blob('Palm',P,(.045,.06,.06),(0,0,0),2)
  for yo in [-.042,-.014,.014,.042]:
   pts=[P+Vector((0,yo,-.03))+inward*0]
   for i in range(1,6):
    t=i/5;pts.append(P+Vector((0,yo*(1+.25*t),-.045-.12*t))+inward*(.05*t*t))
   finger(arm,pts,.027,.016)
  finger(arm,[P+inward*.03+Vector((0,.05,-.01)),P+inward*.05+Vector((0,.08,-.06)),P+inward*.06+Vector((0,.085,-.1))],.022,.013)
 palm.parent=arm;palm.matrix_parent_inverse=arm.matrix_world.inverted()
 bpy.ops.object.select_all(action='DESELECT')
 for part in list(arm.children)+[arm]:part.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 for m in mats:
  if m.name not in arm.data.materials:arm.data.materials.append(m)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Ateş küresi sağ elin içinde durur ve kolla birlikte hareket eder; oyunda alev ve ışık buna bağlanır.
fire=bpy.data.materials.new('Fireball');fire.use_nodes=True
fb=fire.node_tree.nodes.get('Principled BSDF')
fb.inputs['Base Color'].default_value=(1,.35,.05,1);fb.inputs['Emission Color'].default_value=(1,.3,.03,1);fb.inputs['Emission Strength'].default_value=6
armr=bpy.data.objects['ArmR']
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=.13,location=ORB)
orb=bpy.context.object;orb.name='Orb'
orb.data.materials.append(fire)
for p in orb.data.polygons:p.use_smooth=True
orb.parent=armr;orb.matrix_parent_inverse=armr.matrix_world.inverted()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'seer_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'seer_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
