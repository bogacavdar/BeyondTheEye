from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvaval.npy')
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
# Çığ Yuvarlağı (Oğlak yüzeyi; k: 0 pullu deri, 1 koyu ayak, 2 buz kristal, 3 kar tozu)
# Dağ Keçisi'nden uyarlandı (Oğlak yüzeyi: buz ve kar, çatlak ağı yok): arduvaz tüy uzun şeritlerle okunur; kar örtüsü beyaz, mavi gölgeli;
# buz boynuz saydam mavi, içte ince donmuş çizgiler hafifçe ışır. Göz m_eye; boynuz ucu m_claw kendi rengini oyunda alır.
scl=crack(13)
strand=smooth(scl*18)
sn=smooth((noise(6)*.5+.5))
streak=smooth((.5+.5*np.sin(noise(5)*4+z*40)-.75)*4)
stone=np.array([[118,130,142],[29,35,43],[190,232,248],[232,238,244],[127,232,255],[213,66,18]])[k].astype(float)
stone[k==0]*=(.7+.35*strand[k==0])[:,None]
stone[k==3]*=(.9+.12*sn[k==3])[:,None]
stone[k==3]-=np.array([30,18,0])*(1-sn[k==3])[:,None]
stone[k==2]*=(.94+.06*streak[k==2])[:,None]
stone*=np.clip(1+.06*cloud+.07*n+.06*grain,.7,1.3)[:,None]
def mixc(A,c,w):
 w=np.clip(w,0,1)[:,None];return A*(1-w)+np.array(c)*w
def nearc(c,rx,ry,rz,pw=1.5):return np.exp(-(((x-c[0])/rx)**2+((y-c[1])/ry)**2+((z-c[2])/rz)**2)**pw)
FA=np.load(r/'face.npy')
stone=mixc(stone,[206,214,226],.85*nearc(FA[0],.5,.5,.45,3)*(k==0))
for e in FA[1:]:stone=mixc(stone,[34,42,62],.9*nearc(e,.13,.2,.12)*(k==0))
heat=np.zeros(len(k))
albedo=stone
glow=np.zeros((len(k),3))
glow+=((k==2)*(.1+.2*streak))[:,None]*np.array([.35,.8,1.0])
glow+=(k==4)[:,None]*np.array([.5,.9,1.0])
rough=sat(.45+.06*n+.05*grain+.35*(k==0)-.3*(k==2)+.15*(k==3))
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([rough]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
