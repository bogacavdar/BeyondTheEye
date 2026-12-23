from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvurn.npy')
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
# Testi Taşıyıcı (Kova yüzeyi: cam, su; çatlak ağı yok). k: 0 su gövde (akan camgöbeği şeritler, cam maskesi: oyunda
# yansıma ve fresnel), 1 gümüş, 3 cam testi (koyu saydam, içinde ışıyan su seviyesi), 5 m_claw.
flow=.5+.5*np.sin(y*34+np.sin(x*9+z*7)*2.2+noise(6)*2)
stone=np.array([[60,196,224],[223,230,238],[90,216,255],[214,236,244],[159,244,255],[213,66,18]])[k].astype(float)
# Revizyon 3: su gövde: koyu derinlik üstünde parlak kostik ağ (kamera mesafesinde okunur).
net=smooth((.075-crack(5.5))*16);dp=smooth(.5+.5*cloud)
stone[k==0]=((np.array([10,66,122])*(1-dp[:,None])+np.array([24,120,166])*dp[:,None])*(1-.42*net[:,None])+np.array([150,226,244])*(.42*net)[:,None])[k==0]*(.95-.62*smooth((np.abs(x[k==0])-.24)*7))[:,None]
stone[k==1]*=(.9+.1*cloud[k==1])[:,None]
# Revizyon 6: akıntı: açık camgöbeği su, akış boyunca koyu çizgiler ve beyaz köpük; gövdedeki ağdan ayrılır.
fl=.5+.5*np.sin(noise(4)*7+z*26+np.arctan2(y+.1,x)*3);foam=smooth((fl-.72)*6)
stone[k==2]=((np.array([36,132,206])*(1-fl[:,None])+np.array([112,222,250])*fl[:,None])*(1-foam[:,None])+np.array([244,254,255])*foam[:,None])[k==2]
# Revizyon 3: malzeme: gümüşte dövme izi ve kabartma dalga bandı.
hamm=noise(44)
wave=smooth((.03-np.abs(np.mod(z*5+.25*np.sin(np.arctan2(x,y)*6),1)-.5)*.2)*200)
stone[k==1]*=(.92+.1*hamm[k==1]-.3*wave[k==1])[:,None]
stone*=np.clip(1+.03*cloud+.03*n,.9,1.1)[:,None]
P=np.stack([x,y,z],1)
uy=y[k==3];lev=uy.min()+.45*(uy.max()-uy.min()) if (k==3).any() else 0
water=(k==3)&(y<lev)
heat=np.zeros(len(k))
albedo=stone
albedo[water]=np.array([120,206,230])
glow=np.zeros((len(k),3))
glow+=((k==3)&(np.abs(y-lev)<.02))[:,None]*np.array([.5,.95,1.0])*1.2     # su yüzeyi çizgisi ışır
glow+=((k==3)*.06)[:,None]*np.array([.8,.95,1.])
glow+=((k==0)*.05*net)[:,None]*np.array([.5,.95,1.0])
glow+=water[:,None]*np.array([.06,.3,.38])
glow+=((k==2)*(.03+.07*foam))[:,None]*np.array([.5,.9,1.0])
glow+=(k==4)[:,None]*np.array([.55,.95,1.0])
rough=sat(.3+.05*n-.15*(k==1)-.25*(k==3))
glassm=(k==0)*.45+(k==2)*.6+(k==3)*.5
# Revizyon 3: malzeme yükseltmesi (Mars Kâhini v3 düzeyi). Metal bölgelerde fırçalanmış ince çizgi, ince çizikler ve
# pürüz çeşitliliği; metallik Polish dokusunun mavi kanalında (oyunda metal_map=1).
def matup(col,rough,regions,base=.12):
 m=np.full(len(k),base)
 for kk,mv in regions.items():m[k==kk]=mv
 brush=.5+.5*np.sin(noise(31)*40+p[:,2]*170+p[:,0]*40)
 scr=smooth((.014-crack(29.0))*80)
 w=m>.3
 col=col.copy();rough=np.array(rough,float).copy()
 col[w]*=(.9+.1*brush[w]+.22*scr[w])[:,None]
 rough[w]=np.clip(.22+.12*(1-brush[w])+.08*noise(47)[w]-.1*scr[w],.12,.55)
 return col,rough,m
albedo,rough,metalm=matup(albedo,rough,{1:.5,5:.5},.12)
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*2+[np.clip(metalm,0,1)],1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 if name=="Rock":a[ok,3]=1-.5*glassm                    # cam maskesi alfada (0.5 = cam; 0 değil, içe aktarmada renk bozulmasın)
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
