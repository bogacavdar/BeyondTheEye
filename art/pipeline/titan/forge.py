import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Kıskaçlı Titan (Akrep devi): iki ayaklı zırhlı obsidyen titan, plaka aralarında ışıyan asit yeşili damarlar, zehir
# yeşili omuz ve diz plakaları, köz turuncusu ayak tırnakları. Sırttan başın üstüne kıvrılan kalın halkalı kuyruk,
# ucunda ışıyan zehir kesesi ve gözler m_eye. Dev kıskaç kollar ArmL/ArmR, kıskaç ağızları m_claw (yakalama kızılı).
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
S=1.3
FL=.95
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
 k=2                                                     # obsidyen zırh
 if y>.26 and abs(x)>.38:k=1                             # zehir yeşili omuz plakaları
 if -.62<y<-.42 and z>.15:k=1                            # zehir yeşili diz plakaları
 if y<-.86:k=3                                           # köz turuncusu ayak tırnakları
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
# --- Revizyon 4 yardımcıları (geometri): kırık levha, faset parça, çift uçlu kristal, kıvrık kabuk plakası, silindir.
def faceted(name,v,f,idx):
 h=mesh(name,v,f);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=False
 return h
def slab(C,n,up,w,hh,th,idx,seed,sides=6,name='Slab'):
 rs=np.random.default_rng(seed);n=n.normalized();e2=(up-n*up.dot(n)).normalized();e1=e2.cross(n)
 pl=[]
 for i in range(sides):
  a=2*math.pi*(i+rs.uniform(-.28,.28))/sides;r=rs.uniform(.82,1.12);pl.append((w*r*math.cos(a),hh*r*math.sin(a)))
 v=[]
 for q,z in ((1,-.5),(1,.15),(.74,.5)):v+=[C+e1*(a*q)+e2*(b*q)+n*(th*z) for a,b in pl]
 s=sides;f=[tuple(range(s))[::-1],tuple(range(2*s,3*s))]
 for j in (0,s):f+=[(j+i,j+(i+1)%s,j+s+(i+1)%s,j+s+i) for i in range(s)]
 return faceted(name,v,f,idx)
def spar(C,d,h,r,idx,name='Spar',low=.25,K=6):
 # Çift uçlu altıgen kristal: C orta nokta değil kök; low kadarı geriye (gövdeye) uzanır.
 d=d.normalized();ref=Vector((1,0,0)) if abs(d.x)<.9 else Vector((0,1,0));a=d.cross(ref).normalized();b=d.cross(a)
 v=[C-d*(h*low)]
 for t,k in ((0,.8),(.62,1.0)):v+=[C+d*(h*t)+(a*math.cos(2*math.pi*i/K)+b*math.sin(2*math.pi*i/K))*(r*k) for i in range(K)]
 v.append(C+d*h)
 f=[(0,1+(i+1)%K,1+i) for i in range(K)]+[(1+i,1+(i+1)%K,1+K+(i+1)%K,1+K+i) for i in range(K)]+[(1+K+i,1+K+(i+1)%K,1+2*K) for i in range(K)]
 return faceted(name,v,f,idx)
def shell(C,f_,up,w,l,hh,idx,th=.03,arc=1.25,lift=.05,name='ShellPlate'):
 # f_ yönünde uzanan, enine kavisli kabuk plakası; arka kenarı hafif kalkık, ucu daralır.
 f_=f_.normalized();up=(up-f_*up.dot(f_)).normalized();s_=f_.cross(up)
 NU,NV=11,7;v=[]
 for b in range(NV):
  t=b/(NV-1);k=(1-.75*max(0,t-.45)**1.5/.41)
  for a in range(NU):
   u=(a/(NU-1)*2-1)*arc
   v.append(C+f_*(l*(t-.06*u*u))+s_*(w*k*math.sin(u))+up*(hh*(math.cos(u)*(.8+.2*k))+lift*(1-t)**2))
 fs=[(b*NU+a,b*NU+a+1,(b+1)*NU+a+1,(b+1)*NU+a) for b in range(NV-1) for a in range(NU-1)]
 h=mesh(name,v,fs);mod(h,'SOLIDIFY',thickness=th,offset=0);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def drum(A,B,r,idx,K=16,name='Drum'):
 d=(B-A).normalized()
 h=tube(name,[A,A+d*.004,B-d*.004,B],[r*.9,r,r,r*.9],idx,K)
 for p in h.data.polygons:p.use_smooth=len(p.vertices)==4
 return h
