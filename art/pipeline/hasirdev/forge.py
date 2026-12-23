import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Hasır Dev (Başak brute): altın saman demetlerinden örülmüş iri dev. Gövde çapraz örgü dokulu altın saman, belde
# ve bileklerde nane yeşili örgü ip bantları (ip lifleri hafif ışır). Göğüste örgü halka içinde ışıyan nane ruh
# çekirdeği ve gözler m_eye. Başta geriye kıvrık iki örgü boynuz ve saman perçemleri. Kalın örgü kollar ArmL/ArmR,
# saman yumruklardan çıkan sivri saman tırnaklar m_claw.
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
S=1.3
FL=.96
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
mod(torso,'SMOOTH',factor=.6,iterations=8)
mod(torso,'REMESH',mode='VOXEL',voxel_size=.011)
mod(torso,'SMOOTH',factor=.7,iterations=10)   # saman pürüzü hamur topağı olmasın, örgü dokuda
mod(torso,'DECIMATE',ratio=min(1,10000/max(1,len(torso.data.polygons))))
fix(torso)
allmats(torso)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 k=0                                                     # altın saman örgü
 if -.62<y<-.5:k=2                                       # belde nane ip bandı
 if y<-.86:k=1                                           # koyu saman ayak tabanı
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
# Gözler ve ruh çekirdeği: yüzde iki nane ışığı; göğüste örgü halka içinde ışıyan nane küre.
for sd in (-1,1):
 hit=front(sd*.17,.4)
 assert hit[0] is not None,sd
 blob('Eye',hit[0]+Vector((0,-.01,0)),(.08,.025,.055),(0,0,-sd*.25),4,2)
 tube('Brow',[hit[0]+Vector((-sd*.09,.0,.08)),hit[0]+Vector((sd*.0,.02,.1)),hit[0]+Vector((sd*.1,.0,.06))],[.03,.04,.02],0,K=8)
hits=[front(dx,dy) for dy in (-.05,0,.05,-.1,.1) for dx in (0,.04,-.04)]
hits=[h for h in hits if h[0] is not None]
assert hits
C=max(hits,key=lambda h:h[0].y)[0]   # göğüs önünde en öndeki nokta
print('core',back(C))
blob('Core',C+Vector((0,-.04,0)),(.17,.1,.17),(0,0,0),4,3)
bpy.ops.mesh.primitive_torus_add(major_radius=.2,minor_radius=.045,location=C+Vector((0,.01,0)),rotation=(math.pi/2,0,0))
r=bpy.context.object;r.data.materials.append(mats[2])
for i in range(8):
 a=2*math.pi*i/8;d=Vector((math.cos(a),0,math.sin(a)))
 tube('Rib',[C+d*.22+Vector((0,.0,0)),C+d*.32+Vector((0,-.06,0))],[.035,.02],0,K=6)
# Revizyon 4 (Astra): hasır kimliği geometriyle: kalın saman demetleri, çapraz bağlama ipleri, dışarı taşan saman uçları.
rs=np.random.default_rng(25)
def skin(a,z,off=0):
 d=Vector((math.sin(a),math.cos(a),0));h=bvh.ray_cast(d*3+Vector((0,0,z)),-d)
 return (h[0]+d*off if h[0] is not None else None)
zT=conv((0,.2,0)).z;zB=conv((0,-.62,0)).z;zF=conv((0,.29,0)).z
def near_core(p_,m=.27):return p_.y>0 and math.hypot(p_.x-C.x,p_.z-C.z)<m
NB=30
for q in range(NB):
 a=2*math.pi*q/NB;a=(a+math.pi)%(2*math.pi)-math.pi
 top_=zF if abs(a)<.68 else zT+.12
 run=[]
 def flush(run):
  if len(run)<3:return
  n_=len(run);tube('Bundle',run,[.05+.045*abs(math.sin(math.pi*(i/(n_-1)*2.5+.15))) for i in range(n_)],0 if q%3 else 1,K=7)
 for i in range(13):
  z=top_+(zB-top_)*i/12
  p_=skin(a+.03*math.sin(i*1.3+q),z,.015)
  if p_ is None or near_core(p_):
   flush(run);run=[];continue
  run.append(p_)
 flush(run)
 # demet ucundan taşan saman telleri
 e_=skin(a,zB,.03)
 if e_ is not None:
  for t in range(4):
   d=Vector((math.sin(a+rs.uniform(-.35,.35)),math.cos(a+rs.uniform(-.35,.35)),0))
   tube('Straw',[e_,e_+d*.1+Vector((0,0,-.1)),e_+d*rs.uniform(.16,.26)+Vector((0,0,-rs.uniform(.18,.3)))],[.026,.02,.003],t%2,K=5)
# Çapraz ipler: gövdeyi iki yönde saran kalın halatlar; X kesişimleri önde ve arkada okunur.
for s_ in (-1,1):
 for o in range(5):
  pts=[]
  def rope(pts):
   if len(pts)>2:tube('Rope',pts,[.034]*len(pts),2,K=7)
  for i in range(17):
   t=i/16;a=o*2*math.pi/5+s_*t*1.5+.3;a=(a+math.pi)%(2*math.pi)-math.pi;z=zT+(zB-zT)*t
   p_=skin(a,z,.1) if not (abs(a)<.75 and z>zF) else None
   if p_ is None or near_core(p_,.34):
    rope(pts);pts=[];continue
   pts.append(p_)
  rope(pts)
