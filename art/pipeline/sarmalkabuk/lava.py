from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvhermit.npy')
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
# Sarmalkabuk Yengeci: cilalı turkuaz kabuk üstünde seyrek deniz köpüğü benekleri ve hafif tepe parlaması; gümüş kenar
# ve göz küreleri; koyu mavi karın ve bacak uçları; inci ve gözbebekleri ay ışığı gibi ışır.
foam=smooth((noise(16)-.62)*14)
shell=np.array([47,190,186])*(.92+.08*cloud[:,None])
shell=shell*(1-.35*foam[:,None])+np.array([226,248,244])*(.35*foam)[:,None]
night=np.array([28,46,110])*(.95+.05*cloud[:,None])
# Revizyon 3 (Astra: kabuk güçlü, gövdeyi denk getir): turkuaz gövdede gümüş dikişli kabuk plakaları ve sedef parıltısı.
pl=crack(7.0)
pseam=smooth((.03-pl)*40)
ph2=noise(9)*5+p[:,2]*7
shell=shell*(.86+.14*smooth(pl*6))[:,None]+np.stack([10*np.sin(ph2),8*np.sin(ph2+2.1),10*np.sin(ph2+4.2)],1)
shell=shell*(1-pseam[:,None])+np.array([226,236,244])*pseam[:,None]
# Sedef (Void yuvası inciye ayrıldı): açık inci beyazı üstünde yumuşak pembe, mavi ve yeşil yanardöner bantlar.
ph=noise(7)*6.0+p[:,2]*9.0
void=np.array([236,242,246])+np.stack([9*np.sin(ph),8*np.sin(ph+2.1),9*np.sin(ph+4.2)],1)   # sakin sedef: alacalı leke yok
trim=np.array([222,232,240])*np.ones((len(k),1))
col=np.zeros((len(k),3))
for i,c in enumerate([shell,night,void,trim]):col[k==i]=c[k==i]
col[k==4]=[230,251,255];col[k==5]=[143,224,220]
glow=np.zeros((len(k),3))
glow+=((k==4)*.95)[:,None]*np.array([.8,.97,1])
glow+=((k==2)*.03)[:,None]*np.array([.85,.95,1])   # sedef kabuk ışımaz, yalnız hafif parlar
rough=np.choose(k,[.2,.5,.1,.15,.3,.25])+.02*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
