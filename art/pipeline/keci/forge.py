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
# Boyun, baş ve sakal: başı gövdenin önünde, kalın boyunla oturur.
tube('Neck',[conv((-.4,.3,0)),conv((-.62,.55,0)),conv((-.78,.7,0))],[.27,.21,.17],0,K=14)
Hd=conv((-.82,.76,0))
blob('Skull',Hd,(.18,.21,.19),(0,0,0),0)
blob('Muzzle',conv((-1.05,.665,0)),(.165,.2,.15),(math.radians(-30),0,0),3)
blob('Bridge',conv((-.98,.79,0)),(.095,.17,.085),(math.radians(-40),0,0),3)
blob('Nose',conv((-1.245,.65,0)),(.07,.045,.048),(0,0,0),1)
tube('Beard',[conv((-.98,.57,0)),conv((-.98,.44,0)),conv((-.93,.28,0))],[.09,.075,.012],3,K=10)
tube('Mane',[conv((-.72,.86,0)),conv((-.55,.68,0)),conv((-.36,.5,0))],[.07,.09,.04],3,K=10)
for s in [-1,1]:
 tube('Ear',[conv((-.76,.82,s*.15)),conv((-.72,.84,s*.3))],[.045,.012],0,K=8)
 gem('Eye',(-.935,.8,s*.115),(.045,.03,.035),(0,0,s*.4),4)
 # Revizyon 5 (Astra): iri, geriye kıvrık boynuz. Kök koyu halkalı boynuz; yarısından sonra buza döner, uca doğru üst üste binen
 # katmanlı kristal demetlerine ayrılır. En uç m_claw (toslama uzvu).
 N=44
 def hp(t):
  th=t*3.0;R=.52*(1-.12*t)
  return conv((-.86+R*(1-math.cos(th)),.88+R*1.02*math.sin(th)-.02*t,s*(.17+.78*t**.8)))
 def hr(t):return .112*(1-.45*t)+.005
 ts=[i/N for i in range(N+1)]
 tube('Horn',[hp(t) for t in ts[:25]],[hr(t)*(1+.09*math.sin(t*75)) for t in ts[:25]],1,K=14)
 tube('HornIce',[hp(t) for t in ts[20:41]],[hr(t)*(1.02-.35*max(0,t-.6)) for t in ts[20:41]],2,K=7)
 for p in bpy.context.view_layer.objects.active.data.polygons:p.use_smooth=False
 for r_ in range(6):
  t=.44+.088*r_;P0=hp(t);tn=(hp(min(1,t+.02))-hp(t-.02)).normalized();ref=Vector((1,0,0)) if abs(tn.x)<.9 else Vector((0,0,1));e1=tn.cross(ref).normalized();e2=tn.cross(e1)
  m_=4 if r_<4 else 3
  for j in range(m_):
   a=2*math.pi*(j+.5*(r_%2))/m_;rd=e1*math.cos(a)+e2*math.sin(a);k=1+.35*math.sin(r_*1.7+j*2.6)
   spar(P0+rd*hr(t)*.6,tn*1.0+rd*(.62-.05*r_),(.27+.16*(t-.4)/.5)*k,.088*(1-.35*(t-.4)),2)
 tn=(hp(1)-hp(.95)).normalized()
 spar(hp(.93),tn,.46,.09,5,'HornTip')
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
