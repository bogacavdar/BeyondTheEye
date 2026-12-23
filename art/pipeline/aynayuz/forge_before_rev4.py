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
# Ön ayna maske (soluk gümüş) ve arka ikiz maske (karanlık); ikisinde de ışıyan gözler.
for look,fn,idx in ((1,front,3),(-1,rear,2)):
 hit=fn(0,.85)
 assert hit[0] is not None
 Y=Vector((0,look,0))
 M=hit[0]-Y*.015
 K=1.6 if look>0 else 1.0               # Revizyon 3: ön maske kamerada okunsun diye %60 büyük
 if look>0:blob('MaskRim',M-Y*.01,(.13*K,.03*K,.15*K),(0,0,0),2,3)   # Revizyon 3: maskeyi gövdeden ayıran koyu çerçeve
 blob('Mask',M+Y*(.01*(K-1)/.25),(.12*K,.035*K,.14*K),(0,0,0),idx,3)
 for s in (-1,1):
  blob('Eye',M+Vector((s*.052*K,look*.03*K,.025*K)),(.036*K*(1.25 if look>0 else 1),.016*K,.02*K),(0,0,0),4,2)
# Göğüste İkizler işareti: iki dikme, üstte ve altta iki yay.
hit=front(0,.5)
assert hit[0] is not None
cz=hit[0].z
for s in (-1,1):
 tube('Glyph',[surf(s*.05,cz+t) for t in (-.11,-.04,.04,.11)],[.017]*4,4,K=6)
for e in (-1,1):
 tube('Glyph',[surf(u,cz+e*(.115+.035*(1-(u/.1)**2))) for u in (-.1,-.05,0,.05,.1)],[.015]*5,4,K=6)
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
