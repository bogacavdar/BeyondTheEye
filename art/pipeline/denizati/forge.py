import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector,kdtree
from mathutils.bvhtree import BVHTree
import numpy as np
# Deniz Atı (Balık sıçrayanı): dik duran iri deniz atı; sedef pullu gövde (inci-lila), aqua-inci karın, sırttan kuyruğa
# kıvrılan kalın sırt yayı boyunca lila tüy dikenler (silüet), başta lila diken taç, iri sedef göz m_eye, uzun boru
# burnun ucunda m_claw dikenler (gaga darbesi; köpük baloncukları da buradan). Sırtta lila tül yelpaze yüzgeç. Kollar boş.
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
mats=[mat('Wool','c8b4ec'),mat('Plate','b89ae6',.05),mat('Horn','3a1f4c'),mat('Bone','9ee4e0',.1),mat('Ember','b8f4ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.0
OFF=.93
def conv(v):
 # balık (ön -x) -> Blender (ön +Y, yukarı +Z); gövde ekseni Z=1.0'da süzülür.
 x,y,z=v
 return Vector((z*S,-x*S,(y+OFF)*S))
def back(c):
 return -c.y/S,c.z/S-OFF,c.x/S
def smooth_np(a):
 a=np.clip(a,0,1);return a*a*(3-2*a)
data=np.load(root/'vol0.npz')
torso=mesh('Torso',[conv(v) for v in data['v']],data['f'].tolist())
fix(torso)
mod(torso,'SMOOTH',factor=.5,iterations=8)
mod(torso,'DECIMATE',ratio=min(1,9000/max(1,len(torso.data.polygons))))
fix(torso)
for m in mats:torso.data.materials.append(m)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 if -.5<y<.36 and x<-.18+.15*(y+.5)*(y<0):k=3          # aqua-inci karın plakaları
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
def sheet(name,pts,idx,th=.012):
 # Yassı tül levha: verilen dış çizgi (merkez, sonra çevre) yelpaze üçgenleri; iki yüzlü ince kalınlık.
 c=pts[0];ring=pts[1:]
 n_=(ring[1]-ring[0]).cross(ring[-1]-ring[0]).normalized()*th
 v=[c+n_,c-n_]+[q+n_ for q in ring]+[q-n_ for q in ring]
 R=len(ring);f=[]
 for i in range(R-1):
  f.append((0,2+i,2+i+1));f.append((1,2+R+i+1,2+R+i))
  f.append((2+i,2+R+i,2+R+i+1,2+i+1))
 h=mesh(name,v,f);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=False      # tül düz gölgelensin, uçta kararmasın
 return h
def arc(c,r0,a0,a1,rx,ry,n=10,plane='side'):
 out=[]
 for i in range(n+1):
  a=a0+(a1-a0)*i/n
  out.append(c+Vector((0,math.cos(a)*rx,math.sin(a)*ry)) if plane=='side' else c+Vector((math.sin(a)*rx,math.cos(a)*ry,0)))
 return out
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(torso,dg)
def side(sx,sy,sd):
 return bvh.ray_cast(conv((sx,sy,sd*2)),Vector((-sd,0,0)))
def frm(sy,sz):     # arkadan (+x) öne doğru ilk yüzey
 return bvh.ray_cast(conv((2,sy,sz)),Vector((0,1,0)))
def down(sx,sz):
 return bvh.ray_cast(conv((sx,2,sz)),Vector((0,0,-1)))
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
# Göz: başın iki yanında iri sedef göz, lila kapak halkası.
FE=[]
for sd in (-1,1):
 h=side(-.36,.7,sd)
 if h[0]:
  E=h[0]-Vector((sd*.012,0,0))
  blob('Eye',E,(.026,.066,.066),(0,0,0),4);FE.append(tuple(E))
  bpy.ops.mesh.primitive_torus_add(major_radius=.072,minor_radius=.015,location=E,rotation=(0,math.pi/2,0))
  r=bpy.context.object;r.name='Lid';r.data.materials.append(mats[1])
# Burun ucu: boru burnun ağzında yelpaze gibi dizilmiş m_claw dikenler.
tip=None
for yy in np.arange(.4,.62,.02):
 h=bvh.ray_cast(conv((-2,yy,0)),Vector((0,-1,0)))
 if h[0] and (tip is None or h[0].y>tip.y):tip=h[0]
np.save(root/'face.npy',np.array(FE+[tuple(tip)]))
for a in (-.8,-.4,0,.4,.8):
 d=Vector((math.sin(a)*.5,1,math.cos(a)*.6)).normalized()
 tube('Spike',[tip-d*.03,tip+d*.09,tip+d*.18],[.032,.018,.003],5,K=6)
# Sırt yayı dikenleri ve baş tacı: yayın dış kenarı boyunca dışa bakan lila diken tüyler.
pts=[]
for yy in np.arange(-.5,.6,.07):
 h=frm(yy,0)
 if h[0]:pts.append((h[0],Vector((0,-1,0))))
for xx in np.arange(-.4,-.1,.06):
 h=down(xx,0)
 if h[0]:pts.append((h[0],Vector((0,0,1))))
# Revizyon 5 (Astra): başından sırtına uzanan gösterişli, katmanlı mercan yüzgeçleri. Her durakta ortada büyük, iki yana açılan küçük
# yelpaze; kaburgalar mercan gibi çatallanır, aralarında tül.
back_=[q for q,n in pts if n.y<0];head_=[q for q,n in pts if n.z>0]
ch=sorted(back_,key=lambda q:q.z)+sorted([q for q in head_ if q.z>max(b.z for b in back_)-.02],key=lambda q:q.y)
print('CHAIN',len(ch),ch[0],ch[-1])
def fin(P,o,al,nx,L,spread,n=5):
 ends=[]
 for j in range(n):
  a=spread*(j/(n-1)*2-1);d=o*math.cos(a)+al*math.sin(a);l=L*(1-.22*abs(j/(n-1)*2-1))*(1+.1*math.sin(j*2.4))
  bend=al*(.12*l*(1 if a>0 else -1))
  tube('Coral',[P-o*.03+d*.0,P+d*l*.35,P+d*l*.7+bend*.5],[.032,.026,.02],2,K=6)
  F_=P+d*l*.66+bend*.45
  for b_,k_ in ((-.5,.8),(.45,1.0)):
   d2=(d+al*b_).normalized();tube('Branch',[F_,F_+d2*l*.2*k_,F_+d2*l*.38*k_],[.02,.017,.014],2,K=6);blob('Polyp',F_+d2*l*.38*k_,(.022,.022,.022),(0,0,0),2)
  ends.append(P+d*l*.86+bend*.6)
 ring=[]
 for a_,b_ in zip(ends,ends[1:]):ring+=[a_,(a_+b_)*.5-(((a_+b_)*.5)-P)*.1]
 sheet('Fin',[P-o*.02]+ring+[ends[-1]],1,th=.008)
m_=8
for i in range(m_):
 f_=(len(ch)-1)*i/(m_-1);k0=min(int(f_),len(ch)-2);P=ch[k0].lerp(ch[k0+1],f_-k0)
 a_=ch[max(0,k0-2)];b_=ch[min(len(ch)-1,k0+3)];al=(b_-a_).normalized();al.x=0;o=Vector((0,-al.z,al.y)).normalized()
 u=i/(m_-1);L=.3+.3*math.sin(math.pi*min(1,.18+.8*u))
 fin(P,(o+al*.15).normalized(),al,None,L,.5)
 for sd in (-1,1):
  o2=(o*.72+Vector((sd*.75,0,0))+al*.1).normalized();fin(P+Vector((sd*.03,0,0)),o2,al,None,L*.62,.45,4)
# Göğüs yüzgeçleri: başın arkasında iki küçük tül.
for sd in (-1,1):
 Q=conv((-.18,.5,sd*.1))
 ring=[Q,Q+Vector((sd*.12,-.02,.06)),Q+Vector((sd*.16,.06,-.04)),Q+Vector((sd*.1,.08,-.12)),Q]
 sheet('Pectoral',[Q+Vector((sd*.08,.03,-.03))]+ring,1)
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'seahorse_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'seahorse_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
