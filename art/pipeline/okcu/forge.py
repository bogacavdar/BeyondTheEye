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
mats=[mat('Robe','5a3a9a'),mat('Silver','2a3a8a'),mat('Void','1e2140'),mat('Trim','c8963c',.6),mat('Ember','ffd98a',0,3),mat('Talons','e0c890',.6,.4)]
S=1.15
FL=.9
ZC=.25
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
 k=2                                                     # lacivert deri giysi
 if z<.14 or (y<-.22 and abs(x)>.4):k=0                  # mor tüy pelerin
 if y>.6:k=0                                             # mor tüy kukuleta
 if y<-.82:k=3                                           # tunç çizme burnu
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
C=front(0,.2)[0]
if C:
 blob('Chest',C+Vector((0,-.05,.04)),(.2,.05,.32),(math.radians(-6),0,0),1,3)
 for j,h in enumerate((.18,0,-.18)):
  tube('Band',[C+Vector((-.19+.03*abs(j-1),.0,h+.04)),C+Vector((0,.02,h+.04)),C+Vector((.19-.03*abs(j-1),.0,h+.04))],[.02,.024,.02],3,K=8)
for sd in (-1,1):
 for j in range(3):
  blob('Blade',conv((sd*(.38+.06*j),.52-.07*j,.33)),(.2-.025*j,.19,.045),(0,math.radians(sd*(28+14*j)),0),3,3)
# Revizyon 1: kukuleta geri çekilince baş açıkta: tunç miğfer, lacivert deri yüz siperi, yatay göz yarığı m_eye,
# tepeden enseye kısa mor tüy sorguç.
Hc=conv((0,.79,.4))
blob('Neck',conv((0,.66,.32)),(.09,.09,.1),(0,0,0),2,2)
blob('Helm',Hc,(.2,.215,.215),(0,0,0),3,3)
blob('Visor',Hc+Vector((0,.12,-.06)),(.16,.11,.12),(0,0,0),2,3)
for sd in (-1,1):blob('Eye',Hc+Vector((sd*.065,.225,-.035)),(.055,.016,.02),(0,0,sd*.25),4,2)
for i in range(7):
 a=math.radians(-20+25*i)
 blob('Crest',Hc+Vector((0,-math.sin(a)*.24,math.cos(a)*.23)),(.04,.09,.08),(a,0,0),0,2)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: lacivert deri kol, tunç bilezik. ArmL önde dikey büyük tunç geri kavisli yay; kiriş geri çekili. ArmR kirişi
# tutan el ve altın uçlu ok.
arms=[]
np.save(root/'pos.npy',np.array([[*conv((-.3,.32,.85))],[*conv((-.41,.41,.3))],[*conv((.41,.41,.3))],[*Hc]]))
B0=conv((-.3,.32,.85))                                           # yay tutamağı
N=B0+Vector((0,-.42,.02))                                        # çekili kiriş
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.44,.36,.28))
 if sd<0:E=conv((-.46,.3,.55));M=B0
 else:E=conv((.3,.24,.4));M=N
 kids=[blob('Shoulder',Pv,(.1,.1,.1),(0,0,0),2,3),tube('Arm',[Pv,E,M],[.07,.06,.055],2,K=12)]
 kids.append(tube('Bracer',[E.lerp(M,.45),E.lerp(M,.8)],[.07,.062],3,K=12))
 kids.append(blob('Hand',M,(.055,.06,.055),(0,0,0),2,3))
 if sd<0:
  L=[];R=[]
  for i in range(17):
   u=-1+2*i/16
   fw=.34*(1-u*u)-.16*max(0,abs(u)-.72)/.28   # Revizyon 2: derin kavis, uçlar öne kıvrık
   L.append(B0+Vector((0,fw,u*.85)));R.append(.011+.088*(1-abs(u))**2.4)   # Revizyon 3: kalın gövde uçlara doğru zarifçe incelir
  kids.append(tube('Bow',L,R,3,K=8))
  for e in (L[0],L[-1]):
   sg=1 if e.z>B0.z else -1
   kids.append(tube('Horn',[e,e+Vector((0,.06,sg*.06)),e+Vector((0,.14,sg*.08))],[.011,.008,.002],5,K=6))
  kids.append(blob('Grip',B0+Vector((0,.2,0)),(.07,.075,.12),(0,0,0),2,2))
  kids.append(tube('StringA',[L[-1],N],[.006,.006],2,K=4))
  kids.append(tube('StringB',[L[0],N],[.006,.006],2,K=4))
 else:
  T=N+Vector((0,.95,.03))
  kids.append(tube('Shaft',[N,T],[.014,.014],3,K=6))
  kids.append(tube('Head',[T,T+Vector((0,.06,0)),T+Vector((0,.16,0))],[.03,.035,.002],5,K=6))
  for f in (-1,1):kids.append(blob('Fletch',N+Vector((f*.025,.06,0)),(.025,.07,.008),(0,0,f*.2),0,1))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'archer_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'archer_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
