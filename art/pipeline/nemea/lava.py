from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvnemean.npy')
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
# Nemea Aslanı: çatlak altın taş plakalı post; derzler koyu bronz kenarlı, ortası ışıyan kehribar. Alev yele:
# kökte koyu turuncu, dışa doğru parlak altın, dış uçlar ışır. Sıcak beyaz ağız, koyu bronz pençeler.
vb=crack(4.2)   # iri plakalar
seam=smooth((.06-vb)*30)
fur=np.array([240,178,62])*(.85+.15*cloud[:,None])
fur=fur*(1-.8*seam[:,None])+np.array([150,70,12])*(.8*seam)[:,None]
night=np.array([96,54,24])*(.95+.05*cloud[:,None])
C=np.array([.1,.72,1.1])   # yele merkezi (Blender ekseni; Hunyuan yelesi +x yana taşar)
rad=np.hypot(p[:,0]-C[0],p[:,2]-C[2])   # gövde eksenine dik uzaklık: yelenin arkası da kökten uca boyanır
ang=np.arctan2(p[:,2]-C[2],p[:,0]-C[0])
lock=.5+.5*np.sin(ang*26+noise(7)*2.5+rad*6)              # merkezden dışa akan alev perçemleri
out=sat((rad-.56)/.1+noise(9)*.12)
mane=np.array([200,74,12])*(1-out[:,None])+np.array([255,176,46])*out[:,None]
mane=mane*(.62+.38*lock[:,None])
trim=np.array([226,180,128])*np.ones((len(k),1))
shell,void=fur,mane
col=np.zeros((len(k),3))
for i,c in enumerate([shell,night,void,trim]):col[k==i]=c[k==i]
col[k==4]=[255,214,110];col[k==5]=[255,180,72]
glow=np.zeros((len(k),3))
glow+=((k==4)*.95)[:,None]*np.array([1,.85,.45])
glow+=((k==0)*.9*smooth((.03-vb)*50))[:,None]*np.array([1,.5,.1])   # plaka derzlerinin ortası ışır
glow+=((k==2)*(.25*smooth((lock-.8)*8)+.75*smooth((out-.5)*4)))[:,None]*np.array([1,.5,.1])   # alev perçemlerinin sırtı ve dış uçları ışır   # yele uçları ışır

rough=np.choose(k,[.38,.5,.6,.45,.3,.3])+.02*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
