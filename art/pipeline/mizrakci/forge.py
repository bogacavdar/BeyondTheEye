import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Mızrakçı (Yay gölgesi): mavi plaka zırhlı savaşçı, lacivert deri koşum ve tunç perçinler, tunç omuzluk, kemer ve
# miğfer; miğferde mor tüy sorguç, göz yarığı m_eye. ArmR öne uzanan uzun tunç mızrak (uç m_claw), ArmL yuvarlak tunç
# kalkan (çivisi m_claw). Kentaur denemesi (at gövdesi + savaşçı üst gövdesi) okunmadı; REVIZYON notu DUSMAN_SIRASI.md'de.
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
S=1.1
FL=.94
ZC=.1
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
 if y>-.08:k=1                                           # mavi plaka gövde (sınır tunç kemerin altında)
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
XC=0
# Düzgün kenarlı tunç plakalar: kemer halkası, iki katlı omuzluklar; boyun boşluğu bırakılmış ayrı tunç miğfer.
bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.1,location=conv((0,-.08,.16)))
t=bpy.context.object;t.scale=(.25*S,.22*S,.3*S);t.data.materials.append(mats[3])
C=None
for sx_,sy_ in ((0,.25),(.03,.3),(-.03,.3),(.05,.35),(0,.4),(.06,.2),(-.06,.22)):
 C=front(sx_,sy_)[0]
 if C:break
print('CHEST',C)
assert C is not None   # Revizyon 3: göğüs plakaları yerleşmeli
if C:
 # Revizyon 3: göğüs zırhı ayrı parçalar: gövdeye oturan kavisli iki tunç göğüs plakası; kalın tunç kenar, içte mavi
 # kakma oluk ve perçinler. Altta birbirine binen üç tunç karın lamı.
 def fy(x_,z_):
  h_=bvh.ray_cast(Vector((x_,3,z_)),Vector((0,-1,0)))[0]
  return h_.y if h_ else -9
 Zt=conv((0,.62,.12)).z-.05;Zb=conv((0,-.08,.16)).z+.06
 Zm=Zb+(Zt-Zb)*.4
 cols={i_:max(fy(i_*.02,Zm+(Zt-Zm)*q_/8) for q_ in range(9)) for i_ in range(-13,14)}
 cols2={i_:max(fy(i_*.02,Zb+(Zm-Zb)*q_/5) for q_ in range(6)) for i_ in range(-13,14)}
 def surf(x_,c_):
  Y0=max(v_ for k_,v_ in c_.items() if abs(k_)<6)
  return Y0+.035-2.2*x_*x_                                 # düz kenarlı, yuvarlak kuşatan levha
 def sheet(name,P_,idx,th):
  NU,NV=len(P_[0]),len(P_)
  h_=mesh(name,[v_ for r_ in P_ for v_ in r_],[(b_*NU+a_,b_*NU+a_+1,(b_+1)*NU+a_+1,(b_+1)*NU+a_) for b_ in range(NV-1) for a_ in range(NU-1)])
  mod(h_,'SOLIDIFY',thickness=th,offset=0);fix(h_);h_.data.materials.append(mats[idx])
  for p_ in h_.data.polygons:p_.use_smooth=True
 for sd in (-1,1):
  def pt(u_,v_,out=0):
   w_=.245-.07*v_*v_*v_-.05*(1-v_)**3                      # üstte kol boşluğu, altta bele daralma
   x_=sd*(.014+u_*w_);z_=Zm+(Zt-Zm)*v_-.05*(1-v_)*u_*u_-.06*v_*(1-u_)**2
   bulge=.035*math.sin(math.pi*min(1,u_*1.05))*math.sin(math.pi*(.15+.7*v_))
   return Vector((x_,surf(x_,cols)+bulge+out,z_))
  sheet('Plate',[[pt(a_/10,b_/10) for a_ in range(11)] for b_ in range(11)],3,.03)
  def loop(m_,out):
   e_=[(m_+(1-2*m_)*k_/10,m_) for k_ in range(10)]+[(1-m_,m_+(1-2*m_)*k_/10) for k_ in range(10)]+[(1-m_-(1-2*m_)*k_/10,1-m_) for k_ in range(10)]+[(m_,1-m_-(1-2*m_)*k_/10) for k_ in range(11)]
   return [pt(a_,b_,out) for a_,b_ in e_]
  L_=loop(0,.012);tube('PlateRim',L_,[.017]*len(L_),3,K=6)
  L_=loop(.14,.016);tube('PlateInlay',L_,[.011]*len(L_),1,K=6)
  for a_,b_ in ((.07,.07),(.93,.07),(.93,.93),(.07,.93)):blob('Rivet',pt(a_,b_,.026),(.016,.016,.016),(0,0,0),3,1)
 for k in range(3):
  z1=Zm-.015-(Zm-Zb)*k/3;z0=z1-(Zm-Zb)/3-.012
  def lp(u_,v_,out=0):
   x_=u_*(.215-.012*k);return Vector((x_,surf(x_,cols2)+.02-.012*k+.016*(1-v_)+out,z0+(z1-z0)*v_-.03*(1-u_*u_)))
  sheet('Lame',[[lp(-1+a_/7,b_/3) for a_ in range(15)] for b_ in range(4)],3,.022)
  L_=[lp(-1+a_/7,.0,.008) for a_ in range(15)];tube('LameRim',L_,[.013]*15,3,K=6)
  L_=[lp(-.92+.92*a_/7,.42,.014) for a_ in range(15)];tube('LameInlay',L_,[.009]*15,1,K=6)
