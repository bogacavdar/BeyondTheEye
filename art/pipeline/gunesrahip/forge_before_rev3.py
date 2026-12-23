import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Güneşhale Rahibi (Aslan kâhini): sıcak beyaz cüppe, altın aslan başı, altın-beyaz yaka, kehribar kuşak ve etek
# şeridi. Başın arkasında altın güneş halesi ve ışınları; göğüste ışıyan güneş madalyonu ve gözler m_eye. Geniş yenli
# kollar; eller ve sağ eldeki güneş küresi m_claw (güneş ışını hazırlanırken sağ kol kalkar, uyarı rengine geçer).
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
mats=[mat('Robe','f2e8d4'),mat('Silver','ffc94a',.15),mat('Void','9a5a1e'),mat('Trim','f7d27a',.3),mat('Ember','ffd66e',0,3),mat('Talons','ffb448',.3,.4)]
S=1.2
FL=.88
ZC=.25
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
 if y>.3:k=3                                       # altın-beyaz yaka
 if y<-.8:k=3                                      # etek şeridi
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
# Aslan başı: altın baş, sıcak beyaz ağız, kehribar burun, kulaklar; çevresinde alev gibi kehribar yele.
Hn=conv((0,.6,.36))
blob('Neck',Hn-Vector((0,.02,.15)),(.1,.1,.12),(0,0,0),1,2)
# Asil aslan maskesi: uzun yüz, öne çıkan burun köprüsü, keskin kaş çıkıntısı, elmacık plakaları; cilalı altın.
blob('Head',Hn+Vector((0,0,.01)),(.14,.15,.18),(0,0,0),1,3)
blob('Snout',Hn+Vector((0,.14,-.04)),(.07,.11,.065),(-.25,0,0),1,3)
blob('Bridge',Hn+Vector((0,.13,.05)),(.04,.1,.03),(-.5,0,0),1,2)
blob('Brow',Hn+Vector((0,.12,.085)),(.13,.035,.03),(0,0,0),1,2)
blob('Chin',Hn+Vector((0,.1,-.13)),(.06,.06,.04),(0,0,0),1,2)
blob('Nose',Hn+Vector((0,.245,-.03)),(.035,.022,.022),(0,0,0),2,2)
for sd in (-1,1):
 blob('Cheek',Hn+Vector((sd*.09,.1,-.04)),(.05,.06,.07),(0,0,sd*.3),1,2)
 blob('Eye',Hn+Vector((sd*.06,.155,.05)),(.035,.01,.012),(0,-sd*.35,sd*.25),4,2)
 blob('Ear',Hn+Vector((sd*.12,-.02,.15)),(.045,.03,.06),(0,sd*.4,0),1,2)
# Altın yele: başın çevresinde iki sıra alev perçemi; uçları ışır (m_eye).
blob('ManeBack',Hn+Vector((0,-.07,0)),(.24,.1,.24),(0,0,0),1,3)
for row,(r0,LL,dy) in enumerate([(.15,.17,-.02),(.19,.13,-.06)]):
 for i in range(18):
  a=2*math.pi*(i+.5*row+.5)/18;d=Vector((math.cos(a),0,math.sin(a)))
  L=LL if i%2 else LL*.7
  B=Hn+d*r0+Vector((0,dy,0))
  E=B+d*L+Vector((0,-.05,0))
  tube('Mane',[B,B+d*L*.55+Vector((0,-.03,0)),E],[.055,.035,.014],1,K=8)
  blob('ManeTip',E,(.026,.026,.026),(0,0,0),4,1)
# Güneş madalyonu: göğüste altın halkalı ışıyan disk.
hit=front(0,.16)
assert hit[0] is not None
C=hit[0]
bpy.ops.mesh.primitive_torus_add(major_radius=.09,minor_radius=.022,location=C,rotation=(math.pi/2,0,0))
r=bpy.context.object;r.data.materials.append(mats[1])
blob('Sun',C+Vector((0,.012,0)),(.07,.04,.07),(0,0,0),4,3)
# Güneş halesi: başın arkasında altın disk, beyaz-altın halka ve on altı ışın; başa dayanır, kopuk değil.
Hc=Hn+Vector((0,-.17,0))
bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.36,depth=.035,location=Hc,rotation=(math.pi/2,0,0))
d=bpy.context.object;d.data.materials.append(mats[1])
bpy.ops.mesh.primitive_torus_add(major_radius=.36,minor_radius=.025,location=Hc+Vector((0,.01,0)),rotation=(math.pi/2,0,0))
t=bpy.context.object;t.data.materials.append(mats[4])   # ışıyan hale halkası
for i in range(16):
 a=2*math.pi*(i+.5)/16;dd=Vector((math.cos(a),0,math.sin(a)))
 L=.2 if i%2 else .13
 tube('Ray',[Hc+dd*.34,Hc+dd*(.36+L*.5),Hc+dd*(.36+L)],[.035,.025,.008],4,K=6)   # ışıyan ışınlar
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Kollar: omuzdan sarkan, aşağıda genişleyen turkuaz yenler; yen ağzında köpük beyazı şerit; yenden çıkan açık eller m_claw.
arms=[]
for sd,name in ((-1,'ArmL'),(1,'ArmR')):
 Pv=conv((sd*.29,.3,.3))
 E=conv((sd*.42,.04,.33));M=conv((sd*.46,-.22,.35))
 kids=[blob('Shoulder',Pv,(.11,.11,.1),(0,0,0),0,2),
       tube('Sleeve',[Pv,E,M],[.085,.1,.15],0,K=14)]
 bpy.ops.mesh.primitive_torus_add(major_radius=.15,minor_radius=.025,location=M,rotation=(0,0,0))
 t=bpy.context.object;t.data.materials.append(mats[3]);kids.append(t)
 W=M+Vector((0,0,.06))                              # bilek yenin içinden başlar
 Pc=M-Vector((0,0,.1))
 kids+=[tube('Wrist',[W,M,Pc],[.06,.06,.065],5),blob('Cuff',M-Vector((0,0,.02)),(.075,.075,.035),(0,0,0),3,2),blob('Palm',Pc,(.065,.08,.085),(0,0,0),5,3)]
 for xo in (-.035,-.012,.012,.035):
  pts=[Pc+Vector((xo,.0,-.04))]
  for i in range(1,6):
   tt=i/5;pts.append(Pc+Vector((xo*(1+.4*tt),.06*tt*tt,-.04-.13*tt)))
  kids.append(tube('Finger',pts,[.024-.01*i/5 for i in range(6)],5,K=6))
 if sd>0:kids.append(blob('Orb',Pc+Vector((0,.08,-.12)),(.1,.1,.1),(0,0,0),5,3))   # sağ elde güneş küresi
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'priest_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'priest_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
