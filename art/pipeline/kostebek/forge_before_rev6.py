import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Gülburun Köstebek: gövde Hunyuan hacminden; sırtta yosunlu taş kabuk ve plaka sırtları, plakalar arasında
# zümrüt kor kristaller, kabukta küçük güller, pembe uzun burun ve ucunda açmış gül gibi yıldız burun,
# yeşil kor gözler. Ön ayaklar (ArmL/ArmR) gül kırmızısı uzun pençeli kürek ayaklardır.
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
NAMES=['Fur','Stone','Void','Trim','Ember','Talons']
mats=[mat('Fur','6b5f55'),mat('Stone','8a8880'),mat('Void','101414'),mat('Trim','ec6c9a',0,.3),mat('Ember','c0ff70',0,3),mat('Talons','a3345c',0,.3)]
S=.9
FL=.62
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
pivots=[Vector(),conv((-.32,-.34,.2)),conv((.32,-.34,.2))]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(10000 if not j else 900)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  k=0
  if not j:
   shell=y>-.32 and (z<.46 or y>.3)
   if shell:k=1                        # yosunlu taş kabuk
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
# Plaka sırtları: kabuğun üstünde enine taş kabartmalar; üstten bakan oyun kamerası plakaları buradan okur.
for zk in (-.56,-.36,-.15,.06,.26,.42):
 pts=[]
 for i in range(17):
  sx=-.4+.8*i/16
  h=top(sx,zk)
  if h[0] and back(h[0])[1]>-.24 and h[1].z>.15:pts.append(h[0]+h[1]*.012)
 if len(pts)>4:tube('Ridge',pts,[.03]*len(pts),1,K=6)
# Plakalar arasında zümrüt kor kristaller (sırt hattında ve iki yanda).
for sx,sz,h,r in [(0,-.46,.2,.05),(0,-.25,.24,.055),(0,-.04,.22,.05),(0,.16,.17,.045),(-.2,-.3,.13,.035),(.2,-.3,.13,.035),(-.22,-.08,.12,.032),(.22,-.08,.12,.032),(.05,-.47,.12,.03),(-.06,-.24,.13,.032)]:
 hit=top(sx,sz)
 if hit[0]:crystal(hit[0]-hit[1]*.02,(hit[1]+Vector((0,0,.6))).normalized(),h,r)
# Kabukta küçük güller.
for sx,sz,k in [(-.27,-.46,.36),(.29,.1,.32),(-.3,.14,.28)]:
 hit=top(sx,sz)
 if hit[0]:
  nrm=(hit[1]+Vector((0,0,.2))).normalized()
  blob('Cushion',hit[0],(.08*k,.08*k,.08*k),(0,0,0),1,2)
  rose(hit[0]+nrm*.04*k,nrm,k,.72)
# Burun: başın önünden öne uzanan kısa kürklü hortum, pembe uç; ucunda öne açmış gül gibi yıldız burun.
H=front(0,-.06)[0]
assert H is not None
fw=Vector((0,1,0));dn=Vector((0,0,-1))
pts=[H-fw*.07,H+fw*.05+dn*.005,H+fw*.12+dn*.02]
tube('Snout',pts,[.085,.07,.06],0,K=10)
tp=[pts[-1]-fw*.01,H+fw*.17+dn*.035,H+fw*.2+dn*.05]
tube('SnoutTip',tp,[.06,.055,.05],3,K=10)
tip=tp[-1];ax=(Vector((0,1,-.25))).normalized()
blob('NoseRing',tip,(.12,.12,.12),(0,0,0),3,2)   # Revizyon 1: burun gülü %35 büyük
rose(tip+ax*.01,ax,1.0,1.1)
# Revizyon 2: burun gülüne kalın, çanaklı, dışa kıvrık dış taç yaprakları (hacim).
for q in range(8):
 petal(tip+ax*.01,ax,2*math.pi*q/8+.4,.1,.26,.17,1.4,.04,.07,3,th=.03)
for q in range(6):
 petal(tip+ax*.01,ax,2*math.pi*q/6,.07,.22,.15,.95,.035,.05,3,th=.028)
# Gözler: başın iki yanında küçük yeşil kor.
for s in (-1,1):
 hit=front(s*.13,.06)
 if hit[0]:blob('Eye',hit[0]+hit[1]*.004,(.028,.022,.02),(0,0,s*.4),4,2)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Ön ayaklar: gövdenin içinden inen kalın ön kol, yere basan kürek ayak ve öne kıvrılan dört uzun pençe.
# Oyunda kollar boştayken x=.25, z=±.25 (YXZ) döner; ayaklar bu duruşta yere basacak biçimde ters döndürülür.
for side,arm in ((-1,armL),(1,armR)):
 P=arm.location.copy()
 W=conv((side*.33,-.5,.22));C=conv((side*.34,-.585,.29))
 kids=[tube('Forearm',[P+Vector((0,-.02,.08)),W,C+Vector((0,-.02,.02))],[.1,.095,.085],0,K=10),
       blob('Paw',C+Vector((0,.03,0)),(.15,.13,.05),(0,0,0),0,2)]
 for i,o in enumerate((-.09,-.03,.03,.09)):
  b=C+Vector((o,.12,.0))
  L=.22-.03*abs(o)/.09
  cl=[b,b+Vector((o*.25,L*.45,.025)),b+Vector((o*.4,L*.85,.0)),b+Vector((o*.45,L,-.04))]
  kids.append(tube('Claw',cl,[.032,.026,.016,.005],5,K=6))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 R=Matrix.Rotation(.25,3,'X')@Matrix.Rotation(.25*side,3,Vector((0,-1,0)))
 for v in arm.data.vertices:v.co=R.transposed()@v.co
 fix(arm)
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'mole_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'mole_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
