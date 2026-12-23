import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Tohum Ekici (Başak atılganı): küçük porselen peri. Pürüzsüz porselen baş ve gövde, nane yeşili yaprak tunik ve
# yaprak etek, altın kenar; altın çizmeler. Sırtta dört ince yaprak kanat (fildişi-nane, altın damarlar hafif ışır).
# Başta iki ince altın anten, uçlarında tohum. Gözler m_eye. İnce porselen kollar ArmL/ArmR, tohum avuçlu eller m_claw.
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
S=.82
FL=.94
ZC=.12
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
mod(torso,'SMOOTH',factor=.6,iterations=8)
mod(torso,'REMESH',mode='VOXEL',voxel_size=.011)
mod(torso,'SMOOTH',factor=.7,iterations=8)   # porselen pürüzsüz, ince bacaklar erimesin
mod(torso,'DECIMATE',ratio=min(1,10000/max(1,len(torso.data.polygons))))
fix(torso)
allmats(torso)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 k=1                                                     # porselen
 if -.34<y<.34:k=2                                       # nane yaprak tunik ve etek
 if .3<y<.36:k=3                                         # altın yaka
 if y<-.78:k=3                                           # altın çizmeler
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
# Gözler: porselen yüzde iki badem nane ışığı.
FE=[]
for sd in (-1,1):
 hit=front(sd*.09,.6)
 assert hit[0] is not None,sd
 blob('Eye',hit[0]+Vector((0,-.004,0)),(.035,.012,.018),(0,0,-sd*.3),4,2)
 FE.append(tuple(hit[0]))
np.save(root/'face.npy',np.array(FE))
# Antenler: alından geriye kıvrılan ince altın saplar, uçlarında altın tohum.
for sd in (-1,1):
 hit=top(sd*.08,.15)
 assert hit[0] is not None
 B=hit[0]-Vector((0,0,.02))
 pts=[B+Vector((sd*.06*t,-.08*t*t,.22*t)) for t in (0,.3,.6,1)]
 tube('Antenna',pts,[.012,.01,.008,.006],3,K=6)
 blob('Seed',pts[-1],(.025,.025,.04),(0,0,0),3,2)
# Kanatlar: sırttan yukarı ve yana açılan dört ince yaprak kanat; kökleri sırta gömülü, kalınlık ince.
def wing(B,D,Wd,L,Wm):
 D=D.normalized();Wd=(Wd-D*Wd.dot(D)).normalized()
 NU,NV=7,9;vv=[]
 for b in range(NV):
  t=b/(NV-1);w=Wm*math.sin(math.pi*min(.12+t*.88,1))**.8
  for a in range(NU):
   u=a/(NU-1)*2-1
   vv.append(B+D*(L*t)+Wd*(w*u)+D.cross(Wd)*(.03*(1-u*u)*math.sin(math.pi*t)))
 fs=[(b*NU+a,b*NU+a+1,(b+1)*NU+a+1,(b+1)*NU+a) for b in range(NV-1) for a in range(NU-1)]
 h=mesh('Wing',vv,fs);mod(h,'SOLIDIFY',thickness=.014,offset=0);fix(h);h.data.materials.append(mats[0])
 for p in h.data.polygons:p.use_smooth=True
 return h
Bk=conv((0,.22,.0))
for sd in (-1,1):   # Revizyon 1 (Astra): kanatlar %25 büyük
 wing(Bk+Vector((sd*.04,0,.06)),Vector((sd*.75,-.35,.6)),Vector((0,0,1)),1.25,.34)
 wing(Bk+Vector((sd*.04,0,-.02)),Vector((sd*.8,-.3,-.25)),Vector((0,0,1)),.8,.24)
# Tohum kesesi: sol kalçada altın kese.
hit=front(-.2,-.1)
if hit[0] is not None:blob('Pouch',hit[0]+Vector((-.03,-.03,0)),(.07,.06,.08),(0,0,0),3,2)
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
# Revizyon 5 (Astra): göğüste altın köklerle sarılmış, ışık saçan büyük tohum.
hit=front(0,.1);assert hit[0] is not None
C=hit[0]+Vector((0,.11,.0))
def sr(q):return .215*math.sin(math.pi*min(1,max(0,q))**.8)**.75+.004
zs=[i/12 for i in range(13)]
tube('ChestSeed',[C+Vector((0,0,-.25+.56*q)) for q in zs],[sr(q) for q in zs],4,K=20)
for j in range(8):
 a0=2*math.pi*j/8+.2;w_=1.15 if j%2 else -.75;P_=[];R_=[]
 for i in range(15):
  q=.02+.9*i/14;a=a0+w_*q;r=sr(q)*1.06+.012
  P_.append(C+Vector((r*math.cos(a),r*math.sin(a),-.25+.56*q)));R_.append(.03-.012*q)
 tube('Root',P_,R_,3,K=7)
 e_=P_[0];o_=Vector((math.cos(a0),math.sin(a0)*.6+.25,0))
 tube('RootTip',[e_+Vector((0,0,.02)),e_+o_*.07-Vector((0,0,.06)),e_+o_*.12-Vector((0,0,.15)),e_+o_*.21-Vector((0,0,.2+.05*(j%3)))],[.03,.024,.015,.003],3,K=6)
for sd in (-1,1):
 for z0,x1,z1 in ((.22,.25,.2),(.02,.27,.02),(-.12,.2,-.16)):
  tube('RootArm',[C+Vector((sd*.1,.02,z0)),C+Vector((sd*.22,-.03,(z0+z1)/2+.04)),C+Vector((sd*x1,-.16,z1)),C+Vector((sd*(x1-.03),-.3,z1+.03))],[.03,.027,.02,.008],3,K=7)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: omuzdan inen ince porselen kollar, altın bilezik; avucunda ışıyan tohum tutan eller m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.3,.24,.16))
 E=conv((sd*.42,0,.2));M=conv((sd*.47,-.22,.26))
 kids=[blob('Shoulder',Pv,(.055,.055,.055),(0,0,0),1,2),tube('Arm',[Pv,E,M],[.045,.038,.032],1,K=10)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.036,minor_radius=.009,location=M+Vector((0,0,.02)))
 t=bpy.context.object;t.data.materials.append(mats[3]);kids.append(t)
 Pc=M-Vector((0,0,.05))
 kids.append(blob('Palm',Pc,(.04,.035,.05),(0,0,0),5,3))
 if sd<0:   # Revizyon 1 (Astra): sol avuçta ışıyan tohum (m_eye ışığı)
  kids.append(blob('GlowSeed',Pc+Vector((0,.09,-.02)),(.085,.085,.095),(0,0,0),4,3))
  for q in range(6):
   a=q*math.pi/3
   kids.append(tube('Ray',[Pc+Vector((0,.09,-.02))+Vector((math.cos(a),0,math.sin(a)))*.09,Pc+Vector((0,.09,-.02))+Vector((math.cos(a),0,math.sin(a)))*.16],[.014,.002],4,K=5))
 for xo in (-.018,0,.018):
  pts=[Pc+Vector((xo,.0,-.03))]
  for i in range(1,5):
   tt=i/4;pts.append(Pc+Vector((xo,.03*tt,-.03-.06*tt)))
  kids.append(tube('Finger',pts,[.011-.005*i/4 for i in range(5)],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'sower_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'sower_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
