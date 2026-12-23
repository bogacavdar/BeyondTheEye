import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Güneşyele Yavrusu (Aslan gölgesi): dört ayaklı aslan yavrusu. Altın post, alev turuncusu iri yele, sıcak beyaz
# ağız, koyu bronz arka pençeler; gözler kehribar ışık (m_eye). Ön bacaklar ArmL/ArmR: dirsekten aşağı, iri pençeleri
# m_claw (saldırıda uyarı rengi).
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
NAMES=['Silver','Night','Void','Trim','Ember','Talons']
mats=[mat('Silver','d6a03e',.1),mat('Night','6e3e1c',.1),mat('Void','e47620'),mat('Trim','f6ead2',.1),mat('Ember','ffd66e',0,3),mat('Talons','ffb448',.3,.4)]
S=.72
FL=.93
ZC=.05
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S+ZC
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
# Gövde: Hunyuan hacmi. Bölgeler (Hunyuan ekseni): kabuk üstü turkuaz, kabuğun en geniş yerinde gümüş kenar,
# altta koyu mavi karın, bacak uçları koyu mavi, göz küreleri açık gümüş, göz sapları koyu.
data=np.load(root/'vol0.npz')
torso=mesh('Torso',[conv(v) for v in data['v']],data['f'].tolist())
fix(torso)
mod(torso,'SMOOTH',factor=.6,iterations=18)   # hamur gibi topaklı yüzey kalmasın
mod(torso,'DECIMATE',ratio=min(1,9000/max(1,len(torso.data.polygons))))
fix(torso)
allmats(torso)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 H=Vector((-.16,.42,.5))
 if (Vector((x,y,z))-H).length<.6 and z<.82:k=2           # yele
 if x>.5 and y>-.1:k=2                                    # kuyruk püskülü
 if z>.72 and .08<y<.66 and abs(x+.16)<.27:k=0            # yüz altın post
 if z>.82 and y<.36 and abs(x+.16)<.2:k=3                 # ağız
 if y<-.72:k=1                                            # arka pençeler
 p.material_index=k
 p.use_smooth=True
import bmesh
bm=bmesh.new();bm.from_mesh(torso.data);bm.faces.ensure_lookup_table()
nb=[[g.index for e in f.edges for g in e.link_faces if g is not f] for f in bm.faces]
bm.free()
ks=[p.material_index for p in torso.data.polygons]
for it in range(3):
 nk=[]
 for k,n in zip(ks,nb):
  c=np.bincount([ks[q] for q in n],minlength=6)
  nk.append(int(c.argmax()) if c.max()*2>len(n) else k)
 ks=nk
for p,k in zip(torso.data.polygons,ks):p.material_index=k
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(torso,dg)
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
def frame(axis):
 e1=axis.cross(Vector((1,0,0)) if abs(axis.x)<.9 else Vector((0,1,0))).normalized()
 return e1,axis.cross(e1)
def petal(C,axis,ang,r0,length,width,tilt,cup,lip,idx,th=.01):
 e1,e2=frame(axis)
 rad=e1*math.cos(ang)+e2*math.sin(ang)
 tang=axis.cross(rad)
 d=axis*math.cos(tilt)+rad*math.sin(tilt)
 n=rad*math.cos(tilt)-axis*math.sin(tilt)
 NU,NV=6,6
 v=[]
 for b in range(NV):
  t=b/(NV-1)
  w=width*(.3+.7*math.sin(math.pi*min(t*.78+.12,1)))
  for a in range(NU):
   u=a/(NU-1)*2-1
   v.append(C+rad*r0+d*(length*t)+tang*(w*u)-n*(cup*(2*u*u-1))+n*(lip*t**3))
 fs=[(b*NU+a,b*NU+a+1,(b+1)*NU+a+1,(b+1)*NU+a) for b in range(NV-1) for a in range(NU-1)]
 h=mesh('Petal',v,fs)
 mod(h,'SOLIDIFY',thickness=th,offset=0)
 fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def rose(C,axis,k,deep=1.0):
 blob('Bud',C+axis*.06*k,(.06*k,.06*k,.095*k),axis.to_track_quat('Z','Y').to_euler(),3)
 for i,(cnt,r0,ln,wd,tl,cp,lp) in enumerate([(4,.02,.12,.065,.22,.012,0),(5,.04,.16,.09,.5,.018,.01),(6,.06,.19,.115,.85,.02,.025),(7,.08,.2,.13,1.18,.018,.045)]):
  for q in range(cnt):
   petal(C,axis,2*math.pi*q/cnt+i*.9,r0*k,ln*k,wd*k,tl*deep,cp*k,lp*k,3)
