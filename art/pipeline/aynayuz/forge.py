import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Aynayüz: İkizler'in gölgesi. Gövde ve kollar Hunyuan hacminden; bedenin bir yarısı gümüş, öbür yarısı gece mavisi.
# Önde soluk gümüş ayna maske, arkada karanlık ikiz maske (ikisinde de ışıyan gözler), göğüste ışıyan İkizler
# işareti, başta geriye savrulan rüzgâr tutamları, ellerde uzun bıçak pençeler (hazırlıkta uyarı rengine geçer).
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
mats=[mat('Silver','c4ccd8',.6),mat('Night','26346a',.4),mat('Void','121624'),mat('Trim','aacdf0',0,.3),mat('Ember','bfe6ff',0,3),mat('Talons','9fb6d8',.6,.3)]
S=1.1
FL=.9
ZC=.33
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S+ZC
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
parts=[]
pivots=[Vector(),conv((-.45,.38,.33)),conv((.45,.38,.33))]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(7000 if not j else 1500)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  # İkizlik: bedenin sol yarısı gümüş, sağ yarısı gece mavisi.
  p.material_index=(0 if x<0 else 1) if not j else j-1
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
def rear(sx,sy):
 return cast(conv((sx,sy,-2)),(0,1,0))
def surf(xb,zb):
 h=cast((xb,3,zb),(0,-1,0))
 assert h[0] is not None,(xb,zb)
 return h[0]+h[1]*.012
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
# Ön ayna maske (soluk gümüş) ve arka ikiz maske (karanlık); ikisinde de ışıyan gözler.
for look,fn,idx in ((1,front,3),(-1,rear,2)):
 hit=fn(0,.85)
 assert hit[0] is not None
 Y=Vector((0,look,0))
 M=hit[0]-Y*.015
 K=1.6 if look>0 else 1.0               # Revizyon 3: ön maske kamerada okunsun diye %60 büyük
 if look>0:blob('MaskRim',M-Y*.01,(.13*K,.03*K,.15*K),(0,0,0),2,3)   # Revizyon 3: maskeyi gövdeden ayıran koyu çerçeve
 if look<0:blob('Mask',M,(.12*K,.035*K,.14*K),(0,0,0),idx,3)
 else:
  # Revizyon 4 (Astra): büyük, parçalı ayna yüz. Her cam parçası ayrı yüzeydir, farklı açıyla ışığı kırar; kenar
  # parçaları siluetten dışarı taşar.
  M=M+Vector((0,.05,.03));RX,RZ=.35,.41
  blob('MirrorBack',M-Y*.03,(RX*.98,.07,RZ*.98),(.38,0,0),2,3)
  rs=np.random.default_rng(12)
  def pane(poly,th=.022):
   c_=np.mean(poly,0);r2=(c_**2).sum()
   P3=[]
   tx,tz=rs.uniform(-.2,.2,2)
   for p_ in poly:
    q_=c_+(p_-c_)*.93
    P3.append(M+Vector((q_[0]*RX,.085*(1-min(1,r2)*.8)+(q_[0]-c_[0])*tx*.6+(q_[1]-c_[1])*tz*.6-.4*q_[1]*RZ,q_[1]*RZ)))
   n_=len(P3);faceted('Pane',P3+[w-Vector((0,th+.02,0)) for w in P3],[tuple(range(n_)),tuple(range(n_,2*n_))[::-1]]+[(i,(i+1)%n_,n_+(i+1)%n_,n_+i) for i in range(n_)],(3,1,3,1,3,3,1)[len([o for o in bpy.data.objects if o.name.startswith('Pane')])%7])   # parçalar ikizinin iki yarısını da yansıtır: gümüş ve buz
  def pol(r_,a_):return np.array([math.cos(a_)*r_,math.sin(a_)*r_])
  A0=[2*math.pi*i/6+rs.uniform(-.15,.15) for i in range(6)];R0_=[rs.uniform(.72,.8) for _ in range(6)]
  A1=[2*math.pi*i/6+rs.uniform(-.12,.12) for i in range(6)];R1_=[rs.uniform(1.04,1.2) for _ in range(6)]
  pane([pol(R0_[i],A0[i]) for i in range(6)])
  for i in range(6):
   j=(i+1)%6;aj=A0[j]+(2*math.pi if j==0 else 0);bj=A1[j]+(2*math.pi if j==0 else 0)
   pane([pol(R0_[i],A0[i]),pol(R1_[i],A1[i]),pol(R1_[j],bj),pol(R0_[j],aj)])
   continue
   mid=(A1[i]+bj)/2
   pane([pol(R1_[i],A1[i]),pol(rs.uniform(.98,1.22),A1[i]+.06),pol(rs.uniform(1.05,1.2),mid)])
   pane([pol(R1_[i],A1[i]),pol(1.02,mid),pol(R1_[j],bj)])
   pane([pol(R1_[j],bj),pol(rs.uniform(1.0,1.15),mid+.05),pol(rs.uniform(.98,1.3),bj-.05)])
  M=M+Vector((0,.075,.03))
 if look>0:np.save(root/'face.npy',np.array([[*(M+Vector((s*.07*K,.03*K,.025*K)))] for s in (-1,1)]))
 for s in (-1,1):
  blob('Eye',M+Vector((s*(.07 if look>0 else .052)*K,look*.03*K,.025*K)),(.036*K*(1.45 if look>0 else 1),.016*K,.02*K*(1.2 if look>0 else 1)),(0,0,0),4,2)
