from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvconductor.npy')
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
# İletken Golem (Kova yüzeyi: cam ve elektrik; çatlak ağı yok). k: 0 fırçalanmış gümüş-mavi çelik, 1 bakır sargı,
# 2 koyu çelik eklem, 3 cam bobin ve çekirdek (alfa 0.5 cam maskesi; içinde belirlenimli dikey zikzak şimşekler ışır).
brush=.5+.5*np.sin(y*260+noise(8)*3)
stone=np.array([[168,184,204],[192,122,64],[60,70,86],[22,50,84],[159,244,255],[213,66,18]])[k].astype(float)
stone[k==0]*=(.93+.03*brush[k==0]+.06*cloud[k==0])[:,None]
stone[k==1]*=(.85+.2*(.5+.5*np.sin(y*400)))[k==1,None]
stone*=np.clip(1+.03*cloud+.03*n,.9,1.1)[:,None]
tri=np.abs((y*7)%1-.5)*2-.5
u=np.where(np.abs(x)>.3,z,x+.5*z)
bolt=np.exp(-((((u*7+.35*tri)%1)-.5)/.05)**2)
heat=np.zeros(len(k))
albedo=stone
glow=np.zeros((len(k),3))
glow+=((k==3)*1.4*bolt)[:,None]*np.array([.5,.9,1.0])
glow+=(k==4)[:,None]*np.array([.55,.95,1.0])
rough=sat(.32+.05*n-.1*(k==1)-.2*(k==3))
glassm=(k==3).astype(float)
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([rough]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 if name=="Rock":a[ok,3]=1-.5*glassm                    # cam maskesi alfada (0.5 = cam; 0 değil, içe aktarmada renk bozulmasın)
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
