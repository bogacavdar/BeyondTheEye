import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Hakem (Terazi gölgesi): uzun yeşim-camgöbeği cüppe, fildişi ön panelde tunç terazi filigranı (hafif ışır), tunç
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
S=1.05
FL=.96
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
 k=2                                                     # camgöbeği cüppe
 if abs(x)<.16 and z>.1 and -.9<y<.36:k=0                # fildişi ön panel
 if .16<=abs(x)<.2 and z>.1 and -.9<y<.36:k=3            # panel kenarında tunç şerit
 if y<-.88:k=3                                           # tunç etek şeridi
 if .36<y<.6 and abs(x)>.3:k=3                           # tunç omuzluklar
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
# Baş: yeşim boyun, pürüzsüz cilalı tunç maske (dikey burun sırtı), iki ince göz yarığı m_eye; üstünde düz tunç
# taç bandı ve yedi kısa sivri taç dişi, ortada camgöbeği taş.
Nk=conv((0,.68,.06))
blob('Neck',Nk,(.08,.08,.09),(0,0,0),1,2)
Hd=conv((0,.82,.07))
blob('Mask',Hd,(.13,.14,.17),(0,0,0),3,3)
tube('Ridge',[Hd+Vector((0,.13,.08)),Hd+Vector((0,.145,0)),Hd+Vector((0,.13,-.08))],[.012,.018,.012],3,K=6)
for sd in (-1,1):
 blob('Eye',Hd+Vector((sd*.055,.128,.03)),(.042,.012,.011),(0,0,sd*.2),4,2)
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.14,depth=.06,location=Hd+Vector((0,0,.15)))
c=bpy.context.object;c.data.materials.append(mats[3])
for i in range(7):
 a=-math.pi/2+math.pi*(i-3)/7*.9
 P=Hd+Vector((math.cos(a+math.pi/2)*.13*0+math.sin(a+math.pi/2)*0,0,0))
 ang=math.pi/2+(i-3)*.42
 B=Hd+Vector((math.cos(ang)*.13,math.sin(ang)*.13,.17))
 L=.12 if i==3 else .08
 tube('Spike',[B,B+Vector((0,0,L))],[.02,.003],3,K=6)
blob('Gem',Hd+Vector((0,.14,.15)),(.025,.012,.03),(0,0,0),1,2)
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
# Revizyon 5 (Astra): omuzların üstünde iki kefeli büyük altın terazi: sırttan yükselen sütun, kavisli kol, ortada ibreli halka, zincirler
# ve derin kefeler. Kol hafif eğik, bir kefe aşağıda.
Bz=Vector((0,-.24,2.3));tl=.07
tube('Column',[Vector((0,-.1,1.2)),Vector((0,-.3,1.5)),Vector((0,-.31,1.9)),Bz],[.05,.055,.045,.05],3,K=12)
blob('Knot',Vector((0,-.31,1.72)),(.08,.08,.05),(0,0,0),3,2)
def bp(u):return Bz+Vector((.78*u*math.cos(tl),.0,.78*u*math.sin(tl)+.09*math.sin(math.pi*min(1,abs(u)*1.0))-.02*abs(u)))
us=[-1+i/12 for i in range(25)]
band('Beam',[bp(u) for u in us],Vector((0,0,1)),[.03+.05*(1-abs(u))**1.5 for u in us],.04,3,True)
hoop(Bz+Vector((0,.04,0)),Vector((0,1,0)),.13,.022,3,'Dial')
tube('Needle',[Bz+Vector((0,.06,-.02)),Bz+Vector((.01,.06,.08)),Bz+Vector((.02,.06,.17))],[.03,.018,.003],3,K=6)
for sd in (-1,1):
 E_=bp(sd);hoop(E_-Vector((0,0,.03)),Vector((0,1,0)),.05,.014,3,'Hook')
 P_=E_+Vector((0,.06,-.5));R_=.29
 bowl(P_,R_,.15,3);hoop(P_,Vector((0,0,1)),R_,.022,3,'Rim')
 for j in range(3):
  a=math.pi/2+sd*.3+j*2*math.pi/3;q=P_+Vector((math.cos(a)*R_*.96,math.sin(a)*R_*.96,0));a0=E_-Vector((0,0,.07))
  for i in range(7):blob('Link',a0.lerp(q,(i+.5)/7),(.014,.014,.037),(q-a0).to_track_quat('Z','Y').to_euler(),3,1)
  tube('Chain',[a0,a0.lerp(q,.5),q],[.009,.009,.009],3,K=5)
 blob('Finial',P_-Vector((0,0,.17)),(.035,.035,.05),(0,0,0),3,2)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: yenden çıkan yeşim önkol ve el, tunç bilezik; elde aşağı ve hafif öne tutulan düz kılıç: tunç kabza ve
# balçak, ağız m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.42,.42,.08))
 M=conv((sd*.46,.12,.2))
 kids=[blob('Elbow',Pv,(.13,.13,.12),(0,0,0),3,3),tube('Fore',[Pv,Pv.lerp(M,.5),M],[.075,.065,.05],2,K=12)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.055,minor_radius=.014,location=M+Vector((0,0,.03)))
 t=bpy.context.object;t.data.materials.append(mats[3]);kids.append(t)
 Pc=M-Vector((0,0,.05))
 kids.append(blob('Hand',Pc,(.05,.055,.06),(0,0,0),1,3))
 G=Pc+Vector((0,.02,-.02))
 kids.append(tube('Grip',[G+Vector((0,-.01,.08)),G,G+Vector((0,.02,-.1))],[.02,.02,.02],3,K=8))
 kids.append(blob('Pommel',G+Vector((0,-.012,.1)),(.03,.03,.03),(0,0,0),3,2))
 Q=G+Vector((0,.02,-.11))
 kids.append(tube('Guard',[Q+Vector((-.09,0,0)),Q,Q+Vector((.09,0,0))],[.02,.025,.02],3,K=8))
 bl=tube('Blade',[Q,Q+Vector((0,.06,-.35)),Q+Vector((0,.11,-.65)),Q+Vector((0,.13,-.75))],[.062,.056,.044,.005],5,K=8)
 for q in bl.data.vertices:q.co.x=Q.x+(q.co.x-Q.x)*1.0;q.co.y=Q.y+.1*((q.co.z-Q.z)/-.75)*.0+ (q.co.y-(Q.y+.13*((Q.z-q.co.z)/.75)))*.3+.13*((Q.z-q.co.z)/.75)
 kids.append(bl)
 # Revizyon 3: kılıç malzemesi: namlu boyunca yeşim kakma oluk, dipte tunç namlu bileziği.
 kids.append(tube('Fuller',[Q+Vector((0,.012,-.07)),Q+Vector((0,.06,-.35)),Q+Vector((0,.1,-.58))],[.022,.021,.006],1,K=8))
 kids.append(tube('Ricasso',[Q+Vector((0,.002,-.02)),Q+Vector((0,.012,-.075))],[.07,.06],3,K=8))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'arbiter_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'arbiter_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
