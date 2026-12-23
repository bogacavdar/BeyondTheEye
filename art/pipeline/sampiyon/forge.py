import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
# Mars Şampiyonu: hacimlerden gövde ve kollar; elle kurulan koç boynuzları, kor gözler, göğüs çekirdeği,
# sol kolda obsidyen kalkan (Shield) ve sağ yumrukta çift ağızlı balta (Axe).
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
def mat(name,hexcolor,metal=.18,glow=0):
 m=bpy.data.materials.new(name)
 m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 color=tuple((i/255)**2.2 for i in bytes.fromhex(hexcolor))+(1,)
 b.inputs['Base Color'].default_value=color
 b.inputs['Metallic'].default_value=metal
 b.inputs['Roughness'].default_value=.5
 if glow:
  b.inputs['Emission Color'].default_value=color
  b.inputs['Emission Strength'].default_value=glow
 return m
NAMES=['Plate','Bone','Horn','Trim','Ember','Talons']
mats=[mat('Plate','17141b',.3),mat('Bone','c4b096',.1),mat('Horn','291c24',.42),mat('Trim','6b2a17',.5,.6),mat('Ember','ff5209',0,3),mat('Talons','d54212',.25,.8)]
S=1.3
FL=.92
def conv(v):
 x,y,z=v
 return Vector((x*S,z*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
def own(obj,parent,local):
 # Çocuk nesne ebeveynin yerel uzayında durur; glTF düğüm konumu buradan gelir.
 obj.parent=parent;obj.matrix_parent_inverse.identity();obj.location=local
SH=.55
pivots=[Vector(),conv((-SH,.12,0)),conv((SH,.12,0))]
parts=[]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 pts=[conv(v) for v in data['v']]
 obj=mesh(name,[p-pivot for p in pts],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(12000 if not j else 2600)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  ax=abs(x)
  k=0
  if j:
   if -.2<y<-.13:k=3              # bilek manşeti
   if y<-.43 and z>.12:k=5        # yumruk eklemleri
  else:
   if z>.06 and (x/.27)**2+((y-.63)/.21)**2<1:k=1   # koç kafatası yüzü (oval)
   if -.13<y<-.04:k=3             # kemer
   if ax>.4 and .04<y<.11:k=3     # omuzluk alt kenarı
   if -.63<y<-.57 and z>.08:k=3   # diz kenarı
   if y<-.86 and z>.12:k=5        # ayak pençeleri
  p.material_index=k
  p.use_smooth=True
 parts.append(obj)
torso,armL,armR=parts
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(torso,dg)
def front(sx,sy):
 hit=bvh.ray_cast(Vector((sx*S,3,(sy+FL)*S)),Vector((0,-1,0)))
 return hit[0],hit[1]
def blob(name,loc,size,rot,idx,sub=3):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
 a=bpy.context.object;a.name=name;a.scale=size;a.rotation_euler=rot;a.data.materials.append(mats[idx])
 for p in a.data.polygons:p.use_smooth=True
 return a
def ring(name,loc,major,minor,rot,idx):
 bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=40,minor_segments=8,location=loc,rotation=rot)
 a=bpy.context.object;a.name=name;a.data.materials.append(mats[idx])
 for p in a.data.polygons:p.use_smooth=True
 return a
def tube(name,pts,radii,idx,K=10):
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
# --- Boynuzlar: başın tepesinden yana ve arkaya kıvrılan kalın sarmal, kemik kaide üstünde.
def horn(s):
 N=60
 # Kök başın tepesinde; boynuz önce yana ve arkaya, sonra aşağı ve öne döner. Alt kıvrım omuzluğun üstünde kalır.
 rt=conv((s*.22,.84,-.06));R0=.27
 c=rt-Vector((0,0,R0))
 d=Vector((s*math.sin(.95),-math.cos(.95),0))
 def at(t):
  th=t*1.62*math.pi;R=R0*(1-.42*t)
  return c+Vector((s*.65*t,.06*t,.04*t))+d*(R*math.sin(th))+Vector((0,0,R*math.cos(th)))
 pts=[at(i/N) for i in range(N+1)]
 tube('Horn',pts,[(.115*(1-.78*t)+.02)*(1+.1*max(0,math.sin(t*90))) for t in [i/N for i in range(N+1)]],2)
 return rt
for s in [-1,1]:
 rt=horn(s)
 blob('HornBase',rt+Vector((-s*.06,0,-.05)),(.13,.13,.1),(0,s*.5,0),1)
 # Göz: kafatası yüzündeki çukurda kor.
 e,nrm=front(s*.1,.71)
 if e:
  blob('Socket',e-Vector((0,.01,0)),(.07,.035,.045),(0,0,-s*.25),2,2)
  blob('Eye',e+Vector((0,.012,0)),(.05,.025,.028),(0,0,-s*.25),4,2)
# Göğüs çekirdeği ve kemer tokası: oyun kamerasından gövdenin ortası okunur.
c,nrm=front(0,.24)
core=blob('Core',c+Vector((0,.02,0)),(.1,.05,.13),(0,0,0),4)
ring('CoreRing',c+Vector((0,.015,0)),.13,.025,(math.pi/2,0,0),5)
for s in [-1,1]:
 q,_=front(s*.16,.3)
 if q:tube('Seam',[q+Vector((0,.012,0)),q+Vector((s*.12,.0,.1))+Vector((0,.0,0)),q+Vector((s*.24,-.03,.14))],[.018,.015,.01],4,K=6)
b,nrm=front(0,-.085)
blob('Buckle',b+Vector((0,.015,0)),(.08,.04,.06),(0,0,0),4)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
def fist(arm):
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 low=vs[vs[:,2]<vs[:,2].min()+.22]
 return Vector(low.mean(0))
def gather(name,base,others):
 bpy.ops.object.select_all(action='DESELECT')
 for o in others:o.select_set(True)
 base.select_set(True)
 bpy.context.view_layer.objects.active=base
 bpy.ops.object.join()
 base.name=name
 return base
# --- Kalkan: sol yumruğun önünde, yuvarlak obsidyen; kor halka ve göbek. Düğüm kolun yerelinde Y=+0.3 (Godot z=-0.3).
F=fist(armL)
node=Vector((F.x-armL.location.x,.3,F.z+.12-armL.location.z))
place=armL.location+node
disk=mesh('ShieldDisk',[],[]);bm=bmesh.new()
R,Kc=.5,40
rings=[]
for i,r in enumerate([0,.18,.34,.46,.5]):
 dome=.07*(1-(r/R)**2)
 rings.append([bm.verts.new((r*math.cos(2*math.pi*k/Kc),.26+dome,r*math.sin(2*math.pi*k/Kc))) for k in range(Kc)])
back_ring=[bm.verts.new((R*math.cos(2*math.pi*k/Kc),.19,R*math.sin(2*math.pi*k/Kc))) for k in range(Kc)]
centre=bm.verts.new((0,.19,0))
for i in range(1,len(rings)):
 for k in range(Kc):bm.faces.new((rings[i-1][k],rings[i-1][(k+1)%Kc],rings[i][(k+1)%Kc],rings[i][k]) if i>1 else (rings[0][0],rings[i][(k+1)%Kc],rings[i][k]))
for k in range(Kc):
 bm.faces.new((rings[-1][k],rings[-1][(k+1)%Kc],back_ring[(k+1)%Kc],back_ring[k]))
 bm.faces.new((back_ring[k],back_ring[(k+1)%Kc],centre))
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
bm.to_mesh(disk.data);bm.free()
fix(disk);allmats(disk)
for p in disk.data.polygons:p.use_smooth=True;p.material_index=0
disk.location=place
rim=ring('Rim',place+Vector((0,.23,0)),.5,.04,(math.pi/2,0,0),5)
inner=ring('Inner',place+Vector((0,.3,0)),.36,.016,(math.pi/2,0,0),4)
boss=blob('Boss',place+Vector((0,.33,0)),(.11,.07,.11),(0,0,0),4)
spikes=[]
for a in range(6):
 t=a*math.pi/3+math.pi/6
 dirv=Vector((math.cos(t),0,math.sin(t)))
 spikes.append(tube('Stud',[place+Vector((0,.31,0))+dirv*.2,place+Vector((0,.31,0))+dirv*.29],[.03,.012],5,K=6))
shield=gather('Shield',disk,[rim,inner,boss]+spikes)
own(shield,armL,node)
# --- Balta: sağ yumruktan öne uzanan sap, ucunda çift ağızlı obsidyen baş; ağızlar kor çizgili.
F=fist(armR)
node=Vector((F.x-armR.location.x,0,F.z-armR.location.z))
place=armR.location+node
# Sap öne ve yukarı eğik tutulur; baş gövdenin yanında, siluette okunur.
fw=Vector((.45,.6,.66)).normalized()
upv=(Vector((0,0,1))-fw*fw.z).normalized()
sd=fw.cross(upv)
handle=tube('Handle',[place-fw*.3,place+fw*.45,place+fw*1.18],[.04,.038,.036],2,K=8)
handle.data.materials.clear();allmats(handle)
for p in handle.data.polygons:p.material_index=2
def P(a,b,o=0):return tip+fw*a+upv*b+sd*o
heads=[]
tip=place+fw*1.0
for up in (1,-1):
 o=[(-.06,.05),(-.1,.17),(-.25,.3)]+[(.25*u,.43-.07*u*u) for u in np.linspace(-1,1,11)]+[(.25,.3),(.1,.17),(.06,.05)]
 o=[(a*1.2,b*up*1.2) for a,b in o]
 if up<0:o=o[::-1]
 n=len(o)
 v=[P(a,b,sx*.035) for sx in (-1,1) for a,b in o]
 fs=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
 bit=mesh('Bit',v,fs);fix(bit);bit.data.materials.append(mats[0])
 heads.append(bit)
 heads.append(tube('Edge',[P(.3*u*1.02,(.516-.084*u*u+.012)*up) for u in np.linspace(-1,1,15)],[.022]*15,4,K=6))
 heads.append(tube('Edge',[P(.3*u*.8,(.4-.06*u*u)*up) for u in np.linspace(-1,1,11)],[.01]*11,5,K=6))
heads.append(blob('Collar',tip,(.07,.09,.09),(0,0,0),5,2))
heads.append(blob('Pommel',place-fw*.32,(.05,.06,.05),(0,0,0),4,2))
axe=gather('Axe',handle,heads)
for v in axe.data.vertices:v.co-=place
own(axe,armR,node)
for ob in (shield,axe):
 for p in ob.data.polygons:p.use_smooth=True
 fix(ob)
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'champ_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'champ_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,ob.parent.name if ob.parent else '-',len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions],[m.name for m in ob.data.materials])
