from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvsower.npy')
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
# Tohum Ekici: sedef porselen ten, nane yaprak tunik (yaprak damarı gölgeleri), fildişi-nane kanatlarda ince altın
# damarlar hafif ışır; altın kenar ve çizmeler.
vein=smooth((np.abs(np.sin(p[:,0]*18+p[:,2]*9))-.94)*25)+smooth((np.abs(np.sin(np.arctan2(p[:,2]-1.0,np.abs(p[:,0]))*14))-.95)*25)
vein=np.clip(vein,0,1)
fold=.5+.5*np.sin(np.arctan2(p[:,0],p[:,1])*12)
robe=np.array([176,208,194])*(1-vein[:,None])+np.array([230,186,84])*vein[:,None]
silver=np.array([218,186,168])*(.96+.04*cloud[:,None])
void=np.array([150,214,186])*(.82+.18*fold[:,None])
trim=np.array([226,182,84])*(.95+.05*cloud[:,None])
gild=vein
col=np.zeros((len(k),3))
for i,c in enumerate([robe,silver,void,trim]):col[k==i]=c[k==i]
col[k==4]=[200,255,236];col[k==5]=[220,236,232]
col*=np.clip(1+.015*n,.95,1.05)[:,None]

# Görünürlük: yüz çizgileri doku olarak boyanır (göz çukuru, kaş, yanak, ağız); oyun ışığında yüz düz beyaz kalmaz.
FE=np.load(r/'face.npy');fc=FE.mean(0);fs=abs(FE[1,0]-FE[0,0])
fx=(x-fc[0])/fs;fz=(z-fc[2])/fs;fm=(k==1)&(y>fc[1]-1.2*fs)&(np.abs(fx)<1.8)&(np.abs(fz)<2.2)
sock=np.zeros(len(k));brow=np.zeros(len(k));blush=np.zeros(len(k))
for sd in (-.5,.5):
 ex=(fx-sd)*np.sign(sd)
 sock=np.maximum(sock,np.exp(-((ex/.42)**2+(fz/.34)**2)**1.5))
 brow=np.maximum(brow,smooth((.11-np.abs(fz-.5-.1*ex))*14)*smooth((.5-np.abs(ex))*6))
 blush=np.maximum(blush,np.exp(-(((ex-.2)/.34)**2+((fz+.55)/.26)**2)))
lips=smooth((1-((fx/.34)**2+((fz+1.0)/.12)**2))*2)*1.
def paint(c,w,a):
 w=(np.clip(w,0,1)*fm*a)[:,None];col[:]=col*(1-w)+np.array(c)*w
paint([226,112,104],blush,.55);paint([74,42,58],sock,.85);paint([96,54,40],brow,.95);paint([150,48,58],lips,.9)
glow=np.zeros((len(k),3))
glow+=((k==0)*.55*gild)[:,None]*np.array([1,.8,.35])     # Revizyon 2: kanat damarları ışığı yakalar
glow+=((k==2)*.08)[:,None]*np.array([.6,1,.85])         # nane kumaş gölgede kararmasın
glow+=((k==0)*0)[:,None]*np.array([1,.97,.9])   # Revizyon 2: cam kanatta taban ışıma 0
glassm=((k==0)*(1-gild)).astype(float)   # Revizyon 2: kanat zarı yarı saydam cam (oyunda glass=1)
glow+=((k==1)*.012)[:,None]*np.array([.8,1,.92])   # porselen yüz ve kitap sayfaları nane ışığıyla parlar
glow+=((k==4)*.9)[:,None]*np.array([.7,1,.9])
rough=np.choose(k,[.6,.25,.65,.3,.4,.2])+.04*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 if name=='Rock':a[ok,3]=1-.5*glassm
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
