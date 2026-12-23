import bpy,bmesh,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
# Aynakalkan Muhafız: İkizler'in ağır muhafızı. Gövde ve kollar Hunyuan hacminden; cilalı gümüş zırh, gece mavisi bel ve
# baldır zırhı, kask vizöründe ve göğüs çekirdeğinde ışıyan buz mavisi, sol kolda ayna kalkan. İki eldivenli yumruk
# m_claw (ezme ve yere vurmada iki kol birden kalkar, hazırlıkta uyarı rengine geçer). Oyun aynası kodla kurulur.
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
mats=[mat('Silver','c4ccd8',.6),mat('Night','26346a',.4),mat('Void','121624'),mat('Trim','e8eef8',.4,.15),mat('Ember','bfe6ff',0,3),mat('Talons','9fb6d8',.6,.3)]
S=1.1
FL=.96
ZC=.03
def conv(v):
 x,y,z=v
 return Vector((x*S,(z-ZC)*S,(y+FL)*S))
def back(c):
 return c.x/S,c.z/S-FL,c.y/S+ZC
def allmats(obj):
 for m in mats:
  if m.name not in obj.data.materials:obj.data.materials.append(m)
parts=[]
pivots=[Vector(),conv((-.6,.36,.03)),conv((.6,.36,.03))]
for j,name in enumerate(['Torso','ArmL','ArmR']):
 pivot=pivots[j]
 data=np.load(root/('vol%d.npz'%j))
 obj=mesh(name,[conv(v)-pivot for v in data['v']],data['f'].tolist())
 obj.location=pivot
 fix(obj)
 mod(obj,'SMOOTH',factor=.5,iterations=14)
 mod(obj,'DECIMATE',ratio=min(1,(7000 if not j else 1500)/max(1,len(obj.data.polygons))))
 fix(obj)
 allmats(obj)
 for p in obj.data.polygons:
  x,y,z=back(p.center+pivot)
  p.material_index=1                    # Hunyuan gövdesi gece mavisi alt giysi; gümüş zırh plakaları üstüne kurulur
  p.use_smooth=True
 # Renk sınırı tırtıklı saçak gibi durmasın: komşu yüzlerin çoğunluğuna göre birkaç kez düzelt.
 import bmesh
 bm=bmesh.new();bm.from_mesh(obj.data);bm.faces.ensure_lookup_table()
 nb=[[g.index for e in f.edges for g in e.link_faces if g is not f] for f in bm.faces]
 bm.free()
 ks=[p.material_index for p in obj.data.polygons]
 for it in range(6):
  ks=[1 if sum(ks[q] for q in n)*2>len(n) else 0 if sum(ks[q] for q in n)*2<len(n) else k for k,n in zip(ks,nb)]
 for p,k in zip(obj.data.polygons,ks):p.material_index=k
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
# Kask: omuzların arasından yükselen yuvarlak gümüş kask (baş kamburda kaybolmasın), önünde karanlık yarık içinde
# ışıyan buz mavisi vizör, üstünde önden arkaya uzanan alçak gümüş sorguç.
hit=front(0,.8)
assert hit[0] is not None
Hc=hit[0]+Vector((0,-.16,.06))
blob('Helm',Hc,(.21,.22,.23),(0,0,0),0,3)
blob('Slit',Hc+Vector((0,.2,-.01)),(.16,.04,.045),(0,0,0),2,2)
blob('Visor',Hc+Vector((0,.222,-.01)),(.13,.02,.022),(0,0,0),4,2)
tube('Crest',[Hc+Vector((0,.17,.15)),Hc+Vector((0,.04,.25)),Hc+Vector((0,-.12,.24)),Hc+Vector((0,-.24,.1))],[.03,.05,.05,.025],0,K=8)
# Zırh plakaları: keskin kenarlı, düz yüzeyli gümüş levhalar (eliptik silindir dilimleri). Aralarında gece mavisi
# alt giysi koyu çizgi olarak görünür. Her levha kalınlaştırılır ve kenarı pahlanır, yüzeyde keskin metal vurgu oluşur.
def plate(name,cx,cz,a0,a1,y0,y1,off=.03,tree=None,idx=0,th=.035,NY=5,flare=0.0,shift=Vector(),maxr=.9):
 # Levha gövdeye oturur: her noktada gövde yüzeyine yatay ışın atılır, yarıçap haritası yumuşatılır (topaklar
 # levhaya geçmez, yüzey düz kalır) ve levha en çıkıntılı noktanın da dışında kalacak kadar dışa alınır.
 tree=tree or bvh
 NA=max(4,int(abs(a1-a0)/7));full=abs(a1-a0)>=359.9
 R=np.zeros((NY,NA+1))
 for b in range(NY):
  yy=y0+(y1-y0)*b/(NY-1)
  c=conv((cx,yy,cz))
  for i in range(NA+1):
   a=math.radians(a0+(a1-a0)*i/NA)
   d=Vector((math.cos(a),math.sin(a),0))
   h=tree.ray_cast(c-shift,d)          # içeriden dışa: yandaki bacak ya da gövde araya girmez
   R[b,i]=(h[0]-(c-shift)).length if h[0] is not None and (h[0]-(c-shift)).length<maxr*S else np.nan
 print('PLATE',name,int(np.isnan(R).sum()),R.size)
 R=np.where(np.isnan(R),np.nanmean(R) if not np.isnan(R).all() else .3*S,R)
 Rs=R.copy()
 for it in range(12):
  P=np.pad(Rs,1,mode='edge')
  if full:P[1:-1,0]=Rs[:,-2];P[1:-1,-1]=Rs[:,1]
  Rs=(P[1:-1,1:-1]*2+P[1:-1,:-2]+P[1:-1,2:]+.6*(P[:-2,1:-1]+P[2:,1:-1]))/5.2
 Rs=Rs+max(0,(R-Rs).max())*.7+off*S
 v=[]
 for b in range(NY):
  t=b/(NY-1);yy=y0+(y1-y0)*t
  c=conv((cx,yy,cz))
  for i in range(NA+1):
   a=math.radians(a0+(a1-a0)*i/NA)
   v.append(c+Vector((math.cos(a),math.sin(a),0))*(Rs[b,i]+flare*S*(1-t)))
 W=NA+1
 f=[(b*W+i,b*W+i+1,(b+1)*W+i+1,(b+1)*W+i) for b in range(NY-1) for i in range(NA)]
 h=mesh(name,v,f)
 if full:mod(h,'WELD',merge_threshold=.002)
 mod(h,'SOLIDIFY',thickness=th,offset=1)
 mod(h,'BEVEL',width=.012,segments=2,limit_method='ANGLE')
 fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def dome(name,C,r,hgt,idx=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=1,location=C)
 d=bpy.context.object;d.name=name
 b=bmesh.new();b.from_mesh(d.data)
 bmesh.ops.delete(b,geom=[w for w in b.verts if w.co.z<-.05],context='VERTS')
 b.to_mesh(d.data);b.free()
 d.scale=(r,r,hgt);bpy.ops.object.transform_apply(scale=True)
 mod(d,'SOLIDIFY',thickness=.035,offset=-1)
 mod(d,'BEVEL',width=.012,segments=2,limit_method='ANGLE')
 fix(d);d.data.materials.append(mats[idx])
 for p in d.data.polygons:p.use_smooth=True
 return d
