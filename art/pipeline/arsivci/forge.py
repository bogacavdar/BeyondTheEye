import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Arşivci (Başak kâhini): nane yeşili katmanlı bilge cüppesi, fildişi ön panelde altın başak filigranı, altın kenar
# ve etek şeritleri. Göğüste açık altın kaplı kitap, sayfaları nane ışığıyla parlar. Porselen baş, yuvarlak altın
# gözlük ardında gözler m_eye; uzun nane külah, altın bant. Kitabı tutan porselen eller ArmL/ArmR, m_claw.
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
def mat(name,hexcolor,metal=0,glow=0):
 m=bpy.data.materials.new(name)
 m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 color=tuple((i/255)**2.2 for i in bytes.fromhex(hexcolor))+(1,)
 b.inputs['Base Color'].default_value=color
 b.inputs['Metallic'].default_value=metal
 b.inputs['Roughness'].default_value=.6
 if glow:
  b.inputs['Emission Color'].default_value=color
  b.inputs['Emission Strength'].default_value=glow
 return m
NAMES=['Robe','Silver','Void','Trim','Ember','Talons']
mats=[mat('Robe','f4eedf'),mat('Silver','eef2ee',.1),mat('Void','9fdcc4'),mat('Trim','e8c060',.4),mat('Ember','c8fff0',0,3),mat('Talons','d8e8e4',.6,.4)]
S=1.12
FL=.95
ZC=0
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S+ZC
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
parts=[]
def drape(obj,TOP=1.45,FLARE=.18):
 # Etek kenarı düzgün bir elipse çekilir, sonra omuzdan eteğe inen kumaş kıvrımları açılır.
 n=len(obj.data.vertices);co=np.zeros(n*3);obj.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)
 low=co[:,2]<.5;cx,cy=co[low,0].mean(),co[low,1].mean()
 dx,dy=co[:,0]-cx,co[:,1]-cy;ang=np.arctan2(dx,dy);r=np.hypot(dx,dy)
 B=48;bi=((ang+np.pi)/(2*np.pi)*B).astype(int)%B
 band=(co[:,2]>.22)&(co[:,2]<.36)
 ref=np.array([r[band&(bi==b)].max() if (band&(bi==b)).any() else np.nan for b in range(B)])
 ref=np.where(np.isnan(ref),np.nanmedian(ref),ref)
 ref=np.convolve(np.r_[ref[-3:],ref,ref[:3]],np.ones(7)/7,'valid')
 hz=(co[:,2]/.04).astype(int)
 for h in range(int(.32/.04)+1):
  sel=(hz==h)&(co[:,2]<.32)
  for b in range(B):
   s2=sel&(bi==b)
   if not s2.any():continue
   z=co[s2,2].mean();target=ref[b]*(1+FLARE*((.32-z)/.32)**1.3)
   w=smooth_np((.34-co[s2,2])/.14)
   r[s2]*=1+(target/r[s2].max()-1)*w
 co[:,0]=cx+np.sin(ang)*r;co[:,1]=cy+np.cos(ang)*r
 obj.data.vertices.foreach_set('co',co.ravel());obj.data.update()
 # Etek bölgesi yumuşatılır; açısal kademeler ve erimiş görünüm kalkar.
 vg=obj.vertex_groups.new(name='Hem')
 for i,z in enumerate(co[:,2]):
  w=float(smooth_np((.45-z)/.3))
  if w>0:vg.add([i],w,'REPLACE')
 mod(obj,'SMOOTH',factor=.9,iterations=24,vertex_group='Hem')
 co=np.zeros(n*3);obj.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)
 dx,dy=co[:,0]-cx,co[:,1]-cy;ang=np.arctan2(dx,dy);r=np.hypot(dx,dy)
 a=ang+.45*np.sin(3*ang)
 depth=np.clip((TOP-co[:,2])/TOP,0,1)
 amp=(.014+.06*depth)*smooth_np((TOP+.03-co[:,2])/.5)
 r+=amp*((.5+.5*np.cos(16*a))**1.6-.35)
 co[:,0]=cx+np.sin(ang)*r;co[:,1]=cy+np.cos(ang)*r
 co[:,2]=np.where(co[:,2]<.05,co[:,2]*.3,co[:,2])
 obj.data.vertices.foreach_set('co',co.ravel());obj.data.update()
