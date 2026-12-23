from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvtesla.npy')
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
# Şimşek Bilgesi (Kova yüzeyi: cam, su, elektrik; çatlak ağı yok). k: 0 mor cüppe (kumaş kıvrım gölgesi), 1 gümüş, 2 şimşek
# (gerçek ışıma), 3 cam küre (koyu saydam mavi, alfa maskesi 0 = cam; oyunda fresnel ve yansıma).
fold=.5+.5*np.sin(x*40+noise(6)*4)
stone=np.array([[106,76,192],[216,221,232],[90,216,255],[50,92,130],[159,244,255],[213,66,18]])[k].astype(float)
stone[k==0]*=(.82+.22*fold[k==0])[:,None]
strand=.5+.5*np.sin(x*320+y*20)
stone[k==1]*=(.9+.12*strand[k==1])[:,None]                # sakal telleri
stone*=np.clip(1+.03*cloud+.03*n,.9,1.1)[:,None]
# Küre: koyu lacivert cam; içinden geçen ince zikzak şimşek damarları gerçek ışıma verir (yalnız kürede).
P=np.stack([x,y,z],1);c=P[k==3].mean(0) if (k==3).any() else np.zeros(3)
q=P-c;th=np.arctan2(q[:,0],q[:,2]);ph=q[:,1]/max(np.abs(q[:,1]).max(),1e-3)
bolt=np.zeros(len(k))
for j in range(6):                                           # küre içinde altı zikzak şimşek (kutuptan kutba)
 tri=np.abs(((ph*3.5+j*.37)%1)-.5)*2-.5
 d=np.angle(np.exp(1j*(th-j*1.047-.45*tri)))
 bolt=np.maximum(bolt,np.exp(-(d*np.sqrt(np.clip(1-ph**2,0,1))/.03)**2)*(np.abs(ph)<.92))
stone[k==3]=np.array([22,46,78])
print('bolt',(bolt[k==3]>.5).mean().round(3))
heat=np.zeros(len(k))
albedo=stone
glow=np.zeros((len(k),3))
glow+=((k==2)*1.0)[:,None]*np.array([.5,.92,1.0])
glow+=((k==3)*1.4*bolt)[:,None]*np.array([.5,.9,1.0])
glow+=(k==4)[:,None]*np.array([.55,.95,1.0])
rough=sat(.55+.05*n+.05*grain-.3*(k==1)-.4*(k==3))
glassm=(k==3).astype(float)
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([rough]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 if name=="Rock":a[ok,3]=1-.5*glassm                    # cam maskesi alfada (0.5 = cam; 0 değil, içe aktarmada renk bozulmasın)
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
