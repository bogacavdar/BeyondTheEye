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
# --- Revizyon 6 yardımcıları: ızgaradan yüzey, elips kesitli şerit, kendi dokusunu taşıyan parça (Veil), dışbükey blok.
def curve(P,n):
 # Catmull-Rom: denetim noktalarından n+1 noktalı yumuşak yol.
 Q=[P[0]*2-P[1]]+list(P)+[P[-1]*2-P[-2]];m=len(P)-1;o=[]
 for i in range(n+1):
  g=min(m-1e-6,i*m/n);j=int(g);t=g-j;a,b,c,d=Q[j:j+4]
  o.append((b*2+(c-a)*t+(a*2-b*5+c*4-d)*t*t+(b*3-a-c*3+d)*t**3)*.5)
 return o
def interp(xs,n):
 return [float(q) for q in np.interp(np.linspace(0,1,n+1),np.linspace(0,1,len(xs)),xs)]
def loft(name,G,idx=None,th=0.,smooth=True,close=False):
 NV,NU=len(G),len(G[0]);f=[];uv=[]
 for b in range(NV-1):
  for a in range(NU if close else NU-1):
   c=(a+1)%NU;f.append((b*NU+a,b*NU+c,(b+1)*NU+c,(b+1)*NU+a))
   uv+=[(a/(NU-1),b/(NV-1)),((a+1)/(NU-1),b/(NV-1)),((a+1)/(NU-1),(b+1)/(NV-1)),(a/(NU-1),(b+1)/(NV-1))]
 h=mesh(name,[q for r in G for q in r],f)
 if idx is None:
  l=h.data.uv_layers.new(name='UVMap')
  for i,q in enumerate(uv):l.data[i].uv=q
 if th:mod(h,'SOLIDIFY',thickness=th,offset=0)
 if idx is not None:fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=smooth
 return h
