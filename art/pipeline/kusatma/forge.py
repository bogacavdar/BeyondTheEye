import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Kuşatma Devi (Yay devi): mavi tenli iri dev, lacivert deri etek; düzgün kenarlı tunç plakalar (omuzluk, kemer, miğfer,
# dizlik). Sırtında başın üstünden öne uzanan büyük tunç balista: yay kolları, kiriş ve oluktaki dev ok (uç m_claw).
# Altın gözler m_eye. Kalın kollar ArmL/ArmR, tunç bilezik ve dikenli tunç yumruk (dikenler m_claw).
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
S=1.4
FL=.98
ZC=.15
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
 k=2                                                     # lacivert deri
 if y>-.12:k=1                                           # mavi ten (sınır tunç kemerin altında)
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
# Baş: tunç boyunluk, yüz siperlikli yuvarlak tunç miğfer; siperlikte yatay göz yarığı m_eye; tepeden arkaya dökülen
# lacivert tüy sorguç.
XC=0
# Düzgün kenarlı tunç plakalar: kemer halkası, iki katlı omuzluklar, miğfer, dizlikler.
bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.09,location=conv((0,-.12,.15)))
t=bpy.context.object;t.scale=(.46*S,.36*S,.33*S);t.data.materials.append(mats[3])
B=front(0,-.12)[0]
if B:blob('Buckle',B+Vector((0,.02,0)),(.12,.04,.1),(0,0,0),3,3)
for sd in (-1,1):
 blob('Pauldron',conv((sd*.56,.66,.08)),(.34,.32,.07),(0,math.radians(sd*30),0),3,3)
 blob('Pauldron2',conv((sd*.72,.48,.08)),(.27,.28,.06),(0,math.radians(sd*58),0),3,3)
 blob('ShoulderPad',conv((sd*.6,.55,.08)),(.22,.24,.2),(0,0,0),2,3)
 K=front(sd*.33,-.62)[0]
 if K:blob('Knee',K+Vector((0,.01,0)),(.13,.04,.12),(0,0,0),3,3)
blob('Neck',conv((0,.8,.16)),(.3,.24,.12),(0,0,0),1,3)
blob('Trap',conv((0,.76,.12)),(.42,.26,.1),(0,0,0),1,3)
Hd=conv((0,1.0,.26))
blob('Face',Hd+Vector((0,.06,-.05)),(.21,.2,.19),(0,0,0),1,3)
blob('Jaw',Hd+Vector((0,.12,-.15)),(.19,.15,.1),(0,0,0),1,3)
blob('Helm',Hd+Vector((0,-.01,.07)),(.26,.26,.17),(0,0,0),3,3)
blob('Brow',Hd+Vector((0,.19,.03)),(.22,.07,.05),(0,0,0),3,3)
tube('Crest',[Hd+Vector((0,.12,.16)),Hd+Vector((0,-.05,.22)),Hd+Vector((0,-.22,.12))],[.04,.06,.03],0,K=8)
for sd in (-1,1):
 blob('Eye',Hd+Vector((sd*.09,.245,-.04)),(.05,.02,.024),(0,0,sd*.2),4,2)
# Revizyon 4 (Astra): arbalet gerçek kuşatma silahı: omuza cıvatalı tunç yatak, iki yanda burulma tamburları, üç kat kalın
# yay kolu, kol uçlarında ve gövdede mekanik makaralar, arkada çıkrık ve dişli çark; kiriş makaralardan geçer.
BX=.5   # Görünürlük: uç yüzün önüne düşmesin
R0=conv((BX,1.02,-1.06));R1=conv((BX,1.1,.12));fd=(R1-R0).normalized();X=Vector((1,0,0));Zu=X.cross(fd)
P=lambda t,x=0,z=0:R0.lerp(R1,t)+X*x+Zu*z
def beam(A,B,w,hh,idx,name='Beam'):
 d=(B-A).normalized();s_=d.cross(Vector((0,0,1)));s_=s_.normalized() if s_.length>.05 else X;u_=s_.cross(d)
 v=[Q+s_*(a*w)+u_*(b*hh) for Q in (A,B) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
 return faceted(name,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],idx)
for sx in (-.1,.1):beam(P(0,sx),P(1.0,sx),.045,.085,2)
beam(P(.02,0,-.04),P(.98,0,-.04),.1,.03,3)
# omuz yatağı: pauldron üstünde plaka, dört kalın ayak, cıvatalar ve sırta inen payanda
SB=conv((.56,.74,.06));slab(SB+Vector((0,0,.05)),Vector((.35,0,1)),Vector((0,1,0)),.33,.33,.09,3,3,8,'Mount')
for sx,ty in ((-.1,.3),(.1,.3),(-.1,.72),(.1,.72)):
 A_=SB+Vector((sx*1.9,(ty-.5)*.75,.04));beam(A_,P(ty+.24,sx,-.06),.05,.05,3,'Leg');blob('Bolt',A_+Vector((sx*.35,0,.04)),(.045,.045,.04),(0,0,0),2,2)
