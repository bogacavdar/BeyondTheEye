import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Hasır Dev (Başak brute): altın saman demetlerinden örülmüş iri dev. Gövde çapraz örgü dokulu altın saman, belde
# ve bileklerde nane yeşili örgü ip bantları (ip lifleri hafif ışır). Göğüste örgü halka içinde ışıyan nane ruh
# çekirdeği ve gözler m_eye. Başta geriye kıvrık iki örgü boynuz ve saman perçemleri. Kalın örgü kollar ArmL/ArmR,
# saman yumruklardan çıkan sivri saman tırnaklar m_claw.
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
S=1.3
FL=.96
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
mod(torso,'SMOOTH',factor=.6,iterations=8)
mod(torso,'REMESH',mode='VOXEL',voxel_size=.011)
mod(torso,'SMOOTH',factor=.7,iterations=10)   # saman pürüzü hamur topağı olmasın, örgü dokuda
mod(torso,'DECIMATE',ratio=min(1,10000/max(1,len(torso.data.polygons))))
fix(torso)
allmats(torso)
for p in torso.data.polygons:
 x,y,z=back(p.center)
 k=0
 k=0                                                     # altın saman örgü
 if -.62<y<-.5:k=2                                       # belde nane ip bandı
 if y<-.86:k=1                                           # koyu saman ayak tabanı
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
# Gözler ve ruh çekirdeği: yüzde iki nane ışığı; göğüste örgü halka içinde ışıyan nane küre.
for sd in (-1,1):
 hit=front(sd*.17,.4)
 assert hit[0] is not None,sd
 blob('Eye',hit[0]+Vector((0,-.01,0)),(.08,.025,.055),(0,0,-sd*.25),4,2)
 tube('Brow',[hit[0]+Vector((-sd*.09,.0,.08)),hit[0]+Vector((sd*.0,.02,.1)),hit[0]+Vector((sd*.1,.0,.06))],[.03,.04,.02],0,K=8)
hits=[front(dx,dy) for dy in (-.05,0,.05,-.1,.1) for dx in (0,.04,-.04)]
hits=[h for h in hits if h[0] is not None]
assert hits
C=max(hits,key=lambda h:h[0].y)[0]   # göğüs önünde en öndeki nokta
print('core',back(C))
blob('Core',C+Vector((0,-.04,0)),(.17,.1,.17),(0,0,0),4,3)
bpy.ops.mesh.primitive_torus_add(major_radius=.2,minor_radius=.045,location=C+Vector((0,.01,0)),rotation=(math.pi/2,0,0))
r=bpy.context.object;r.data.materials.append(mats[2])
for i in range(8):
 a=2*math.pi*i/8;d=Vector((math.cos(a),0,math.sin(a)))
 tube('Rib',[C+d*.22+Vector((0,.0,0)),C+d*.32+Vector((0,-.06,0))],[.035,.02],0,K=6)
# Örgü boynuzlar: başın yanlarından çıkıp yukarı ve geriye kıvrılan kalın saman örgüler, uçları sivri.
for sd in (-1,1):
 B=conv((sd*.42,.5,-.05))
 pts=[B+Vector((sd*(.25*t+.05*t*t),-.12*t*t,.45*t-.12*t*t)) for t in (0,.25,.5,.75,1)]
 tube('Horn',pts,[.11,.1,.08,.05,.01],0,K=10)
 bpy.ops.mesh.primitive_torus_add(major_radius=.1,minor_radius=.025,location=pts[1])
 t=bpy.context.object;t.rotation_euler=(pts[2]-pts[0]).to_track_quat('Z','Y').to_euler();t.data.materials.append(mats[2])
# Saman perçemleri: başın tepesinden çıkan sivri saman demetleri.
for i in range(11):
 a=-1+2*i/10
 B=conv((a*.36,.6,-.04+.06*math.cos(a*2)))
 L=.22+.1*math.cos(a*3)
 tube('Tuft',[B,B+Vector((a*.06,-.03,L*.6)),B+Vector((a*.12,-.07,L))],[.05,.035,.004],0,K=6)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: omuzdan sarkan kalın örgü kollar, bilekte nane ip bandı; iri saman yumruk ve öne bakan sivri saman tırnaklar m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.56,.2,.08))
 E=conv((sd*.72,-.1,.16));M=conv((sd*.76,-.36,.24))
 kids=[blob('Shoulder',Pv,(.2,.2,.2),(0,0,0),0,3),tube('Arm',[Pv,E,M],[.17,.15,.14],0,K=14)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.15,minor_radius=.035,location=M)
 t=bpy.context.object;t.data.materials.append(mats[2]);kids.append(t)
 Pc=M-Vector((0,0,.13))
 kids.append(blob('Fist',Pc,(.19,.19,.17),(0,0,0),0,3))
 for xo in (-.1,-.035,.035,.1):
  c=Pc+Vector((xo,.12,-.06))
  kids.append(tube('Claw',[c,c+Vector((0,.08,-.02)),c+Vector((0,.13,-.08))],[.035,.025,.005],5,K=6))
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
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'wicker_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'wicker_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
