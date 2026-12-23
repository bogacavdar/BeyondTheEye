from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvwraith.npy')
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
# Aynayüz: bir yarı cilalı gümüş, öbür yarı gece mavisi; ikisinde de rüzgâr gibi akan ince çizgiler.
# Maske soluk buz mavisi, arka maske karanlık; gözler ve göğüs işareti ışır.
seam=smooth((.04-v)*30)
streak=smooth((np.sin(z*24+noise(4)*4+x*5)-.93)*10)
silver=np.array([214,222,236])*(.9+.1*cloud[:,None]+.03*grain[:,None])
silver=silver*(1-.18*seam-.3*streak)[:,None]+np.array([60,90,160])*(.3*streak)[:,None]
night=np.array([38,52,106])*(.85+.2*cloud[:,None]+.06*grain[:,None])
night=night*(1-.35*seam)[:,None]+np.array([150,180,230])*(.35*streak)[:,None]
void=np.array([18,22,36])*np.ones((len(k),1))
trim=np.array([205,232,252])*(.92+.1*cloud[:,None])
col=np.zeros((len(k),3))
for i,c in enumerate([silver,night,void,trim]):col[k==i]=c[k==i]
col[k==4]=[191,230,255];col[k==5]=[159,182,216]
col*=np.clip(1+.04*cloud+.04*n+.04*grain,.85,1.15)[:,None]
FE=np.load(r/'face.npy')
for e in FE:
 w_=np.exp(-(((x-e[0])/.115)**2+((z-e[2])/.075)**2+((y-e[1])/.25)**2)**2)*(k==3)
 col=col*(1-.88*w_[:,None])+np.array([26,40,104])*(.88*w_)[:,None]
ice=np.array([.55,.75,1.0])
glow=np.zeros((len(k),3))
glow+=((k==3)*.1)[:,None]*ice
glow+=((k==1)*.12*streak)[:,None]*ice
glow+=((k==4)*.9)[:,None]*np.array([.7,.88,1])
rough=np.choose(k,[.22,.4,.9,.06,.4,.25])+.03*n*(k!=3)   # Revizyon 4: ayna parçaları cilalı
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*2+[np.where(k==3,.4,0.)],1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
