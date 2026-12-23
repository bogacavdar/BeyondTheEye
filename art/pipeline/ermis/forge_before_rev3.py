import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Okçu (Yay büyücüsü): mor tüy kukuleta ve pelerin, lacivert deri giysi, mavi göğüs plakası, tunç omuz bıçakları;
# kukuletanın gölgesinde iki altın göz m_eye. ArmL önde dikey tutulan büyük tunç geri kavisli yay (uç bıçakları m_claw),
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
mats=[mat('Robe','707c8a'),mat('Silver','e8eef4'),mat('Void','2c323c'),mat('Trim','bee8f8',.1),mat('Ember','7fe8ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.2
FL=.86
ZC=.12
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
 if .3<y<.7 and abs(x)<.17 and z>.2:k=1                  # beyaz sakal
 if .46<y<.68 and abs(x)>.24:k=1                          # omuzlarda kar
 if (y>.66 and abs(x)>.21) or y>.95:k=3                   # buz boynuzlar
 if y<-.78:k=2                                           # koyu çizmeler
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
# Baş: tunç boyunluk, yüz siperlikli yuvarlak tunç miğfer; siperlikte yatay göz yarığı m_eye; tepeden arkaya dökülen
# lacivert tüy sorguç.
# Düzgün kenarlı plakalar: mavi göğüs plakası ve üç tunç kuşak; her omuzda üç kat tunç bıçak plaka.
for sd in (-1,1):
 hit=front(sd*.075,.8)
 blob('Eye',conv((sd*.085,.81,.41)),(.045,.02,.022),(0,0,sd*.25),4,2)
# Keçi yüzü: öne çıkan burun, koyu burun ucu; çeneden göbeğe inen kalın beyaz sakal.
blob('Muzzle',conv((0,.72,.42)),(.1,.13,.09),(math.radians(-20),0,0),0,3)
bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.09,location=conv((-.02,-.04,.1)))
t=bpy.context.object;t.name='Sash';t.scale=(.37*S,.25*S,.5*S);t.data.materials.append(mats[2])
blob('Knot',conv((.1,-.06,.42)),(.08,.05,.09),(0,0,0),2,2)
blob('Nose',conv((0,.71,.52)),(.05,.035,.035),(0,0,0),2,2)
tube('Beard',[conv((0,.66,.42)),conv((0,.45,.48)),conv((0,.22,.47)),conv((0,.04,.43)),conv((0,-.06,.4))],[.12,.13,.11,.06,.006],1,K=14)
for sd in (-1,1):blob('Moustache',conv((sd*.1,.64,.5)),(.08,.035,.06),(0,math.radians(sd*25),0),1,3)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: geniş tüy yen, koyu el. ArmL yere dayanan boğumlu buz asa tutar; tepesinde büyük buz kristali, çevresinde
# m_claw sivri buz kıymıkları (büyü uzvu). ArmR boşta, avucu açık.
arms=[]
St=conv((-.5,.1,.42))
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.36,.38,.08))
 if sd<0:E=conv((-.46,.12,.22));M=St
 else:E=conv((.47,.1,.1));M=conv((.45,-.28,.22))
 kids=[blob('Shoulder',Pv,(.13,.13,.13),(0,0,0),0,3),tube('Arm',[Pv,E,M],[.1,.11,.12],0,K=12)]
 kids.append(tube('Cuff',[E.lerp(M,.7),E.lerp(M,.95)],[.125,.135],1,K=12))
 kids.append(blob('Hand',M+Vector((0,.02,-.07)),(.065,.065,.08),(0,0,0),0,3))
 if sd<0:
  F=conv((-.5,-.86,.42));T=conv((-.5,.72,.42))
  pts=[F.lerp(T,i/8)+Vector((.015*math.sin(i*1.7),.012*math.cos(i*2.3),0)) for i in range(9)]
  kids.append(tube('Staff',pts,[.03]*8+[.04],2,K=8))
  for i in (3,5,7):kids.append(blob('Knot',pts[i],(.042,.042,.03),(0,0,0),2,2))
  C=T+Vector((0,0,.22))
  kids.append(tube('Crystal',[T,C+Vector((0,0,-.1)),C+Vector((0,0,.06)),C+Vector((0,0,.3))],[.02,.13,.11,.004],3,K=6))
  for j in range(4):
   a=j*math.pi/2+.4
   d=Vector((math.cos(a),math.sin(a),.9)).normalized()
   P0=C+Vector((math.cos(a)*.09,math.sin(a)*.09,-.06))
   kids.append(tube('Shard',[P0,P0+d*.08,P0+d*.17],[.03,.02,.002],5,K=6))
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
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'hermit_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'hermit_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
