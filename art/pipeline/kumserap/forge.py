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
# --- Revizyon 5 yardımcıları: elmas kesitli şerit (kum şeridi, hilal ağız, yıldırım) ve tas.
def band(name,P,SD,W,th,idx,smooth=False):
 n=len(P);v=[]
 for i in range(n):
  t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized();s=SD[i] if isinstance(SD,list) else SD
  s=(s-t*s.dot(t)).normalized();q=t.cross(s);h=th*min(1,W[i]/max(th,1e-6))
  v+=[P[i]+s*W[i],P[i]+q*h,P[i]-s*W[i],P[i]-q*h]
 f=[(i*4+k,i*4+(k+1)%4,(i+1)*4+(k+1)%4,(i+1)*4+k) for i in range(n-1) for k in range(4)]+[(3,2,1,0),tuple((n-1)*4+k for k in range(4))]
 h_=faceted(name,v,f,idx)
 for p in h_.data.polygons:p.use_smooth=smooth
 return h_
def bowl(C,R,dp,idx,th=.022,K=28,name='Pan'):
 prof=[(R*math.sin(a),-dp*math.cos(a)) for a in [math.pi/2*j/7 for j in range(8)]]
 v=[C+Vector((r*math.cos(2*math.pi*k/K),r*math.sin(2*math.pi*k/K),z)) for r,z in prof[1:] for k in range(K)]+[C+Vector((0,0,-dp))]
 f=[(j*K+k,j*K+(k+1)%K,(j+1)*K+(k+1)%K,(j+1)*K+k) for j in range(6) for k in range(K)]+[(len(v)-1,(k+1)%K,k) for k in range(K)]
 h=mesh(name,v,f);mod(h,'SOLIDIFY',thickness=th,offset=0);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
# Revizyon 5 (Astra): sırttan kuyruğa uzanan, havada ayrışan altın kum şeritleri. Her şerit sırtta gömülü başlar, dalgalanarak
# geriye yükselir, uca doğru parçalara ve kum tanelerine dağılır.
rs_=np.random.default_rng(5)
def sm(q):
 q=max(0,min(1,q));return q*q*(3-2*q)
for x0,y0,dx,L_,H_,W_,ph in ((-.02,.3,.0,2.0,.3,.11,0),(-.14,.2,-.5,1.8,.16,.1,.7),(.1,.2,.5,1.8,.2,.1,1.5),(-.22,.05,-.8,1.5,.0,.085,2.2),(.17,.05,.8,1.5,.02,.085,3.)):
 zz=[]
 for i in range(41):
  y_=y0-L_*i/40;h_=bvh.ray_cast(Vector((x0,max(-.72,y_),3)),Vector((0,0,-1)))[0];zz.append(h_.z if h_ else (zz[-1] if zz else 1.))
 zz=[max(q,zz[0]-.22) for q in zz]
 for _ in range(6):zz=[zz[0]]+[(zz[i-1]+zz[i]*2+zz[i+1])/4 for i in range(1,40)]+[zz[40]]
 def path(t):
  g=min(39.999,max(0,t*40));i=int(g);z_=zz[i]*(1-g+i)+zz[i+1]*(g-i);k=sm((t-.15)/.45)
  return Vector((x0+dx*k*t+.1*k*math.sin(t*9+ph+1),y0-L_*t,z_+.03*min(1,t*8)-.02+H_*k+.17*k*math.sin(t*11+ph)))
 def sdv(t):
  a=.7*math.sin(t*9+ph)*sm((t-.25)*3);return Vector((math.cos(a),0,math.sin(a)))
 def wd(t):return W_*(.35+.65*min(1,t*7))*(1-.45*t)
 for a,b in ((0,.74),(.755,.82),(.84,.885),(.905,.935),(.955,.975)):
  n_=max(4,int((b-a)*60));ts=[a+(b-a)*i/n_ for i in range(n_+1)]
  band('Sand',[path(t) for t in ts],[sdv(t) for t in ts],[max(.006,wd(t)*(max(0,min(1,(b-t)/.05))**.5 if a==0 else math.sin(math.pi*(.12+.76*(t-a)/(b-a)))**.6)) for t in ts],.02,2,a==0)
 for i in range(18):
  t=.72+.36*i/18;q=path(t)+sdv(t)*float(rs_.uniform(-1.8,1.8))*W_+Vector((0,0,float(rs_.uniform(-.07,.07))))
  r_=float(rs_.uniform(.01,.022));spar(q,Vector((float(rs_.uniform(-.5,.5)),-1,float(rs_.uniform(-.3,.5)))),r_*2,r_,2,'Grain',.9,4)
# Revizyon 1 (Astra): güçlü anatomi. Arka bacaklar kalın kalça kası ve baldır tüpüyle sarılır, omuz kası ön bacağın
# üstünü taşır; ön bacaklar kalın.
for xc in (-.22,.11):
 blob('Haunch',conv((xc+(-.05 if xc<0 else .05),.12,-.7)),(.24,.3,.29),(0,0,0),0,3)
 tube('Gaskin',[conv((xc,.05,-.72)),conv((xc,-.28,-.86)),conv((xc,-.55,-.9)),conv((xc,-.8,-.86))],[.2,.16,.12,.1],0,K=12)
 blob('HindPaw',conv((xc,-.82,-.78)),(.11,.14,.065),(0,0,0),1,3)
