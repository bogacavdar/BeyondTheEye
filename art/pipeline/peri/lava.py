from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvsprite.npy')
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
# Fırtına Perisi (Kova yüzeyi: cam, su, elektrik; çatlak ağı yok). k: 0 cam gövde, 1 su kuyruğu ve saç kökü, 3 şimşek saç
# ve cam kanat. Cam pürüzsüz ve açık, içinde yumuşak kostik dalga; su kuyruğu mor-camgöbeği akış bantları; şimşek saç içten
# camgöbeği ışır.
caus=.5+.5*np.sin(noise(4)*9+y*30)*np.sin(noise(6)*7+x*26)
flow=.5+.5*np.sin(z*22+np.arctan2(x,y)*2+noise(5)*3)
stone=np.array([[138,220,242],[138,114,224],[46,42,102],[200,244,255],[159,244,255],[213,66,18]])[k].astype(float)
deep=smooth((caus-.12)*1.8)
stone[k==0]=(np.array([24,92,168])*(1-deep[:,None])+np.array([176,246,255])*deep[:,None])[k==0]   # Revizyon 3: kostik belirgin
fil=smooth((.02-crack(5.0))*80)          # Revizyon 3: cam içinde ince şimşek lifleri
mix=.6*smooth((flow-.3)*1.6)
stone[k==1]=stone[k==1]*(1-mix[k==1,None])+np.array([110,214,240])*mix[k==1,None]
stone*=np.clip(1+.03*cloud+.03*n,.9,1.1)[:,None]
def mixc(A,c,w):
 w=np.clip(w,0,1)[:,None];return A*(1-w)+np.array(c)*w
def nearc(c,rx,ry,rz,pw=1.5):return np.exp(-(((x-c[0])/rx)**2+((y-c[1])/ry)**2+((z-c[2])/rz)**2)**pw)
FA=np.load(r/'face.npy');Hc=FA[0];HR=FA[1,0]
head=(k==0)*(np.sqrt(((p-Hc)**2).sum(1))<HR*1.25)*smooth((y-Hc[1])/HR*2.5+.4)
stone=mixc(stone,[150,214,240],.88*head)
for e in FA[2:]:stone=mixc(stone,[10,26,70],.92*nearc(e,.13,.3,.1)*(k==0))
stone=mixc(stone,[16,40,96],.9*nearc([Hc[0],Hc[1]+HR,Hc[2]-HR*.5],.1,.25,.026)*(k==0))
vn=smooth((.03-crack(6.5))*50)
stone[k==2]=(np.array([176,150,246])*(1-vn[:,None])+np.array([244,236,255])*vn[:,None])[k==2]
heat=np.zeros(len(k))
albedo=stone
glow=np.zeros((len(k),3))
glow+=((k==3)*1.4)[:,None]*np.array([.5,.92,1.0])          # şimşek saç gerçek ışık verir (Kova notu)
glow+=((k==2)*(.05+.16*vn))[:,None]*np.array([.8,.7,1.])
glow+=((k==0)*.3*fil*(1-head))[:,None]*np.array([.6,.95,1.0])
glow+=((k==1)*.08*mix)[:,None]*np.array([.6,.9,1.0])
glow+=(k==4)[:,None]*np.array([.55,.95,1.0])
rough=sat(.1+.03*n+.22*(k==1)-.06*(k==3))
glassm=(k==0)*(1-.8*head)+(k==2)*.6                                 # cam gövde, baş ve kanatlar: oyunda glass=1
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([rough]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 if name=="Rock":a[ok,3]=1-.5*glassm                    # cam maskesi alfada (0.5 = cam)
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
