from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvarbiter.npy')
pts=np.zeros((N,N,4),np.float32)
pts[:,:,3]=-1
# Piksel merkezine düşmeyen küçük üçgenler de kendi değerleriyle yazılır; yoksa komşu adanın rengini alırlar.
small=[]
for t in tris:
 a,b,c=t[:,:2]*N-.5
 cen=np.clip(np.rint((a+b+c)/3).astype(int),0,N-1)
 l=np.maximum(np.ceil(np.minimum(np.minimum(a,b),c)).astype(int),0)
 h=np.minimum(np.floor(np.maximum(np.maximum(a,b),c)).astype(int)+1,N)
 u=b-a;v=c-a;d=u[0]*v[1]-u[1]*v[0]
 if (l>=h).any() or abs(d)<1.e-8:
  small.append((cen,t[:,2:].mean(0)));continue
 y,x=np.mgrid[l[1]:h[1],l[0]:h[0]]
 f=((x-a[0])*v[1]-(y-a[1])*v[0])/d
 g=((y-a[1])*u[0]-(x-a[0])*u[1])/d
 pick=(f>=0)&(g>=0)&(f+g<=1)
 if not pick.any():
  small.append((cen,t[:,2:].mean(0)));continue
 pts[y[pick],x[pick]]=np.stack([1-f[pick]-g[pick],f[pick],g[pick]],axis=1)@t[:,2:]
for cen,val in small:
 if pts[cen[1],cen[0],3]<0:pts[cen[1],cen[0]]=val
print('small',len(small))
ok=pts[:,:,3]>=0
near=tuple(nd.distance_transform_edt(~ok,return_distances=False,return_indices=True))
p=pts[ok][:,:3]
x,y,z=p.T
k=np.rint(pts[ok][:,3]).astype(int)
rng=np.random.default_rng(31203)
def noise(scale):
 grid=rng.normal(size=(60,60,60)).astype('f')
 return nd.map_coordinates(grid,p.T*scale+25,order=1,mode='wrap')
def sat(q):return np.clip(q,0,1)
def smooth(q):
 a=sat(q);return a*a*(3-2*a)
def crack(f):
 q=p*f+np.stack([noise(10)*.063+noise(38)*.032 for _ in range(3)],1)
 a=rng.uniform(q.min(0)-2,q.max(0)+2,size=(int(np.prod(np.ptp(q,axis=0)+4)),3))
 d=cKDTree(a).query(q,k=2)[0]
 return d[:,1]-d[:,0]
