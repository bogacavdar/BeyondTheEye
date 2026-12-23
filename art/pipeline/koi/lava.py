from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvkoi.npy')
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
# Rüya Balığı (Balık yüzeyi: pul ve sedef; çatlak ağı yok). k: 0 sedef pullu gövde, 1 lila tül yüzgeç, 2 koyu ağız içi,
# 3 aqua-inci karın. Pullar sıra sıra kayık yarım daireler; her pulun kenarı koyu, ortası sedef ışıltılı (lila-aqua geçiş).
ax=-y;ang=np.arctan2(z-1.0,x)
u=ax*16;row=np.floor(u)
vv=ang*4+.5*(row%2)
cu=u-row;cv=vv-np.floor(vv)-.5
d=np.sqrt((cu-.15)**2*1.6+cv**2)
edge=smooth((d-.36)*12)
iri=.5+.5*np.sin(ang*3+ax*5+noise(5)*2+d*6)   # Revizyon 3: pul içinde yanardöner geçiş
lil=np.array([200,176,236]);aq=np.array([150,226,224]);pearl=np.array([238,232,246])
hue=.5+.5*np.sin(ax*7+ang*1.5+noise(3)*.8)            # kamera mesafesinde okunan sedef geçişi: eflatun-turkuaz
body=(np.array([186,92,214])*(1-hue[:,None])+np.array([64,214,206])*hue[:,None])*(.86+.28*iri[:,None])
edge2=np.exp(-((d-.42)/.05)**2)
body=body*(1-.62*edge2[:,None])+pearl*(.3*(1-edge))[:,None]
stone=np.array([[200,176,236],[232,214,252],[58,30,76],[170,232,226],[184,244,255],[213,66,18]])[k].astype(float)
stone[k==0]=body[k==0]
belly=aq*.4+pearl*.6
stone[k==3]=(belly*(1-.3*edge2[:,None]))[k==3]
ray=.5+.5*np.sin(np.arctan2(z-1.0,y+.5)*40+noise(6)*2)
stone[k==1]*=(.82+.22*ray[k==1])[:,None]
stone*=np.clip(1+.03*cloud+.03*n,.9,1.1)[:,None]
heat=np.zeros(len(k))
albedo=stone
glow=np.zeros((len(k),3))
glow+=(k==4)[:,None]*np.array([.6,.95,1.0])
rough=sat(.12+.03*n+.3*edge*(k==0)+.26*(k==1)+.4*(k==2))   # Revizyon 3: pul merkezleri cilalı
glow+=((k==1)*.12*ray)[:,None]*np.array([.75,.7,1.0])   # Revizyon 3: yüzgeç telleri hafif ışır
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([rough]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
