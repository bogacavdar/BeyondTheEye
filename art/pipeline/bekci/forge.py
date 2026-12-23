import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Bekci (Terazi gölgesi): uzun yeşim-camgöbeği cüppe, fildişi ön panelde tunç terazi filigranı (hafif ışır), tunç
# kenar şeritleri ve omuzluklar. Taçlı cilalı tunç maske, iki ince göz yarığı m_eye. Yenlerden çıkan yeşim eller
# ArmL/ArmR; her elde aşağı tutulan düz tunç kılıç, ağızları m_claw.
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
S=1.3
FL=.925
ZC=.0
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
 k=2                                                     # camgöbeği cüppe ve sivri kapüşon
 if abs(x-.08)<.12 and z>.12 and -.78<y<.4:k=0           # fildişi iç cüppe
 if .12<=abs(x-.08)<.16 and z>.12 and -.78<y<.4:k=3      # iç cüppe kenarında tunç şerit
 if y<-.74:k=3                                           # tunç etek şeridi
 if .4<=y<.74 and abs(x-.11)<.15 and z>.18:k=0           # beyaz sakal
 if .74<=y<.84 and abs(x-.12)<.1 and z>.18:k=1            # yeşim yüz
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
# Gözler: kapüşonun gölgesinde iki küçük camgöbeği ışık (m_eye); kapüşon ağzında tunç bant ve camgöbeği taş.
FE=[]
for sd in (-1,1):
 hit=front(.12+sd*.045,.78)
 assert hit[0] is not None,sd
 blob('Eye',hit[0]+Vector((0,.004,0)),(.024,.012,.014),(0,0,0),4,2)
 FE.append(tuple(hit[0]))
 blob('Brow',hit[0]+Vector((sd*.005,.01,.03)),(.04,.018,.014),(0,0,-sd*.3),0,2)
 tube('Mous',[hit[0]+Vector((-sd*.045,.02,-.06)),hit[0]+Vector((sd*.01,.02,-.08)),hit[0]+Vector((sd*.04,.0,-.14))],[.022,.02,.006],0,K=8)
np.save(root/'face.npy',np.array(FE))
n=front(.12,.76)
assert n[0] is not None
blob('Nose',n[0]+Vector((0,.01,0)),(.024,.03,.04),(0,0,0),1,2)
hit=front(.12,.9)
assert hit[0] is not None
blob('Gem',hit[0]+Vector((0,.006,0)),(.028,.014,.032),(0,0,0),4,2)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: yenden çıkan yeşim önkol ve el, tunç bilezik. Sağ elde uzun tunç asa, tepesinde terazi: kiriş ve iki
# kefe ışıyan m_claw (hüküm saldırısının uyarı rengi); sol elde açık avuçta küçük tunç kefe, kenarı m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((-.36,.3,.1)) if sd<0 else conv((.44,.25,.05))
 M=conv((-.42,.02,.2)) if sd<0 else conv((.52,.0,.14))
 kids=[blob('Elbow',Pv,(.12,.12,.11),(0,0,0),2,3),tube('Fore',[Pv,Pv.lerp(M,.5),M],[.08,.07,.055],2,K=12)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.06,minor_radius=.015,location=M+Vector((0,0,0)))
 t=bpy.context.object;t.rotation_euler=(math.radians(70),0,0);t.data.materials.append(mats[3]);kids.append(t)
 Pc=M+Vector((0,.05,-.03))
 kids.append(blob('Hand',Pc,(.05,.055,.06),(0,0,0),1,3))
 if sd<0:
  G=Pc+Vector((0,.03,0))
  kids.append(tube('Staff',[G+Vector((.13,.02,-.45)),G,G+Vector((-.34,-.06,1.06))],[.025,.028,.025],3,K=8))
  T=G+Vector((-.35,-.06,1.08))
  kids.append(blob('Knob',T,(.05,.05,.06),(0,0,0),3,2))
  kids.append(tube('Beam',[T+Vector((-.31,0,.03)),T,T+Vector((.31,0,.03))],[.024,.036,.024],3,K=8))
  for e in (-1,1):
   E=T+Vector((e*.3,0,.03))
   kids.append(blob('Tip',E,(.03,.03,.03),(0,0,0),5,2))
   for c in (-1,1):
    kids.append(tube('Chain',[E,E+Vector((c*.12,0,-.24))],[.011,.011],3,K=5))
   bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.115,depth=.03,location=E+Vector((0,0,-.235)))
   pn=bpy.context.object;pn.data.materials.append(mats[5]);kids.append(pn)
   kids.append(blob('Pan',E+Vector((0,0,-.25)),(.165,.165,.08),(0,0,0),3,3))
   bpy.ops.mesh.primitive_torus_add(major_radius=.16,minor_radius=.02,location=E+Vector((0,0,-.232)))
   gr=bpy.context.object;gr.data.materials.append(mats[3]);kids.append(gr)
 else:
  # sağ elden üç zincirle sarkan büyük tunç kefe, ağzı m_claw
  P=Pc+Vector((0,0,-.42))
  for c in range(3):
   a=2*math.pi*c/3
   kids.append(tube('Chain',[Pc+Vector((0,0,-.03)),P+Vector((math.cos(a)*.17,math.sin(a)*.17,.02))],[.012,.012],3,K=5))
  kids.append(blob('Bowl',P+Vector((0,0,-.04)),(.19,.19,.1),(0,0,0),3,3))
  bpy.ops.mesh.primitive_torus_add(major_radius=.205,minor_radius=.022,location=P+Vector((0,0,-.004)))
  gr=bpy.context.object;gr.data.materials.append(mats[3]);kids.append(gr)
  bpy.ops.mesh.primitive_torus_add(major_radius=.168,minor_radius=.018,location=P)
  pn=bpy.context.object;pn.data.materials.append(mats[5]);kids.append(pn)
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'keeper_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'keeper_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
