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
# Baş: gövdenin önünde kısa kalın boyun, yassı geniş kafatası, küt burun ve alt çene; gözler m_eye; burnun üstünde m_claw
# uçlu kısa buz boynuz.
tube('Neck',[conv((-.55,.0,0)),conv((-.72,-.02,0)),conv((-.84,-.03,0))],[.32,.27,.2],0,K=16)
# Revizyon 3 (Astra: yüz küçük): baş boyun ucundan 1.4 kat büyür; gözler ayrıca iri.
HS=1.5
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
np.save(root/'face.npy',np.array([[*conv(hd((-.93,0,0)))]]+[[*conv(hd((-.995,.07,sd*.12)))] for sd in (-1,1)]))
# Buz kristal plakalar: sırt yüzeyinden, iki yana hafif açılarak dikilen yassı altıgen kristaller; ön ve arka küçük, ortası
# büyük. Kök sırta gömülür, kopuk durmaz.
dg=bpy.context.evaluated_depsgraph_get()
from mathutils.bvhtree import BVHTree
bvh=BVHTree.FromObject(torso,dg)
# Revizyon 4 (Astra): gövde üst üste binen kırık buz plakalarıyla katmanlanır; plakalar kiremit gibi dizilir, alt kenarları kalkıktır.
ys=[v_.co.y for v_ in torso.data.vertices];y0,y1=min(ys),max(ys)
CZ=conv((0,.0,0)).z
sd_=0
for r_,yb in enumerate([y0+.42+(y1-y0-.64)*q/5 for q in range(6)]):
 for a_ in range(-4,5):
  an=math.radians(a_*25+(12 if r_%2 else 0))
  if abs(an)>math.radians(112):continue
  d=Vector((math.sin(an),0,math.cos(an)))
  hit=bvh.ray_cast(Vector((0,yb,CZ))+d*3,-d)
  if hit[0] is None or hit[0].z<.3:continue
  sd_+=1
  dn=Vector((math.cos(an),0,-math.sin(an)))*(1 if an>=0 else -1)
  nn=(hit[1]+d*.6-dn*.28+Vector((0,-.25,0))).normalized()
  q=1+.18*math.sin(sd_*2.3)
  slab(hit[0]+hit[1]*.035,nn,-dn,.2*q,.19*q,.085,3 if abs(an)<.5 and sd_%3 else 2,40+sd_,5+sd_%3)
# Asimetrik kristal sırt: bir yanda dev kristaller, öbür yanda kırık kütükler.
for hx_,hz_,h,r,lx,ly in [(.02,.17,1.0,.15,.42,-.1),(-.2,.1,.74,.12,.2,.16),(.26,.13,.7,.125,.5,-.35),(.1,.0,.6,.1,.0,-.2),(-.02,.3,.52,.1,.95,.05),(.42,.04,.42,.09,.15,-.6),(-.36,.05,.36,.08,.1,.35),(.06,-.17,.3,.1,-.5,0),(.28,-.15,.24,.085,-.4,-.2),(-.16,-.14,.22,.08,-.45,.15)]:
 hit=bvh.ray_cast(conv((hx_,2,hz_)),Vector((0,0,-1)))
 if hit[0]:spar(hit[0]-Vector((0,0,.04)),Vector((lx,ly,1)),h,r,2)
# Yüz buz zırhıyla çerçevelenir: alın siperi, iki yanda geriye açılan yanak plakaları, çene altı ve taç dikenleri.
Sk=conv(hd((-.86,0,0)))
slab(Sk+Vector((0,-.06,.36)),Vector((0,.45,1)),Vector((0,1,0)),.2,.17,.08,2,7,6,'FaceIce')
for sd in (-1,1):
 slab(Sk+Vector((sd*.33,-.06,.3)),Vector((sd*.55,.35,.9)),Vector((sd*.3,1,0)),.14,.15,.075,2,11+sd,5,'FaceIce')
 slab(Sk+Vector((sd*.48,-.08,.04)),Vector((sd*1,.35,.15)),Vector((0,.2,1)),.17,.2,.085,2,21+sd,6,'FaceIce')
 slab(Sk+Vector((sd*.42,-.04,-.22)),Vector((sd*.9,.5,-.4)),Vector((0,.6,1)),.14,.14,.075,2,31+sd,5,'FaceIce')
 for dx,dz,h,r in ((.36,.22,.46,.075),(.43,.05,.36,.065),(.4,-.12,.26,.055),(.2,.32,.4,.065)):
  spar(Sk+Vector((sd*(dx+.07),-.18,dz+.04)),Vector((sd*dx*1.6,-.75,dz*1.8+.25)),h,r,2)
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
