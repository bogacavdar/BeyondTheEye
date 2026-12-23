from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvmole.npy')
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
# Gülburun Köstebek: toprak grisi kürk (ince tüy çizgileri, aşağıda koyulaşır), yosunlu taş kabuk
# (tepede ve plaka diplerinde zümrüt yosun), gül pembesi burun ve güller. Pembe kısımlar hafifçe ışır.
streak=.5+.5*np.sin(z*90+x*25+noise(9)*6)
fur=np.array([206,146,110])*(.86+.05*streak[:,None]+.1*cloud[:,None])*(.78+.22*np.clip((z-.05)/.8,0,1))[:,None]
moss=smooth((noise(6)*.9+.35*cloud+.5*np.clip((z-.6)/.5,0,1)-.2)*3)
stone=np.array([70,72,68])*(.82+.25*cloud[:,None]+.08*grain[:,None])
stone=stone*(1-.7*moss[:,None])+np.array([74,128,78])*.7*moss[:,None]
void=np.array([26,28,26])*np.ones((len(k),1))
CC=np.load(r/'cup.npy');cr=np.hypot(p[:,0]-CC[0],p[:,2]-CC[2]);ct=smooth((cr-.19)/.27)[:,None]   # Revizyon 6: çanak içte koyu, uçta açık
trim=(np.array([92,6,44])*(1-ct)+np.array([246,128,172])*ct)*(.92+.1*cloud[:,None])
col=np.zeros((len(k),3))
for i,c in enumerate([fur,stone,void,trim]):col[k==i]=c[k==i]
col[k==4]=[200,255,140];col[k==5]=[163,52,92]
col*=np.clip(1+.06*cloud+.06*n+.06*grain,.8,1.2)[:,None]
pink=np.array([.95,.42,.6])
fd=np.sqrt((x-CC[0])**2+(z-CC[2])**2);face=(k==0)*smooth((.34-fd)*9)*smooth((y-CC[1]+.12)*9)   # Görünürlük: gülün içindeki yüz
w=(face*.8)[:,None];col=col*(1-w)+np.array([250,206,168])*w
glow=np.zeros((len(k),3))
glow+=(face*.05)[:,None]*np.array([1,.74,.55])
glow+=((k==3)*(.005+.05*ct[:,0]))[:,None]*pink
glow+=((k==4)*.9)[:,None]*np.array([.75,1,.35])
rough=np.choose(k,[.9,.8,.95,.6,.4,.45])+.05*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
