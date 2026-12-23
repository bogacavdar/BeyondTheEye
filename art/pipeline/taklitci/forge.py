import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Ölü Taklitçi (Akrep sıçrayanı): uzun sekiz bacaklı, dikenli kubbe kabuklu kara akrep; plaka aralarında köz turuncusu
# ışıyan damarlar, bacak uçları köz turuncusu. Sırttan öne kıvrılan ince halkalı kuyruk, ucunda kancalı köz iğne.
# Gözler m_eye (ölü taklidinde söner, canlanmadan önce parlar). İnce uzun kıskaçlar ArmL/ArmR, ağızları m_claw.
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
S=1.2
FL=.6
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
 k=2                                                     # obsidyen kabuk
 if y<-.5:k=3                                            # köz turuncusu bacak uçları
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
# Gözler: kabuğun önünde iki küçük asit yeşili göz (m_eye).
for sd in (-1,1):
 hit=front(sd*.08,.36)
 assert hit[0] is not None,sd
 blob('Eye',hit[0]+Vector((0,.004,.01)),(.075,.035,.06),(0,0,0),4,2)
# Kuyruk: kabuğun arkasından yukarı ve öne kıvrılan, giderek incelen yedi halkalı obsidyen bölüt; uçta ışıyan zehir
# kesesi (m_eye) ve öne bakan kara iğne.
pts=[conv(q) for q in [(0,.3,-.15),(0,.5,-.5),(0,.95,-.5),(0,1.2,-.25),(0,1.28,.05),(0,1.12,.28)]]
from mathutils import geometry
curve=geometry.interpolate_bezier(pts[0],pts[1],pts[2],pts[3],8)[:-1]+geometry.interpolate_bezier(pts[3],pts[3]+(pts[3]-pts[2])*.6,pts[4],pts[5],8)
n=len(curve)
for i in range(0,n,2):
 r=.12-.065*i/n
 blob('Seg',curve[i],(r,r,r*1.05),(0,0,0),2,3)
tube('TailCore',curve,[.085-.05*i/n for i in range(n)],2,K=12)
E=curve[-1]
blob('Bulb',E+Vector((0,.02,-.03)),(.07,.09,.07),(math.radians(30),0,0),2,3)
tube('Sting',[E+Vector((0,.06,-.06)),E+Vector((0,.15,-.12)),E+Vector((0,.2,-.24)),E+Vector((0,.16,-.3))],[.04,.025,.012,.002],3,K=8)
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
# Revizyon 5 (Astra): sırt kabuğu çatlamış, içi boş bir kafatası. Eski kubbe basıklaştırılır; üstüne ince cidarlı kafatası oturur: göz
# çukurları, burun boşluğu, kırık tepe ve boydan çatlak gerçek deliktir, içinden karanlık ve köz damarları görünür.
dv=[v_.co for v_ in torso.data.vertices if v_.co.z>1.28 and abs(v_.co.x)<.6]
cx=0.;cy=sum(c.y for c in dv)/len(dv);print('DOME',len(dv),round(cy,3),max(c.z for c in dv))
for v_ in torso.data.vertices:
 if v_.co.z>1.2 and math.hypot(v_.co.x-cx,v_.co.y-cy)<.55:v_.co.z=1.2+(v_.co.z-1.2)*.3
