import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Ülker Rahibesi: zümrüt cüppe ve geniş yenler hacimlerden; taş omuz örtüsü, gül pembesi etek ve kuşak,
# başlıktan çıkan taş boğa boynuzları, başlık içinde yeşil kor gözler, cüppede güller, sağ elde yeşil kristalli taş asa.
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
NAMES=['Robe','Stone','Void','Trim','Ember','Talons']
mats=[mat('Robe','1f7a55'),mat('Stone','8a8880'),mat('Void','101414'),mat('Trim','ec6c9a',0,.3),mat('Ember','c0ff70',0,3),mat('Talons','a3345c',0,.3)]
S=1.25
FL=.885
ZC=.15
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S+ZC
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
parts=[]
pivots=[Vector(),conv((-.3,.3,.18)),conv((.3,.3,.18))]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=8)
 mod(obj,'DECIMATE',ratio=min(1,(10000 if not j else 2200)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  ax=abs(x)
  k=0
  if j:
   if ax>.74:k=3                       # yen ağzı gül pembesi
   if y>.22 and ax<.42:k=1             # omuz örtüsünün kola inen ucu
  else:
   if .24<y<.47 and z<.42:k=1          # taş omuz örtüsü
   if .16<y<.22:k=3                    # kuşak
   if y<-.82:k=3                       # etek kenarı
   if z>.26 and (x/.12)**2+((y-.7)/.13)**2<1:k=2   # başlığın karanlık içi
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
 # deep<1: yapraklar daha kapalı, gül yüzeyden kabarık durur.
 blob('Bud',C+axis*.06*k,(.06*k,.06*k,.095*k),axis.to_track_quat('Z','Y').to_euler(),3)
 for i,(cnt,r0,ln,wd,tl,cp,lp) in enumerate([(4,.02,.12,.065,.22,.012,0),(5,.04,.16,.09,.5,.018,.01),(6,.06,.19,.115,.85,.02,.025),(7,.08,.2,.13,1.18,.018,.045)]):
  for q in range(cnt):
   petal(C,axis,2*math.pi*q/cnt+i*.9,r0*k,ln*k,wd*k,tl*deep,cp*k,lp*k,3)
 for q in range(5):
  petal(C-axis*.02*k,axis,2*math.pi*q/5+.3,.05*k,.2*k,.05*k,1.95,.008*k,-.02*k,0,th=.008)
def front(sx,sy):
 return bvh.ray_cast(Vector((sx*S,3,(sy+FL)*S)),Vector((0,-1,0)))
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
# Boğa boynuzları: başlığın tepesinden yana ve yukarı kıvrılan kısa taş boynuzlar, kökte taş halka.
tv=np.array([v.co[:] for v in torso.data.vertices])
for s in (-1,1):
 r=conv((s*.12,.84,.2))
 pts=[r+Vector((s*(.12*t+.1*t*t),-.03*t,.05*t+.16*t*t*t)) for t in [i/10 for i in range(11)]]
 pts=[r+Vector((s*.0,0,0))]+[r+Vector((s*(.02+.17*t),-.02*t,.03+.03*t+.19*t**2.2)) for t in [i/10 for i in range(1,11)]]
 tube('Horn',pts,[.06*(1-.85*t)+.008 for t in [i/10 for i in range(11)]],1)
 blob('HornRing',r+Vector((s*.02,0,.02)),(.065,.065,.04),(0,s*.9,0),1,2)
# Revizyon 4 (Astra): kapüşonun altında yıldız gözlü taş maske: alnı sivri, çenesi dar; gözler beş kollu ışıyan yıldız.
hs_=[front(dx,dy) for dx in (-.05,0,.05) for dy in (.66,.72,.78)];hs_=[h for h in hs_ if h[0] is not None];assert hs_
Mk=Vector((0,max(h[0].y for h in hs_)+.1,conv((0,.685,0)).z))
def mp(u,v_,o=0):
 w=.2*(1-.62*max(0,-v_)**1.6)*(1-.25*max(0,v_)**2);return Mk+Vector((u*w,.11*(1-u*u)*(1-.35*v_*v_)+o-.07*v_,v_*.25))   # üstü geriye yatık: tepeden kamerada yüz görünür
NU,NV=13,13
vv=[mp(a/(NU-1)*2-1,b/(NV-1)*2-1) for b in range(NV) for a in range(NU)]
mk=mesh('Mask',vv,[(b*NU+a,b*NU+a+1,(b+1)*NU+a+1,(b+1)*NU+a) for b in range(NV-1) for a in range(NU-1)])
mod(mk,'SOLIDIFY',thickness=.03,offset=0);fix(mk);mk.data.materials.append(mats[1])
for p in mk.data.polygons:p.use_smooth=True
tube('Nose',[mp(0,.3,.01),mp(0,0,.03),mp(0,-.2,.035)],[.01,.018,.022],1,K=6)
e_=[mp(u,v_,.004) for u,v_ in [(-1,.1),(-.95,.6),(-.6,.95),(0,1.0),(.6,.95),(.95,.6),(1,.1),(.9,-.45),(.5,-.9),(0,-1),(-.5,-.9),(-.9,-.45),(-1,.1)]]
tube('MaskRim',e_,[.016]*13,3,K=6)
for s in (-1,1):
 E_=mp(s*.46,.14,.018);pts=[]
 for i in range(10):
  a=math.pi/2+i*math.pi/5;r=.09 if i%2==0 else .035;pts.append(E_+Vector((math.cos(a)*r,-abs(math.cos(a)*r)*.35*(1 if math.cos(a)*s>0 else -.4),math.sin(a)*r)))
 faceted('StarEye',[E_+Vector((0,.028,0))]+pts+[q-Vector((0,.02,0)) for q in pts],[(0,1+i,1+(i+1)%10) for i in range(10)]+[(1+i,11+i,11+(i+1)%10,1+(i+1)%10) for i in range(10)]+[tuple(range(11,21))[::-1]],4)
faceted('BrowStar',[mp(0,.72,.035)]+[mp(0,.72,.006)+Vector((math.cos(math.pi/2+i*math.pi/4)*(.045 if i%2==0 else .016),0,math.sin(math.pi/2+i*math.pi/4)*(.06 if i%2==0 else .016))) for i in range(8)],[(0,1+i,1+(i+1)%8) for i in range(8)]+[tuple(range(1,9))[::-1]],3)
# Revizyon 4 (Astra): omuzlarda katmanlı gül yaprakları: dıştan içe üç kat, omuzluk gibi üst üste biner.
for s in (-1,1):
 for lay,(cnt,oy,L_,w_,rz) in enumerate(((5,0,.58,.185,-.07),(4,.02,.43,.16,.05),(3,.03,.29,.13,.16))):
  for q in range(cnt):
   f_=(q/(cnt-1)*2-1)*1.15;out=Vector((s*math.cos(f_),math.sin(f_)*.95,0))
   B_=conv((s*.1,.47,.15))+Vector((s*.02,out.y*.08,rz))+out*(.05-.012*lay)
   side=Vector((-out.y,out.x,0));v=[];NA,NB_=9,9
   for b in range(NB_):
    t=b/(NB_-1);wd=w_*(.45+.62*math.sin(math.pi*min(1,t*.8+.1)))*(1-.35*max(0,t-.75)/.25)
    for a in range(NA):
     u=a/(NA-1)*2-1
     v.append(B_+out*(L_*(t-.1*u*u*t))+side*(wd*u)+Vector((0,0,.1*math.sin(t*2.2)-.2*t*t+.05*(1-u*u)+.16*max(0,t-.75)/.25)))
   h=mesh('ShoulderPetal',v,[(b*NA+a,b*NA+a+1,(b+1)*NA+a+1,(b+1)*NA+a) for b in range(NB_-1) for a in range(NA-1)])
   mod(h,'SOLIDIFY',thickness=.022,offset=0);fix(h);h.data.materials.append(mats[3])
   for p in h.data.polygons:p.use_smooth=True
# Cüppede güller: kuşakta ve eteğin önünde.
for sx,sy,k in [(-.1,.19,.5),(.12,.17,.38),(.1,-.55,.55),(.16,-.66,.45),(-.12,-.1,.4)]:
 hit=front(sx,sy)
 if hit[0]:
  # Gül cüppeden kabarır: altta kumaş bir tümsek, üstünde kapalı yapraklı gül.
  nrm=(hit[1]+Vector((0,0,.12))).normalized()
  blob('Cushion',hit[0],(.1*k,.1*k,.1*k),(0,0,0),0,2)
  rose(hit[0]+nrm*.045*k,nrm,k,.72)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Eller: yen ağzından çıkan solgun taş eller, pembe tırnaklı ince parmaklar. Sağ el taş asayı kavrar.
def finger(pts,r0,r1):
 n=len(pts)
 t=tube('Finger',pts,[r0+(r1-r0)*i/(n-1) for i in range(n)],1,K=6)
 d=(pts[-1]-pts[-2]).normalized()
 return [t,blob('Nail',pts[-1]+d*r1*.4,(r1*.9,r1*.9,r1*1.8),d.to_track_quat('Z','Y').to_euler(),5,2)]
for side,arm in ((-1,armL),(1,armR)):
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 tip=vs[np.abs(vs[:,0])>np.abs(vs[:,0]).max()-.06]
 W=Vector(tip.mean(0));W.x=side*(abs(W.x)-.02)
 out=Vector((side,0,0))
 # Bilek yenin içinden çıkar; el kolla bağlı kalır.
 kids=[tube('Wrist',[W-out*.18,W-out*.05,W+out*.06],[.055,.05,.042],1),blob('Palm',W+out*.08,(.07,.05,.045),(0,0,0),1,2)]
 if side>0:
  # Asa yumruğun içinden dikey geçer; parmaklar asanın çevresine sarılır.
  A=W+out*.11+Vector((0,.02,0))
  # Oyunda kol boştayken (Godot dönüşü x=.25, z=.25, YXZ) asa dikey durur ve ucu yere değer.
  # Rahibe .35 yukarıda süzülür (vis ölçeği 1); asanın ucu z=-.33'e iner, kovalarken ucu yere değer.
  P=armR.location.copy()
  R=Matrix.Rotation(.25,3,'X')@Matrix.Rotation(.25,3,Vector((0,-1,0)))
  Aw=P+R@(A-P)
  topz=Aw.z+(2.15-A.z)
  staff=[tube('Staff',[Vector((Aw.x,Aw.y,-.33)),Vector((Aw.x,Aw.y,Aw.z)),Vector((Aw.x,Aw.y,topz))],[.035,.03,.028],1)]
  for zz in (.03,-.01,-.05,-.09):
   pts=[W+out*.08+Vector((0,-.02,zz))]
   for a in range(0,301,50):
    th=math.radians(a-120);pts.append(A+Vector((math.cos(th)*.05,math.sin(th)*.05,zz)))
   kids+=finger(pts,.022,.016)
  # Asa başı: taş çatal içinde yeşil kor kristal.
  top=Vector((Aw.x,Aw.y,topz))
  for a in range(3):
   th=a*2*math.pi/3
   d=Vector((math.cos(th),math.sin(th),0))
   staff.append(tube('Prong',[top-Vector((0,0,.02)),top+d*.07+Vector((0,0,.08)),top+d*.05+Vector((0,0,.2))],[.025,.018,.006],1,K=6))
  c=top+Vector((0,0,.16))
  bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.09,radius2=0,depth=.2,location=c+Vector((0,0,.07)))
  up=bpy.context.object;up.data.materials.append(mats[4])
  bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=.09,radius2=0,depth=.12,location=c-Vector((0,0,.045)),rotation=(math.pi,0,0))
  dn=bpy.context.object;dn.data.materials.append(mats[4])
  staff+=[up,dn,blob('Collar',top,(.05,.05,.03),(0,0,0),3,2)]
 else:
  # Sol el açık, parmaklar yana ve aşağı hafifçe kıvrılır.
  for yo in (-.04,-.013,.013,.04):
   pts=[W+out*.08+Vector((0,yo,0))]
   for i in range(1,6):
    t=i/5;pts.append(W+out*(.08+.13*t)+Vector((0,yo*(1+.3*t),-.07*t*t)))
   kids+=finger(pts,.02,.012)
  kids+=finger([W+out*.05+Vector((0,.05,0)),W+out*.1+Vector((0,.09,-.03)),W+out*.13+Vector((0,.1,-.07))],.018,.011)
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 fix(arm)
# Asa sağ kolun çocuğu olan ayrı bir düğümdür (Staff); kolla birlikte kalkar.
base=staff[0];base.data.materials.clear();allmats(base)
for p in base.data.polygons:p.material_index=1
bpy.ops.object.select_all(action='DESELECT')
for o in staff:o.select_set(True)
bpy.context.view_layer.objects.active=base
bpy.ops.object.join()
base.name='Staff'
for v in base.data.vertices:v.co=P+R.transposed()@(v.co-P)-armR.location
base.parent=armR;base.matrix_parent_inverse.identity();base.location=Vector((0,0,0))
fix(base)
for ob in (torso,armL,armR,base):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'priest_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'priest_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