def hoop(C,ax,R,r,idx,name='Hoop',sc=(1,1,1),MS=28):
 bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=MS,minor_segments=8,location=C)
 t=bpy.context.object;t.name=name;t.rotation_euler=ax.to_track_quat('Z','Y').to_euler();t.scale=sc;t.data.materials.append(mats[idx])
 for p in t.data.polygons:p.use_smooth=True
 return t
# Gözler: kabuğun önünde iki küçük asit yeşili göz (m_eye).
# Baş: omuzların arasında zırhlı obsidyen akrep başı; iki yana ve yukarı kıvrılan zehir yeşili boynuz, aşağı kıvrık
# köz turuncusu çeneler, iki asit yeşili göz (m_eye).
Hd=conv((0,.8,.12))
blob('Head',Hd,(.2,.2,.19),(0,0,0),2,3)
blob('Brow',Hd+Vector((0,.1,.08)),(.17,.1,.07),(0,0,0),2,3)
for sd in (-1,1):
 blob('Eye',Hd+Vector((sd*.075,.175,.04)),(.045,.022,.03),(0,0,sd*.3),4,2)
 tube('Horn',[Hd+Vector((sd*.12,0,.1)),Hd+Vector((sd*.26,-.02,.24)),Hd+Vector((sd*.3,.06,.38))],[.06,.04,.004],1,K=8)
 Q=Hd+Vector((sd*.07,.15,-.1))
 tube('Mandible',[Q,Q+Vector((sd*.05,.06,-.08)),Q+Vector((-sd*.02,.07,-.16))],[.035,.025,.004],3,K=8)
# Kuyruk: kabuğun arkasından yukarı ve öne kıvrılan, giderek incelen yedi halkalı obsidyen bölüt; uçta ışıyan zehir
# kesesi (m_eye) ve öne bakan kara iğne.
pts=[conv(q) for q in [(0,-.1,-.35),(0,.1,-.85),(0,.75,-.95),(0,1.12,-.7),(0,1.32,-.4),(0,1.25,-.12)]]
from mathutils import geometry
curve=geometry.interpolate_bezier(pts[0],pts[1],pts[2],pts[3],8)[:-1]+geometry.interpolate_bezier(pts[3],pts[3]+(pts[3]-pts[2])*.6,pts[4],pts[5],8)
n=len(curve)
# Revizyon 4 (Astra): eklem karmaşası azaldı: boncuk dizisi yerine düz kalın kuyruk ve üst üste binen beş büyük kabuk plakası.
tube('TailCore',curve,[.15-.06*i/n for i in range(n)],2,K=14)
for q in range(5):
 i=1+q*(n-3)//5;f_=curve[min(i+2,n-1)]-curve[i];c_=curve[i]
 up_=(c_-conv((0,.5,-.35)));up_.x=0
 shell(c_+f_.normalized()*-.04,f_,up_,.21-.018*q,.36-.02*q,.2-.016*q,1,.03,1.35,.06)
E=curve[-1]
# Zehir kesesi belirgin: iri ışıyan küre, onu tutan dört kara pençe kaburga, altta damla keseler.
Vc=E+Vector((0,.12,-.06))
blob('Venom',Vc,(.215,.25,.22),(math.radians(25),0,0),4,4)
hoop(E+Vector((0,-.06,.03)),Vector((0,1,-.4)),.15,.05,1)
for q in range(5):
 a=2*math.pi*q/5+.3;d=Vector((math.cos(a),0,math.sin(a)))
 tube('SacRib',[E+Vector((0,-.06,.02))+d*.12,Vc+d*.235+Vector((0,-.07,0)),Vc+d*.225+Vector((0,.1,-.03)),Vc+d*.1+Vector((0,.25,-.07))],[.045,.04,.03,.012],2,K=8)
