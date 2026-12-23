from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvkeeper.npy')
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
# Bekci: fildişi ön panelde yatay terazi kirişleri ve sarkan kefe halkaları gibi tunç filigran (hafif ışır), camgöbeği
# cüppede dikey kıvrım gölgeleri ve ince tunç işleme; cilalı tunç maske, omuzluk ve şeritler.
ang=np.arctan2(p[:,0],p[:,1])
fold=.5+.5*np.cos(14*ang+.45*np.sin(3*ang))
beam=smooth((.012-np.abs(np.mod(p[:,2]*5,1)-.5)*.12)*400)
ring=smooth((.01-np.abs(np.hypot(np.mod(p[:,0]*8,1)-.5,np.mod(p[:,2]*5+.25,1)-.5)-.25)*.12)*500)
gild=np.clip(beam+ring,0,1)*(p[:,2]<1.5)              # sakalda filigran yok
robe=np.array([176,160,136])*(.92+.08*fold[:,None])
robe=robe*(1-gild[:,None])+np.array([200,150,70])*gild[:,None]
silver=np.array([110,200,168])*(.95+.05*cloud[:,None])
stitch=smooth((np.abs(np.sin(ang*10+p[:,2]*2))-.985)*60)   # seyrek tunç işleme
void=np.array([40,150,132])*(.78+.22*fold[:,None])
void=void*(1-stitch[:,None])+np.array([196,150,80])*stitch[:,None]
trim=np.array([204,156,80])*(.92+.08*cloud[:,None])
# sakal: dikine beyaz kıl telleri
hair=(p[:,2]>=1.5)&(k==0)
strand=.5+.5*np.cos(p[:,0]*140+np.sin(p[:,2]*20)*1.5)
lock=.5+.5*np.cos((p[:,0]-.15)*34+np.sin(p[:,2]*5)*.6)
robe[hair]=np.array([208,212,218])*(.64+.16*lock[hair,None]+.2*(.5+.5*np.cos(p[:,0]*84+np.sin(p[:,2]*9)*1.1))[hair,None])
col=np.zeros((len(k),3))
for i,c in enumerate([robe,silver,void,trim]):col[k==i]=c[k==i]
col[k==4]=[170,255,238];col[k==5]=[230,210,150]
col*=np.clip(1+.015*n,.95,1.05)[:,None]
sc_=(k==3)&((np.abs(x)>.5)|(y>.42))
shine=.5+.5*np.sin(z*46+noise(7)*1.2)
mt=np.array([206,142,44])*(1-shine[:,None])+np.array([255,224,128])*shine[:,None]
col[sc_]=mt[sc_]
# Görünürlük: kapüşonun içindeki yüz yeşim yerine sıcak ten; gözlerin çevresi koyu.
FE=np.load(r/'face.npy');fc=FE.mean(0);fs=abs(FE[1,0]-FE[0,0])
fd=np.sqrt((x-fc[0])**2+((z-fc[2])*.9)**2+(y-fc[1])**2)/fs
skin=(k==1)&(fd<2.6)
col[skin]=np.array([214,146,104])*np.clip(1+.03*n[skin],.9,1.1)[:,None]
for e in FE:
 w=(np.exp(-(((x-e[0])/(.4*fs))**2+((z-e[2])/(.34*fs))**2)**1.5)*skin*.75)[:,None];col=col*(1-w)+np.array([70,36,34])*w
glow=np.zeros((len(k),3))
glow+=(skin*.018)[:,None]*np.array([1,.62,.4])
glow+=((k==0)*.12*gild)[:,None]*np.array([.4,1,.85])     # terazi filigranı camgöbeği ışır
glow+=((k==2)*(.06+.3*stitch))[:,None]*np.array([.4,1,.85])   # cüppe işlemesi camgöbeği ışır
glow+=((k==0)*0)[:,None]*np.array([1,.97,.9])
glow+=((k==4)*.9)[:,None]*np.array([.7,1,.9])
rough=np.choose(k,[.6,.25,.65,.3,.4,.2])+.04*n
rough=np.where(sc_,.16,rough);metalm=np.where(sc_,.4,.12)
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*2+[metalm],1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
