import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector,kdtree
import numpy as np
# Kor Koçu: yünlü gövde, kemik kaideli sarmal boynuzlar, obsidyen alın plakası, kor halkalı toynaklar.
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
mats=[mat('Wool','2a2629'),mat('Plate','15131a',.5),mat('Horn','291c24',.42),mat('Bone','a08c73',.2),mat('Ember','ff5209',0,3),mat('Talons','d54212',.25,.8)]
S=1.05
def conv(v):
 # Hunyuan (baş -x) -> Blender (ön +Y, yukarı +Z); toynak kesimi y=-.7, zemin Z=0.
 x,y,z=v
 return Vector((z*S,-(x+.25)*S,(y+.7)*S+.1))
def back(c):
 return -c.y/S-.25,(c.z-.1)/S-.7,c.x/S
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
wool=(hx[:,0]>-.8)&(hx[:,1]>-.38)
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
fade=smooth_np((hx[:,0]+.8)/.08)*smooth_np((hx[:,1]+.38)/.1)
co+=nor*(np.minimum(bump,1.2)*.02*fade)[:,None]
for i,v in enumerate(me.vertices):v.co=co[i]
me.update()
mod(torso,'DECIMATE',ratio=min(1,9000/max(1,len(me.polygons))))
fix(torso)
for m in mats:torso.data.materials.append(m)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 if x<-.83:k=2                 # yüz
 if y<-.42:k=2                 # alt bacaklar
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
def horn(s):
 # Revizyon 5 (Astra): boynuz büyüdü; yüzeyi iki spiral oluk boyunca yarılır, olukların içinde kökten uca dönerek ilerleyen kızgın
 # magma damarı akar (m_eye ışığı).
 N=110;K_=28;TW=3.6
 c=conv((-.69,.2,s*.3))
 d=Vector((s*math.sin(.42),-math.cos(.42),0))
 def at(t):
  th=t*1.85*math.pi;R=.315*(1-.5*t)
  return c+Vector((s*(.0+.17*t),0,0))+d*(R*math.sin(th))+Vector((0,0,R*math.cos(th)))
 def rd(t):return .165*(1-.76*t)+.018
 ts=[i/N for i in range(N+1)];pts=[at(t) for t in ts];fr=[]
 for i in range(N+1):
  tan=(pts[min(i+1,N)]-pts[max(i-1,0)]).normalized();side=tan.cross(Vector((1,0,0))).normalized();fr.append((side,tan.cross(side)))
 v=[]
 for i,t in enumerate(ts):
  for k in range(K_):
   a=2*math.pi*k/K_;g=0
   for q in (0,1):
    dl=abs((a-2*math.pi*(TW*t+q*.5)+math.pi)%(2*math.pi)-math.pi);g=max(g,math.exp(-(dl/.36)**2))
   r=rd(t)*(1.04-.36*g)*(1+.05*max(0,math.sin(t*90))*(1-g))
   v.append(pts[i]+(fr[i][0]*math.cos(a)+fr[i][1]*math.sin(a))*r)
 f=[(i*K_+k,i*K_+(k+1)%K_,(i+1)*K_+(k+1)%K_,(i+1)*K_+k) for i in range(N) for k in range(K_)]+[tuple(range(K_))[::-1],tuple(N*K_+k for k in range(K_))]
 h=mesh('Horn',v,f);fix(h);h.data.materials.append(mats[3])
 for p in h.data.polygons:p.use_smooth=True
 for q in (0,1):
  P_=[];R_=[]
  for i,t in enumerate(ts[2:-2]):
   a=2*math.pi*(TW*t+q*.5);e=fr[i+2];P_.append(pts[i+2]+(e[0]*math.cos(a)+e[1]*math.sin(a))*rd(t)*.74);R_.append(rd(t)*.2)
  tube('Vein',P_,R_,4,K=7)
 return pts[0]
for s in [-1,1]:
 hr=horn(s)
 # Boynuz kökü obsidyen bir kaideyle kafatasına oturur.
 blob('HornBase',hr+Vector((-s*.04,-.01,-.06)),(.08,.085,.06),(0,s*.5,0),3)
 gem('Socket',(-.878,.215,s*.168),(.038,.026,.028),(0,0,0),1)
 gem('Eye',(-.888,.215,s*.178),(.04,.024,.026),(0,0,s*.5),4)
 gem('Nostril',(-.975,.0,s*.05),(.02,.014,.02),(0,0,0),1)
# Hücum alnı: obsidyen plaka ve kor çizgisi.
gem('Brow',(-.955,.31,0),(.17,.05,.1),(.25,0,0),1)
gem('BrowEmber',(-.975,.3,0),(.1,.012,.014),(.25,0,0),5)
co=np.array([v.co[:] for v in torso.data.vertices])
# Toynaklar: bacak uçlarına obsidyen toynak ve kor halka; sivri voksel uç kalmaz.
for fx,fy,fz in data['feet']:
 p=conv((fx,fy,fz))
 # Kalkık bacakta toynak bacağın ucuna oturur, yere değen bacakta zemine iner.
 z0=max(p.z-.12,0)
 bpy.ops.mesh.primitive_cone_add(vertices=18,radius1=.085,radius2=.068,depth=.15,location=(p.x,p.y,z0+.075))
 h=bpy.context.object;h.name='Hoof';h.data.materials.append(mats[2])
 bpy.ops.mesh.primitive_torus_add(major_radius=.071,minor_radius=.013,location=(p.x,p.y,z0+.14))
 r=bpy.context.object;r.name='HoofEmber';r.data.materials.append(mats[5])
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'ram_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'ram_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
