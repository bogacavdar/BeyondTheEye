from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvmimic.npy')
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
# Ölü Taklitçi: parlak obsidyen kara kabuk, plaka aralarında ışıyan köz turuncusu damarlar; köz turuncusu bacak uçları.
gild=np.zeros(len(k))
seam=smooth((.016-crack(3.6))*70)
robe=np.array([26,26,32])*np.ones((len(k),1))
silver=np.array([226,212,184])*(.84+.16*cloud[:,None])*(1-.45*smooth((.02-crack(5.5))*60))[:,None]   # Revizyon 5: kemik kafatası
stitch=seam
void=np.array([22,22,28])*(.85+.3*cloud[:,None])
void=void*(1-seam[:,None])+np.array([255,130,40])*seam[:,None]
trim=np.array([226,106,32])*(.9+.1*cloud[:,None])
# Revizyon 3: bacaklar ayrışsın: gövde dışındaki bacaklarda açık kül grisi bölüt ve köz turuncusu eklem halkaları.
rr=np.hypot(p[:,0],p[:,1])   # lava koordinatı: z yukarı
legz=smooth((rr-.42)*10)
joint=smooth((np.abs(np.sin(rr*26))-.9)*12)*legz
robe=robe*(1+1.6*legz)[:,None]
robe=robe*(1-joint[:,None])+np.array([230,110,40])*joint[:,None]
legc=np.array([128,120,126])*(.85+.15*cloud[:,None])*(1-joint[:,None])+np.array([240,112,36])*joint[:,None]
void=void*(1-legz[:,None])+legc*legz[:,None]   # bacaklar kara gövdeden açık kül tonuyla ayrılır
col=np.zeros((len(k),3))
for i,c in enumerate([robe,silver,void,trim]):col[k==i]=c[k==i]
col[k==4]=[255,150,60];col[k==5]=[255,140,50]
col*=np.clip(1+.015*n,.95,1.05)[:,None]
glow=np.zeros((len(k),3))
glow+=((k==2)*.8*stitch*(1-legz))[:,None]*np.array([1,.5,.12])   # plaka damarları köz turuncusu ışır
glow+=((k==4)*.9)[:,None]*np.array([1,.55,.15])
rough=np.choose(k,[.15,.25,.12,.3,.4,.2])+.04*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
