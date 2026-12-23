import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Asit Tükürücü (Akrep büyücüsü): parlak zehir yeşili kabuk-cüppe, ön açıklıkta obsidyen kara iç kabuk, köz turuncusu
# etek şeridi. Obsidyen böcek başı, antenli; iri gözler m_eye. Sırtta ve boğazda ışıyan şişkin asit keseleri (m_eye).
# İnce kara kollar ArmL/ArmR, pençeli parmakları m_claw.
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
mats=[mat('Robe','1a1a20'),mat('Silver','20302a',.1),mat('Void','121216'),mat('Trim','e06a20',.5),mat('Ember','9dff40',0,3),mat('Talons','ff8a30',.6,.4)]
S=1.4
FL=.62
ZC=.08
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
 k=1                                                     # zehir yeşili kabuk-cüppe
 if y>-.02:k=2                                           # obsidyen böcek başı
 if abs(x+.02)<.13 and z>.25 and y<-.02:k=2              # ön açıklıkta kara iç kabuk
 if y<-.54:k=3                                           # köz turuncusu etek şeridi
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
# Gözler: başın önündeki iki iri böcek gözü (m_eye). Asit keseleri: sırtta iri, boğazda küçük ışıyan şişkin kese
# (m_eye); sırt kesesinin kökünde kara kabuk halka.
for sd in (-1,1):
 hit=front(-.02+sd*.18,.3)
 assert hit[0] is not None,sd
 blob('Eye',hit[0]+Vector((0,-.01,0)),(.1,.06,.085),(0,0,sd*.2),4,3)
# Çeneler: göz altından aşağı ve içe kıvrılan iki köz turuncusu böcek çenesi.
m=front(-.02,.12)
assert m[0] is not None
for sd in (-1,1):
 Q=m[0]+Vector((sd*.1,-.02,0))
 tube('Mandible',[Q,Q+Vector((sd*.06,.08,-.1)),Q+Vector((-sd*.02,.1,-.2))],[.04,.03,.004],3,K=8)
# Revizyon 1: ağız çevresinde parlak asit keseleri (m_eye ışığı), çene arasından sarkan asit damlası.
for sd in (-1,1):
 # Yanak keseleri: ağız köşelerinden sarkan şişkin, parlak asit keseleri; altlarında küçük ikizleri.
 blob('AcidSac',m[0]+Vector((sd*.2,-.05,-.08)),(.17,.15,.2),(0,sd*.3,0),4,3)
 blob('AcidSac2',m[0]+Vector((sd*.14,-.06,-.26)),(.1,.09,.11),(0,0,0),4,3)
 blob('AcidSac3',m[0]+Vector((sd*.26,-.08,.08)),(.09,.08,.1),(0,0,0),4,3)
 # Revizyon 2: yarı saydam kesenin içinde parlak çekirdek (iç ışık).
 blob('SacCore',m[0]+Vector((sd*.2,-.05,-.08)),(.07,.06,.09),(0,0,0),4,2)
D0=m[0]+Vector((0,.02,-.1))
tube('Drip',[D0,D0+Vector((0,.01,-.06)),D0+Vector((0,.015,-.13))],[.025,.018,.004],4,K=8)
blob('DripBead',D0+Vector((0,.015,-.15)),(.03,.03,.04),(0,0,0),4,2)
B=conv((-.02,-.05,-.3))
blob('Sac',B+Vector((0,-.12,.02)),(.33,.28,.38),(0,0,0),4,3)
bpy.ops.mesh.primitive_torus_add(major_radius=.3,minor_radius=.045,location=B+Vector((0,-.02,0)))
t=bpy.context.object;t.rotation_euler=(math.radians(90),0,0);t.data.materials.append(mats[2])
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: cüppe omzundan inen ince bölütlü kara kollar; üç uzun pençeli parmak (m_claw, asit atarken uyarı rengi).
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((-.02+sd*.38,-.02,.1))
 E2=conv((-.02+sd*.46,-.2,.32));M=conv((-.02+sd*.36,-.3,.56))
 kids=[blob('Joint',Pv,(.08,.08,.08),(0,0,0),2,2),tube('Arm',[Pv,E2,M],[.08,.07,.06],2,K=10),blob('Elbow',E2,(.085,.085,.085),(0,0,0),2,2)]
 kids.append(blob('Hand',M,(.09,.075,.075),(0,0,0),2,2))
 D=(M-E2).normalized()
 for j in (-1,0,1):
  Q=M+D*.03
  kids.append(tube('Claw',[Q,Q+D*.1+Vector((j*.045,0,-.015)),Q+D*.2+Vector((j*.07,0,-.07))],[.035,.022,.003],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'spitter_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'spitter_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