for dx,dz,r in ((.1,-.2,.07),(-.11,-.17,.06)):blob('Drip',Vc+Vector((dx,-.02,dz)),(r,r,r*1.3),(0,0,0),4,3)
tube('Sting',[Vc+Vector((0,.2,-.06)),Vc+Vector((0,.36,-.12)),Vc+Vector((0,.42,-.3))],[.075,.045,.002],2,K=10)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: kabuğun önünden çıkan bölütlü obsidyen kıskaç kollar; iri kıskaç gövdesi, iki kavisli ağız (m_claw).
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.58,.18,0))
 E2=conv((sd*.8,-.12,.12));M=conv((sd*.7,-.32,.42))
 kids=[blob('Joint',Pv,(.19,.19,.19),(0,0,0),2,3),tube('Arm',[Pv,Pv.lerp(E2,.5),E2,E2.lerp(M,.5),M],[.16,.165,.165,.16,.15],2,K=14)]   # Revizyon 4: yalın tek parça kol
 # Kıskaç: yassı uzun obsidyen avuç, kenarında zehir yeşili plaka; önünde yana açılan iki kalın kavisli obsidyen
 # parmak (dış sabit, iç oynak); parmak uçları ve iç kenar dişleri m_claw (yukarıdan bakınca kıskaç ağzı okunur).
 G=1.45                                # kıskaç ölçeği: titanın kimliği, oyun kamerasından okunmalı
 C=M+Vector((0,.12*G,0))
 kids.append(blob('Palm',C,(.2*G,.3*G,.15*G),(0,0,0),2,3))
 # Revizyon 4 (Astra): kıskaç üst üste binen kabuk plakalarıyla katmanlı: avuçta üç geniş plaka, her parmakta iki plaka, ön kolda biri.
 up_=Vector((sd*.12,0,1))
 kids.append(shell(E2+Vector((0,-.04,.02)),M-E2,up_,.21,.36,.19,1,.03,1.35,.05))
 for q,(yo,w_,l_,h_) in enumerate(((.02,.215,.26,.225),(-.14,.235,.26,.215),(-.3,.205,.26,.185))):
  kids.append(shell(C+Vector((0,yo*G,0)),Vector((0,1,-.05)),up_,w_*G,l_*G,h_*G,1,.035,1.4,.075))
 F=C+Vector((0,.24*G,0))
 for j,L in ((1,1.0),(-1,.88)):        # j=1 dış sabit parmak, j=-1 iç oynak parmak
  o=sd*j
  P=[F+Vector((o*.09,0,0))*1,F+Vector((o*.2*G,.14*L*G,0)),F+Vector((o*.18*G,.285*L*G,0)),F+Vector((o*.04*G,.375*L*G,0))]   # Revizyon 4: ağız açık, kıskaç okunur
  P[0]=F+Vector((o*.09*G,0,0))
  kids.append(tube('Finger',P,[.1*G,.08*G,.05*G,.02*G],2,K=10))
  kids.append(tube('Tip',[P[2].lerp(P[3],.45),P[3],P[3]+(P[3]-P[2]).normalized()*.06*G],[.042*G,.022*G,.002],5,K=8))
  for q,(i0,i1,w_,l_) in enumerate(((0,1,.115,.24),)):
   kids.append(shell(P[i0].lerp(P[i1],-.12),P[i1]-P[i0],Vector((o*.25,0,1)),w_*G,l_*G*L,.115*G-.02*(1-q),1,.028,1.35,.045))
  for t in (.45,.8):
   Q=P[0].lerp(P[1],t*2) if t<.5 else P[1].lerp(P[2],(t-.5)*2)
   d=Vector((-o,.25,0)).normalized()
   kids.append(tube('Tooth',[Q-d*.02,Q+d*.07*G,Q+d*.11*G],[.03*G,.016*G,.002],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'grabber_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'grabber_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
