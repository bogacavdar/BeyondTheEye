import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Yelkanat Habercisi: soluk mavi cüppe ve yenler hacimlerden; gümüş omuz örtüsü ve başlık, gece mavisi kuşak,
# kuşakta ışıyan buz mavisi taş, başlığın iki yanında gümüş Merkür kanatları, başlık içinde ışıyan gözler,
# gümüş eldivenli eller (m_claw) ve sağ elde ikiz yılanlı kanatlı asa; asa başındaki kanatlar ve yılan başları m_claw,
# küre m_eye (hazırlıkta uyarı rengine geçer).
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
mats=[mat('Robe','22306a'),mat('Silver','c8d0de',.6),mat('Void','141828'),mat('Trim','eef4ff',.3,.1),mat('Ember','bfe6ff',0,3),mat('Talons','9fb6d8',.6,.3)]
S=1.25
FL=.86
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
pivots=[Vector(),conv((-.38,.28,.1)),conv((.4,.28,.1))]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 if not j:drape(obj)
 mod(obj,'DECIMATE',ratio=min(1,(10000 if not j else 2200)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  k=0
  if j:
   if y>.16:k=1                        # omuz örtüsünün kola inen ucu
   if y<-.04:k=1                       # yen ağzındaki gümüş şerit
  else:
   if y>.3:k=1                         # gümüş omuz örtüsü ve başlık
   if -.02<y<.1:k=2                    # gece mavisi kuşak (koyu)
   if y<-.77:k=1                       # etek kenarındaki gümüş şerit
   if z>.2 and ((x-.16)/.1)**2+((y-.75)/.1)**2<1:k=2   # başlığın karanlık içi
  p.material_index=k
  p.use_smooth=True
 parts.append(obj)
torso,armL,armR=parts
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(torso,dg)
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
def frame(axis):
 e1=axis.cross(Vector((1,0,0)) if abs(axis.x)<.9 else Vector((0,1,0))).normalized()
 return e1,axis.cross(e1)
def petal(C,axis,ang,r0,length,width,tilt,cup,lip,idx,th=.01):
 e1,e2=frame(axis)
 rad=e1*math.cos(ang)+e2*math.sin(ang)
 tang=axis.cross(rad)
 d=axis*math.cos(tilt)+rad*math.sin(tilt)
 n=rad*math.cos(tilt)-axis*math.sin(tilt)
 NU,NV=6,6
 v=[]
 for b in range(NV):
  t=b/(NV-1)
  w=width*(.3+.7*math.sin(math.pi*min(t*.78+.12,1)))
  for a in range(NU):
   u=a/(NU-1)*2-1
   v.append(C+rad*r0+d*(length*t)+tang*(w*u)-n*(cup*(2*u*u-1))+n*(lip*t**3))
 fs=[(b*NU+a,b*NU+a+1,(b+1)*NU+a+1,(b+1)*NU+a) for b in range(NV-1) for a in range(NU-1)]
 h=mesh('Petal',v,fs)
 mod(h,'SOLIDIFY',thickness=th,offset=0)
 fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def rose(C,axis,k,deep=1.0):
 # deep<1: yapraklar daha kapalı, gül yüzeyden kabarık durur.
 blob('Bud',C+axis*.06*k,(.06*k,.06*k,.095*k),axis.to_track_quat('Z','Y').to_euler(),3)
 for i,(cnt,r0,ln,wd,tl,cp,lp) in enumerate([(4,.02,.12,.065,.22,.012,0),(5,.04,.16,.09,.5,.018,.01),(6,.06,.19,.115,.85,.02,.025),(7,.08,.2,.13,1.18,.018,.045)]):
  for q in range(cnt):
   petal(C,axis,2*math.pi*q/cnt+i*.9,r0*k,ln*k,wd*k,tl*deep,cp*k,lp*k,3)
 for q in range(5):
  petal(C-axis*.02*k,axis,2*math.pi*q/5+.3,.05*k,.2*k,.05*k,1.95,.008*k,-.02*k,0,th=.008)
def front(sx,sy):
 return bvh.ray_cast(Vector((sx*S,3,(sy+FL)*S)),Vector((0,-1,0)))
# Merkür kanatları: başlığın iki yanından geriye ve yana süpürülen, tek tek seçilen altı gümüş tüy; uçları açık renk.
for sd in (-1,1):
 r=conv((.16+sd*.16,.86,.16))
 blob('WingRoot',r,(.06,.07,.06),(0,0,0),1,2)
 for i in range(6):
  t=i/5
  L=.36-.15*t
  d=Vector((sd*(.35+.5*t),-.85+.25*t,.55-.75*t)).normalized()
  q=d.to_track_quat('Z','Y').to_euler()
  c=r+d*(L*.5)
  blob('Feather',c,(.05,.014,L*.5),q,1,2)
  blob('FeatherTip',r+d*(L*.86),(.04,.016,L*.17),q,3,2)
# Kuşak tokası: gümüş çerçeve içinde ışıyan buz mavisi taş (gövdedeki ışık vurgusu).
hit=front(.02,.04)
assert hit[0] is not None
blob('Buckle',hit[0]+Vector((0,-.01,0)),(.075,.03,.065),(0,0,0),1,2)
blob('Gem',hit[0]+Vector((0,.02,0)),(.045,.02,.04),(0,0,0),4,2)
# Gözler: başlık içinin karanlığında iki buz mavisi ışık.
for sd in (-1,1):
 hit=front(.16+sd*.045,.74)
 if hit[0]:blob('Eye',hit[0]+Vector((0,.012,0)),(.028,.014,.018),(0,0,-sd*.2),4,2)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Eller: yen ağzından aşağı inen gümüş eldivenler (m_claw). Sağ el ikiz yılanlı asayı kavrar.
def finger(pts,r0,r1):
 n=len(pts)
 return [tube('Finger',pts,[r0+(r1-r0)*i/(n-1) for i in range(n)],5,K=6)]
for side,arm in ((-1,armL),(1,armR)):
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 low=vs[vs[:,2]<vs[:,2].min()+.05]
 W=Vector(low.mean(0))
 # Bilek yenin içinden çıkar; el kolla bağlı kalır.
 kids=[tube('Wrist',[W+Vector((0,0,.14)),W+Vector((0,0,.03)),W-Vector((0,0,.05))],[.052,.05,.044],5),blob('Palm',W-Vector((0,0,.1)),(.05,.062,.07),(0,0,0),5,2)]
 Pc=W-Vector((0,0,.1))
 if side>0:
  A=Pc+Vector((0,.075,0))
  # Oyunda kol boştayken (Godot dönüşü x=.25, z=.25, YXZ) asa dikey durur; haberci .35 yukarıda süzülür,
  # asanın ucu z=-.33'e iner ve kovalarken yere değer.
  P=armR.location.copy()
  R=Matrix.Rotation(.25,3,'X')@Matrix.Rotation(.25,3,Vector((0,-1,0)))
  Aw=P+R@(A-P)
  topz=Aw.z+(1.95-A.z)
  staff=[tube('Staff',[Vector((Aw.x,Aw.y,-.33)),Vector((Aw.x,Aw.y,Aw.z)),Vector((Aw.x,Aw.y,topz))],[.03,.028,.026],1)]
  for zz in (.05,.01,-.03,-.07):
   pts=[Pc+Vector((0,0,zz))]
   for a in range(0,301,50):
    th=math.radians(a-90);pts.append(A+Vector((math.cos(th)*.045,math.sin(th)*.045,zz)))
   kids+=finger(pts,.02,.015)
  # Asa başı: iki gümüş yılan sarmal halinde yükselir, başları (m_claw) küreye bakar; üstte kanatlar (m_claw) ve buz mavisi küre.
  top=Vector((Aw.x,Aw.y,topz))
  for ph in (0,math.pi):
   pts=[top+Vector((math.cos(ph+t*4*math.pi)*.065,math.sin(ph+t*4*math.pi)*.065,-.42+.42*t)) for t in [i/24 for i in range(25)]]
   staff.append(tube('Serpent',pts,[.022]*25,1,K=6))
   d=Vector((math.cos(ph),math.sin(ph),0))
   staff.append(blob('SerpentHead',top+d*.08+Vector((0,0,.03)),(.045,.035,.03),(0,0,ph),5,2))
  for sd in (-1,1):
   for L,dz in ((1,0),(.75,-.05)):
    pts=[top+Vector((0,0,.06))+Vector((sd*.2*t*L,-.04*t,dz*t+.14*t*t*L)) for t in [i/6 for i in range(7)]]
    staff.append(tube('StaffWing',pts,[.03*(1-.8*t)+.006 for t in [i/6 for i in range(7)]],5,K=6))
  staff+=[blob('Orb',top+Vector((0,0,.17)),(.095,.095,.095),(0,0,0),4,3),blob('Collar',top+Vector((0,0,.07)),(.055,.055,.035),(0,0,0),1,2)]
 else:
  # Sol el açık, parmaklar aşağı ve hafifçe öne kıvrılır.
  for xo in (-.035,-.012,.012,.035):
   pts=[Pc+Vector((xo,.0,-.04))]
   for i in range(1,6):
    t=i/5;pts.append(Pc+Vector((xo*(1+.3*t),.06*t*t,-.04-.13*t)))
   kids+=finger(pts,.018,.01)
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 fix(arm)
# Asa sağ kolun çocuğu olan ayrı bir düğümdür (Staff); kolla birlikte kalkar.
base=staff[0];base.data.materials.clear();allmats(base)
for p in base.data.polygons:p.material_index=1
bpy.ops.object.select_all(action='DESELECT')
for o in staff:o.select_set(True)
bpy.context.view_layer.objects.active=base
bpy.ops.object.join()
base.name='Staff'
for v in base.data.vertices:v.co=P+R.transposed()@(v.co-P)-armR.location
base.parent=armR;base.matrix_parent_inverse.identity();base.location=Vector((0,0,0))
fix(base)
for ob in (torso,armL,armR,base):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'herald_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'herald_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