cloud=noise(3.8)
n=noise(21)
grain=noise(79)
v=crack(10.4)
# Hakem: fildişi ön panelde yatay terazi kirişleri ve sarkan kefe halkaları gibi tunç filigran (hafif ışır), camgöbeği
# cüppede dikey kıvrım gölgeleri ve ince tunç işleme; cilalı tunç maske, omuzluk ve şeritler.
ang=np.arctan2(p[:,0],p[:,1])
fold=.5+.5*np.cos(14*ang+.45*np.sin(3*ang))
beam=smooth((.012-np.abs(np.mod(p[:,2]*5,1)-.5)*.12)*400)
ring=smooth((.01-np.abs(np.hypot(np.mod(p[:,0]*8,1)-.5,np.mod(p[:,2]*5+.25,1)-.5)-.25)*.12)*500)
gild=np.clip(beam+ring,0,1)
robe=np.array([150,140,118])*(.88+.12*fold[:,None])
# Kamerada okunan iri altın terazi sembolleri: kiriş, sütun ve iki kefe, alt alta.
sx=np.abs(x-.0);sv=np.mod(z*2.1,1)
def ln(d,w):return smooth((w-d)*140)
sym=np.maximum.reduce([ln(np.abs(sv-.78)/2.1,.014)*(sx<.125),ln(sx,.013)*(sv>.22)*(sv<.86),ln(np.abs(np.hypot((sx-.095),(sv-.55)/2.1)-.042),.011)*(sv<.56),ln(np.abs(sx-.095),.007)*(sv>.55)*(sv<.78),ln(np.abs(sv-.22)/2.1,.013)*(sx<.06)])
gild=np.clip(sym,0,1)
robe=robe*(1-gild[:,None])+np.array([232,160,44])*gild[:,None]
# Revizyon 3: malzeme: yeşim kılıç ve plakalarda derin bulutlu damar ve cila; cüppede dokuma.
jv=smooth((.02-crack(5.0))*50)
silver=np.array([40,190,140])*(.82+.22*cloud[:,None])[:,None][:,0]*(1-.25*jv[:,None])+np.array([210,255,236])*(.25*jv)[:,None]
stitch=smooth((np.abs(np.sin(ang*10+p[:,2]*2))-.985)*60)   # seyrek tunç işleme
void=np.array([40,150,132])*(.78+.22*fold[:,None])*np.clip(.9+.1*np.sin(p[:,0]*300)*np.sin(p[:,2]*300)+.06*np.sin(p[:,1]*260+p[:,2]*80),.8,1.1)[:,None]
void=void*(1-stitch[:,None])+np.array([196,150,80])*stitch[:,None]
# Kamera mesafesinde okunan kadife: koyu zemin, açık yeşim damask motifi.
bu=ang*6;bw=p[:,2]*9
dam=smooth((np.sin(bu+bw)*np.sin(bu-bw)-.35)*6);edge=smooth((.1-np.abs(np.sin(bu+bw)*np.sin(bu-bw)-.35))*14)
void=void*(.42+.8*dam)[:,None]
void=void*(1-.6*edge[:,None])+np.array([206,158,84])*(.6*edge)[:,None]
trim=np.array([204,156,80])*(.92+.08*cloud[:,None])
scale_=((np.abs(p[:,0])>.6)|(p[:,2]>2.18)|(p[:,1]<-.27))&(p[:,2]>1.25)
trim[scale_]=(np.array([255,200,84])*(.94+.06*cloud[:,None]))[scale_]   # Revizyon 5: altın terazi
col=np.zeros((len(k),3))
for i,c in enumerate([robe,silver,void,trim]):col[k==i]=c[k==i]
col[k==4]=[170,255,238];
# Kılıçlar: cilalı çelik-yeşim, dalgalı şam deseni, parlak ağız.
dms=.5+.5*np.sin(p[:,2]*70+noise(9)*3.5)
col[k==5]=(np.array([120,150,150])*(1-dms[:,None])+np.array([226,246,240])*dms[:,None])[k==5]
col*=np.clip(1+.015*n,.95,1.05)[:,None]
glow=np.zeros((len(k),3))
glow+=((k==0)*.08*gild)[:,None]*np.array([1,.62,.15])     # terazi filigranı camgöbeği ışır
glow+=((k==2)*(.02+.12*stitch))[:,None]*np.array([.4,1,.85])   # cüppe işlemesi camgöbeği ışır
glow+=((k==4)*.9)[:,None]*np.array([.7,1,.9])
rough=np.choose(k,[.6,.1,.72,.3,.4,.2])-.35*(k==2)*dam+.04*n
# Revizyon 3: malzeme yükseltmesi (Mars Kâhini v3 düzeyi). Metal bölgelerde fırçalanmış ince çizgi, ince çizikler ve
# pürüz çeşitliliği; metallik Polish dokusunun mavi kanalında (oyunda metal_map=1).
def matup(col,rough,regions,base=.12):
 m=np.full(len(k),base)
 for kk,mv in regions.items():m[k==kk]=mv
 brush=.5+.5*np.sin(noise(31)*40+p[:,2]*170+p[:,0]*40)
 scr=smooth((.014-crack(29.0))*80)
 w=m>.3
 col=col.copy();rough=np.array(rough,float).copy()
 col[w]*=(.9+.1*brush[w]+.22*scr[w])[:,None]
 rough[w]=np.clip(.22+.12*(1-brush[w])+.08*noise(47)[w]-.1*scr[w],.12,.55)
 return col,rough,m
col,rough,metalm=matup(col,rough,{3:.55,5:.5},.12)
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*2+[np.clip(metalm,0,1)],1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
