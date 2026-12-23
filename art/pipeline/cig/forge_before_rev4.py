import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector,kdtree
import numpy as np
# Çığ Yuvarlağı: pullu arduvaz gövdeli, kısa bacaklı iri buz kertenkelesi; sırtında iki sıra halinde dikilen büyük saydam
# buz kristal plakalar (silüet özelliği), sırtta kar tozu, burunda m_claw uçlu kısa buz boynuz (hücum), gözler m_eye.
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
NAMES=['Wool','Plate','Horn','Bone','Ember','Talons']
mats=[mat('Wool','6e7a86'),mat('Plate','1d232b',.3),mat('Horn','a6dcef',.1),mat('Bone','e6edf2',.05),mat('Ember','7fe8ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.15
def conv(v):
 # Hunyuan (baş -x) -> Blender (ön +Y, yukarı +Z); toynak kesimi y=-.7, zemin Z=0.
 x,y,z=v
 return Vector((z*S,-x*S,(y+.7)*S+.1))
def back(c):
 return -c.y/S,(c.z-.1)/S-.7,c.x/S
def smooth_np(a):
 a=np.clip(a,0,1);return a*a*(3-2*a)
data=np.load(root/'vol0.npz')
torso=mesh('Torso',[conv(v) for v in data['v']],data['f'].tolist())
fix(torso)
mod(torso,'SMOOTH',factor=.5,iterations=8)
# Yün tutamları: gövde yüzeyine yuvarlak kıvırcık kabartılar; baş, alt bacaklar ve karın düz kalır.
me=torso.data;me.update()
n=len(me.vertices)
co=np.array([v.co[:] for v in me.vertices]);nor=np.array([v.normal[:] for v in me.vertices])
hx=np.array([back(Vector(c)) for c in co])
wool=(hx[:,1]>-.38)
rng=np.random.default_rng(3107)
cand=np.flatnonzero(wool)
centers=co[rng.choice(cand,min(1100,len(cand)),replace=False)]
kd=kdtree.KDTree(len(centers))
for i,c in enumerate(centers):kd.insert(c,i)
kd.balance()
bump=np.zeros(n)
for i in np.flatnonzero(wool):
 for (c,idx,d) in kd.find_range(co[i],.07):
  bump[i]+=math.exp(-(d/.034)**2)
fade=smooth_np((hx[:,1]+.38)/.1)
co+=nor*(np.minimum(bump,1.2)*.0*fade)[:,None]          # pullar dokuda
for i,v in enumerate(me.vertices):v.co=co[i]
me.update()
mod(torso,'DECIMATE',ratio=min(1,9000/max(1,len(me.polygons))))
fix(torso)
for m in mats:torso.data.materials.append(m)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 if y>.42+.08*math.cos(z*5)+.1*math.cos(x*4):k=3   # sırtta kar tozu
 if y<-.56:k=1                 # koyu ayaklar
 p.material_index=k
 p.use_smooth=True
def gem(name,center,size,rot,idx):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=conv(center))
 a=bpy.context.object;a.name=name;a.scale=size;a.rotation_euler=rot;a.data.materials.append(mats[idx])
 for p in a.data.polygons:p.use_smooth=True
 return a
def blob(name,loc,size,rot,idx):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=loc)
 a=bpy.context.object;a.name=name;a.scale=size;a.rotation_euler=rot;a.data.materials.append(mats[idx])
 for p in a.data.polygons:p.use_smooth=True
 return a
def tube(name,pts,radii,idx,K=12):
 rings=[]
 for i,p in enumerate(pts):
  q=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
  tan=q.normalized();ref=Vector((1,0,0)) if abs(tan.x)<.9 else Vector((0,0,1))
  side=tan.cross(ref).normalized();up=tan.cross(side)
  rings.append([p+(side*math.cos(a)+up*math.sin(a))*radii[i] for a in [2*math.pi*k/K for k in range(K)]])
 N=len(pts)-1
 v=[w for ring in rings for w in ring]
 fs=[(i*K+k,i*K+(k+1)%K,(i+1)*K+(k+1)%K,(i+1)*K+k) for i in range(N) for k in range(K)]
 fs.append(tuple(range(K))[::-1]);fs.append(tuple(N*K+k for k in range(K)))
 h=mesh(name,v,fs);fix(h)
 h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
