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
# Güneş yelesi: yüzün çevresini 360 derece saran üç kat kalın alev tutamı; içten dışa uzayıp arkaya kıvrılır, ucu
# incelir (önden ve yukarıdan güneş halesi). Renk lava.py'de kökte koyu kor turuncusu, uçta altın.
Hc=conv((-.16,.42,.42))
for ring,(N,L,R,back_) in enumerate(((22,.16,.055,.08),(18,.22,.06,.3),(14,.28,.065,.6))):
 for i in range(N):
  a=2*math.pi*(i+.5*ring)/N
  d=Vector((math.cos(a),-back_,math.sin(a))).normalized()
  h=bvh.ray_cast(Hc+d*1.2,-d)
  if h[0] is None or (h[0]-Hc).length>.6:continue
  B=h[0]-d*.04
  side=Vector((-math.sin(a),0,math.cos(a)))
  w=.03*(1 if i%2 else -1)
  LL=L*(1.15 if i%3==0 else 1.0)
  pts=[B,B+d*LL*.4+side*w,B+d*LL*.75-side*w*.6+Vector((0,-.03,0)),B+d*LL+Vector((0,-.06,0))]
  tube('Flame',pts,[R,R*.85,R*.5,.004],2,K=7)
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