TL=math.radians(16);O_=Vector((cx,cy-.2,1.29));RX_=Matrix.Rotation(TL,4,'X')
sk=[blob('Skull',Vector((0,-.1,.16)),(.5,.52,.44),(0,0,0),1,4),blob('S',Vector((0,.4,.06)),(.29,.2,.2),(0,0,0),1,3)]
for sd in (-1,1):sk+=[blob('S',Vector((sd*.33,.27,.07)),(.16,.18,.12),(0,0,0),1,3),blob('S',Vector((sd*.2,.38,.34)),(.19,.1,.07),(0,sd*.25,0),1,3)]
bpy.ops.object.select_all(action='DESELECT')
for o in sk:o.select_set(True)
bpy.context.view_layer.objects.active=sk[0];bpy.ops.object.join();SK=sk[0]
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
mod(SK,'REMESH',mode='VOXEL',voxel_size=.02);mod(SK,'SMOOTH',factor=.5,iterations=5);fix(SK)
def el(c,o,r):return ((c.x-o[0])/r[0])**2+((c.y-o[1])/r[1])**2+((c.z-o[2])/r[2])**2<1
crk=[[(.03,.34),(-.07,.2),(.06,.06),(-.06,-.1),(.07,-.26),(-.04,-.44),(.03,-.62)],[(-.06,-.1),(-.2,-.04),(-.28,-.16),(-.42,-.1),(-.52,-.2)],[(.06,.06),(.2,.1),(.3,.02)]]
def cd(c):
 best=9
 for L in crk:
  for i,(a,b) in enumerate(zip(L,L[1:])):
   ax,ay=a;bx,by=b;t=max(0,min(1,((c.x-ax)*(bx-ax)+(c.y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2)))
   best=min(best,math.hypot(c.x-ax-(bx-ax)*t,c.y-ay-(by-ay)*t)/(1 if L is crk[0] else .7))
 return best
def gone(c):
 if c.z<-.04:return True
 for sd in (-1,1):
  if el(c,(sd*.19,.46,.19),(.135,.24,.115)) or el(c,(sd*.045,.62,.1),(.04,.2,.075)):return True
 if c.z>.2 and cd(c)<.026:return True
 a=math.atan2(c.y+.12,c.x-.27);return c.z>.15 and math.hypot(c.x-.27,c.y+.12)<.17*(1+.28*math.sin(a*5)+.12*math.sin(a*9+1))
bm=bmesh.new();bm.from_mesh(SK.data)
bmesh.ops.delete(bm,geom=[f for f in bm.faces if gone(f.calc_center_median())],context='FACES')
bm.to_mesh(SK.data);bm.free()
mod(SK,'SMOOTH',factor=.5,iterations=4)   # delik kenarları tırtıklı kalmasın
mod(SK,'DECIMATE',ratio=min(1,6000/max(1,len(SK.data.polygons))))
mod(SK,'SOLIDIFY',thickness=.05,offset=-1)
SK.data.materials.clear();SK.data.materials.append(mats[1])
for p in SK.data.polygons:p.use_smooth=True
for i in range(-3,4):
 a=i*.3;b=Vector((.25*math.sin(a),.4+.17*math.cos(a),-.02))
 t_=tube('Tooth',[b+Vector((0,0,.05)),b,b-Vector((0,0,.07))],[.034,.036,.018],1,K=7);t_.data.transform(Matrix.Translation(O_)@RX_)
SK.data.transform(Matrix.Translation(O_)@RX_)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: kabuğun önünden çıkan bölütlü obsidyen kıskaç kollar; iri kıskaç gövdesi, iki kavisli ağız (m_claw).
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.25,.12,.6))
 E2=conv((sd*.48,.05,.82));M=conv((sd*.3,.05,1.08))
 kids=[blob('Joint',Pv,(.09,.09,.09),(0,0,0),2,2),tube('Arm',[Pv,E2,M],[.055,.05,.045],2,K=10),blob('Elbow',E2,(.08,.08,.08),(0,0,0),2,2)]
 C=M+Vector((0,.08,0))
 kids.append(blob('Pincer',C,(.09,.17,.08),(0,0,sd*.25),2,3))
 J=C+Vector((-sd*.03,.19,0))
 for j in (-1,1):
  kids.append(tube('Jaw',[J+Vector((j*.035,0,0)),J+Vector((j*.08,.13,0)),J+Vector((-j*.01,.27,0))],[.055,.04,.004],5,K=8))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'mimic_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'mimic_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
