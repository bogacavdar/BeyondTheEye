from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvsiren.npy')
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
# Deniz Kızı (Balık yüzeyi: pul ve sedef; çatlak ağı yok). k: 0 inci ten (yumuşak sedef parıltı), 1 lila saç (uzun
# tel çizgiler), 2 lila tül hilal yüzgeç (ışın çizgileri), 3 sedef pullar (kayık yarım daire, lila-aqua geçiş).
ax=z;ang=np.arctan2(x,y)
u=ax*18;row=np.floor(u)
vv=ang*5+.5*(row%2)
cu=u-row;cv=vv-np.floor(vv)-.5
d=np.sqrt((cu-.15)**2*1.6+cv**2)
edge2=np.exp(-((d-.42)/.05)**2)
iri=.5+.5*np.sin(ang*3+ax*4+noise(5)*2)
lil=np.array([84,176,214]);aq=np.array([92,226,204]);pearl=np.array([240,234,246])
sc=lil*(1-iri[:,None])+aq*iri[:,None]
sc=sc*(1-.4*edge2[:,None])+pearl*(.12*(1-edge2))[:,None]
stone=np.array([[255,222,202],[122,52,190],[150,232,226],[190,170,236],[184,244,255],[213,66,18]])[k].astype(float)
stone[k==3]=sc[k==3]
strand=.5+.5*np.sin(x*90+y*90+noise(7)*3)
stone[k==1]*=(.82+.22*strand[k==1])[:,None]
ray=.5+.5*np.sin(np.arctan2(z-.3,x)*36+noise(6)*2)
stone[k==2]*=(.85+.18*ray[k==2])[:,None]
stone[k==0]*=(.95+.06*cloud[k==0])[:,None]
stone*=np.clip(1+.03*cloud+.03*n,.9,1.1)[:,None]
def mixc(A,c,w):
 w=np.clip(w,0,1)[:,None];return A*(1-w)+np.array(c)*w
def nearc(c,rx,ry,rz,pw=1.5):return np.exp(-(((x-c[0])/rx)**2+((y-c[1])/ry)**2+((z-c[2])/rz)**2)**pw)
FA=np.load(r/'face.npy');fc=FA.mean(0);fs=abs(FA[1,0]-FA[0,0])
fm=(k==0)&(y>fc[1]-.12)
for e in FA:
 stone=mixc(stone,[92,44,98],.85*nearc(e,.42*fs,.2,.34*fs)*fm)
 stone=mixc(stone,[92,40,120],.9*nearc([e[0],e[1],e[2]+.5*fs],.45*fs,.2,.09*fs,2)*fm)
stone=mixc(stone,[204,64,96],.95*nearc([fc[0],fc[1],fc[2]-.95*fs],.34*fs,.2,.13*fs,2)*fm)
fw=(k==0)*smooth((z-fc[2]+.3)*8)
heat=np.zeros(len(k))
albedo=stone
glow=np.zeros((len(k),3))
glow+=(fw*.05)[:,None]*np.array([1.,.8,.7])
glow+=(k==4)[:,None]*np.array([.6,.95,1.0])
rough=sat(.3+.04*n+.2*edge2*(k==3)+.15*(k==1)+.2*(k==2))
glassm=np.zeros(len(k))
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([rough]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 if name=="Rock":a[ok,3]=1-.5*glassm                    # cam maskesi alfada (0.5 = cam; 0 değil, içe aktarmada renk bozulmasın)
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
