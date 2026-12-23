import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Şimşek Bilgesi (Kova büyücüsü): kukuletalı, gümüş sakallı, mor cüppeli bilge; kukuleta gölgesinde camgöbeği gözler
# m_eye. Başının üstünde gümüş halkalı saydam cam küre, içinde ışıyan zikzak şimşekler (silüet). İki kol küreye doğru
# kalkık; avuçlarda m_claw kıvılcımları. k: 0 mor cüppe, 1 gümüş sakal ve süs, 2 şimşek (ışır), 3 cam küre (cam maskesi).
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
mats=[mat('Robe','6a4cc0'),mat('Silver','eef1f6',.2),mat('Void','5ad8ff',0,2),mat('Trim','3c6c90',.1),mat('Ember','9ff4ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.2
FL=.74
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
# Gözler kukuleta gölgesinde; gümüş kuşak.
for sd in (-1,1):
 hit=front(sd*.08,.76)
 if hit[0]:blob('Eye',hit[0]+Vector((0,.012,.005)),(.085,.03,.05),(0,0,sd*.25),4,2)   # Revizyon 2: iri, parlak elektrik mavisi
# Uzun gümüş sakal: çenenin altından göğse dökülür, yüzeye gömülü.
pts=[];rad=[]
for i,(yy,r) in enumerate(((.58,.07),(.5,.1),(.4,.1),(.3,.08),(.2,.05),(.12,.012))):
 hit=front(0,yy)
 if hit[0]:pts.append(hit[0]+Vector((0,.05-.0*i,0)));rad.append(r*S)
bd=tube('Beard',pts,rad,1,K=12)
mw=bd.matrix_world.copy();iw=mw.inverted()
for vv in bd.data.vertices:
 w=mw@vv.co;w.x=pts[0].x+(w.x-pts[0].x)*1.7;w.y=pts[0].y+(w.y-pts[0].y)*.6;vv.co=iw@w   # sakal geniş ve yassı, gaga gibi değil
# Fırtına küresi: başın üstünde cam küre (cam maskesi), içinde ışıyan zikzak şimşekler, çevresinde iki eğik gümüş halka.
O=conv((-.52,1.3,0));OR=.24*S   # Revizyon 1: küre yüzü kapatmasın: sol omuzun üstüne, yana, yukarı ve biraz geriye alındı
blob('Orb',O,(OR,OR,OR),(0,0,0),3,4)
for j,(rx,ry) in enumerate(((70,20),(110,-25))):
 bpy.ops.mesh.primitive_torus_add(major_radius=OR*1.22,minor_radius=.014,location=O,rotation=(math.radians(rx),math.radians(ry),0))
 r=bpy.context.object;r.name='Ring';r.data.materials.append(mats[1])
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
# Revizyon 5 (Astra): omuzların arkasında yıldırım biçimli büyük iletken çember; gümüş zikzak halka, önünde ışıyan akım, küreye iki arkla bağlı.
def bs(x_,z_):
 h_=bvh.ray_cast(Vector((x_,-3,z_)),Vector((0,1,0)))[0];return h_.y if h_ else None
yb=min(q for q in (bs(x_/10,z_/10) for x_ in range(-7,8) for z_ in range(8,24)) if q is not None)-.09;print('RING',yb)
RC=Vector((0,yb,1.66));NT=9;zz=[]
for i in range(NT):
 for u_,r_ in ((0,.68),(.62,.98),(.46,.81)):
  a=2*math.pi*(i+u_)/NT;zz.append((a,r_))
def rp(a,r,dy=0):return RC+Vector((math.sin(a)*r,dy-.06*math.cos(a),math.cos(a)*r))
P_=[];zz2=zz+zz[:1]
for (a,r),(b,q) in zip(zz2,zz2[1:]):
 if b<a and b<.01:b+=2*math.pi
 for t in (0,.5):P_.append((a+(b-a)*t,r+(q-r)*t))
P_.append((2*math.pi,.68))
for i in range(0,len(P_)-1,2):
 a,b=P_[i],P_[i+2] if i+2<len(P_) else P_[-1];A_=rp(*a);B_=rp(*b);e=(B_-A_).normalized()
 band('Conductor',[A_-e*.035,A_,B_,B_+e*.035],Vector((0,1,0)).cross(e),[.02,.058,.058,.02],.045,1)
 tube('Arc',[A_+Vector((0,.05,0)),B_+Vector((0,.05,0))],[.024,.024],2,K=6);tube('Arc',[A_-Vector((0,.05,0)),B_-Vector((0,.05,0))],[.024,.024],2,K=6)
hoop(RC-Vector((0,.02,0)),Vector((0,1,.06)),.65,.03,1,'Hoop',(1,1,1),48)
for a in (math.radians(50),math.radians(-50),math.radians(125),math.radians(-125)):
 q=rp(a,.65);e_=Vector((q.x*.3,0,RC.z+(q.z-RC.z)*.35));y_=bs(e_.x,e_.z);e_.y=(yb+.25 if y_ is None else y_+.05)
 tube('Strut',[q,q.lerp(e_,.5)-Vector((0,.03,0)),e_],[.028,.032,.036],1,K=8)
for k_,(a,ps) in enumerate(((math.radians(-28),1),(math.radians(-58),-1))):
 S_=rp(a,.9);E_=O+(S_-O).normalized()*OR*1.16;sdv=(E_-S_).cross(Vector((0,1,0))).normalized()
 tube('Link',[S_.lerp(E_,q)+sdv*ps*w_ for q,w_ in ((0,0),(.28,.09),(.4,-.05),(.68,.07),(.8,-.04),(1,0))],[.045,.042,.038,.036,.032,.028],2,K=6)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Cam kürenin yüzleri dışa baksın (ters yüz camda fresnel'i her yerde 1 yapıyor).
b=bmesh.new();b.from_mesh(torso.data)
flip=[f for f in b.faces if abs((f.calc_center_median()-O).length-OR)<.03 and f.normal.dot(f.calc_center_median()-O)<0]
bmesh.ops.reverse_faces(b,faces=flip);b.to_mesh(torso.data);b.free();print('orb flipped',len(flip))
# Kollar: geniş mor yen, gümüş yen ağzı; kollar küreye doğru kalkık, açık avuçta m_claw kıvılcımları.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.33,.42,.06))
 E=conv((sd*.55,.62,.12));M=conv((-.52,1.05,.02)) if sd<0 else conv((sd*.42,.9,.16))
 kids=[blob('Shoulder',Pv,(.12,.12,.12),(0,0,0),0,3),tube('Arm',[Pv,E,M],[.1,.11,.12],0,K=12)]
 kids.append(tube('Cuff',[E.lerp(M,.72),E.lerp(M,.98)],[.122,.135],1,K=12))
 H=M+Vector((-sd*.02,0,.08))
 kids.append(blob('Hand',H,(.055,.045,.075),(0,math.radians(sd*25),0),1,3))
 for j in (-1,0,1):
  d=Vector((-sd*.4+j*.35,.2,1)).normalized()
  kids.append(tube('Spark',[H+d*.05,H+d*.1,H+d*.16],[.018,.013,.002],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'tesla_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'tesla_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
