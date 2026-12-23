from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvwicker.npy')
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
# Hasır Dev: çapraz örgü altın saman (lif aralıkları koyu, sırtları açık altın), nane yeşili ip bantlar (lifleri
# hafif ışır), koyu saman tabanlar.
ang=np.arctan2(p[:,0],p[:,1]-.1)
fib=.5+.5*np.sin(ang*26+noise(12)*2+p[:,2]*3)                # Revizyon 3: daha seyrek, geniş saman lifleri (sade)
bind=smooth((np.abs(np.sin(p[:,2]*4.5+noise(5)*.4))-.94)*16)   # Revizyon 3: daha az sargı bandı
weave=fib*(1-bind)
robe=np.array([236,184,82])*(.84+.14*fib[:,None])   # Revizyon 3: lif kontrastı yumuşak
robe=robe*(1-.45*bind[:,None])+np.array([150,96,36])*(.45*bind)[:,None]
silver=np.array([150,104,46])*(.9+.1*cloud[:,None])
rope=.5+.5*np.sin(p[:,0]*45+p[:,1]*22)
void=np.array([120,210,176])*(.75+.25*rope[:,None])
trim=np.array([226,182,84])*(.95+.05*cloud[:,None])
gild=smooth((rope-.85)*8)
col=np.zeros((len(k),3))
for i,c in enumerate([robe,silver,void,trim]):col[k==i]=c[k==i]
col[k==4]=[200,255,236];col[k==5]=[220,236,232]
col*=np.clip(1+.015*n,.95,1.05)[:,None]
glow=np.zeros((len(k),3))
glow+=((k==2)*.45*gild)[:,None]*np.array([.5,1,.8])   # nane ip lifleri hafif ışır
glow+=((k==0)*.06*weave)[:,None]*np.array([1,.8,.4])   # saman sırtları sıcak parlar
glow+=((k==4)*.9)[:,None]*np.array([.7,1,.9])
rough=np.choose(k,[.6,.25,.65,.3,.4,.2])+.04*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