Nk=conv((0,.62,.12))
blob('Neck',Nk,(.06,.06,.07),(0,0,0),2,2)
Hd=conv((0,.79,.14))
blob('Helm',Hd,(.13,.14,.15),(0,0,0),3,3)
blob('Brim',Hd+Vector((0,.02,-.07)),(.15,.16,.04),(0,0,0),3,3)
blob('Eye',Hd+Vector((0,-.135,-.005)),(.075,.016,.016),(0,0,0),4,2)
for sd in (-1,1):blob('Cheek',Hd+Vector((sd*.09,-.07,-.08)),(.04,.07,.07),(0,0,sd*.25),3,2)
# Revizyon 1: belirgin sorguç: miğferin üstünden arkaya uzanan, iki kat yüksek kavisli tüy yelesi ve önde dik tüy.
for i in range(15):
 t=i/14
 a=math.radians(-60+175*t)
 h=1+.25*math.sin(t*math.pi)
 blob('Plume',Hd+Vector((0,-math.sin(a)*.27*h+.02,.13+math.cos(a)*.25*h)),(.05,.15,.13),(a,0,0),0,2)
F0=Hd+Vector((0,-.1,.14))
tube('Aigrette',[F0,F0+Vector((0,-.01,.12)),F0+Vector((0,.02,.26)),F0+Vector((0,.06,.34))],[.03,.04,.035,.006],0,K=8)
# Bacaklar: kalça altından iki ayrı bacak, aralarında boşluk (birleşik Hunyuan bacakları kesildi). Lacivert deri uyluk,
# düzgün kenarlı tunç dizlik, mavi plaka baldırlık, lacivert deri çizme ve tunç burun.
blob('Hips',conv((.02,-.3,.06)),(.21*S,.17*S,.12*S),(0,0,0),2,3)
for sd in (-1,1):
 Hp=conv((.02+sd*.12,-.3,.06));Kn=conv((.02+sd*.14,-.62,.1));An=conv((.02+sd*.14,-.86,.06))
 tube('Thigh',[Hp,Hp.lerp(Kn,.5),Kn],[.11*S,.1*S,.085*S],2,K=12)
 blob('Knee',Kn+Vector((0,.05,0)),(.075*S,.05*S,.08*S),(0,0,0),3,3)
 tube('Greave',[Kn+Vector((0,.02,-.02)),Kn.lerp(An,.5)+Vector((0,.025,0)),An+Vector((0,.01,.03))],[.085*S,.08*S,.065*S],1,K=12)
 Bt=conv((.02+sd*.14,-.9,.12))
 blob('Boot',Bt,(.08*S,.15*S,.06*S),(0,0,0),2,3)
 blob('Toe',Bt+Vector((0,.11*S,-.005)),(.06*S,.05*S,.045*S),(0,0,0),3,3)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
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
# --- Revizyon 5 yardımcıları: elmas kesitli şerit (kum şeridi, hilal ağız, yıldırım) ve tas.
def band(name,P,SD,W,th,idx,smooth=False):
 n=len(P);v=[]
 for i in range(n):
  t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized();s=SD[i] if isinstance(SD,list) else SD
  s=(s-t*s.dot(t)).normalized();q=t.cross(s);h=th*min(1,W[i]/max(th,1e-6))
  v+=[P[i]+s*W[i],P[i]+q*h,P[i]-s*W[i],P[i]-q*h]
 f=[(i*4+k,i*4+(k+1)%4,(i+1)*4+(k+1)%4,(i+1)*4+k) for i in range(n-1) for k in range(4)]+[(3,2,1,0),tuple((n-1)*4+k for k in range(4))]
 h_=faceted(name,v,f,idx)
 for p in h_.data.polygons:p.use_smooth=smooth
 return h_
