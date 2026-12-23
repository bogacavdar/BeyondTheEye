import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Gülburun Köstebek: gövde Hunyuan hacminden; sırtta yosunlu taş kabuk ve plaka sırtları, plakalar arasında
# zümrüt kor kristaller, kabukta küçük güller, pembe uzun burun ve ucunda açmış gül gibi yıldız burun,
# yeşil kor gözler. Ön ayaklar (ArmL/ArmR) gül kırmızısı uzun pençeli kürek ayaklardır.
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
NAMES=['Fur','Stone','Void','Trim','Ember','Talons']
mats=[mat('Fur','6b5f55'),mat('Stone','8a8880'),mat('Void','101414'),mat('Trim','ec6c9a',0,.3),mat('Ember','c0ff70',0,3),mat('Talons','a3345c',0,.3)]
S=.9
FL=.62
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
pivots=[Vector(),conv((-.32,-.34,.2)),conv((.32,-.34,.2))]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(10000 if not j else 900)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  k=0
  if not j:
   shell=y>-.32 and (z<.46 or y>.3)
   if shell:k=1                        # yosunlu taş kabuk
  p.material_index=k
  p.use_smooth=True
 parts.append(obj)
torso,armL,armR=parts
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
# Plaka sırtları: kabuğun üstünde enine taş kabartmalar; üstten bakan oyun kamerası plakaları buradan okur.
for zk in (-.56,-.36,-.15,.06,.26,.42):
 pts=[]
 for i in range(17):
  sx=-.4+.8*i/16
  h=top(sx,zk)
  if h[0] and back(h[0])[1]>-.24 and h[1].z>.15:pts.append(h[0]+h[1]*.012)
 if len(pts)>4:tube('Ridge',pts,[.03]*len(pts),1,K=6)
# Plakalar arasında zümrüt kor kristaller (sırt hattında ve iki yanda).
for sx,sz,h,r in [(0,-.46,.2,.05),(0,-.25,.24,.055),(0,-.04,.22,.05),(0,.16,.17,.045),(-.2,-.3,.13,.035),(.2,-.3,.13,.035),(-.22,-.08,.12,.032),(.22,-.08,.12,.032),(.05,-.47,.12,.03),(-.06,-.24,.13,.032)]:
 hit=top(sx,sz)
 if hit[0]:crystal(hit[0]-hit[1]*.02,(hit[1]+Vector((0,0,.6))).normalized(),h,r)
# Kabukta küçük güller.
for sx,sz,k in [(-.27,-.46,.36),(.29,.1,.32),(-.3,.14,.28)]:
 hit=top(sx,sz)
 if hit[0]:
  nrm=(hit[1]+Vector((0,0,.2))).normalized()
  blob('Cushion',hit[0],(.08*k,.08*k,.08*k),(0,0,0),1,2)
  rose(hit[0]+nrm*.04*k,nrm,k,.72)
# Burun: başın önünden öne uzanan kısa kürklü hortum, pembe uç; ucunda öne açmış gül gibi yıldız burun.
H=front(0,-.06)[0]
assert H is not None
fw=Vector((0,1,0));dn=Vector((0,0,-1))
pts=[H-fw*.07,H+fw*.05+dn*.005,H+fw*.12+dn*.02]
tube('Snout',pts,[.085,.07,.06],0,K=10)
tp=[pts[-1]-fw*.01,H+fw*.17+dn*.035,H+fw*.2+dn*.05]
tube('SnoutTip',tp,[.06,.055,.05],3,K=10)
tip=tp[-1];ax=(Vector((0,1,-.25))).normalized()
blob('NoseRing',tip,(.075,.07,.07),(0,0,0),3,2)   # Revizyon 1: burun gülü %35 büyük
# Gözler: başın iki yanında küçük yeşil kor.
for s in (-1,1):
 hit=front(s*.13,.06)
 if hit[0]:blob('Eye',hit[0]+hit[1]*.004,(.028,.022,.02),(0,0,s*.4),4,2)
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
# Revizyon 6: gül çanağı. Yapraklar başın çevresinden kök alır; üsttekiler geriye yatar, yüz açık kalır.
CC=H-fw*.13+Vector((0,0,.05));np.save(root/'cup.npy',np.array([*CC]))
def headr(a):
 d=Vector((math.cos(a),0,math.sin(a)));h=bvh.ray_cast(CC+d*.8,-d)
 return min(.3,max(.13,(h[0]-CC).length)) if h[0] is not None else .2