# Göğüs: önde ve arkada iki büyük levha, altında iki karın bandı; belden aşağı önde iki bel eteği levhası;
# bacaklarda diz kapağı ve çizmeyi de saran baldır zırhı; omuzda kubbe ve altında dış yana açılan iki katman.
plate('Breast',0,-.02,25,155,.3,.8,NY=7)
plate('BackPlate',0,-.02,205,335,.3,.8,NY=7)
plate('Band1',0,-.02,0,360,.2,.285,NY=3)
plate('Band2',0,-.02,0,360,.105,.185,NY=3)
for sx in (-1,1):
 plate('Tasset',sx*.3,0,40 if sx>0 else 75,105 if sx>0 else 140,-.34,-.02,NY=4,flare=.03,maxr=.6)
 plate('Greave',sx*.34,0,0,360,-.86,-.6,off=.015,NY=5,flare=.015,maxr=.26)
 dome('Knee',conv((sx*.34,-.52,.25)),.12,.08)
 dome('Pauldron',conv((sx*.6,.6,-.02)),.29,.19)
 ar=(-110,110) if sx>0 else (70,290)
 plate('Lame1',sx*.6,-.02,ar[0],ar[1],.49,.58,off=.02,NY=3,flare=.02,maxr=.45)
 plate('Lame2',sx*.6,-.02,ar[0],ar[1],.39,.48,off=.04,NY=3,flare=.03,maxr=.45)