beam(conv((BX-.22,.45,-.42)),P(.34,-.04,-.05),.055,.055,3,'Brace')
# burulma tamburları ve çerçeve
F_=P(.8);TX=.27
for sg in (-1,1):
 drum(F_+X*sg*TX-Zu*.2,F_+X*sg*TX+Zu*.2,.1,2)
 for e in (-1,1):
  hoop(F_+X*sg*TX+Zu*e*.17,Zu,.105,.03,3);drum(F_+X*sg*TX+Zu*e*.2,F_+X*sg*TX+Zu*e*.25,.125,3)
for e in (-1,1):beam(F_-X*.36+Zu*e*.2,F_+X*.36+Zu*e*.2,.06,.032,3,'Frame')
# yay kolları: tamburdan çıkan üç katlı geri kavisli yaprak yay
tips=[]
for sg in (-1,1):
 o=F_+X*sg*(TX+.03)
 for lv,(ln,r) in enumerate(((1.0,.11),(.74,.1),(.48,.095))):
  pts=[o+X*sg*(.78*ln*t)+fd*(.16*math.sin(t*ln*2.2)-.42*(t*ln)**2-.11*lv)for t in [i/8 for i in range(9)]]
  tube('ArmLeaf',pts,[r*(1-.45*t*ln) for t in [i/8 for i in range(9)]],3,K=8)
  if lv==0:tips.append(pts[-1]);mid=pts
 for i in (2,4):hoop(mid[i]-fd*.05,(mid[i+1]-mid[i-1]),.165-.014*i,.03,2)
def pulley(C,ax,R):
 hoop(C-ax*.035,ax,R,.024,3);hoop(C+ax*.035,ax,R,.024,3);drum(C-ax*.03,C+ax*.03,R*.82,2);drum(C-ax*.075,C+ax*.075,R*.3,3)
for t_ in tips:pulley(t_,Zu,.12)
for sg in (-1,1):pulley(P(.45,sg*.2,.06),Zu,.1)
Nk=P(.26,0,.1)
for sg,t_ in zip((-1,1),tips):
 a_=P(.45,sg*.2,.1);tube('String',[F_+X*sg*TX+Zu*.1,t_+X*sg*.11+Zu*.02,t_-fd*.12+Zu*.02,a_+X*sg*.1,Nk],[.02]*5,3,K=6)
# çıkrık: enine mil, iki yanda kollu çark, ortada halat tamburu ve dişli
W_=P(.08,0,.02);drum(W_-X*.34,W_+X*.34,.035,2);drum(W_-X*.12,W_+X*.12,.1,2)
for sg in (-1,1):
 Cw=W_+X*sg*.32;hoop(Cw,X,.2,.034,3)
 for q in range(6):
  a=q*math.pi/3;d=fd*math.cos(a)+Zu*math.sin(a);tube('Spoke',[Cw,Cw+d*.2,Cw+d*.3],[.03,.026,.02],3,K=6);blob('Knob',Cw+d*.3,(.035,.035,.035),(0,0,0),2,1)
for q in range(10):
 a=q*math.pi/5;d=fd*math.cos(a)+Zu*math.sin(a);beam(W_+X*.16+d*.09,W_+X*.16+d*.17,.03,.03,3,'Tooth')
# dev ok
T=P(1.0,0,.1)+fd*.16
tube('Bolt',[Nk,T],[.05,.05],2,K=8)
for a in (0,2.09,4.19):
 d=X*math.cos(a+.52)+Zu*math.sin(a+.52);faceted('Fletch',[Nk+fd*.02+d*.03,Nk+fd*.08+d*.17,Nk+fd*.3+d*.15,Nk+fd*.4+d*.03,Nk+fd*.2+d*.08+d.cross(fd)*.015],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,3,2,1)],0)
tube('BoltHead',[T,T+fd*.14,T+fd*.4],[.09,.15,.004],5,K=6)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: kalın mavi kol, tunç bilezik; dikenli tunç yumruk (dikenler m_claw).
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.62,.3,.1))
 E=conv((sd*.78,.0,.12));M=conv((sd*.74,-.3,.28))
 kids=[blob('Shoulder',Pv,(.2,.2,.2),(0,0,0),1,3),tube('Arm',[Pv,E,M],[.19,.17,.15],1,K=14)]
 kids.append(tube('Bracer',[E.lerp(M,.3),E.lerp(M,.85)],[.19,.17],3,K=14))
 kids.append(blob('Fist',M+Vector((0,.04,-.08)),(.18,.2,.18),(0,0,0),3,3))
 for j in (-1,0,1):
  P=M+Vector((j*.09,.2,-.08))
  kids.append(tube('Spike',[P,P+Vector((0,.12,0))],[.04,.003],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'siege_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'siege_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