def cuppetal(a,r0,L,W,tilt,curl,back_):
 rad=Vector((math.cos(a),0,math.sin(a)));tang=Vector((-math.sin(a),0,math.cos(a)))
 up_=max(0,math.sin(a));tl=tilt+.5*up_;L=L*(1-.12*up_)
 if rad.z<0:L=min(L,max(.12,(CC.z+rad.z*r0-.07)/max(.05,-rad.z*math.sin(tl))))
 P=CC+rad*r0-fw*back_;G=[]
 for b in range(10):
  t=b/9;w=W*(.42+.58*math.sin(math.pi*min(1,t*.72+.14)))*(1-.28*max(0,t-.8)/.2)
  g=tl-.35*(1-t)+curl*max(0,t-.55)/.45
  if b:P=P+(fw*math.cos(g)+rad*math.sin(g))*(L/9)
  n_=rad*math.cos(g)-fw*math.sin(g);row=[]
  for q in range(9):
   u=q/4-1;row.append(P+tang*(w*u)-n_*(W*.34*u*u*(1-.5*t))+(fw*math.cos(g)+rad*math.sin(g))*(-.05*W*8*abs(u)**3*(t>.85)*.3)+n_*(.012*math.sin(u*7+a*3)*t))
  G.append(row)
 return loft('CupPetal',G,3,.022)
for cnt,L,W,tl,cu,o,bk,dr in ((9,.40,.19,1.12,.75,0,.07,.0),(8,.33,.165,.86,.6,.35,.02,.0),(7,.25,.135,.62,.45,.1,-.03,.0)):
 for q in range(cnt):
  a=2*math.pi*q/cnt+o+math.pi/2;cuppetal(a,headr(a)-.025+dr,L,W,tl,cu,bk)
# Çanağın dibinde kürkü saran küçük taç yaprakları: çanak başa doğal bağlanır.
for q in range(10):
 a=2*math.pi*(q+.5)/10;rad=Vector((math.cos(a),0,math.sin(a)))
 slab(CC-fw*.1+rad*(headr(a)+.02),(rad-fw*.5),-fw+rad*.8,.07,.12,.02,1,40+q,6,'Sepal')
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Ön ayaklar: gövdenin içinden inen kalın ön kol, yere basan kürek ayak ve öne kıvrılan dört uzun pençe.
# Oyunda kollar boştayken x=.25, z=±.25 (YXZ) döner; ayaklar bu duruşta yere basacak biçimde ters döndürülür.
for side,arm in ((-1,armL),(1,armR)):
 P=arm.location.copy()
 W=conv((side*.33,-.5,.22));C=conv((side*.34,-.585,.29))
 kids=[tube('Forearm',[P+Vector((0,-.02,.08)),W,C+Vector((0,-.02,.02))],[.1,.095,.085],0,K=10),
       blob('Paw',C+Vector((0,.03,0)),(.15,.13,.05),(0,0,0),0,2)]
 for i,o in enumerate((-.09,-.03,.03,.09)):
  b=C+Vector((o,.12,.0))
  L=.22-.03*abs(o)/.09
  cl=[b,b+Vector((o*.25,L*.45,.025)),b+Vector((o*.4,L*.85,.0)),b+Vector((o*.45,L,-.04))]
  kids.append(tube('Claw',cl,[.032,.026,.016,.005],5,K=6))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 R=Matrix.Rotation(.25,3,'X')@Matrix.Rotation(.25*side,3,Vector((0,-1,0)))
 for v in arm.data.vertices:v.co=R.transposed()@v.co
 fix(arm)
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'mole_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'mole_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
