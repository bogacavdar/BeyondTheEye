import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Gültaç Golemi: gövde ve kollar Hunyuan hacminden; yosunlu taş kütle, öne ve yana kıvrılan taş boğa boynuzları,
# boynuz köklerinde gül çelengi, göğüste taş yuvada zümrüt kor kalp, omuzlarda kristaller, yeşil kor gözler,
# kol uçlarında kristal boğumlu kaya yumruklar ve önkolda güller.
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
NAMES=['Earth','Stone','Void','Trim','Ember','Talons']
mats=[mat('Earth','6e665c'),mat('Stone','8a8880'),mat('Void','101414'),mat('Trim','ec6c9a',0,.3),mat('Ember','c0ff70',0,3),mat('Talons','a3345c',0,.3)]
S=1.3
FL=.78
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
pivots=[Vector(),conv((-.6,.34,.2)),conv((.6,.34,.2))]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(11000 if not j else 2400)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  k=1
  if not j and y<-.42:k=0               # toprak rengi bacak altları
  if not j and z>.5 and y>.4 and abs(x)<.3 and abs(x)>.04 and abs(y-.64)<.06:k=2   # göz çukurları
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
# Boğa boynuzları: başın iki yanından yana, sonra yukarı ve öne kıvrılan kalın taş boynuzlar.
for s in (-1,1):
 r=conv((s*.26,.8,.48))
 pts=[r-Vector((s*.06,0,0))]+[r+Vector((s*(.08+.62*t-.12*t**3),-.05*t+.2*t**2.5,.06*t+.62*t**2.2)) for t in [i/12 for i in range(1,13)]]
 tube('Horn',pts,[.15*(1-.9*t)+.012 for t in [i/12 for i in range(13)]],0,K=10)
 blob('HornRoot',r,(.13,.12,.11),(0,0,0),0,2)
 # Boynuz kökünde gül çelengi.
 for q in range(6):
  a=q/6*2*math.pi
  d=Vector((0,math.cos(a),math.sin(a)))
  rose(r+Vector((s*.1,0,0))+d*.13,(d+Vector((s*.4,0,0))).normalized(),.3,.8)
# Göğüs: taş yuvada zümrüt kor kalp (iki uçlu altıgen kristal ve çevresinde küçük kristaller).
hit=front(0,.2)
assert hit[0] is not None
C=hit[0]+Vector((0,-.04,0))
bpy.ops.mesh.primitive_torus_add(major_radius=.2,minor_radius=.055,location=C+Vector((0,.04,0)),rotation=(math.pi/2,0,0))
ring=bpy.context.object;ring.data.materials.append(mats[5])   # gül kırmızısı halka: hazırlıkta uyarı rengine geçer
blob('Socket',C,(.2,.08,.22),(0,0,0),2,2)
# Revizyon 4 (Astra): göğüste köklerle çevrili parlayan çekirdek: iri kor küre, üstüne kavrayan ve gövdeye yayılan kalın kökler.
blob('CoreBall',C+Vector((0,.17,0)),(.27,.25,.28),(0,0,0),4,4)
rs=np.random.default_rng(8)
for q in range(11):
 a=2*math.pi*q/11+rs.uniform(-.12,.12);L_=rs.uniform(.62,.9);w_=rs.uniform(-.35,.35)
 pts=[C+Vector((math.cos(a)*.13,.41,math.sin(a)*.14)),C+Vector((math.cos(a)*.27,.27,math.sin(a)*.28))]
 last=pts[-1].y
 for t in (.3,.42,.55,.68,.82,1.0):
  aa=a+w_*(t-.3)+.12*math.sin(t*11+q);x_=C.x+math.cos(aa)*L_*t;z_=C.z+math.sin(aa)*L_*t*1.05
  hh=cast((x_,3,z_),(0,-1,0));last=hh[0].y+.04 if hh[0] else last-.06
  pts.append(Vector((x_,last,z_)))
 tube('Root',pts,[.022,.06,.085,.085,.075,.06,.042,.01],0,K=7)
 b_=pts[4];a2=a+(.6 if q%2 else -.6);tube('Rootlet',[b_,b_+Vector((math.cos(a2)*.1,.01,math.sin(a2)*.1)),b_+Vector((math.cos(a2)*.2,-.03,math.sin(a2)*.2))],[.05,.036,.005],0,K=6)
for a in range(0):
 th=a/5*2*math.pi+.3
 crystal(C+Vector((math.cos(th)*.1,0,math.sin(th)*.12)),Vector((math.cos(th)*.6,1,math.sin(th)*.6)).normalized(),.14,.045)
