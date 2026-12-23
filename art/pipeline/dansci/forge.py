import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Tüy Dansçısı (Terazi sıçrayanı): ince porselen dansçı, camgöbeği tüy pullu korse ve denizkızı etek, tunç kemer.
# Sırtta tek tek tüy bıçaklarından iki yelpaze kanat (camgöbeği, tunç uçlu); başta tunç tüy tacı, gözler m_eye.
# Açık porselen kollar ArmL/ArmR, tunç bilezik; parmak ucunda üç sivri tunç tüy m_claw.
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
mats=[mat('Robe','f2ead8'),mat('Silver','5fc8a8',.1),mat('Void','2a9e8c'),mat('Trim','c89a52',.5),mat('Ember','aaffee',0,3),mat('Talons','e0c890',.6,.4)]
S=.98
FL=.94
ZC=.45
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
 k=2                                                     # camgöbeği tüy korse ve etek
 if y>.3:k=0                                             # porselen omuz, boyun ve yüz
 if -.14<y<-.04:k=3                                      # tunç kemer
 if .2<y<.28:k=3                                         # Revizyon 1: göğüs altında tunç kuşak (gövde kontrastı)
 if y<-.8:k=3                                            # etek ucunda tunç şerit
 if y>.84:k=3                                            # tunç tüy tacı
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
# Gözler: porselen yüzde iki badem camgöbeği ışık (m_eye); tacın önünde camgöbeği taş.
FE=[]
for sd in (-1,1):
 hit=front(.04+sd*.04,.74)
 assert hit[0] is not None,sd
 blob('Eye',hit[0]+Vector((0,.003,0)),(.022,.01,.011),(0,0,sd*.25),4,2)
 FE.append(tuple(hit[0]))
np.save(root/'face.npy',np.array(FE))
hit=front(.04,.86)
if hit[0] is not None:blob('Gem',hit[0]+Vector((0,.005,0)),(.025,.012,.03),(0,0,0),4,2)
# Kanatlar: sırttan yukarı ve yana yelpaze gibi açılan yedişer ince tüy bıçağı (kalınlık ince, kökler sırta gömülü),
# her tüyün ucunda tunç; altta kısa örtü tüyleri.
def feather(B,D,L,Wm,idx):
 D=D.normalized();Wd=D.cross(Vector((0,1,0))).normalized()
 NU,NV=5,8;vv=[]
 for b in range(NV):
  t=b/(NV-1);w=Wm*math.sin(math.pi*min(.1+t*.9,1))**.7
  for a in range(NU):
   u=a/(NU-1)*2-1
   vv.append(B+D*(L*t)+Wd*(w*u)+Vector((0,-1,0))*(.02*(1-u*u)*math.sin(math.pi*t)))
 fs=[(b*NU+a,b*NU+a+1,(b+1)*NU+a+1,(b+1)*NU+a) for b in range(NV-1) for a in range(NU-1)]
 h=mesh('Feather',vv,fs);mod(h,'SOLIDIFY',thickness=.012,offset=0);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
# Baş: kısa tunç gaga ve başın üstünden geriye kavis yapan beş tüylük camgöbeği tepelik, uçları tunç.
n=front(.04,.68)
assert n[0] is not None
tube('Beak',[n[0]+Vector((0,-.01,.01)),n[0]+Vector((0,.05,-.005)),n[0]+Vector((0,.09,-.03))],[.028,.016,.002],3,K=8)
Ht=conv((.04,.86,.45))
for i in range(5):
 a=math.radians(-40+i*20)
 D=Vector((math.sin(a)*.6,-.55,1.0))
 feather(Ht+Vector((math.sin(a)*.03,0,0)),D,.3-.04*abs(i-2),.035,2)
 feather(Ht+Vector((math.sin(a)*.03,0,0))+D.normalized()*(.27-.04*abs(i-2)),D,.07,.03,3)
Bk=conv((.05,.42,.36))
for sd in (-1,1):
 # Revizyon 1: yelpaze genişler: yataydan biraz aşağıdan tepeye kadar onar uzun tüy (açı ve boy büyük).
 for i in range(10):
  a=math.radians(-24+i*15)
  L=.85+.22*math.sin(math.pi*i/9)
  D=Vector((sd*math.cos(a),-.25,math.sin(a)))
  feather(Bk+Vector((sd*.05,0,0)),D,L,.07,2)
  feather(Bk+Vector((sd*.05,0,0))+D.normalized()*(L-.05),D,.17,.055,3)
 for i in range(4):
  a=math.radians(20+i*18)
  D=Vector((sd*math.cos(a),-.1,math.sin(a)))
  feather(Bk+Vector((sd*.05,.02,-.02)),D,.28,.05,1)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: omuzdan yana ve hafif aşağı açılan ince porselen kollar, tunç bilezik; parmak ucunda üç sivri tunç tüy
# (m_claw, pençe saldırısının uyarı rengi).
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((.06+sd*.18,.24,.45))
 E=conv((.06+sd*.38,.08,.5));M=conv((.06+sd*.56,-.02,.54))
 kids=[blob('Shoulder',Pv,(.05,.05,.05),(0,0,0),0,2),tube('Arm',[Pv,E,M],[.04,.032,.026],0,K=10)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.032,minor_radius=.009,location=E.lerp(M,.7))
 t=bpy.context.object;t.rotation_euler=(0,math.radians(sd*-70),0);t.data.materials.append(mats[3]);kids.append(t)
 Dh=(M-E).normalized()
 kids.append(blob('Hand',M+Dh*.03,(.035,.03,.025),(0,0,0),0,2))
 for j in (-1,0,1):
  Q=M+Dh*.05
  kids.append(tube('Claw',[Q,Q+Dh*.06+Vector((0,.015*j,.02*j)),Q+Dh*.13+Vector((0,.03*j,.04*j-.02))],[.016,.01,.002],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'dancer_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'dancer_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