def cast(o,d):
 return bvh.ray_cast(Vector(o),Vector(d))
def top(sx,sz):
 return cast(conv((sx,2,sz)),(0,0,-1))
def front(sx,sy):
 return cast(conv((sx,sy,2)),(0,-1,0))
def crystal(C,axis,h,r):
 # Altıgen zümrüt kristal: kökü kabuğa gömülü, ucu dışa doğru.
 q=axis.to_track_quat('Z','Y').to_euler()
 bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r,radius2=r*.35,depth=h,location=C+axis*(h*.35))
 a=bpy.context.object;a.rotation_euler=q;a.data.materials.append(mats[4])
 bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r*.35,radius2=0,depth=h*.35,location=C+axis*(h*1.02))
 b=bpy.context.object;b.rotation_euler=q;b.data.materials.append(mats[4])
def rear(sx,sy):
 return cast(conv((sx,sy,-2)),(0,1,0))
# Gözler: yüzde iki kehribar ışık.
for sx in (-1,1):
 hit=front(-.16+sx*.1,.47)
 assert hit[0] is not None,sx
 blob('Eye',hit[0]+Vector((0,-.01,0)),(.045,.03,.028),(0,0,sx*.25),4,2)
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
# Güneş yelesi: yüzün çevresini 360 derece saran üç kat kalın alev tutamı; içten dışa uzayıp arkaya kıvrılır, ucu
# incelir (önden ve yukarıdan güneş halesi). Renk lava.py'de kökte koyu kor turuncusu, uçta altın.
Hc=conv((-.16,.42,.42))
def ray(a,L,W,back_,wav,Rq):
 d=Vector((math.cos(a),-back_,math.sin(a))).normalized();h=bvh.ray_cast(Hc+d*1.2,-d)
 if h[0] is None or (h[0]-Hc).length>.62:return
 L=L*(1-.42*max(0,-math.sin(a)));B=h[0]-d*.07;sd_=Vector((-math.sin(a),0,math.cos(a)));n=14;P_=[];W_=[];H_=[]
 for i in range(n+1):
  t=i/n;P_.append(B+d*(L+.07)*t+sd_*(wav*math.sin(t*6.6)*t**.7)+Vector((0,-.05*t*t,0)));W_.append(max(.003,W*(1-t)**.85*(1+.12*math.sin(t*6))));H_.append(max(.003,Rq*(1-t)**.8))
 sweep('Ray',P_,sd_,W_,H_,2,8)
# Revizyon 6: güneş ışınları. Uzun düz ve kısa dalgalı ışınlar sırayla dizilir; arkada ikinci kat boşlukları doldurur.
for i in range(12):
 a=2*math.pi*i/12+math.pi/2;ray(a,.36,.082,.16,0,.042);ray(a+math.pi/12,.24,.062,.1,.032,.038)
for i in range(12):ray(2*math.pi*(i+.25)/12,.27,.075,.62,.02,.04)
for i in range(18):ray(2*math.pi*i/18,.12,.05,-.05,.012,.03)
# Burun: koyu bronz.
hit=front(-.16,.33)
if hit[0] is not None:blob('Nose',hit[0]+Vector((0,-.005,0)),(.05,.03,.035),(0,0,0),1,2)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Ön bacaklar: dirsekten aşağı altın bacak, sıcak beyaz bilek tüyü, koyu bronz avuç ve dört m_claw tırnak.
arms=[]
for sd,name,xc,xp in ((-1,'ArmL',-.37,-.41),(1,'ArmR',.08,.09)):
 Pv=conv((xc,-.3,.34))
 Kn=conv((xc,-.62,.4));Pw=conv((xp,-.77,.48))
 kids=[tube('Leg',[Pv,Pv.lerp(Kn,.5),Kn,Pw],[.1,.085,.07,.07],0,K=12),
       blob('Fluff',Kn.lerp(Pw,.5),(.08,.08,.07),(0,0,0),0,2),
       blob('Paw',Pw+Vector((0,.03,-.02)),(.1,.13,.06),(0,0,0),1,3)]
 for q in (-1.5,-.5,.5,1.5):
  c=Pw+Vector((q*.04,.13,-.03))
  kids.append(tube('Claw',[c,c+Vector((0,.04,-.005)),c+Vector((0,.065,-.03))],[.022,.016,.006],5,K=6))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 bpy.context.view_layer.objects.active=kids[0]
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
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'cub_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'cub_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