# Saz çatı gibi tepeden dışa taşan demetler; yüzün üstünde kısa, yanlarda ve arkada uzun.
hT=top(0,-.02)[0]
for lay,(n_,L0,dz) in enumerate(((22,.62,0),(16,.42,.07))):
 for q in range(n_):
  a=2*math.pi*(q+.5*lay)/n_;a=(a+math.pi)%(2*math.pi)-math.pi
  d=Vector((math.sin(a),math.cos(a),0));L_=(L0*(.62 if abs(a)<.8 else 1))*rs.uniform(.9,1.15)
  pts=[]
  for t in (0.05,.35,.65,.85,1.0):
   h=bvh.ray_cast(Vector((hT.x,hT.y,0))+d*(L_*t)+Vector((0,0,4)),Vector((0,0,-1)))
   z=h[0].z+.05+dz if h[0] is not None and h[0].z>hT.z-.5 else pts[-1].z-.09
   pts.append(Vector((hT.x,hT.y,0))+d*(L_*t)+Vector((0,0,z)))
  pts.append(pts[-1]+d*.12+Vector((0,0,-.03 if abs(a)<.8 else -.12)))
  tube('Thatch',pts,[.05,.065,.06,.05,.034,.004],(q+lay)%3==0 and 1 or 0,K=6)
  for w in range(2):
   dd=Vector((math.sin(a+rs.uniform(-.3,.3)),math.cos(a+rs.uniform(-.3,.3)),0))
   tube('Straw',[pts[3],pts[3]+dd*.14,pts[3]+dd*.25+Vector((0,0,rs.uniform(-.12,.08)))],[.02,.015,.002],0,K=5)
# Örgü boynuzlar: başın yanlarından çıkıp yukarı ve geriye kıvrılan kalın saman örgüler, uçları sivri.
for sd in (-1,1):
 B=conv((sd*.42,.5,-.05))
 pts=[B+Vector((sd*(.25*t+.05*t*t),-.12*t*t,.45*t-.12*t*t)) for t in (0,.25,.5,.75,1)]
 tube('Horn',pts,[.11,.1,.08,.05,.01],0,K=10)
 bpy.ops.mesh.primitive_torus_add(major_radius=.1,minor_radius=.025,location=pts[1])
 t=bpy.context.object;t.rotation_euler=(pts[2]-pts[0]).to_track_quat('Z','Y').to_euler();t.data.materials.append(mats[2])
# Saman perçemleri: başın tepesinden çıkan sivri saman demetleri.
for i in range(11):
 a=-1+2*i/10
 B=conv((a*.36,.6,-.04+.06*math.cos(a*2)))
 L=.22+.1*math.cos(a*3)
 tube('Tuft',[B,B+Vector((a*.06,-.03,L*.6)),B+Vector((a*.12,-.07,L))],[.05,.035,.004],0,K=6)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: omuzdan sarkan kalın örgü kollar, bilekte nane ip bandı; iri saman yumruk ve öne bakan sivri saman tırnaklar m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.56,.2,.08))
 E=conv((sd*.72,-.1,.16));M=conv((sd*.76,-.36,.24))
 kids=[blob('Shoulder',Pv,(.2,.2,.2),(0,0,0),0,3),tube('Arm',[Pv,E,M],[.17,.15,.14],0,K=14)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.15,minor_radius=.035,location=M)
 t=bpy.context.object;t.data.materials.append(mats[2]);kids.append(t)
 # Revizyon 4: kolda boyuna demetler, çapraz ip ve bilekten, omuzdan taşan saman uçları.
 ax_=[Pv,Pv.lerp(E,.5),E,E.lerp(M,.5),M];rr_=[.2,.17,.155,.15,.145]
 for q in range(9):
  a=2*math.pi*q/9;o_=Vector((math.cos(a),math.sin(a),0))
  kids.append(tube('ArmBundle',[c_+o_*(r_+.01) for c_,r_ in zip(ax_,rr_)],[.05,.075,.05,.075,.045],0 if q%3 else 1,K=7))
  for c_,L_,dz in ((M,.2,.1),(Pv+Vector((0,0,.06)),.24,.12)):
   d_=(o_+Vector((sd*.25,0,0))).normalized();kids.append(tube('Straw',[c_+o_*.13,c_+d_*(.15+L_*.4)+Vector((0,0,dz*.6)),c_+d_*(.15+L_)+Vector((0,0,dz*(.2 if q%2 else 1.1)))],[.035,.026,.003],q%2,K=5))
 for s_ in (-1,1):
  pr=[]
  for i in range(15):
   t=i/14*4;j_=min(3,int(t));c_=ax_[j_].lerp(ax_[j_+1],t-j_);r_=rr_[j_]+(rr_[j_+1]-rr_[j_])*(t-j_)+.075;a=s_*i/14*2*math.pi*1.25
   pr.append(c_+Vector((math.cos(a)*r_,math.sin(a)*r_,0)))
  kids.append(tube('ArmRope',pr,[.028]*15,2,K=6))
 Pc=M-Vector((0,0,.13))
 kids.append(blob('Fist',Pc,(.19,.19,.17),(0,0,0),0,3))
 for xo in (-.1,-.035,.035,.1):
  c=Pc+Vector((xo,.12,-.06))
  kids.append(tube('Claw',[c,c+Vector((0,.08,-.02)),c+Vector((0,.13,-.08))],[.035,.025,.005],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'wicker_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'wicker_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
