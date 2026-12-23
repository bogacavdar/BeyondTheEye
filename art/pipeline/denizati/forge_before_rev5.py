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
# Göz: başın iki yanında iri sedef göz, lila kapak halkası.
for sd in (-1,1):
 h=side(-.36,.7,sd)
 if h[0]:
  E=h[0]-Vector((sd*.012,0,0))
  blob('Eye',E,(.022,.052,.052),(0,0,0),4)
  bpy.ops.mesh.primitive_torus_add(major_radius=.056,minor_radius=.015,location=E,rotation=(0,math.pi/2,0))
  r=bpy.context.object;r.name='Lid';r.data.materials.append(mats[1])
# Burun ucu: boru burnun ağzında yelpaze gibi dizilmiş m_claw dikenler.
tip=None
for yy in np.arange(.4,.62,.02):
 h=bvh.ray_cast(conv((-2,yy,0)),Vector((0,-1,0)))
 if h[0] and (tip is None or h[0].y>tip.y):tip=h[0]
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
for P,n in pts:
 d=(n+Vector((0,-.3*(n.z>0),.25*(n.y<0)))).normalized()
 L=.16 if n.z>0 and P.y>.3 else .11
 tube('Crest',[P-d*.02,P+d*L*.5,P+d*L],[.035,.022,.003],1,K=6)
# Sırt yelpaze yüzgeci: karnın arkasında, sırttan dışa açılan lila tül yelpaze.
F=conv((.16,-.12,0))
ring=[conv((.12,.2,0)),conv((.34,.16,0)),conv((.46,-.02,0)),conv((.44,-.22,0)),conv((.3,-.36,0)),conv((.18,-.38,0)),conv((.12,.2,0))]
sheet('Dorsal',[F]+ring,1,th=.014)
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