# Omuzlarda kristaller (üstten bakan kameradan görünür).
for sx,sz,h,r in [(0,-.15,.2,.05)]:
 hit=top(sx,sz)
 if hit[0]:crystal(hit[0]-hit[1]*.02,(hit[1]+Vector((sx*.8,0,.6))).normalized(),h,r)
# Revizyon 4 (Astra): omuzlarda iri kristal güller: üç kat sivri fasetli kristal yaprak, ortada yeşil kor tomurcuk.
def gem_petal(C,ax,ang,r0,l,w,tilt,th):
 e1,e2=frame(ax);rad=e1*math.cos(ang)+e2*math.sin(ang);tg=ax.cross(rad)
 d=ax*math.cos(tilt)+rad*math.sin(tilt);n=rad*math.cos(tilt)-ax*math.sin(tilt);B=C+rad*r0
 v=[B-tg*w*.35,B+tg*w*.35,B+d*l*.55+tg*w,B+d*l,B+d*l*.55-tg*w,B+d*l*.5-n*th,B+d*l*.45+n*th*1.2]
 f=[(0,1,5),(1,2,5),(2,3,5),(3,4,5),(4,0,5),(1,0,6),(2,1,6),(3,2,6),(4,3,6),(0,4,6)]
 return faceted('GemPetal',v,f,3)
for s in (-1,1):
 hit=top(s*.39,.02);assert hit[0] is not None
 ax=Vector((s*.35,.28,1)).normalized();C_=hit[0]-ax*.03
 for cnt,r0,l,w,tl,o in ((8,.1,.4,.15,1.2,0),(7,.08,.37,.135,.85,.4),(5,.05,.31,.1,.42,.2)):
  for q in range(cnt):gem_petal(C_,ax,2*math.pi*q/cnt+o,r0,l,w,tl,.035)
 crystal(C_+ax*.06,ax,.27,.075)
 for q in range(4):
  e1,e2=frame(ax);a=q*math.pi/2+.4;crystal(C_+(e1*math.cos(a)+e2*math.sin(a))*.06,(ax+(e1*math.cos(a)+e2*math.sin(a))*.35).normalized(),.17,.04)
# Gözler: kaş altında yeşil kor.
for s in (-1,1):
 hit=front(s*.12,.64)
 if hit[0]:
  # Revizyon 3: yüz odağı: yuvasından taşan iri yeşil kor gözler; kara göz çukuru ve gözün üstünde kalın taş kaş.
  E_=hit[0]+Vector((s*.035,.03,.0))
  blob('EyeSocket',E_-Vector((0,.015,0)),(.125,.055,.09),(0,0,-s*.25),2,2)
  blob('Eye',E_+Vector((0,.04,.005)),(.088,.045,.056),(0,0,-s*.25),4,3)
  blob('Brow',E_+Vector((s*.01,.0,.1)),(.14,.075,.035),(0,s*.3,-s*.25),1,2)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kaya yumruklar: önkolun ucunda iri yumru taş, boğumlarında zümrüt kristaller; önkolda güller.
for side,arm in ((-1,armL),(1,armR)):
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 low=vs[vs[:,2]<vs[:,2].min()+.08]
 W=Vector(low.mean(0))
 F=W+Vector((side*.02,.04,-.2))
 kids=[tube('Wrist',[W+Vector((0,0,.12)),W,F+Vector((0,0,.12))],[.17,.16,.17],1,K=10),
       blob('Fist',F,(.27,.29,.25),(0,0,0),1,2),
       blob('Knuckles',F+Vector((0,.17,.04)),(.23,.13,.17),(0,0,0),5,2)]   # boğum bandı uyarı rengine geçer
 for i,o in enumerate((-.13,-.045,.045,.13)):
  crystal(F+Vector((o,.26,.1)),Vector((o*1.5,.7,.7)).normalized(),.2,.06)
 bpy.context.view_layer.objects.active=None
 kids+=[o for o in bpy.context.scene.objects if o.name.startswith('Cone')]
 # BVHTree yerel koordinat verir: ışın kolun yerel uzayında atılır.
 hit=BVHTree.FromObject(arm,bpy.context.evaluated_depsgraph_get()).ray_cast(W+Vector((side*.4,.25,.35))-arm.location,Vector((-side,-.6,-.4)).normalized())
 if hit[0]:
  rose(hit[0]+arm.location,hit[1],.36,.8)
  kids+=[o for o in bpy.context.scene.objects if o.name.startswith(('Bud','Petal'))]
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 fix(arm)
# Eski modelin genişliğine yakın olsun: tüm figür K oranında küçültülür (yaklaşık 1,7 genişlik).
K=1.7/torso.dimensions.x
for ob in (torso,armL,armR):
 for v in ob.data.vertices:v.co*=K
 ob.location*=K
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'golem_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'golem_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
