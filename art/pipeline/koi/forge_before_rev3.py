import bpy,bmesh,math
from pathlib import Path
from mathutils import Vector,kdtree
import numpy as np
# Rüya Balığı (Balık gölgesi): havada süzülen iri, yan basık koi; sedef pullu gövde (lila sırt, aqua yanlar, inci karın),
# kör iri baş, açık ağızda m_claw dişler (ısırık ve hücum), iri sedef gözler m_eye, ağız köşelerinde iki bıyık. Sırtta
# yelken gibi lila tül yüzgeç, yanda ve altta tül yüzgeçler, arkada iki loblu büyük tül kuyruk (silüet). Yüzgeçler yassı
# tül levha, şişme tüp değil. Kollar boş (oyun boş Node3D kurar).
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
OFF=.9
def conv(v):
 # balık (ön -x) -> Blender (ön +Y, yukarı +Z); gövde ekseni Z=1.0'da süzülür.
 x,y,z=v
 return Vector((z*S,-x*S,(y+OFF)*S+.1))
def back(c):
 return -c.y/S,(c.z-.1)/S-OFF,c.x/S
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
 if y<-.12+.04*math.sin(x*6):k=3                        # aqua-inci karın
 if x<-.56 and abs(y+.04)<.55*(-.56-x)+.02:k=2          # ağız içi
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
# Gözler: başın iki yanında iri sedef göz, kalın lila göz kapağı halkası.
for sd in (-1,1):
 E=conv((-.5,.11,sd*.245))
 blob('Eye',E,(.025,.085,.085),(0,0,0),4)
 bpy.ops.mesh.primitive_torus_add(major_radius=.09,minor_radius=.022,location=E,rotation=(0,math.pi/2,0))
 r=bpy.context.object;r.name='Lid';r.data.materials.append(mats[1])
# Dişler: üst ve alt dudak boyunca ağız içine dönük m_claw sivri dişler.
for xx,zz in ((-.7,0),(-.68,.07),(-.68,-.07),(-.64,.13),(-.64,-.13),(-.6,.18),(-.6,-.18)):
 kk=.55*(-.56-xx)
 for up in (1,-1):
  P=conv((xx+.015,-.04+up*kk*.9,zz))
  tube('Tooth',[P,P+Vector((0,.005,-up*.025)),P+Vector((0,.01,-up*.045))],[.014,.009,.002],5,K=6)
# Bıyıklar: ağız köşesinden aşağı ve geriye sarkan iki ince lila bıyık.
for sd in (-1,1):
 B=conv((-.62,-.1,sd*.14))
 tube('Barbel',[B,B+Vector((sd*.05,-.06,-.12)),B+Vector((sd*.07,-.16,-.22)),B+Vector((sd*.05,-.28,-.26))],[.016,.013,.009,.002],1,K=6)
# Sırt yelken yüzgeci: sırt boyunca yükselen, arkaya taşan lila tül.
top=[conv((-.25,.36,0)),conv((-.15,.62,0)),conv((.05,.72,0)),conv((.25,.66,0)),conv((.45,.42,0)),conv((.5,.2,0))]
base=[conv((xx,.4-.31*max(0,(xx+.78)/1.28-.38)/.62*1.0,0)) for xx in (.5,.3,.1,-.1,-.25)]
sheet('Dorsal',[conv((.1,.45,0))]+top+[base[0]+Vector((0,0,-.1))]+base[1:]+[top[0]],1)
# Kuyruk: iki loblu büyük tül yelpaze.
T=conv((.48,.03,0))
lobe=[T+Vector((0,-.72,.62)),T+Vector((0,-.92,.4)),T+Vector((0,-.76,.1)),T+Vector((0,-.56,0)),T+Vector((0,-.76,-.12)),T+Vector((0,-.94,-.42)),T+Vector((0,-.72,-.66)),T+Vector((0,-.1,-.08)),T+Vector((0,-.1,.1)),T+Vector((0,-.72,.62))]
sheet('Tail',[T+Vector((0,-.2,0))]+lobe,1)
# Yan yüzgeçler: başın arkasında aşağı ve geriye açılan tül; karın altında uzun sarkan çift tül.
for sd in (-1,1):
 P=conv((-.3,-.12,sd*.24))
 ring=[P+Vector((sd*.02,.02,.04)),P+Vector((sd*.2,-.12,-.08)),P+Vector((sd*.28,-.3,-.22)),P+Vector((sd*.18,-.36,-.3)),P+Vector((sd*.04,-.16,-.06)),P+Vector((sd*.02,.02,.04))]
 sheet('Pectoral',[P+Vector((sd*.1,-.12,-.08))]+ring,1)
 Q=conv((.05,-.3,sd*.12))
 ring=[Q,Q+Vector((sd*.06,-.1,-.2)),Q+Vector((sd*.1,-.32,-.36)),Q+Vector((sd*.06,-.42,-.3)),Q+Vector((sd*.02,-.25,-.05)),Q]
 sheet('Ventral',[Q+Vector((sd*.05,-.2,-.15))]+ring,1)
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'koi_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'koi_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