# Kemer: gümüş ile gece mavisinin buluştuğu yerde gövdeyi saran düzgün gümüş halkalar (sınır saçaklanmasın).
def ring(name,cx,yb,cz,r,rad):
 pts=[]
 for i in range(33):
  a=2*math.pi*i/32
  d=Vector((math.cos(a),math.sin(a),0))
  c=conv((cx,yb,cz))
  h=cast(c+d*1.5,-d)
  pts.append((h[0] if h[0] is not None and (h[0]-c).length<r else c+d*r*.6)+d*.012)
 return tube(name,pts,[rad]*len(pts),0,K=8)
ring('Belt',0,.07,.02,.9,.045)
# Göğüs çekirdeği: gümüş çerçeve içinde ışıyan buz mavisi kristal.
hit=front(0,.36)
assert hit[0] is not None
blob('CoreRim',hit[0]+Vector((0,.08,0)),(.15,.04,.15),(0,0,0),0,2)   # göğüs levhasının önünde
crystal(hit[0]+Vector((0,.09,0)),Vector((0,1,0)),.14,.1)
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
 if ob.name not in ('ArmL','ArmR'):ob.select_set(True)
bpy.context.view_layer.objects.active=torso
bpy.ops.object.join()
fix(torso)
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
# --- Revizyon 6 yardımcıları: ızgaradan yüzey, elips kesitli şerit, kendi dokusunu taşıyan parça (Veil), dışbükey blok.
def curve(P,n):
 # Catmull-Rom: denetim noktalarından n+1 noktalı yumuşak yol.
 Q=[P[0]*2-P[1]]+list(P)+[P[-1]*2-P[-2]];m=len(P)-1;o=[]
 for i in range(n+1):
  g=min(m-1e-6,i*m/n);j=int(g);t=g-j;a,b,c,d=Q[j:j+4]
  o.append((b*2+(c-a)*t+(a*2-b*5+c*4-d)*t*t+(b*3-a-c*3+d)*t**3)*.5)
 return o
def interp(xs,n):
 return [float(q) for q in np.interp(np.linspace(0,1,n+1),np.linspace(0,1,len(xs)),xs)]
def loft(name,G,idx=None,th=0.,smooth=True,close=False):
 NV,NU=len(G),len(G[0]);f=[];uv=[]
 for b in range(NV-1):
  for a in range(NU if close else NU-1):
   c=(a+1)%NU;f.append((b*NU+a,b*NU+c,(b+1)*NU+c,(b+1)*NU+a))
   uv+=[(a/(NU-1),b/(NV-1)),((a+1)/(NU-1),b/(NV-1)),((a+1)/(NU-1),(b+1)/(NV-1)),(a/(NU-1),(b+1)/(NV-1))]
 h=mesh(name,[q for r in G for q in r],f)
 if idx is None:
  l=h.data.uv_layers.new(name='UVMap')
  for i,q in enumerate(uv):l.data[i].uv=q
 if th:mod(h,'SOLIDIFY',thickness=th,offset=0)
 if idx is not None:fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=smooth
 return h
