import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Testi Taşıyıcı (Kova sıçrayanı): kaslı su ruhu; gövde akan su ve cam (cam maskesi), gümüş peştamal ve bilezikler,
# suyun içinde camgöbeği gözler m_eye. ArmR sağ omzunun üstünde gümüş bantlı büyük cam testiyi taşır (silüet; ağzı m_claw,
# içinde ışıyan su), ArmL su pençesi (m_claw). k: 0 su-cam gövde, 1 gümüş, 3 cam testi.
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
mats=[mat('Robe','4cc8e0'),mat('Silver','dfe6ee',.6),mat('Void','5ad8ff',0,2),mat('Trim','3c6c90',.1),mat('Ember','9ff4ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.15
FL=.82
ZC=.02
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
 if -.5<y<-.22 and abs(x)<.3:k=1                      # gümüş peştamal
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
# Baş: kalın boyun, kaşları çıkık iri su başı, geriye akan su saç tutamları; gözler m_eye.
tube('NeckW',[conv((0,.36,.06)),conv((0,.5,.1))],[.13*S,.11*S],0,K=12)
Hc=conv((0,.6,.12));HR=.16*S
blob('Head',Hc,(HR*.95,HR*1.05,HR*1.1),(0,0,0),0,3)
blob('Jaw',conv((0,.52,.2)),(.1*S,.08*S,.09*S),(0,0,0),0,3)
blob('Brow',conv((0,.64,.25)),(.13*S,.04*S,.05*S),(math.radians(-10),0,0),0,3)
for sd in (-1,1):
 blob('Eye',conv((sd*.065,.6,.275)),(.04,.02,.022),(0,0,sd*.3),4,2)
for i in range(7):
 a=-1.1+2.2*i/6
 R=Hc+Vector((math.sin(a)*HR*.8,-HR*.2,HR*.75))
 pts=[R,R+Vector((math.sin(a)*.12,-.18,.12)),R+Vector((math.sin(a)*.22,-.36,.05)),R+Vector((math.sin(a)*.28,-.5,-.12))]
 tube('Hair',pts,[.06,.05,.03,.004],0,K=8)
O=Vector((0,0,0));OR=0
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Cam kürenin yüzleri dışa baksın (ters yüz camda fresnel'i her yerde 1 yapıyor).
# Kollar: kaslı su kolları, gümüş bilezik. ArmR omuzdan yukarı kalkık, büyük cam testiyi omzun üstünde tutar (testi
# kolla birlikte sallanır ve fırlatılır gibi okunur); ArmL açık su pençesi, parmaklar m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.36,.36,.04))
 if sd>0:
  E=conv((.55,.5,.0));M=conv((.5,.78,.02))
 else:
  E=conv((-.52,.1,.1));M=conv((-.5,-.15,.22))
 kids=[blob('Shoulder',Pv,(.12,.12,.12),(0,0,0),0,3),tube('Arm',[Pv,E,M],[.1,.085,.075],0,K=12)]
 kids.append(tube('Cuff',[E.lerp(M,.55),E.lerp(M,.8)],[.085,.08],1,K=12))
 kids.append(blob('Hand',M,(.07,.07,.07),(0,0,0),0,3))
 if sd>0:
  U=M+Vector((-.05,0,.27))                                  # testi omuz ve başın üstünde, eli tutuşta
  # Amfora: dar taban, geniş karın, omuz, ince boyun, geniş ağız (tornalanmış profil); ağız öne eğik.
  ax=Vector((0,.25,1)).normalized()
  prof=((-.2,.07),(-.15,.16),(-.04,.24),(.08,.23),(.16,.16),(.22,.075),(.3,.07),(.34,.1))
  pts=[U+ax*h for h,_ in prof]
  kids.append(tube('Urn',pts,[r for _,r in prof],3,K=24))
  N=U+ax*.34
  kids.append(tube('Lip',[N,N+ax*.03],[.105,.105],5,K=20))
  for h,rr in ((.2,.12),(-.12,.2)):
   bpy.ops.mesh.primitive_torus_add(major_radius=rr,minor_radius=.016,location=U+ax*h)
   r=bpy.context.object;r.name='Band';r.data.materials.append(mats[1]);r.rotation_mode='QUATERNION';r.rotation_quaternion=Vector((0,0,1)).rotation_difference(ax);kids.append(r)
  for sd2 in (-1,1):                                         # iki kulp
   kids.append(tube('Handle',[U+ax*.15+Vector((sd2*.17,0,0)),U+ax*.22+Vector((sd2*.26,0,0)),U+ax*.02+Vector((sd2*.25,0,0)),U+ax*-.02+Vector((sd2*.21,0,0))],[.022,.022,.022,.022],1,K=8))
  W=N+ax*.03                                  # ağızdan öne ve aşağı dökülen su kavisi
  kids.append(tube('Pour',[W,W+Vector((-.04,.12,.06)),W+Vector((-.06,.26,-.04)),W+Vector((-.07,.33,-.3)),W+Vector((-.07,.35,-.62))],[.05,.045,.04,.034,.012],0,K=10))
 else:
  for j in (-1,0,1):
   d=Vector((-.3+j*.3,.55,-.75)).normalized()
   kids.append(tube('Claw',[M+d*.05,M+d*.12,M+d*.2],[.022,.015,.002],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'urn_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'urn_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