def smooth_np(a):
 a=np.clip(a,0,1);return a*a*(3-2*a)
data=np.load(root/'vol0.npz')
torso=mesh('Torso',[conv(v) for v in data['v']],data['f'].tolist())
fix(torso)
mod(torso,'SMOOTH',factor=.6,iterations=16)   # Hunyuan cüppesindeki derin oluklar kararmasın
mod(torso,'REMESH',mode='VOXEL',voxel_size=.014)   # yumuşatmada içe kıvrılan yüzler (kara leke) temiz kabukla yenilenir
mod(torso,'SMOOTH',factor=.8,iterations=30)   # ince dalgalanma yandan ışıkta kara gölge yapıyordu
# drape kapalı: Hunyuan cüppesinde kıvrımlar kendiliğinden var, ek kıvrım kara çizgi yapıyor
mod(torso,'SMOOTH',factor=.6,iterations=10)   # kıvrımlar kara çizgi bırakmasın
mod(torso,'DECIMATE',ratio=min(1,10000/max(1,len(torso.data.polygons))))
fix(torso)
allmats(torso)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 k=2                                                     # nane yeşili cüppe
 if abs(x)<.17 and z>.05 and y<.26:k=0                   # fildişi ön panel
 if .17<=abs(x)<.21 and z>.05 and y<.26:k=3              # panel kenarında altın şerit
 if y<-.86:k=3                                           # altın etek şeridi
 if y>.6 and z>.08 and abs(x)<.16:k=3                    # önde altın yaka
 p.material_index=k
 p.use_smooth=True
# Renk sınırları tırtıklı saçak gibi durmasın: komşu yüzlerin çoğunluğuna göre düzelt.
bm=bmesh.new();bm.from_mesh(torso.data);bm.faces.ensure_lookup_table()
nb=[[g.index for e in f.edges for g in e.link_faces if g is not f] for f in bm.faces]
bm.free()
ks=[p.material_index for p in torso.data.polygons]
for it in range(4):
 nk=[]
 for kk,n in zip(ks,nb):
  c=np.bincount([ks[q] for q in n],minlength=6)
  nk.append(int(c.argmax()) if c.max()*2>len(n) else kk)
 ks=nk
for p,kk in zip(torso.data.polygons,ks):p.material_index=kk
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(torso,dg)
def front(sx,sy):
 return bvh.ray_cast(conv((sx,sy,2)),Vector((0,-1,0)))
def top(sx,sz):
 return bvh.ray_cast(conv((sx,2,sz)),Vector((0,0,-1)))
def blob(name,loc,size,rot,idx,sub=3):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
 a=bpy.context.object;a.name=name;a.scale=size;a.rotation_euler=rot;a.data.materials.append(mats[idx])
 for p in a.data.polygons:p.use_smooth=True
 return a
def tube(name,pts,radii,idx,K=8):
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
# Porselen baş: boyundan yükselen pürüzsüz yüz, yuvarlak altın gözlük, ardında gözler m_eye; uzun nane külah.
Nk=conv((0,.7,-.02))
blob('Neck',Nk,(.09,.09,.1),(0,0,0),1,2)
Hd=conv((0,.86,.02))
blob('Head',Hd,(.18,.19,.21),(0,0,0),1,3)
blob('Nose',Hd+Vector((0,.195,-.02)),(.022,.03,.04),(0,0,0),1,2)
for sd in (-1,1):
 E=Hd+Vector((sd*.072,.175,.035))
 blob('Eye',E,(.03,.01,.02),(0,0,0),4,2)
 bpy.ops.mesh.primitive_torus_add(major_radius=.055,minor_radius=.011,location=E+Vector((0,.012,0)),rotation=(math.pi/2,0,0))
 t=bpy.context.object;t.data.materials.append(mats[3])
