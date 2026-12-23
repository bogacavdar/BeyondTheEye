import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Ay Denizanası (Yengeç atılgan): Hunyuan çanı, cilalı turkuaz, üstünde gümüş ışınsal çizgiler, kenarında gümüş halka
# ve köpük beyazı fırfır; çanın altı koyu mavi. Çanın altında asılı ışıyan ay incisi m_eye (nabız atarken parlar,
# uyarı rengine bürünür). Kenardan sarkan dokunaçlar ve iki fırfırlı ağız kolu ArmL/ArmR: uçları m_claw (saldırıda
# uyarı rengine geçer).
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
mats=[mat('Silver','3cc8c0',.3),mat('Night','1c2f6e',.2),mat('Void','101826'),mat('Trim','dfe8f0',.6),mat('Ember','e6fbff',0,3),mat('Talons','8fe0dc',.4,.3)]
S=.75
FL=1.47
ZC=0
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
mod(torso,'SMOOTH',factor=.5,iterations=10)
mod(torso,'DECIMATE',ratio=min(1,9000/max(1,len(torso.data.polygons))))
fix(torso)
allmats(torso)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 if y<.34:k=1                                          # çanın altı koyu mavi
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
C0=conv((0,.3,0))
# Çan kenarı: en geniş yerinde yarıçap ölçülür; gümüş halka ve altında köpük beyazı fırfır.
R=[]
for i in range(48):
 a=2*math.pi*i/48;d=Vector((math.cos(a),math.sin(a),0))
 c=conv((0,.36,0));h=bvh.ray_cast(c+d*1.5,-d)
 R.append((h[0]-c).length if h[0] is not None else np.nan)
R=np.array(R);R=np.where(np.isnan(R),np.nanmedian(R),R)
R=np.array([np.median(np.take(R,range(i-3,i+4),mode='wrap')) for i in range(48)])
Rc=conv((0,.34,0))
ring=[Rc+Vector((math.cos(2*math.pi*i/48),math.sin(2*math.pi*i/48),0))*(R[i%48]+.01) for i in range(49)]
tube('Rim',ring,[.03]*49,3,K=6)
for i in range(24):
 a=2*math.pi*(i+.5)/24;d=Vector((math.cos(a),math.sin(a),0))
 rr=R[int((i+.5)*2)%48]
 blob('Frill',Rc+d*(rr-.01)-Vector((0,0,.05)),(.075,.03,.06),(0,0,a+math.pi/2),3,2)
# Işınsal gümüş çizgiler: çanın tepesinden kenarına.
Cc=conv((0,.36,0))
for i in range(8):
 a=2*math.pi*i/8+math.pi/8
 pts=[]
 for t in np.linspace(.12,1.32,9):
  d=Vector((math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t)))
  h=bvh.ray_cast(Cc+d*2,-d)
  if h[0] is not None:pts.append(h[0]+d*.006)
 if len(pts)>3:tube('Line',pts,[.014]*len(pts),3,K=5)
# Ay incisi: çanın altında asılı, gümüş halkalı ışıyan inci.
P=conv((0,.06,.06))     # çanın altından görünsün diye aşağıda ve hafif önde
blob('Stem',P+Vector((0,0,.12)),(.06,.06,.14),(0,0,0),1,2)
blob('Pearl',P,(.15,.15,.14),(0,0,0),4,3)
bpy.ops.mesh.primitive_torus_add(major_radius=.14,minor_radius=.018,location=P)
t=bpy.context.object;t.data.materials.append(mats[3])
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: ArmL/ArmR, her biri çanın bir yarısındaki dokunaçlar ve bir fırfırlı ağız kolu. Dokunaçlar kenarın içinden
# çıkar, dalgalanarak sarkar; alt yarıları m_claw. Ağız kolu koyu mavi gövdeli, alt yarısı m_claw, kenarında fırfır.
arms=[]
random.seed(16)
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.12,.26,0))
 kids=[]
 for i in range(16):
  a=2*math.pi*(i+.5)/16
  if (math.cos(a)>0)!=(sd>0):continue
  d=Vector((math.cos(a),math.sin(a),0));rr=R[int((i+.5)*3)%48]*.86
  A=Rc+d*rr+Vector((0,0,.02))
  L=.85+.15*random.random();ph=random.random()*6
  pts=[A+d*(.05*math.sin(math.pi*q/10))+Vector((.035*math.sin(ph+q*.7),.035*math.cos(ph+q*.6),-L*q/10)) for q in range(11)]
  rad=[.022-.014*q/10 for q in range(11)]
  kids.append(tube('Tent',pts[:6],rad[:6],0,K=6))
  kids.append(tube('TentTip',pts[5:],rad[5:],5,K=6))
 B=conv((sd*.2,.22,-.02))
 pts=[B+Vector((sd*(.03+.05*math.sin(q*.6)),.03*math.cos(q*.8),-.08*q)) for q in range(9)]
 kids.append(tube('Oral',pts[:5],[.07,.075,.07,.065,.06],1,K=10))
 kids.append(tube('OralTip',pts[4:],[.06,.055,.05,.04,.025],5,K=10))
 for q in range(1,9):
  kids.append(blob('Ruffle',pts[q]+Vector((sd*.05,0,0)),(.03,.06,.05),(0,0,q*.5),5 if q>=4 else 3,2))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 bpy.context.view_layer.objects.active=kids[0]   # boru: dönüşü yok, birleşince yerinde kalır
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'jelly_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'jelly_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
