import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Fırtına Perisi (Kova gölgesi): cam gövdeli, büyük başlı, aşağıda mor-camgöbeği su kuyruğuna dönen süzülen peri; başında
# yukarı fışkıran şimşek saç tacı (silüet), sırtında ince cam yusufçuk kanatları, gözler m_eye; ince cam kollar, elde m_claw
# kıvılcım pençeleri.
# ArmR kirişi çekilmiş altın uçlu ok (uç m_claw). Siluette ilk okunan şey yay.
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
NAMES=['Robe','Silver','Void','Trim','Ember','Talons']
mats=[mat('Robe','8adcf2',.1),mat('Silver','8a72e0',.1),mat('Void','2e2a66'),mat('Trim','c8f4ff',.1),mat('Ember','9ff4ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.3
FL=.82
ZC=.22
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S+ZC
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
parts=[]
def drape(obj,TOP=1.45,FLARE=.18):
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
   z=co[s2,2].mean();target=ref[b]*(1+FLARE*((.32-z)/.32)**1.3)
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
 depth=np.clip((TOP-co[:,2])/TOP,0,1)
 amp=(.014+.06*depth)*smooth_np((TOP+.03-co[:,2])/.5)
 r+=amp*((.5+.5*np.cos(16*a))**1.6-.35)
 co[:,0]=cx+np.sin(ang)*r;co[:,1]=cy+np.cos(ang)*r
 co[:,2]=np.where(co[:,2]<.05,co[:,2]*.3,co[:,2])
 obj.data.vertices.foreach_set('co',co.ravel());obj.data.update()
def smooth_np(a):
 a=np.clip(a,0,1);return a*a*(3-2*a)
data=np.load(root/'vol0.npz')
torso=mesh('Torso',[conv(v) for v in data['v']],data['f'].tolist())
fix(torso)
mod(torso,'SMOOTH',factor=.6,iterations=16)   # Hunyuan cüppesindeki derin oluklar kararmasın
mod(torso,'REMESH',mode='VOXEL',voxel_size=.014)   # yumuşatmada içe kıvrılan yüzler (kara leke) temiz kabukla yenilenir
mod(torso,'SMOOTH',factor=.8,iterations=30)   # ince dalgalanma yandan ışıkta kara gölge yapıyordu
# drape kapalı: Hunyuan cüppesinde kıvrımlar kendiliğinden var, ek kıvrım kara çizgi yapıyor
mod(torso,'SMOOTH',factor=.6,iterations=10)   # kıvrımlar kara çizgi bırakmasın
mod(torso,'DECIMATE',ratio=min(1,10000/max(1,len(torso.data.polygons))))
fix(torso)
allmats(torso)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 if y<-.12:k=1                                           # su kuyruğu
 p.material_index=k
 p.use_smooth=True
# Renk sınırları tırtıklı saçak gibi durmasın: komşu yüzlerin çoğunluğuna göre düzelt.
bm=bmesh.new();bm.from_mesh(torso.data);bm.faces.ensure_lookup_table()
nb=[[g.index for e in f.edges for g in e.link_faces if g is not f] for f in bm.faces]
bm.free()
ks=[p.material_index for p in torso.data.polygons]
for it in range(4):
 nk=[]
 for kk,n in zip(ks,nb):
  c=np.bincount([ks[q] for q in n],minlength=6)
  nk.append(int(c.argmax()) if c.max()*2>len(n) else kk)
 ks=nk
for p,kk in zip(torso.data.polygons,ks):p.material_index=kk
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(torso,dg)
def front(sx,sy):
 return bvh.ray_cast(conv((sx,sy,2)),Vector((0,-1,0)))
def top(sx,sz):
 return bvh.ray_cast(conv((sx,2,sz)),Vector((0,0,-1)))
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
# Baş: ince cam boyun üstünde iri yuvarlak cam baş, sivri cam kulaklar; büyük badem gözler m_eye; başın tepesinden yelpaze
# gibi yukarı ve dışa fışkıran yedi zikzak şimşek saç (Trim, kendi içinden ışır); kökler başa gömülü.
tube('NeckG',[conv((0,.22,.26)),conv((0,.36,.27))],[.06,.05],0,K=10)
Hc=conv((0,.52,.27));HR=.25*S
blob('Head',Hc,(HR,HR*.92,HR*.95),(0,0,0),0,3)
blob('Chin',conv((0,.4,.36)),(.1,.08,.08),(0,0,0),0,3)
np.save(root/'face.npy',np.array([[*Hc],[HR,HR,HR]]+[[*(conv((sd*.1,.5,.27))+Vector((0,HR*.88,0)))] for sd in (-1,1)]))
for sd in (-1,1):
 blob('Eye',conv((sd*.1,.5,.27))+Vector((0,HR*.88,0)),(.07,.03,.05),(0,math.radians(sd*-20),sd*.35),4,2)
 tube('Ear',[conv((sd*.26,.54,.27)),conv((sd*.4,.62,.24))],[.05,.004],0,K=8)
BOLTS=[]
for i in range(7):
 a=-1.05+2.1*i/6
 d=Vector((math.sin(a),-.18,math.cos(a))).normalized()
 R=Hc+d*HR*.7
 L=(.42+.14*math.cos(a*1.6))*S
 side=Vector((math.cos(a),0,-math.sin(a))).normalized()
 pts=[R];rad=[.06]
 for k in range(1,6):
  pts.append(R+d*L*k/5+side*(.05*S*(1 if k%2 else -1)*(k<5)))
  rad.append(.055*(1-k/5.5)+.004)
 BOLTS.append((pts,[q*1.1 for q in rad]))
# Kanatlar: sırttan yukarı ve dışa açılan iki çift ince cam yusufçuk kanadı; gümüş kenar damarı.
for sd in (-1,1):
 for j,(ang,ln,w) in enumerate(((30,.75,.2),(-12,.6,.15))):
  P0=conv((sd*.08,.16-.1*j,.12))
  a=math.radians(ang)
  d=Vector((sd*math.cos(a),-.25,math.sin(a))).normalized()
  C=P0+d*ln*S*.5
  bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10,radius=1,location=C)
  wg=bpy.context.object;wg.name='Wing';wg.data.materials.append(mats[2])   # cam kanat (Kova camı); şimşek saçtan ayrı
  wg.scale=(ln*S*.5,.012,w*S*.5)
  wg.rotation_mode='QUATERNION';wg.rotation_quaternion=Vector((1,0,0)).rotation_difference(Vector((d.x*sd,d.y,d.z)) if sd>0 else d)
  for p in wg.data.polygons:p.use_smooth=True
  tube('Vein',[P0,P0+d*ln*S*.55,P0+d*ln*S*.98],[.012,.009,.002],3,K=5)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: ince cam kol, gümüş bilezik; elde üç m_claw kıvılcım pençesi.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.15,.22,.22))
 E=conv((sd*.32,.05,.25));M=conv((sd*.42,-.1,.33))
 kids=[blob('Shoulder',Pv,(.05,.05,.05),(0,0,0),0,3),tube('Arm',[Pv,E,M],[.045,.04,.035],0,K=10)]
 kids.append(tube('Cuff',[E.lerp(M,.6),E.lerp(M,.85)],[.045,.045],3,K=10))
 kids.append(blob('Hand',M,(.045,.05,.045),(0,0,0),0,3))
 for j in (-1,0,1):
  d=Vector((sd*.3+j*.35,.5,-.6)).normalized()
  kids.append(tube('Spark',[M+d*.03,M+d*.09,M+d*.15],[.016,.012,.002],5,K=6))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 bpy.context.view_layer.objects.active=kids[1]
 bpy.ops.object.join()
 w=bpy.context.object;w.name=name
 fix(w)
 idx=[NAMES.index(m.name) for m in w.data.materials]
 new=[idx[p.material_index] for p in w.data.polygons]
 w.data.materials.clear();allmats(w)
 for p,k in zip(w.data.polygons,new):p.material_index=k
 w.data.transform(Matrix.Translation(-Pv));w.location=Pv
 arms.append(w)
armL,armR=arms
# Görünürlük: siyah kontur ince şimşekleri kapatıyordu; şimşek saç konturlanmayan, kendinden ışıklı ayrı parça (Veil).
vm=bpy.data.materials.new('Veil');vm.use_nodes=True;vb=vm.node_tree.nodes.get('Principled BSDF')
vb.inputs['Base Color'].default_value=(.02,.12,.2,1);vb.inputs['Roughness'].default_value=.4
vb.inputs['Emission Color'].default_value=(.07,.4,.95,1);vb.inputs['Emission Strength'].default_value=.8
bs=[tube('Bolt',a_,b_,3,K=6) for a_,b_ in BOLTS]
bpy.ops.object.select_all(action='DESELECT')
for o in bs:o.select_set(True)
bpy.context.view_layer.objects.active=bs[0];bpy.ops.object.join()
vl=bpy.context.object;vl.name='Veil';fix(vl);vl.data.materials.clear();vl.data.materials.append(vm)
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'sprite_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'sprite_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
