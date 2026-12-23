from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvseer.npy')
pts=np.zeros((N,N,4),np.float32)
pts[:,:,3]=-1
for t in tris:
 a,b,c=t[:,:2]*N-.5
 l=np.maximum(np.ceil(np.minimum(np.minimum(a,b),c)).astype(int),0)
 h=np.minimum(np.floor(np.maximum(np.maximum(a,b),c)).astype(int)+1,N)
 if (l>=h).any():continue
 y,x=np.mgrid[l[1]:h[1],l[0]:h[0]]
 u=b-a;v=c-a;d=u[0]*v[1]-u[1]*v[0]
 if abs(d)<1.e-8:continue
 f=((x-a[0])*v[1]-(y-a[1])*v[0])/d
 g=((y-a[1])*u[0]-(x-a[0])*u[1])/d
 pick=(f>=0)&(g>=0)&(f+g<=1)
 pts[y[pick],x[pick]]=np.stack([1-f[pick]-g[pick],f[pick],g[pick]],axis=1)@t[:,2:]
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
s=crack(4.45)
v=crack(10.4)
band=sat(.55+.39*noise(5)+.16*cloud)
mask=smooth((band-.33)*2.2)
w=.017+.024*band
heat=(.79*np.exp(-s*s/w**2)+.19*np.exp(-s*8))*mask
heat+=np.exp(-v*32)*.22*mask**2
# Cüppe koyu obsidyen kumaş: lav çatlakları göğüste kalır, aşağıda söner. Işıma etek kenarında ince bir şerit.
heat*=np.choose(k,[.62,.22,.16,.3,0,.3])
heat*=np.where(k==0,.06+.94*smooth((z-1.3)*2.4),1)
# Arkada çatlaklar söner; kor göğüste kalır.
heat*=np.where(k==0,.15+.85*smooth(y*7+.35),1)
ax=abs(x)
hem=smooth((.12-z)*14)
heat=np.maximum(heat,(k==0)*hem*(.35+.5*np.exp(-s*9)))
heat=np.maximum(heat,(k==3)*(.22+.3*np.exp(-s*9)+.05*n))
heat=np.maximum(heat,(k==5)*(.34+.43*np.exp(-s*9)+.06*n))
# Boynuz sarmalının alt kıvrımı kor gibi ısınır.
heat=np.maximum(heat,(k==2)*(z>1.93)*smooth((2.18-z)*5)*smooth((ax-.42)*6)*(.55+.2*n))
heat=np.maximum(heat,(k==4)*.98)
heat=sat(heat)
stone=np.array([[15,13,18],[176,158,134],[30,24,30],[91,46,29],[242,52,9],[55,22,18]])[k].astype(float)
stone*=np.clip(1+.14*cloud+.18*n+.11*grain+.20*np.exp(-s*8),.46,1.72)[:,None]
lava=np.stack([255*sat(heat*1.85),130*heat**1.9,40*heat**3],1)
albedo=stone*(1-heat[:,None])+lava
glow=np.stack([sat(heat*1.15)**2,heat**2.6*.17,heat**4*.012],1)
rough=sat(.37+.063*n+.052*grain+.1*cloud+.34*heat)
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([rough]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.round(np.quantile(heat,[.5,.85,.95,.99]),2))