def bowl(C,R,dp,idx,th=.022,K=28,name='Pan'):
 prof=[(R*math.sin(a),-dp*math.cos(a)) for a in [math.pi/2*j/7 for j in range(8)]]
 v=[C+Vector((r*math.cos(2*math.pi*k/K),r*math.sin(2*math.pi*k/K),z)) for r,z in prof[1:] for k in range(K)]+[C+Vector((0,0,-dp))]
 f=[(j*K+k,j*K+(k+1)%K,(j+1)*K+(k+1)%K,(j+1)*K+k) for j in range(6) for k in range(K)]+[(len(v)-1,(k+1)%K,k) for k in range(K)]
 h=mesh(name,v,f);mod(h,'SOLIDIFY',thickness=th,offset=0);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
# Kollar: tunç omuzluk, tunç zırhlı kol, lacivert deri eldiven. ArmR öne uzanan uzun tunç mızrak, ucu m_claw; ArmL
# yuvarlak tunç kalkan, ortasında sivri çivi m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.37,.28,.12))
 E=conv((sd*.44,.04,.16));M=conv((sd*.38,-.12,.38))
 kids=[blob('Pauldron',Pv+Vector((0,0,.05)),(.15,.13,.07),(0,math.radians(sd*25),0),3,3),blob('Pauldron2',Pv+Vector((sd*.04,0,-.04)),(.13,.12,.06),(0,math.radians(sd*40),0),3,3),tube('Arm',[Pv,E,M],[.075,.065,.06],1,K=12),blob('Couter',E,(.08,.08,.08),(0,0,0),3,2)]
 kids.append(blob('Glove',M,(.055,.06,.055),(0,0,0),2,3))
 if sd>0:
  d=Vector((-.12,.62,.78)).normalized()                          # çapraz tutuş: öne ve yukarı
  A=M-d*.95;T=M+d*1.12
  kids.append(tube('Shaft',[A,M,T],[.02,.022,.018],3,K=8))
  # Revizyon 5 (Astra): mızrak ucu büyük hilal bıçak; hilalin içinden Yay burcunun oku geçer (gövde, çapraz çubuk, ok başı).
  # Ağız düzlemi, oyundaki kol duruşunda kameraya dönük olacak biçimde seçilir (kol dönüşü oyunda sıfırlanır).
  Q_=(Matrix.Rotation(.25,3,'X')@Matrix.Rotation(.25,3,Vector((0,-1,0))))@Matrix.Rotation(math.radians(40),3,'Y').inverted()
  de=(Q_@d).normalized();cam_=Vector((.2,.62,.7));ne=(cam_-de*cam_.dot(de)).normalized();side=(Q_.inverted()@de.cross(ne)).normalized()
  print('SPEAR',de,ne)
  fs_=[-2.3+4.6*i/30 for i in range(31)];wf=[.15*max(0,math.cos(f_/2.3*math.pi/2))**.75+.004 for f_ in fs_]
  cn=T+d*.5;rv=[-d*math.cos(f_)+side*math.sin(f_) for f_ in fs_]
  kids.append(band('Crescent',[cn+r_*(.56-w_) for r_,w_ in zip(rv,wf)],rv,wf,.04,5))
  kids.append(tube('ArrowShaft',[T-d*.05,T+d*.5,T+d*1.08],[.036,.034,.034],3,K=8))
  kids.append(tube('ArrowBar',[T+d*.52-side*.2,T+d*.52,T+d*.52+side*.2],[.026,.034,.026],3,K=8))
  kids.append(band('ArrowHead',[T+d*.98,T+d*1.06,T+d*1.46],side,[.05,.21,.003],.045,5))
  for o_ in (-.06,-.14):kids.append(blob('Ring',T+d*o_,(.05,.05,.05),(0,0,0),3,2))
  kids.append(blob('Collar',T,(.035,.035,.035),(0,0,0),3,2))
  kids.append(blob('Butt',A,(.03,.03,.03),(0,0,0),3,2))
 else:
  C=M+Vector((-.04,.02,0))
  bpy.ops.mesh.primitive_cylinder_add(vertices=28,radius=.24,depth=.04,location=C,rotation=(0,math.radians(90),math.radians(-20)))
  d=bpy.context.object;d.name='Shield';d.data.materials.append(mats[3])
  for p in d.data.polygons:p.use_smooth=True
  kids.append(d)
  bpy.ops.mesh.primitive_torus_add(major_radius=.23,minor_radius=.02,location=C,rotation=(0,math.radians(90),math.radians(-20)))
  r=bpy.context.object;r.data.materials.append(mats[2]);kids.append(r)
  O=C+Vector((-.02,0,0)).copy()
  nrm=Vector((-math.cos(math.radians(20)),math.sin(math.radians(20)),0))
  kids.append(tube('Spike',[C+nrm*.02,C+nrm*.1,C+nrm*.18],[.05,.03,.003],5,K=8))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'lancer_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'lancer_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