# Göğüste İkizler işareti: iki dikme, üstte ve altta iki yay.
hit=front(0,.5)
assert hit[0] is not None
cz=hit[0].z
for s in (-1,1):
 tube('Glyph',[surf(s*.05,cz+t) for t in (-.11,-.04,.04,.11)],[.017]*4,4,K=6)
for e in (-1,1):
 tube('Glyph',[surf(u,cz+e*(.115+.035*(1-(u/.1)**2))) for u in (-.1,-.05,0,.05,.1)],[.015]*5,4,K=6)
# Revizyon 4 (Astra): omuzlar ikiz ama zıt: gümüş omuzda iç içe üç yuvarlak cilalı kubbe, gece omuzda sivri kırık ayna dikenleri.
PL=conv((-.5,.5,.3));PR=conv((.48,.48,.3))
blob('Dome',PL+Vector((-.06,0,.06)),(.36,.36,.29),(0,-.5,0),0,4)
hoop(PL+Vector((-.05,0,.02)),Vector((-.55,0,1)),.375,.042,3)
blob('Dome2',PL+Vector((-.2,0,-.13)),(.31,.33,.18),(0,-.7,0),0,4)
hoop(PL+Vector((-.21,0,-.17)),Vector((-.75,0,1)),.33,.036,3)
blob('Pole',PL+Vector((-.2,0,.31)),(.1,.1,.1),(0,0,0),3,3)
for dx,dy,h,r,ux,uy in ((.0,.0,.62,.095,.45,-.1),(.1,.05,.5,.085,1.0,.1),(-.08,-.04,.44,.075,.05,-.25),(.06,-.12,.42,.075,.7,-.8),(.06,.14,.36,.07,.7,.8),(.14,0,.36,.07,1.6,.1)):
 spar(PR+Vector((dx,dy,-.02)),Vector((ux,uy,1)),h*1.55,r*1.5,1,K=4)
for i,(dx,dz) in enumerate(((.12,.06),(.18,-.06),(.04,.12))):slab(PR+Vector((dx,.12,dz)),Vector((.7,.9,.5)),Vector((0,0,1)),.17,.18,.06,3,60+i,4)
# Rüzgâr tutamları: tepeden geriye savrulup kıvrılan iki soluk mavi şerit.
for s in (-1,1):
 hit=top(s*.08,.42)
 assert hit[0] is not None
 r=hit[0]-Vector((0,0,.03))
 pts=[r+Vector((s*(.02+.06*t),-.36*t,.05*t+.18*t*t-.12*t**3)) for t in [i/10 for i in range(11)]]
 tube('Wind',pts,[.05*(1-.85*t)+.006 for t in [i/10 for i in range(11)]],3,K=8)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Bıçak pençeler: elin ucundan aşağı ve öne kıvrılan üç uzun gümüş-mavi bıçak (m_claw).
for side,arm in ((-1,armL),(1,armR)):
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 low=vs[vs[:,2]<vs[:,2].min()+.05]
 W=Vector(low.mean(0))
 kids=[blob('Knuckle',W+Vector((0,.01,.02)),(.07,.065,.05),(0,0,0),5,2)]
 for o in (-.055,0,.055):
  b=W+Vector((o,.02,0))
  kids.append(tube('Claw',[b,b+Vector((o*.3,.05,-.12)),b+Vector((o*.5,.13,-.25)),b+Vector((o*.55,.24,-.34))],[.032,.026,.014,.003],5,K=6))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 fix(arm)
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'wraith_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'wraith_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
