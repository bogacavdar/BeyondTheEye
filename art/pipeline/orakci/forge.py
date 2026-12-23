import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Orakçı (Başak gölgesi): fildişi ön paneli altın başak filigranlı, nane yeşili kapüşonlu cüppe; altın etek ve kenar
# şeritleri. Kapüşonun içinde pürüzsüz porselen maske, iki ince göz yarığı m_eye. Uzun nane yenler, porselen eller;
# sağ elde uzun saplı, kavisli orak: ağız m_claw (biçme hazırlanırken uyarı rengine geçer), sol el de m_claw.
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
S=1.05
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
 k=2                                                     # nane yeşili cüppe ve kapüşon
 if abs(x)<.2 and z>.02 and y<.42:k=0                    # fildişi ön panel
 if .2<=abs(x)<.25 and z>.02 and y<.42:k=3               # panel kenarında altın şerit
 if y<-.86:k=3                                           # altın etek şeridi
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
# Porselen maske: kapüşonun içinde öne bakan pürüzsüz yüz, iki ince yatık göz yarığı m_eye; alında altın başak.
hit=front(0,.62)
assert hit[0] is not None
F=hit[0]
print('hood front',back(F))
Mk=conv((0,.6,back(F)[2]))
blob('Mask',Mk,(.13,.07,.17),(0,0,0),1,3)
for sd in (-1,1):
 blob('Eye',Mk+Vector((sd*.05,.062,.035)),(.04,.014,.011),(0,0,sd*.25),4,2)
# Revizyon 4 (Astra): cüppede kurumuş başak katmanları: omuz pelerini, bel ve etek sırası; başaklar dışa ve aşağı taşar.
def ear(B_,d,L_,r_):
 d=d.normalized();n_=11;pts=[];rr=[]
 for i in range(n_):
  t=i/(n_-1);pts.append(B_+d*(L_*t)+Vector((0,0,-.1*L_*t*t)));rr.append(r_*(.3 if t<.3 else (1.0 if i%2 else .62)*(1-.75*max(0,t-.55)/.45)))
 tube('Ear',pts,rr,3,K=6)
 sd_=d.cross(Vector((0,0,1)));sd_=sd_.normalized() if sd_.length>.05 else Vector((1,0,0))
 for o,t in ((-1,.5),(1,.62),(0,.9),(-1,.8),(1,.85)):
  q=B_+d*(L_*t)+Vector((0,0,-.1*L_*t*t));tube('Awn',[q,q+(d+sd_*o*.45).normalized()*L_*.28,q+(d+sd_*o*.6).normalized()*L_*.5],[.013,.01,.002],3,K=4)
def skin(a,z):
 d=Vector((math.sin(a),math.cos(a),0));h=bvh.ray_cast(d*3+Vector((0,0,z)),-d);return h[0]
for y_,n_,L_,r_,out,off in ((.3,13,.36,.06,.75,0),(.16,14,.34,.056,.5,.5),(-.2,15,.4,.06,.45,0),(-.42,16,.34,.06,.5,.5),(-.62,18,.2,.05,.7,0)):
 z=conv((0,y_,0)).z;ring=[]
 for q in range(n_):
  a=2*math.pi*(q+off)/n_;a=(a+math.pi)%(2*math.pi)-math.pi;p_=skin(a,z)
  if p_ is None:continue
  ring.append((a,p_))
  if abs(a)<.42:continue                                  # fildişi ön panel açık kalır
  ear(p_-Vector((math.sin(a),math.cos(a),0))*.02,Vector((math.sin(a)*out,math.cos(a)*out,-1)),L_,r_)
 for (a0,p0),(a1,p1) in zip(ring,ring[1:]+ring[:1]):
  if abs(a0)<.42 and abs(a1)<.42:continue
  mid=skin((a0+a1)/2 if abs(a1-a0)<2 else math.pi,z) or p0.lerp(p1,.5);tube('Twine',[p0,mid,p1],[.022]*3,3,K=6)
tube('Brow',[Mk+Vector((-.07,.045,.085)),Mk+Vector((0,.055,.1)),Mk+Vector((.07,.045,.085))],[.008,.01,.008],3,K=6)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: omuzdan sarkan uzun nane yenler, ağızlarında altın şerit; yenden çıkan ince porselen eller m_claw.
# Sağ elde dikine tutulan uzun saplı orak; kavisli ağız m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.3,.38,0))
 E=conv((sd*.4,.12,.06));M=conv((sd*.42,-.14,.12))
 kids=[blob('Shoulder',Pv,(.12,.12,.11),(0,0,0),2,2),
       tube('Sleeve',[Pv,E,M],[.09,.11,.15],2,K=14)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.15,minor_radius=.022,location=M,rotation=(0,0,0))
 t=bpy.context.object;t.data.materials.append(mats[3]);kids.append(t)
 W=M+Vector((0,0,.06))
 Pc=M-Vector((0,0,.1))
 kids+=[tube('Wrist',[W,M,Pc],[.04,.04,.045],5),blob('Palm',Pc,(.045,.06,.07),(0,0,0),5,3)]
 for xo in (-.025,-.008,.008,.025):
  pts=[Pc+Vector((xo,.0,-.04))]
  for i in range(1,6):
   tt=i/5;pts.append(Pc+Vector((xo*(1+.3*tt),.05*tt*tt,-.04-.12*tt)))
  kids.append(tube('Finger',pts,[.016-.007*i/5 for i in range(6)],5,K=6))
 if sd>0:
  G=Pc+Vector((0,.03,-.02))
  kids.append(tube('Haft',[G+Vector((0,0,-.35)),G,G+Vector((0,.02,.55)),G+Vector((0,.03,.75))],[.025,.025,.022,.02],3,K=8))
  T=G+Vector((0,.03,.75))
  # Revizyon 4 (Astra): dev hilal orak: sapın tepesinden yukarı çıkıp dışa ve aşağı dönen, ortası geniş iki ucu sivri hilal.
  R_=.46;a0=math.radians(200);a1=math.radians(-42);Cc=T-Vector((math.cos(a0)*R_,0,math.sin(a0)*R_));NB_=25
  v=[];spine=[]
  for i in range(NB_):
   t=i/(NB_-1);a=a0+(a1-a0)*t;d=Vector((math.cos(a),0,math.sin(a)));w=.205*math.sin(math.pi*min(1,.1+.9*t))**.75+.002;th=.032*(w/.2)+.002
   o_=Cc+d*R_;v+=[o_,o_-d*w*.35+Vector((0,th,0)),o_-d*w,o_-d*w*.35-Vector((0,th,0))];spine.append(o_)
  f=[(i*4+k_,i*4+(k_+1)%4,i*4+4+(k_+1)%4,i*4+4+k_) for i in range(NB_-1) for k_ in range(4)]+[(3,2,1,0),tuple(range(NB_*4-4,NB_*4))]
  kids.append(faceted('Blade',v,f,5))
  kids.append(tube('Spine',spine[:18],[.034*(1-.6*i/17) for i in range(18)],3,K=8))
  kids.append(blob('Socket',T,(.055,.055,.07),(0,0,0),3,3))
  for k_ in (-.05,-.12):kids.append(hoop(T+Vector((0,0,k_)),Vector((0,0,1)),.035,.013,1))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'reaper_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'reaper_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