# Revizyon 3 (Astra: omuz küresel eklem gibi): gövde, kürek kası ve ön bacaklar tek voksel örgüde kaynar, birleşim
# yumuşatılır. Hareketli bacak bu tek yüzeyden kesilir; pivot çevresinde gövdeyle örtüşür, dikiş ve küre görünmez.
LEGS=((-1,'ArmL',-.2,.3),(1,'ArmR',.22,.36))
def legline(xc,zc,sd):
 return ([conv((xc*.75,.4,zc-.22)),conv((xc*.95,.24,zc-.06)),conv((xc,.08,zc)),conv((xc,-.16,zc+.0)),conv((xc,-.42,zc+.02)),conv((xc,-.62,zc+.04)),conv((xc,-.79,zc+.06))],
         [.13,.175,.165,.135,.108,.1,.105])
bpy.ops.object.select_all(action='DESELECT')
U=torso.copy();U.data=torso.data.copy();bpy.context.collection.objects.link(U)
fuse=[U]
for sd,name,xc,zc in LEGS:
 P_,R_=legline(xc,zc,sd)
 fuse.append(tube('Fuse',P_,R_,0,K=16))
 fuse.append(blob('FuseCap',P_[0],(.13,.13,.13),(0,0,0),0,3))
bpy.ops.object.select_all(action='DESELECT')   # primitive_add seçimi bozar: hepsi burada seçilir
for o_ in fuse:o_.select_set(True)
bpy.context.view_layer.objects.active=U
bpy.ops.object.join()
mod(U,'REMESH',mode='VOXEL',voxel_size=.017)
vg=U.vertex_groups.new(name='J')
from mathutils.geometry import intersect_point_line
def legdist(co,P_):
 best=9
 for a_,b_ in zip(P_,P_[1:]):
  q_,t_=intersect_point_line(co,a_,b_);q_=a_.lerp(b_,min(1,max(0,t_)))
  best=min(best,(co-q_).length)
 return best
lines={n:legline(xc,zc,sd)[0] for sd,n,xc,zc in LEGS}
for v_ in U.data.vertices:
 if v_.co.z>.35:
  d_=min(legdist(v_.co,P_) for P_ in lines.values())
  w_=max(0,min(1,(.36-d_)/.12))
  if w_>0:vg.add([v_.index],w_,'REPLACE')
mod(U,'SMOOTH',factor=.5,iterations=45,vertex_group='J')
mod(U,'SMOOTH',factor=.5,iterations=3)
mod(U,'DECIMATE',ratio=min(1,16000/max(1,len(U.data.polygons))))
fix(U)
U.data.materials.clear();allmats(U)
oldk=[f_.material_index for f_ in torso.data.polygons]
for f_ in U.data.polygons:
 hit_=bvh.find_nearest(f_.center)
 f_.material_index=oldk[hit_[2]] if hit_[0] is not None and hit_[3]<.04 else 0
 f_.use_smooth=True
def cut(src,keep):
 o_=src.copy();o_.data=src.data.copy();bpy.context.collection.objects.link(o_)
 bm_=bmesh.new();bm_.from_mesh(o_.data)
 bmesh.ops.delete(bm_,geom=[f_ for f_ in bm_.faces if not keep(f_.calc_center_median())],context='FACES')
 bm_.to_mesh(o_.data);bm_.free();return o_
def owner(co):
 ds={n:legdist(co,P_) for n,P_ in lines.items()}
 n=min(ds,key=ds.get);return n if ds[n]<.2 else None
PZ=conv((0,.1,0)).z
legparts={}
for sd,name,xc,zc in LEGS:
 o_=cut(U,lambda co,name=name:co.z<PZ+.05 and owner(co)==name)
 for v_,nrm in zip(o_.data.vertices,[v_.normal.copy() for v_ in o_.data.vertices]):
  v_.co-=nrm*.012*max(0,min(1,(v_.co.z-(PZ-.07))/.12))     # örtüşen üst kısım gövdenin hemen içinde kalır
 legparts[name]=o_
tn=cut(U,lambda co:not(co.z<PZ-.06 and owner(co)))
bpy.data.objects.remove(torso,do_unlink=True);bpy.data.objects.remove(U,do_unlink=True)
torso=tn;torso.name='Torso'
assert all(min(v_.co.z for v_ in q_.data.vertices)<.15 for q_ in legparts.values()),'bacak kesimi eksik'
print('FUSE',len(torso.data.polygons),{k_:len(v_.data.polygons) for k_,v_ in legparts.items()})
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob not in legparts.values():ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
# Ön bacaklar: dirsekten aşağı altın bacak, sıcak beyaz bilek tüyü, koyu bronz avuç ve dört m_claw tırnak.
arms=[]
for sd,name,xc,zc in LEGS:
 Pv=conv((xc,.1,zc));Pw=conv((xc,-.79,zc+.06))
 kids=[legparts[name],blob('Joint',Pv,(.12,.12,.12),(0,0,0),0,3),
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
