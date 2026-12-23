import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Sarmalkabuk Yengeci (Yengeç ağır): sırtında sedefli dev kabuk taşıyan keşiş yengeci. Kabuğun üstünde gümüş sarmal
# sırt (yukarıdan görünen kimlik), kabuk ağzında gümüş yuvada ışıyan ay incisi ve gözbebekleri m_eye. Turkuaz gövde ve
# bacaklar, koyu mavi bacak uçları. Omuzdan öne uzanan iki iri ezici kıskaç m_claw (saldırıda uyarı rengi).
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
NAMES=['Silver','Night','Void','Trim','Ember','Talons']
mats=[mat('Silver','2fc4c0',.3),mat('Night','1c2f6e',.2),mat('Void','101826'),mat('Trim','dfe8f0',.6),mat('Ember','e6fbff',0,3),mat('Talons','8fe0dc',.4,.3)]
S=1.15
FL=.71
ZC=.05
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S+ZC
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
# Gövde: Hunyuan hacmi. Bölgeler (Hunyuan ekseni): kabuk üstü turkuaz, kabuğun en geniş yerinde gümüş kenar,
# altta koyu mavi karın, bacak uçları koyu mavi, göz küreleri açık gümüş, göz sapları koyu.
data=np.load(root/'vol0.npz')
torso=mesh('Torso',[conv(v) for v in data['v']],data['f'].tolist())
fix(torso)
mod(torso,'SMOOTH',factor=.6,iterations=18)   # hamur gibi topaklı yüzey kalmasın
mod(torso,'DECIMATE',ratio=min(1,9000/max(1,len(torso.data.polygons))))
fix(torso)
allmats(torso)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 if y>.12:k=2                                         # sedefli kabuk
 if y<-.5:k=1                                          # bacak uçları
 p.material_index=k
 p.use_smooth=True
import bmesh
bm=bmesh.new();bm.from_mesh(torso.data);bm.faces.ensure_lookup_table()
nb=[[g.index for e in f.edges for g in e.link_faces if g is not f] for f in bm.faces]
bm.free()
ks=[p.material_index for p in torso.data.polygons]
for it in range(3):
 nk=[]
 for k,n in zip(ks,nb):
  c=np.bincount([ks[q] for q in n],minlength=6)
  nk.append(int(c.argmax()) if c.max()*2>len(n) else k)
 ks=nk
for p,k in zip(torso.data.polygons,ks):p.material_index=k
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
 blob('Bud',C+axis*.06*k,(.06*k,.06*k,.095*k),axis.to_track_quat('Z','Y').to_euler(),3)
 for i,(cnt,r0,ln,wd,tl,cp,lp) in enumerate([(4,.02,.12,.065,.22,.012,0),(5,.04,.16,.09,.5,.018,.01),(6,.06,.19,.115,.85,.02,.025),(7,.08,.2,.13,1.18,.018,.045)]):
  for q in range(cnt):
   petal(C,axis,2*math.pi*q/cnt+i*.9,r0*k,ln*k,wd*k,tl*deep,cp*k,lp*k,3)
def cast(o,d):
 return bvh.ray_cast(Vector(o),Vector(d))
def top(sx,sz):
 return cast(conv((sx,2,sz)),(0,0,-1))
def front(sx,sy):
 return cast(conv((sx,sy,2)),(0,-1,0))
def crystal(C,axis,h,r):
 # Altıgen zümrüt kristal: kökü kabuğa gömülü, ucu dışa doğru.
 q=axis.to_track_quat('Z','Y').to_euler()
 bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r,radius2=r*.35,depth=h,location=C+axis*(h*.35))
 a=bpy.context.object;a.rotation_euler=q;a.data.materials.append(mats[4])
 bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r*.35,radius2=0,depth=h*.35,location=C+axis*(h*1.02))
 b=bpy.context.object;b.rotation_euler=q;b.data.materials.append(mats[4])
def rear(sx,sy):
 return cast(conv((sx,sy,-2)),(0,1,0))
# Gözler: kabuğun ön üstünden çıkan kısa koyu mavi saplar, uçlarında iki ayrı küçük gümüş göz ve ışıyan gözbebeği.
for sx in (-1,1):
 hit=front(sx*.16,-.1)
 assert hit[0] is not None,sx
 B=hit[0]-Vector((0,.03,0))
 T=B+Vector((sx*.05,.08,.26))
 tube('Stalk',[B,B.lerp(T,.5)+Vector((0,.01,0)),T],[.035,.03,.028],1,K=8)
 blob('Eye',T+Vector((0,.01,.05)),(.065,.065,.07),(0,0,0),3,2)
 blob('Pupil',T+Vector((0,.065,.055)),(.03,.012,.035),(0,0,0),4,2)
