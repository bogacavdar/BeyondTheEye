from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvcounter.npy')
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
# Karşı Ağırlık: camgöbeği yeşim gövde (bulutlu damar, ince tunç kakma çizgiler hafif ışır); oymalı tunç zırh
# (yatay ve dikey oyma çizgileri, kenarlarda koyu oluk).
gild=np.zeros(len(k))
robe=np.array([244,236,216])*np.ones((len(k),1))
# Revizyon 3: malzeme ve temizlik: yeşimde sakin derin damar, cilalı yüzey.
jv=smooth((.018-crack(4.0))*50)
silver=np.array([112,210,180])*(.9+.1*cloud[:,None])*(1-.2*jv[:,None])+np.array([220,255,240])*(.2*jv)[:,None]
stitch=smooth((.012-np.abs(crack(3.2)))*60)
void=np.array([40,156,138])*(.82+.18*cloud[:,None])
void=void*(1-stitch[:,None])+np.array([200,156,80])*stitch[:,None]
eng=smooth((np.abs(np.sin(p[:,2]*14))-.97)*30)                   # seyrek yatay oyma bantlar
trim=np.array([206,158,82])*(.92+.08*cloud[:,None])*(1-.35*np.clip(eng,0,1)[:,None])
col=np.zeros((len(k),3))
for i,c in enumerate([robe,silver,void,trim]):col[k==i]=c[k==i]
col[k==4]=[170,255,238];col[k==5]=[230,210,150]
glow=np.zeros((len(k),3))   # Revizyon 3: pütür kaldırıldı (temiz yüzey)
glow+=((k==2)*(.04+.35*stitch))[:,None]*np.array([.4,1,.85])   # kakma çizgiler camgöbeği ışır
glow+=((k==0)*.1)[:,None]*np.array([1,.97,.9])
glow+=((k==4)*.9)[:,None]*np.array([.7,1,.9])
rough=np.choose(k,[.6,.1,.5,.3,.4,.2])+.01*n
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
col,rough,metalm=matup(col,rough,{3:.55,5:.5},.12)
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*2+[np.clip(metalm,0,1)],1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