def sweep(name,P,SD,W,H,idx,K=14):
 # Yol boyunca elips kesit: W yan yarı genişlik, H kalınlık yarısı.
 n=len(P);G=[]
 for i in range(n):
  t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized();s=SD[i] if isinstance(SD,list) else SD
  s=(s-t*s.dot(t)).normalized();q=t.cross(s)
  G.append([P[i]+s*(W[i]*math.cos(2*math.pi*k/K))+q*(H[i]*math.sin(2*math.pi*k/K)) for k in range(K)])
 v=[q for r in G for q in r]
 f=[(i*K+k,i*K+(k+1)%K,(i+1)*K+(k+1)%K,(i+1)*K+k) for i in range(n-1) for k in range(K)]+[tuple(range(K))[::-1],tuple((n-1)*K+k for k in range(K))]
 h=mesh(name,v,f);fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=True
 return h
def skin(h,name,col,emit=None,es=1.,rough=.4,alpha=True):
 # col: HxWx4 sRGB (alt satır önce). Parça kendi dokusunu taşır; oyunda glTF malzemesi aynen kalır.
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes.get('Principled BSDF')
 b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=0
 def tex(nm,a):
  im=bpy.data.images.new(nm,width=a.shape[1],height=a.shape[0],alpha=True)
  im.pixels.foreach_set(np.ascontiguousarray(a,np.float32).ravel());im.update();im.file_format='PNG';im.pack()
  k_=nt.nodes.new('ShaderNodeTexImage');k_.image=im;return k_
 c=tex(name+'Col',col);nt.links.new(c.outputs[0],b.inputs['Base Color'])
 if alpha:
  nt.links.new(c.outputs[1],b.inputs['Alpha'])
  try:m.surface_render_method='BLENDED'
  except Exception:pass
 if emit is not None:
  e=tex(name+'Emi',emit);nt.links.new(e.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=es
 m.use_backface_culling=False
 h.data.materials.clear();h.data.materials.append(m)
 return h
def hull(name,C,sz,n,idx,seed):
 # Buz bloğu: elips üstündeki rastgele noktaların dışbükey kabuğu, düz fasetli.
 rs=np.random.default_rng(seed);q=rs.normal(size=(n,3));q/=np.linalg.norm(q,axis=1)[:,None];q*=rs.uniform(.86,1.08,size=(n,1))
 h=mesh(name,[C+Vector((a*sz[0],b*sz[1],c*sz[2])) for a,b,c in q],[])
 b=bmesh.new();b.from_mesh(h.data);r=bmesh.ops.convex_hull(b,input=list(b.verts))
 bmesh.ops.delete(b,geom=[g for g in r['geom_interior'] if isinstance(g,bmesh.types.BMVert)],context='VERTS');b.to_mesh(h.data);b.free()
 fix(h);h.data.materials.append(mats[idx])
 for p in h.data.polygons:p.use_smooth=False
 return h
def ss(q):
 q=max(0.,min(1.,q));return q*q*(3-2*q)
# Kol zırhı: üst kolda ve ön kolda kolu saran, kola oturan gümüş levhalar.
for side,arm in ((-1,armL),(1,armR)):
 atree=BVHTree.FromObject(arm,bpy.context.evaluated_depsgraph_get())
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 pcs=[]
 for zb0,zb1 in ((.18,.33),(-.1,.08)):
  sl=vs[(vs[:,2]>conv((0,zb0,0)).z)&(vs[:,2]<conv((0,zb1,0)).z)]
  bx,by,bz=back(Vector((sl[:,0].mean(),sl[:,1].mean(),0)))
  pcs.append(plate('Vambrace',bx,bz,0,360,zb0,zb1,off=.02,tree=atree,NY=3,shift=arm.location.copy(),maxr=.4))
 bpy.ops.object.select_all(action='DESELECT')
 for o in pcs:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
# Yumruklar: kol zırhının ucundan çıkan iri gümüş eldivenler (m_claw), boğumlarda kısa çıkıntılar.
for side,arm in ((-1,armL),(1,armR)):
 vs=np.array([arm.matrix_world@w.co for w in arm.data.vertices])
 low=vs[vs[:,2]<vs[:,2].min()+.06]
 W=Vector(low.mean(0))
 F=W-Vector((0,0,.12))
 kids=[tube('Wrist',[W+Vector((0,0,.1)),W,W-Vector((0,0,.06))],[.1,.1,.095],5,K=10),
       blob('Fist',F,(.16,.17,.15),(0,0,0),5,2)]
 for o in (-.08,0,.08):
  b=F+Vector((o,.13,-.02))
  kids.append(tube('Knuckle',[b-Vector((0,.04,0)),b,b+Vector((0,.06,0))],[.04,.035,.01],5,K=6))
 if side<0:
  # Ayna kalkan: muhafızın kimliği. Sol ön kolda, gövdenin önünde, yukarı ve biraz dışa bakan büyük yuvarlak kalkan.
  # Gümüş kenar, parlak ayna yüzü, ortada gümüş ◈ simgesi ve ışıyan iç taş.
  C=Vector((W.x+.12,max(W.y+.34,.66),W.z+.34))
  n=Vector((-.18,.9,.42)).normalized()
  q=n.to_track_quat('Z','Y').to_euler()
  bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=.5,depth=.07,location=C,rotation=q)
  rim=bpy.context.object;rim.data.materials.append(mats[0])
  mod(rim,'BEVEL',width=.015,segments=2,limit_method='ANGLE')
  bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=.42,depth=.02,location=C+n*.03,rotation=q)
  face=bpy.context.object;face.data.materials.append(mats[3])
  e1=n.cross(Vector((0,0,1))).normalized();e2=n.cross(e1)
  # Revizyon 6: düz merkez yerine kesme taş gibi fasetli ayna; her faset başka yöne bakar.
  M0=C+n*.035;np.save(root/'mirror.npy',np.array([*M0,*e1,*e2]))
  def mp(r_,a,h_):return M0+(e1*math.cos(a)+e2*math.sin(a))*r_+n*h_
  A8=[2*math.pi*(q+.5)/8 for q in range(8)];A16=[2*math.pi*q/16 for q in range(16)]
  v=[mp(.15,a,.15) for a in A8]+[mp(.29,2*math.pi*q/8,.105 if q%2 else .125) for q in range(8)]+[mp(.435,a,.0 if q%2 else .02) for q,a in enumerate(A16)]
  f=[tuple(range(8))]
  for q in range(8):
   m0=8+q;m1=8+(q+1)%8;o=16
   f+=[(q,m0,(q-1)%8),(q,m1,m0),(m0,o+(2*q)%16,o+(2*q-1)%16),(m0,o+(2*q+1)%16,o+(2*q)%16),(m0,m1,o+(2*q+1)%16)]
  mir=faceted('Mirror',v,f,3)
  F0=M0+n*.15
  kids+=[rim,face,mir,spar(F0,n,.07,.055,4,'ShieldGem',.5,4)]
  for q in range(8):kids.append(blob('Rivet',mp(.462,A8[q],.012),(.022,.022,.022),(0,0,0),0,2))
 bpy.ops.object.select_all(action='DESELECT')
 for o in kids:o.select_set(True)
 arm.select_set(True)
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.join()
 fix(arm)
for ob in (torso,armL,armR):
 assert [m.name for m in ob.data.materials]==NAMES,[m.name for m in ob.data.materials]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'guard_first.blend'))
bpy.ops.export_scene.gltf(filepath=str(root/'guard_first.glb'),export_format='GLB',export_animations=False,export_yup=True)
for ob in bpy.context.scene.objects:print(ob.name,len(ob.data.polygons) if ob.data else 0,[round(c,2) for c in ob.location],[round(c,2) for c in ob.dimensions])