# Sarmal deniz kabuğu (conch): gövdenin sırtına oturan, arkaya yatık eksende yukarı doğru daralarak dönen sedef helis
# tüp. Kıvrımlar üst üste biner; aralarındaki dikiş çizgisi koyu mavi (yukarıdan ve yandan okunan sarmal kimlik). Kabuk
# ağzı öne bakar; ağızda gümüş yuvada ışıyan ay incisi.
O=conv((0,-.08,-.1))
tilt=math.radians(28)
U=Vector((1,0,0));W=Vector((0,-math.sin(tilt),math.cos(tilt)));V=W.cross(U)   # Blender: ön +Y, yukarı +Z
def whorl(th):
 sc=math.exp(-.2*th)
 Rc=.4*S*sc;rw=.48*S*sc;h=1.0*S*(1-sc)
 return O+U*(Rc*math.cos(th))+V*(-Rc*math.sin(th))+W*h,rw
N_=90;TH=4.6*math.pi
pts=[];rad=[]
for i in range(N_+1):
 th=TH*i/N_;P,r=whorl(th);pts.append(P);rad.append(r)
pts.append(pts[-1]+W*.05*S);rad.append(.004)
shellobj=tube('Conch',pts,rad,2,K=20)
# Dikiş çizgisi: her kıvrımın üst kenarında, bir önceki kıvrımla birleştiği yerde koyu mavi ince şerit.
sut=[];sr=[]
for i in range(N_-6):
 th=TH*i/N_;P,r=whorl(th)
 out=(P-O-W*((P-O).dot(W)));out=out.normalized() if out.length>1e-6 else U
 sut.append(P+W*r*.5+out*r*.84);sr.append(.03*S*math.exp(-.12*th)+.008)
tube('Suture',sut,sr,1,K=8)
# Ay incisi: koyu kabuk ağzının ortasında ışıyan inci.
P0,r0=whorl(0);P1,_=whorl(.02)
tg=(P1-P0).normalized()          # ağız -tg yönüne (öne) bakar
from mathutils import Quaternion
tan=(pts[1]-pts[0]).normalized();ref=Vector((1,0,0)) if abs(tan.x)<.9 else Vector((0,0,1))
sd_=tan.cross(ref).normalized();up_=tan.cross(sd_)
qd=Vector((0,0,1)).rotation_difference(tan).to_euler()
bpy.ops.mesh.primitive_cylinder_add(radius=r0*.9,depth=.03,location=P0+tan*.03,rotation=qd)
ap=bpy.context.object;ap.name='Aperture';ap.data.materials.append(mats[1])   # kabuk ağzı koyu: açıklık gibi okunur
blob('Pearl',P0-tan*.04,(.16,.16,.16),(0,0,0),4,3)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: omuzdan sarkan, öne kıvrılan iki boğumlu turkuaz kol; gümüş eklem halkaları; ucunda iri kıskaç (m_claw):
# avuç, üstte sabit parmak, altta hareketli parmak, iç kenarlarında dişler.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.55,-.06,.42))
 E=conv((sd*.8,-.14,.6));Wr=conv((sd*.74,-.22,.82))   # kıskaç vuruşta yere girmesin
 kids=[tube('Upper',[Pv,Pv.lerp(E,.5)+Vector((sd*.03,0,.02)),E],[.13,.12,.11],0,K=10),
       tube('Fore',[E,E.lerp(Wr,.5),Wr],[.11,.12,.11],0,K=10),
       blob('Joint',E,(.12,.12,.12),(0,0,0),3,2),blob('WristRing',Wr,(.12,.12,.12),(0,0,0),3,2)]
 fw=(Wr-E).normalized()
 fw=Vector((fw.x*.4,1,.25)).normalized()            # kıskaç ucu hafif yukarı bakar
 side=Vector((sd,0,0))
 up=fw.cross(side).normalized()*-sd
 if up.z<0:up=-up
 Q=1.6                                             # ezici kıskaç: incikabuk kıskacının 1,6 katı
 Pm=Wr+fw*.14*Q
 kids.append(blob('Palm',Pm,(.13*Q,.18*Q,.12*Q),fw.to_track_quat('Y','Z').to_euler(),5,3))
 B=Pm+fw*.12*Q
 top_f=[B+(up*.05)*Q,B+(fw*.12+up*.07)*Q,B+(fw*.24+up*.04)*Q,B+(fw*.32-up*.02)*Q]
 low_f=[B-up*.06*Q,B+(fw*.1-up*.09)*Q,B+(fw*.2-up*.08)*Q,B+(fw*.27-up*.03)*Q]
 kids.append(tube('FingerTop',top_f,[.075*Q,.065*Q,.045*Q,.015],5,K=10))
 kids.append(tube('FingerLow',low_f,[.06*Q,.05*Q,.035*Q,.014],5,K=10))
 for t in (.35,.6):
  c=B+fw*(.32*t*Q)
  kids.append(tube('Tooth',[c+up*.01,c-up*.05],[.03,.008],3,K=5))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 bpy.context.view_layer.objects.active=kids[0]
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'hermit_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'hermit_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
