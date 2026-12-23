import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Arşivci (Başak kâhini): nane yeşili katmanlı bilge cüppesi, fildişi ön panelde altın başak filigranı, altın kenar
# ve etek şeritleri. Göğüste açık altın kaplı kitap, sayfaları nane ışığıyla parlar. Porselen baş, yuvarlak altın
# gözlük ardında gözler m_eye; uzun nane külah, altın bant. Kitabı tutan porselen eller ArmL/ArmR, m_claw.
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
mats=[mat('Robe','f4eedf'),mat('Silver','eef2ee',.1),mat('Void','9fdcc4'),mat('Trim','e8c060',.4),mat('Ember','c8fff0',0,3),mat('Talons','d8e8e4',.6,.4)]
S=1.12
FL=.95
ZC=0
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
 k=2                                                     # nane yeşili cüppe
 if abs(x)<.17 and z>.05 and y<.26:k=0                   # fildişi ön panel
 if .17<=abs(x)<.21 and z>.05 and y<.26:k=3              # panel kenarında altın şerit
 if y<-.86:k=3                                           # altın etek şeridi
 if y>.6 and z>.08 and abs(x)<.16:k=3                    # önde altın yaka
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
# Porselen baş: boyundan yükselen pürüzsüz yüz, yuvarlak altın gözlük, ardında gözler m_eye; uzun nane külah.
Nk=conv((0,.7,-.02))
blob('Neck',Nk,(.09,.09,.1),(0,0,0),1,2)
Hd=conv((0,.86,.02))
blob('Head',Hd,(.18,.19,.21),(0,0,0),1,3)
blob('Nose',Hd+Vector((0,.195,-.02)),(.022,.03,.04),(0,0,0),1,2)
for sd in (-1,1):
 E=Hd+Vector((sd*.072,.175,.035))
 blob('Eye',E,(.03,.01,.02),(0,0,0),4,2)
 bpy.ops.mesh.primitive_torus_add(major_radius=.055,minor_radius=.011,location=E+Vector((0,.012,0)),rotation=(math.pi/2,0,0))
 t=bpy.context.object;t.data.materials.append(mats[3])
tube('Bridge',[Hd+Vector((-.02,.2,.035)),Hd+Vector((0,.205,.04)),Hd+Vector((.02,.2,.035))],[.007,.007,.007],3,K=6)
tube('Cap',[Hd+Vector((0,-.01,.12)),Hd+Vector((0,-.015,.25)),Hd+Vector((0,-.02,.4))],[.185,.18,.16],2,K=16)
bpy.ops.mesh.primitive_torus_add(major_radius=.188,minor_radius=.02,location=Hd+Vector((0,-.01,.15)))
t=bpy.context.object;t.data.materials.append(mats[3])
blob('CapTop',Hd+Vector((0,-.02,.4)),(.16,.16,.045),(0,0,0),3,2)
# Açık kitap: göğüs önünde V açılmış iki altın kapak, üstünde nane ışığıyla parlayan sayfa blokları ve ortada ip.
Bk=conv((0,.38,.32))
for sd in (-1,1):
 bpy.ops.mesh.primitive_cube_add(size=1,location=Bk+Vector((sd*.17,0,.01)),rotation=(0,sd*.18,0))
 c=bpy.context.object;c.scale=(.34,.36,.018);c.data.materials.append(mats[3])
 bpy.ops.mesh.primitive_cube_add(size=1,location=Bk+Vector((sd*.165,0,.035)),rotation=(0,sd*.14,0))
 g=bpy.context.object;g.scale=(.31,.33,.035);g.data.materials.append(mats[1])
tube('Spine',[Bk+Vector((0,-.17,.0)),Bk+Vector((0,.17,.0))],[.02,.02],3,K=8)
tube('Ribbon',[Bk+Vector((0,.1,.05)),Bk+Vector((.01,.19,-.05)),Bk+Vector((-.01,.21,-.2))],[.012,.01,.008],4,K=6)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: yenin içinden kitaba uzanan porselen önkol ve eller m_claw; kitabın iki yanını tutar.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.4,.22,.08))
 M=conv((sd*.36,.36,.3))
 kids=[blob('Elbow',Pv,(.07,.07,.07),(0,0,0),2,2),tube('Fore',[Pv,Pv.lerp(M,.5),M],[.07,.06,.05],2,K=12)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.06,minor_radius=.014,location=M,rotation=(math.pi/2,0,0))
 t=bpy.context.object;t.data.materials.append(mats[3]);kids.append(t)
 Pc=M+Vector((0,.05,.0))
 kids.append(blob('Palm',Pc,(.05,.06,.035),(0,0,0),5,3))
 for zo in (-.025,-.008,.008,.025):
  pts=[Pc+Vector((0,.03,zo))]
  for i in range(1,5):
   tt=i/4;pts.append(Pc+Vector((-sd*.07*tt,.04+.02*tt,zo*(1+.2*tt))))
  kids.append(tube('Finger',pts,[.014-.006*i/4 for i in range(5)],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'archivist_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'archivist_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
