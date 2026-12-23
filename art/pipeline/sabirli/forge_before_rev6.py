import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Sabırlı Dev (Oğlak devi): keçi başlı arduvaz taş dev; Hunyuan sarmal boynuzları buz, uzun beyaz sakal, omuzlarda kar,
# koyu post etek. Omuzlarda buz kristal kümeleri. Gözler m_eye. Kalın taş kollar ArmL/ArmR, buz bilezik, taş yumrukta m_claw
# buz dikenleri. Zamanla kuşandığı buz zırh plakaları oyunda (_ice_plates) döner.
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
mats=[mat('Robe','68727e'),mat('Silver','eef3f8'),mat('Void','34383f'),mat('Trim','bee8f8',.1),mat('Ember','7fe8ff',0,3),mat('Talons','d54212',.25,.8)]
S=1.35
FL=1.0
ZC=.05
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
 if -.62<y<-.1 and abs(x)<.47:k=2                        # koyu post etek ve kuşak
 if .4<y<.62 and abs(x)>.3:k=1                            # omuzlarda kar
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
# Baş: tunç boyunluk, yüz siperlikli yuvarlak tunç miğfer; siperlikte yatay göz yarığı m_eye; tepeden arkaya dökülen
# lacivert tüy sorguç.
# Baş: kalın taş boyun ve ense, keçi kafatası, öne uzanan burun, kaş çıkıntısı; çeneden göbeğe inen beyaz sakal.
blob('Trap',conv((0,.56,.0)),(.5,.3,.25),(0,0,0),0,3)
Hd=conv((0,.8,.14))
blob('Skull',Hd,(.27,.26,.29),(0,0,0),0,3)
blob('Muzzle',conv((0,.72,.36)),(.17,.17,.16),(math.radians(-20),0,0),0,3)
blob('Nose',conv((0,.71,.48)),(.08,.04,.05),(0,0,0),2,2)
blob('Brow',conv((0,.86,.33)),(.24,.07,.06),(math.radians(-10),0,0),0,3)
tube('Beard',[conv((0,.64,.38)),conv((0,.48,.42)),conv((0,.26,.4)),conv((0,.06,.34)),conv((0,-.06,.3))],[.16,.17,.14,.07,.006],1,K=14)
for sd in (-1,1):
 blob('Eye',conv((sd*.1,.82,.37)),(.05,.022,.024),(0,0,sd*.3),4,2)
 tube('Ear',[conv((sd*.2,.82,.1)),conv((sd*.36,.8,.08))],[.06,.015],0,K=8)
 # Buz boynuz: kafatası tepesinden geriye, aşağıya ve öne dönen kalın koç sarmalı; yandan halka okunur.
 R0=conv((sd*.2,.95,.1));r0=.24*S
 C=R0-Vector((0,0,r0))
 pts=[];rad=[]
 for i in range(41):
  t=i/40;th=t*1.75*math.pi;r=r0*(1-.42*t)
  pts.append(C+Vector((sd*(r*math.sin(th)+.04*t*S),-(.04+.22*t)*S,r*math.cos(th))))
  rad.append((.11*(1-.75*t)+.015)*S)
 tube('Horn',pts,rad,3,K=12)
 # Omuz buz kümesi: omuz tepesinden yukarı ve dışa açılan üç kristal; kök omuza gömülü.
 hit=top(sd*.42,.02)
 if hit[0]:
  for j,(a,h) in enumerate(((0,.42),(-.5,.3),(.5,.28))):
   d=Vector((sd*.55,math.sin(a)*.5,1)).normalized()
   B0=hit[0]+Vector((0,math.sin(a)*.1,-.08))
   tube('Shard',[B0,B0+d*h*.25,B0+d*h*.6,B0+d*h],[.05,.07,.04,.002],3,K=6)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: kalın arduvaz taş kol, dirsekte taş topuz, buz bilezik; iri taş yumruk, parmak boğumlarında m_claw buz dikenleri.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.55,.32,.05))
 E=conv((sd*.72,.0,.0));M=conv((sd*.7,-.34,.12))
 kids=[blob('Shoulder',Pv,(.26,.26,.26),(0,0,0),0,3),tube('Arm',[Pv,E,M],[.22,.2,.17],0,K=14)]
 kids.append(blob('Elbow',E+Vector((0,-.06,0)),(.17,.17,.17),(0,0,0),0,3))
 kids.append(tube('Bracer',[E.lerp(M,.35),E.lerp(M,.85)],[.2,.185],3,K=14))
 F=M+Vector((0,.05,-.14))
 kids.append(blob('Fist',F,(.22,.22,.2),(0,0,0),0,3))
 for j in (-1,0,1):
  P=F+Vector((j*.1,.18,.0))
  kids.append(tube('Spike',[P,P+Vector((0,.08,0)),P+Vector((0,.15,0))],[.045,.03,.003],5,K=6))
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'elder_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'elder_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
