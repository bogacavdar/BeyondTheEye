import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Leviatan Yavrusu (Balık devi): iki kısa kalın bacak üstünde dikilen iri deniz canavarı; sedef pullu lila-aqua post,
# inci karın plakaları, yılan başı, gözler m_eye, başın yanlarında lila tül kulak yüzgeçleri, başın tepesinden sırta
# inen lila diken sırası (silüet). Kollar kaslı ve iri; omuzdan bileğe lila tül perde yüzgeç, yumrukta m_claw pençeler
# (ezme darbesi). k: 0 inci karın, 1 lila diken, 2 lila tül yüzgeç, 3 sedef pullu post.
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
mats=[mat('Robe','eee6f4'),mat('Silver','b49ae6',.05),mat('Void','5ad8ff',0,2),mat('Trim','3c6c90',.1),mat('Ember','9ff4ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.6
FL=.8
ZC=.05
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
 k=3
 if z>.3 and abs(x+.03)<.24 and -.62<y<.34:k=0           # inci karın plakaları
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
def sheet(name,pts,idx,th=.012):
 c=pts[0];ring=pts[1:]
 n_=(ring[1]-ring[0]).cross(ring[-1]-ring[0]).normalized()*th
 v=[c+n_,c-n_]+[q+n_ for q in ring]+[q-n_ for q in ring]
 R=len(ring);f=[]
 for i in range(R-1):
  f.append((0,2+i,2+i+1));f.append((1,2+R+i+1,2+R+i))
  f.append((2+i,2+R+i,2+R+i+1,2+i+1))
 h=mesh(name,v,f);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=False
 return h
def back_ray(sx,sy):
 return bvh.ray_cast(conv((sx,sy,-2)),Vector((0,1,0)))
# Gözler: yılan başının iki yanında, burnun üstünde iri sedef gözler m_eye.
FE=[];MO=[]
for sd in (-1,1):
 h=front(-.05+sd*.11,.75)
 if h[0]:
  E=h[0]+Vector((sd*.03,-.01,0));FE.append(tuple(E))
  blob('Eye',E,(.085,.04,.045),(0,sd*-.45,sd*-.35),4,2)
  tube('Brow',[E+Vector((sd*.17,-.1,.17)),E+Vector((sd*.05,.03,.1)),E+Vector((-sd*.09,.07,-.005))],[.03,.058,.035],1,K=10)
# Ağız: burnun çevresinde koyu çizgi, üstte ve altta sivri dişler.
c0=conv((-.05,.545,.62))
for q in range(33):
 a=math.radians(-80+160*q/32);d_=Vector((math.sin(a),math.cos(a),0))
 h=bvh.ray_cast(c0+Vector((0,0,.05*abs(math.sin(a))*1.6))+d_*2,-d_)
 if h[0]:
  MO.append(tuple(h[0]))
  if q%3==0:
   up_=(q//3)%2;L=.15 if not up_ else .1;s_=1 if up_ else -1
   tube('Fang',[h[0]-d_*.02-Vector((0,0,s_*.02)),h[0]+d_*.03+Vector((0,0,s_*L*.5)),h[0]+d_*.015+Vector((0,0,s_*L))],[.034,.024,.003],0,K=8)
np.save(root/'face.npy',np.array(FE));np.save(root/'mouth.npy',np.array(MO))
# Kulak yüzgeçleri: başın yanlarından geriye açılan lila tül yelpaze.
for sd in (-1,1):
 K=conv((-.05+sd*.1,.7,.38))
 ring=[K,K+Vector((sd*.14,-.04,.12)),K+Vector((sd*.24,-.14,.06)),K+Vector((sd*.22,-.22,-.06)),K+Vector((sd*.08,-.14,-.08)),K]
 sheet('EarFin',[K+Vector((sd*.1,-.1,.01))]+ring,2)
# Sırt dikenleri: başın tepesinden sırt boyunca kuyruğa inen, arkaya yatık lila dikenler (silüet).
for yy in np.arange(-.5,.86,.09):
 h=back_ray(-.04,yy) if yy<.5 else top(-.05,yy*0+.4+(yy-.5)*.6)
 if h[0]:
  d=Vector((0,-.8,.6)).normalized() if yy<.5 else Vector((0,-.9,.45)).normalized()
  L=.34 if -.1<yy<.5 else (.14 if yy>=.5 else .24)
  tube('Crest',[h[0]-d*.04,h[0]+d*L*.5,h[0]+d*L],[.055,.03,.004],1,K=8)
O=Vector((0,0,0));OR=0
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Cam kürenin yüzleri dışa baksın (ters yüz camda fresnel'i her yerde 1 yapıyor).
# Kollar: omuzdan aşağı ve öne inen kaslı pullu kollar; dirsekten bileğe lila tül perde yüzgeç; iri yumruk ve dört
# m_claw pençe (ezme darbesi bu kollarla).
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.33,.28,.08))
 E=conv((sd*.52,.0,.18));M=conv((sd*.5,-.28,.4))
 kids=[blob('Shoulder',Pv+conv((-sd*.04,0,0))-conv((0,0,0)),(.15,.14,.14),(0,0,0),3,3),tube('Arm',[Pv,E.lerp(Pv,.5),E,E.lerp(M,.5),M],[.13,.13,.11,.1,.1],3,K=12)]
 kids.append(blob('Fist',M+Vector((0,.04,-.04)),(.14,.14,.13),(0,0,0),3,3))
 ring=[Pv+Vector((sd*.02,-.12,.05)),Pv+Vector((sd*.2,-.2,-.05)),E+Vector((sd*.24,-.16,-.06)),M+Vector((sd*.2,-.2,.0)),M+Vector((sd*.04,-.08,.02)),E+Vector((sd*.05,-.06,0)),Pv+Vector((sd*.02,-.12,.05))]
 kids.append(sheet('ArmFin',[E+Vector((sd*.12,-.1,0))]+ring,2,th=.014))
 for j in (-1.5,-.5,.5,1.5):
  H=M+Vector((j*.06,.14,-.02))
  d=Vector((j*.15,.75,-.55)).normalized()
  kids.append(tube('Claw',[H-d*.03,H+d*.09,H+d*.18],[.04,.024,.003],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'leviathan_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'leviathan_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
