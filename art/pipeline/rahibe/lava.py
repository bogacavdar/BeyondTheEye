from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvpriest.npy')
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
# Ülker Rahibesi: zümrüt yün cüppe (ince dokuma ve dikey kıvrım gölgesi), yosunlu taş omuz örtüsü ve boynuzlar,
# başlığın karanlık içi, gül pembesi etek, yen ağızları, kuşak ve güller. Pembe kısımlar hafifçe ışır.
weave=.5+.25*np.sin(x*260)*np.sin(z*260)+.25*np.sin(y*240+x*60)
fold=.5+.5*np.sin(np.arctan2(x,y+.05)*14+noise(5)*3)
robe=np.array([50,170,112])*(.76+.24*fold[:,None])*(.92+.12*weave[:,None])   # Revizyon 3: cüppe açıldı
moss=smooth((noise(6)+.2*cloud-.15)*3)
stone=np.array([138,136,128])*(.85+.25*cloud[:,None])
stone=stone*(1-.6*moss[:,None])+np.array([92,124,66])*.6*moss[:,None]
void=np.array([14,20,18])*np.ones((len(k),1))
trim=np.array([232,96,146])*(.92+.1*cloud[:,None])
col=np.zeros((len(k),3))
for i,c in enumerate([robe,stone,void,trim]):col[k==i]=c[k==i]
col[k==4]=[200,255,140];col[k==5]=[163,52,92]
col*=np.clip(1+.06*cloud+.06*n+.06*grain,.8,1.2)[:,None]
pink=np.array([.95,.42,.6])
glow=np.zeros((len(k),3))
glow+=((k==3)*.12)[:,None]*pink
glow+=((k==0)*.012)[:,None]*np.array([.45,1,.7])   # Revizyon 3: kıvrım gölgeleri kararmasın
glow+=((k==4)*.9)[:,None]*np.array([.75,1,.35])
rough=np.choose(k,[.86,.8,.95,.6,.4,.45])+.05*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