tube('Bridge',[Hd+Vector((-.02,.2,.035)),Hd+Vector((0,.205,.04)),Hd+Vector((.02,.2,.035))],[.007,.007,.007],3,K=6)
tube('Cap',[Hd+Vector((0,-.01,.12)),Hd+Vector((0,-.015,.25)),Hd+Vector((0,-.02,.4))],[.185,.18,.16],2,K=16)
bpy.ops.mesh.primitive_torus_add(major_radius=.188,minor_radius=.02,location=Hd+Vector((0,-.01,.15)))
t=bpy.context.object;t.data.materials.append(mats[3])
blob('CapTop',Hd+Vector((0,-.02,.4)),(.16,.16,.045),(0,0,0),3,2)
# Açık kitap: göğüs önünde V açılmış iki altın kapak, üstünde nane ışığıyla parlayan sayfa blokları ve ortada ip.
Bk=conv((0,.38,.32))
for sd in (-1,1):
 bpy.ops.mesh.primitive_cube_add(size=1,location=Bk+Vector((sd*.17,0,.01)),rotation=(0,sd*.18,0))
 c=bpy.context.object;c.scale=(.34,.36,.018);c.data.materials.append(mats[3])
 bpy.ops.mesh.primitive_cube_add(size=1,location=Bk+Vector((sd*.165,0,.035)),rotation=(0,sd*.14,0))
 g=bpy.context.object;g.scale=(.31,.33,.035);g.data.materials.append(mats[1])
tube('Spine',[Bk+Vector((0,-.17,.0)),Bk+Vector((0,.17,.0))],[.02,.02],3,K=8)
tube('Ribbon',[Bk+Vector((0,.1,.05)),Bk+Vector((.01,.19,-.05)),Bk+Vector((-.01,.21,-.2))],[.012,.01,.008],4,K=6)
bpy.ops.object.select_all(action='DESELECT')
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
# Revizyon 6: parşömen yolu: kitabın ortasından çıkar, yüzün yanından geçip başın arkasını dolanır, önde yukarıda rulo olur.
SP=[Bk+Vector((.06,-.02,.05)),Bk+Vector((.2,.05,.13)),Hd+Vector((.4,.24,-.28)),Hd+Vector((.5,-.04,-.12)),Hd+Vector((.33,-.36,.04)),Hd+Vector((-.03,-.48,.15)),Hd+Vector((-.38,-.32,.23)),Hd+Vector((-.5,.02,.3)),Hd+Vector((-.4,.26,.36))]
NS=72;SC=curve(SP,NS);WS=interp([.1,.13,.16,.17,.17,.17,.17,.16,.15],NS);SG=[]
for i in range(NS+1):
 t=(SC[min(i+1,NS)]-SC[max(i-1,0)]).normalized();o_=SC[i]-Vector((Hd.x,Hd.y,SC[i].z));o_=o_.normalized() if o_.length>.01 else Vector((0,1,0))
 e=ss(i/NS*5);s_=(Vector((0,0,1))-o_*.55)*e+Vector((0,1,.2))*(1-e);s_=(s_-t*s_.dot(t)).normalized()
 SG.append([SC[i]+s_*(WS[i]*(u/4-1)*(1+.03*math.sin(i*.9)))+o_*(.02*math.sin(u*.8+i*.35)) for u in range(9)])
