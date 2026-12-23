from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvpriest.npy')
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
# Güneşhale Rahibi: sıcak fildişi cüppe, dikey kıvrım gölgeleri; kıvrım sırtları boyunca ince altın filigran
# çizgileri hafifçe ışır. Altın baş, yaka ve etek şeritleri cilalı altın; gözler, madalyon, hale ışınları ve yele
# uçları güneş ışığı gibi ışır.
ang=np.arctan2(p[:,0],p[:,1])
fold=.5+.5*np.cos(16*ang+.45*np.sin(3*ang))
gild=smooth((np.cos(8*ang+.3*np.sin(3*ang))-.96)*30)
robe=np.array([246,206,132])*(.88+.12*fold[:,None])   # açık altın cüppe: mor ışıkta gri görünmesin
robe=robe*(1-gild[:,None])+np.array([255,226,150])*gild[:,None]
# Revizyon 3 (Astra: cüppe sade): etekte kızıl-amber bant ve içinde altın güneş ışınları, belde sekiz güneş madalyonu.
zr=(p[:,2]-p[:,2].min())/np.ptp(p[:,2])
hem=smooth((zr-.04)*60)*smooth((.2-zr)*60)
rays=smooth((np.cos(14*ang)-.55)*5)*smooth((.19-zr)*14)
robe=robe*(1-hem[:,None])+np.array([150,40,16])*hem[:,None]
robe=robe*(1-(hem*rays)[:,None])+np.array([255,184,40])*(hem*rays)[:,None]
a8=(ang+np.pi)%(2*np.pi/8)-np.pi/8
dd=np.sqrt((a8*.32)**2+(zr-.47)**2)
disc=smooth((.045-dd)*90);ring=smooth((.012-np.abs(dd-.06))*120)
robe=robe*(1-np.maximum(disc,ring)[:,None])+(np.array([255,176,30])*disc[:,None]+np.array([150,40,16])*np.maximum(ring-disc,0)[:,None])
emb=np.clip(np.maximum(hem,np.maximum(disc,ring)),0,1)
gild=np.maximum(gild*(1-emb),.3*(hem*rays+disc))
silver=np.array([232,150,30])*(.93+.07*cloud[:,None])
void=np.array([226,150,40])*np.ones((len(k),1))
trim=np.array([240,188,84])*(.95+.05*cloud[:,None])
col=np.zeros((len(k),3))
for i,c in enumerate([robe,silver,void,trim]):col[k==i]=c[k==i]
col[k==4]=[255,170,30];col[k==5]=[255,180,72]   # hale, ışınlar, yele uçları doygun altın
col*=np.clip(1+.015*n,.95,1.05)[:,None]
ice=np.array([.55,.78,1.0])
glow=np.zeros((len(k),3))
glow+=((k==0)*.35*gild)[:,None]*np.array([1,.7,.25])   # filigran hafif ışır
glow+=((k==0)*.12*(1-emb))[:,None]*np.array([1,.86,.6])   # güneş kutsamış cüppe: gölgede kara lekeye düşmesin
glow+=((k==4)*.8)[:,None]*np.array([1,.55,.08])
glow+=((k==1)*.1)[:,None]*np.array([1,.72,.3])   # altın maske ve yele sıcak parlar, zeytin kahvesine düşmesin
rough=np.choose(k,[.75,.32,.6,.35,.4,.3])+.04*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
