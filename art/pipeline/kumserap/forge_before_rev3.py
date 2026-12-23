import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Kumserap Avcısı (Aslan atılganı): yelesiz, uzun bacaklı ince dişi aslan. Kum altını post üstünde ışıyan sıcak
# serap çizgileri (lava glow), sıcak beyaz karın ve ağız, koyu bronz arka pençeler; alnında altın güneş tacı ve
# taç taşı, kehribar gözler m_eye. Ön bacaklar ArmL/ArmR, pençe tırnakları m_claw. Püsküllü kuyruk boru.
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
S=.75
FL=.87
ZC=-.1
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
 if y<.2 and abs(x)<.2 and -.8<z<.35:k=3               # karın
 if z>.95 and y<.62:k=3                                   # ağız
 if y<-.74:k=1                                            # arka pençeler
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
HX=.17
for sx in (-1,1):
 hit=front(HX+sx*.075,.7)
 assert hit[0] is not None,sx
 blob('Eye',hit[0]+Vector((0,-.01,0)),(.03,.014,.013),(0,0,-sx*.35),4,2)
hit=front(HX,.55)
if hit[0] is not None:blob('Nose',hit[0]+Vector((0,-.005,0)),(.035,.025,.025),(0,0,0),1,2)
# Güneş tacı: alında altın bant, yukarı açılan beş ışın ve ortada ışıyan taç taşı.
hit=top(HX,.78)
assert hit[0] is not None
T=hit[0]
blob('Gem',T+Vector((0,.03,.01)),(.04,.03,.045),(0,0,0),4,2)
for q in (-2,-1,0,1,2):
 a=q*.45;d=Vector((math.sin(a),-.15,math.cos(a))).normalized()
 tube('CrownRay',[T+d*.03,T+d*.11],[.024,.006],2,K=6)
# Kuyruk: sağrıdan çıkıp aşağı kıvrılan ince kuyruk, ucunda koyu bronz püskül.
R0=conv((.03,.3,-.86))
pts=[R0+Vector((0,-.05*q,-.11*q+.012*q*q)) for q in range(8)]
pts=[p+Vector((.02*math.sin(i*.7),0,0)) for i,p in enumerate(pts)]
tube('Tail',pts,[.04-.003*i for i in range(8)],0,K=8)
blob('Tuft',pts[-1]+Vector((0,-.02,-.04)),(.045,.045,.07),(0,0,0),1,2)
# Revizyon 1 (Astra): güçlü anatomi. Arka bacaklar kalın kalça kası ve baldır tüpüyle sarılır, omuz kası ön bacağın
# üstünü taşır; ön bacaklar kalın.
for xc in (-.22,.11):
 blob('Haunch',conv((xc+(-.05 if xc<0 else .05),.12,-.7)),(.24,.3,.29),(0,0,0),0,3)
 tube('Gaskin',[conv((xc,.05,-.72)),conv((xc,-.28,-.86)),conv((xc,-.55,-.9)),conv((xc,-.8,-.86))],[.2,.16,.12,.1],0,K=12)
 blob('HindPaw',conv((xc,-.82,-.78)),(.11,.14,.065),(0,0,0),1,3)
for xc,zc,sd in ((-.12,.3,-1),(.16,.38,1)):
 blob('Shoulder',conv((xc+sd*.03,.2,zc-.02)),(.2,.25,.33),(0,0,0),0,3)   # Revizyon 2: omuz kası bacak başına iner
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Ön bacaklar: dirsekten aşağı altın bacak, sıcak beyaz bilek tüyü, koyu bronz avuç ve dört m_claw tırnak.
arms=[]
for sd,name,xc,zc in ((-1,'ArmL',-.12,.3),(1,'ArmR',.16,.38)):
 Pv=conv((xc,.1,zc))
 Kn=conv((xc,-.4,zc+.02));Pw=conv((xc,-.79,zc+.06))
 kids=[tube('Leg',[Pv,Pv.lerp(Kn,.35),Pv.lerp(Kn,.75),Kn,Kn.lerp(Pw,.5),Pw],[.19,.2,.16,.12,.11,.11],0,K=12),blob('Forearm',Pv.lerp(Kn,.28),(.2,.2,.26),(0,0,0),0,3),
       blob('Paw',Pw+Vector((0,.03,-.015)),(.12,.15,.07),(0,0,0),1,3)]
 for q in (-1.5,-.5,.5,1.5):
  c=Pw+Vector((q*.03,.1,-.02))
  kids.append(tube('Claw',[c,c+Vector((0,.035,-.005)),c+Vector((0,.055,-.025))],[.018,.013,.006],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'stalker_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'stalker_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
