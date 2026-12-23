import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector,kdtree
import numpy as np
# Dağ Keçisi: arduvaz tüylü gövde, sırtında kar örtüsü; simetrik keçi başı, beyaz sakal, geriye kıvrılan saydam buz boynuzlar
# (uçları m_claw, toslama uzvu), buz mavisi gözler m_eye, koyu arduvaz toynaklar.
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
mats=[mat('Wool','7a8794'),mat('Plate','1d232b',.3),mat('Horn','a6dcef',.1),mat('Bone','e6edf2',.05),mat('Ember','7fe8ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.0
def conv(v):
 # Hunyuan (baş -x) -> Blender (ön +Y, yukarı +Z); toynak kesimi y=-.7, zemin Z=0.
 x,y,z=v
 return Vector((z*S,-x*S,(y+.84)*S+.1))
def back(c):
 return -c.y/S,(c.z-.1)/S-.84,c.x/S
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
co+=nor*(np.minimum(bump,1.2)*.007*fade)[:,None]
for i,v in enumerate(me.vertices):v.co=co[i]
me.update()
mod(torso,'DECIMATE',ratio=min(1,9000/max(1,len(me.polygons))))
fix(torso)
for m in mats:torso.data.materials.append(m)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 if y>.3+.12*math.cos(z*4)-.08*(x>.4):k=3   # sırt ve omuzlarda kar örtüsü
 if y<-.5:k=1                  # koyu alt bacaklar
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
# Boyun, baş ve sakal: başı gövdenin önünde, kalın boyunla oturur.
tube('Neck',[conv((-.4,.3,0)),conv((-.62,.55,0)),conv((-.78,.7,0))],[.27,.21,.17],0,K=14)
Hd=conv((-.82,.76,0))
blob('Skull',Hd,(.18,.21,.19),(0,0,0),0)
blob('Muzzle',conv((-1.0,.66,0)),(.11,.15,.1),(math.radians(-30),0,0),0)
blob('Nose',conv((-1.1,.63,0)),(.065,.045,.05),(0,0,0),1)
tube('Beard',[conv((-.98,.57,0)),conv((-.98,.44,0)),conv((-.93,.28,0))],[.09,.075,.012],3,K=10)
tube('Mane',[conv((-.72,.86,0)),conv((-.55,.68,0)),conv((-.36,.5,0))],[.07,.09,.04],3,K=10)
for s in [-1,1]:
 tube('Ear',[conv((-.76,.82,s*.15)),conv((-.72,.84,s*.3))],[.045,.012],0,K=8)
 gem('Eye',(-.935,.8,s*.115),(.045,.03,.035),(0,0,s*.4),4)
 # Buz boynuz: alından yukarı çıkıp geriye ve dışa kıvrılan kalın pala; uç m_claw.
 N=28
 pts=[];rad=[]
 for i in range(N+1):
  t=i/N;th=t*2.2
  pts.append(conv((-.84+.42*(1-math.cos(th))*1.0+.06*t,.9+.33*math.sin(th)-.12*t*t,s*(.08+.22*t))))
  rad.append(.075*(1-.82*t)+.012)
 tube('Horn',pts[:N-5],rad[:N-5],2,K=12)
 tube('HornTip',pts[N-6:],rad[N-6:N]+[.004],5,K=12)
 for j in range(3):
  t=.15+.2*j;i=int(t*N)
  bpy.ops.mesh.primitive_torus_add(major_radius=rad[i]*1.02,minor_radius=.012,location=pts[i])
  r=bpy.context.object;r.name='HornRing';r.data.materials.append(mats[2])
  r.rotation_mode='QUATERNION';r.rotation_quaternion=Vector((0,0,1)).rotation_difference((pts[i+1]-pts[i-1]).normalized())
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'goat_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'goat_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