ed=[SG[i][0] for i in range(NS+1)],[SG[i][-1] for i in range(NS+1)]
for q in ed:tube('ScrollEdge',q,[.012]*len(q),3,K=6)
# Uçtaki rulo ve altın çubuğu.
aR=(SG[-1][-1]-SG[-1][0]).normalized();cR=(SG[-1][-1]+SG[-1][0])*.5
tube('ScrollRod',[cR-aR*.21,cR-aR*.19,cR+aR*.19,cR+aR*.21],[.02,.03,.03,.02],3,K=10)
for q in (-1,1):blob('Knob',cR+aR*(q*.22),(.036,.036,.036),(0,0,0),3,2)
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: yenin içinden kitaba uzanan porselen önkol ve eller m_claw; kitabın iki yanını tutar.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.4,.22,.08))
 M=conv((sd*.36,.36,.3))
 kids=[blob('Elbow',Pv,(.07,.07,.07),(0,0,0),2,2),tube('Fore',[Pv,Pv.lerp(M,.5),M],[.07,.06,.05],2,K=12)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.06,minor_radius=.014,location=M,rotation=(math.pi/2,0,0))
 t=bpy.context.object;t.data.materials.append(mats[3]);kids.append(t)
 Pc=M+Vector((0,.05,.0))
 kids.append(blob('Palm',Pc,(.05,.06,.035),(0,0,0),5,3))
 for zo in (-.025,-.008,.008,.025):
  pts=[Pc+Vector((0,.03,zo))]
  for i in range(1,5):
   tt=i/4;pts.append(Pc+Vector((-sd*.07*tt,.04+.02*tt,zo*(1+.2*tt))))
  kids.append(tube('Finger',pts,[.014-.006*i/4 for i in range(5)],5,K=6))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 bpy.context.view_layer.objects.active=kids[1]
 bpy.ops.object.join()
 w=bpy.context.object;w.name=name
 fix(w)
 idx=[NAMES.index(m.name) for m in w.data.materials]
 new=[idx[p.material_index] for p in w.data.polygons]
 w.data.materials.clear();allmats(w)
 for p,k in zip(w.data.polygons,new):p.material_index=k
 w.data.transform(Matrix.Translation(-Pv));w.location=Pv
 arms.append(w)
armL,armR=arms
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
tE=(SC[-1]-SC[-3]).normalized();nE=aR.cross(tE).normalized();roll=[]
for j in range(1,26):
 th_=j*.42;r_=.085-.0022*j;ce=cR+nE*.085;w_=(-nE*math.cos(th_)+tE*math.sin(th_))*r_
 roll.append([ce+w_+aR*(WS[-1]*(u/4-1)) for u in range(9)])
vl=loft('Veil',SG+roll,None,.008)
h_,w_=1024,128;im_=np.ones((h_,w_,4),np.float32);rs_=np.random.default_rng(23);yy,xx=np.mgrid[0:h_,0:w_]
im_[:,:,:3]=np.array([1.,.9,.66]);im_[:,:,:3]*=(1-.16*np.abs(xx/w_*2-1)**3)[:,:,None]*(1+.03*np.sin(yy*.05)*np.sin(xx*.09))[:,:,None]
ink=np.array([.2,.09,.05])
for y0 in range(14,h_-10,17):                                  # enine yazı satırları: kelime kelime mürekkep
 x_=16
 if (y0//17)%9==4:
  c_=(np.hypot((yy-y0)*1.0,(xx-64)*1.0)<9)&(np.hypot(yy-y0,xx-64)>4);im_[c_,:3]=(.75,.45,.1);continue   # altın mühür
 while x_<w_-22:
  l_=int(rs_.integers(9,24));l_=min(l_,w_-16-x_);im_[y0:y0+6,x_:x_+l_,:3]=ink
  for g_ in range(x_+3,x_+l_-2,6):im_[y0-3:y0+int(rs_.integers(6,10)),g_:g_+2,:3]=ink
  x_+=l_+6
skin(vl,'Veil',im_,im_,.4,.7,False)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'archivist_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'archivist_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