def sweep(name,P,SD,W,H,idx,K=14):
 # Yol boyunca elips kesit: W yan yarı genişlik, H kalınlık yarısı.
 n=len(P);G=[]
 for i in range(n):
  t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized();s=SD[i] if isinstance(SD,list) else SD
  s=(s-t*s.dot(t)).normalized();q=t.cross(s)
  G.append([P[i]+s*(W[i]*math.cos(2*math.pi*k/K))+q*(H[i]*math.sin(2*math.pi*k/K)) for k in range(K)])
 v=[q for r in G for q in r]
 f=[(i*K+k,i*K+(k+1)%K,(i+1)*K+(k+1)%K,(i+1)*K+k) for i in range(n-1) for k in range(K)]+[tuple(range(K))[::-1],tuple((n-1)*K+k for k in range(K))]
 h=mesh(name,v,f);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def skin(h,name,col,emit=None,es=1.,rough=.4,alpha=True):
 # col: HxWx4 sRGB (alt satır önce). Parça kendi dokusunu taşır; oyunda glTF malzemesi aynen kalır.
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes.get('Principled BSDF')
 b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=0
 def tex(nm,a):
  im=bpy.data.images.new(nm,width=a.shape[1],height=a.shape[0],alpha=True)
  im.pixels.foreach_set(np.ascontiguousarray(a,np.float32).ravel());im.update();im.file_format='PNG';im.pack()
  k_=nt.nodes.new('ShaderNodeTexImage');k_.image=im;return k_
 c=tex(name+'Col',col);nt.links.new(c.outputs[0],b.inputs['Base Color'])
 if alpha:
  nt.links.new(c.outputs[1],b.inputs['Alpha'])
  try:m.surface_render_method='BLENDED'
  except Exception:pass
 if emit is not None:
  e=tex(name+'Emi',emit);nt.links.new(e.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=es
 m.use_backface_culling=False
 h.data.materials.clear();h.data.materials.append(m)
 return h
def hull(name,C,sz,n,idx,seed):
 # Buz bloğu: elips üstündeki rastgele noktaların dışbükey kabuğu, düz fasetli.
 rs=np.random.default_rng(seed);q=rs.normal(size=(n,3));q/=np.linalg.norm(q,axis=1)[:,None];q*=rs.uniform(.86,1.08,size=(n,1))
 h=mesh(name,[C+Vector((a*sz[0],b*sz[1],c*sz[2])) for a,b,c in q],[])
 b=bmesh.new();b.from_mesh(h.data);r=bmesh.ops.convex_hull(b,input=list(b.verts))
 bmesh.ops.delete(b,geom=[g for g in r['geom_interior'] if isinstance(g,bmesh.types.BMVert)],context='VERTS');b.to_mesh(h.data);b.free()
 fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=False
 return h
def ss(q):
 q=max(0.,min(1.,q));return q*q*(3-2*q)
# Kuyruk: iki loblu büyük tül yelpaze.
T=conv((.48,.03,0))
# Revizyon 6: kuyruk dibinde kısa lila yüzgeç kökü ve tüle uzanan ince ışınlar; tül ayrı, yarı saydam parçadır.
def vp(u,t,rot,L0,W0,ph):
 # u -1..1 genişlik, t 0..1 boy: çatallı, dalgalı, burularak açılan tül.
 L=L0*(.74+.42*abs(u)**1.2);w=W0*(.1+.95*math.sin(min(1,t*1.12)*math.pi*.5)**1.15)
 g=rot*(.35+.65*t)+.25*math.sin(t*4+ph);q=Vector((math.sin(g),0,math.cos(g)));n_=Vector((math.cos(g),0,-math.sin(g)))
 return T+Vector((0,.1,0))+Vector((0,-L*t,.16*math.sin(t*3.1+ph)-.1*t*t))+q*(u*w)+n_*((.13*math.sin(t*6.2+u*2.4+ph)+.05*math.sin(u*9+t*4))*t)
for rot,L0,W0,ph in ((.75,1.42,.62,0.),(-.7,1.12,.46,1.7)):
 for u in (-.92,-.6,-.28,0,.28,.6,.92):
  tube('FinRay',[vp(u,.62*q/9,rot,L0,W0,ph) for q in range(10)],[.021*(1-q/9)+.003 for q in range(10)],1,K=6)
 G=[[vp(a/8-1,.2*b/4,rot,L0,W0,ph) for a in range(17)] for b in range(5)]
 loft('FinRoot',G,1,.016)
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
NU,NV=25,31;G=[];
vs_=[];fs_=[];uv_=[]
for rot,L0,W0,ph in ((.75,1.42,.62,0.),(-.7,1.12,.46,1.7)):
 o=len(vs_);vs_+=[vp(a/12-1,.12+.88*b/30,rot,L0,W0,ph) for b in range(NV) for a in range(NU)]
 for b in range(NV-1):
  for a in range(NU-1):
   fs_.append((o+b*NU+a,o+b*NU+a+1,o+(b+1)*NU+a+1,o+(b+1)*NU+a));uv_+=[(a/24,b/30),((a+1)/24,b/30),((a+1)/24,(b+1)/30),(a/24,(b+1)/30)]
vl=mesh('Veil',vs_,fs_);l_=vl.data.uv_layers.new(name='UVMap')
for i,q in enumerate(uv_):l_.data[i].uv=q
for p in vl.data.polygons:p.use_smooth=True
Z=512;yy,xx=np.mgrid[0:Z,0:Z]/(Z-1);im_=np.zeros((Z,Z,4),np.float32);em=np.zeros((Z,Z,4),np.float32);em[:,:,3]=1
c0=np.array([.86,.62,1.]);c1=np.array([.52,.5,1.]);c2=np.array([.5,.95,1.]);m_=yy[:,:,None]
im_[:,:,:3]=np.where(m_<.55,c0*(1-m_/.55)+c1*(m_/.55),c1*(1-(m_-.55)/.45)+c2*((m_-.55)/.45))
fold=.5+.5*np.sin(xx*46+np.sin(yy*7)*1.6);im_[:,:,3]=(.6-.3*yy)*(.66+.42*fold);im_[:,:,3]*=np.clip((1-yy)*14+.25,0,1)
edge=np.clip((np.maximum(np.abs(xx*2-1),yy)-.965)*50,0,1);im_[:,:,3]=np.maximum(im_[:,:,3],.8*edge);im_[:,:,:3]=im_[:,:,:3]*(1-edge[:,:,None])+np.array([.85,.95,1])*edge[:,:,None]
em[:,:,:3]=im_[:,:,:3]*.36;rs_=np.random.default_rng(46);pts_=[]
for it in range(900):                                           # beş köşeli yıldızlar, üst üste binmeden
 cx_,cy_=rs_.uniform(.06,.94),rs_.uniform(.1,.95);r_=float(rs_.choice([.018,.026,.045],p=[.45,.35,.2]))
 if any(math.hypot(cx_-a,cy_-b)<r_*1.3+c*1.3+.015 for a,b,c in pts_) or len(pts_)>54:continue
 pts_.append((cx_,cy_,r_));dx,dy=xx-cx_,(yy-cy_)*1.15;an=np.arctan2(dx,dy)+rs_.uniform(0,1.2);rr=np.hypot(dx,dy)
 k_=np.abs(np.mod(an/(2*math.pi)*5,1)-.5)*2;s_=np.clip((r_*(.42+.58*k_**1.6)-rr)/.004,0,1);hl=np.exp(-(rr/(r_*.9))**2)*.35
 im_[:,:,:3]=im_[:,:,:3]*(1-s_[:,:,None])+np.array([1,.97,.8])*s_[:,:,None];im_[:,:,3]=np.maximum(im_[:,:,3],s_);em[:,:,:3]=np.maximum(em[:,:,:3],np.array([1,.93,.7])*np.maximum(s_,hl)[:,:,None])
skin(vl,'Veil',np.clip(im_,0,1),np.clip(em,0,1),1.6,.35)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'koi_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'koi_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons),[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