# Baş: gövdenin önünde kısa kalın boyun, yassı geniş kafatası, küt burun ve alt çene; gözler m_eye; burnun üstünde m_claw
# uçlu kısa buz boynuz.
tube('Neck',[conv((-.55,.0,0)),conv((-.72,-.02,0)),conv((-.84,-.03,0))],[.32,.27,.2],0,K=16)
# Revizyon 3 (Astra: yüz küçük): baş boyun ucundan 1.4 kat büyür; gözler ayrıca iri.
HS=1.4
def hd(v):return (-.84+(v[0]+.84)*HS,v[1]*HS,v[2]*HS)
def hs(s):return tuple(c*HS for c in s)
blob('Skull',conv(hd((-.86,.0,0))),hs((.25,.22,.19)),(0,0,0),0)
blob('Snout',conv(hd((-1.02,-.07,0))),hs((.16,.14,.12)),(math.radians(-10),0,0),0)
blob('Jaw',conv(hd((-.97,-.17,0))),hs((.14,.16,.07)),(math.radians(-8),0,0),0)
blob('Nose',conv(hd((-1.13,-.04,0))),hs((.07,.04,.05)),(0,0,0),1)
for sd in (-1,1):
 gem('Brow',hd((-.95,.09,sd*.12)),hs((.07,.065,.04)),(0,0,sd*.3),0)
 gem('Eye',hd((-.995,.07,sd*.12)),hs((.05,.042,.035)),(0,0,sd*.4),4)
H0=conv(hd((-1.06,.02,0)));H1=conv(hd((-1.16,.2,0)))
tube('SnoutHorn',[H0,H0.lerp(H1,.6),H1],[.06,.04,.004],2,K=10)
tube('SnoutTip',[H0.lerp(H1,.55),H0.lerp(H1,.8),H1+Vector((0,-.01,.01))],[.042,.026,.003],5,K=10)
# Buz kristal plakalar: sırt yüzeyinden, iki yana hafif açılarak dikilen yassı altıgen kristaller; ön ve arka küçük, ortası
# büyük. Kök sırta gömülür, kopuk durmaz.
dg=bpy.context.evaluated_depsgraph_get()
from mathutils.bvhtree import BVHTree
bvh=BVHTree.FromObject(torso,dg)
for row,sd in enumerate((-1,1)):
 for i in range(4):
  u=i/4
  hx_=-.45+.9*u
  hz_=sd*(.1+.05*math.sin(u*math.pi))
  hit=bvh.ray_cast(conv((hx_,2,hz_)),Vector((0,0,-1)))
  if not hit[0]:continue
  h=(.2+.24*math.sin(u*math.pi)**.8)*S
  base=hit[0]-Vector((0,0,.06))
  d=Vector((sd*.32,(.15-.3*u)*.3,1)).normalized()
  tip=base+d*h
  c=tube('Crystal',[base,base.lerp(tip,.25),base.lerp(tip,.75),tip],[.07*h/.5+.03,.1*h/.5+.035,.075*h/.5+.025,.004],2,K=6)
  c.scale=(1,1,1)
co=np.array([v.co[:] for v in torso.data.vertices])
# Toynaklar: bacak uçlarına obsidyen toynak ve kor halka; sivri voksel uç kalmaz.
for fx,fy,fz in data['feet']:
 p=conv((fx,fy,fz))
 # Kalkık bacakta toynak bacağın ucuna oturur, yere değen bacakta zemine iner.
 z0=max(p.z-.12,0)
 bpy.ops.mesh.primitive_cone_add(vertices=18,radius1=.085,radius2=.068,depth=.15,location=(p.x,p.y,z0+.075))
 h=bpy.context.object;h.name='Hoof';h.data.materials.append(mats[1])
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'aval_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'aval_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
