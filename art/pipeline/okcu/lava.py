from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvarcher.npy')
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
# Kentaur Mızrakçısı (Yay: deri, tüy, tunç): mor deri post (ince kıl dokusu, sırtta koyu gölge), lacivert koşum derisinde
# dikiş sırası ve tunç perçin dizileri (perçinler sıcak altın parlar), lacivert tüylerde tüy telleri ve mor uçlar
# (tüy uçları hafif mor ışır), cilalı tunç zırhta dövme izi. Çatlak ağı yok.
hammer=noise(40)
hair=.5+.5*np.sin(p[:,2]*90+noise(14)*6)
coat=np.array([100,66,168])*(.82+.12*hair[:,None]+.06*cloud[:,None])
coat*=np.clip(1.08-.25*smooth((p[:,1]-.6)*2),0.8,1.1)[:,None]
row=np.abs(np.mod(p[:,1]*3,1)-.5)
stitch=smooth((.03-row*.12)*300)*(np.mod(p[:,2]*60,1)<.55)
rivet=smooth((.012-np.hypot(np.mod(p[:,0]*8,1)-.5,np.mod(p[:,2]*8,1)-.5)*.12)*400)*(row<.05)
void=np.array([34,38,80])*(.85+.15*grain[:,None])
void=void*(1-stitch[:,None]*.5)+np.array([90,80,130])*stitch[:,None]*.5

barb=.5+.5*np.sin((p[:,1]*60+p[:,2]*25)+noise(9)*4)
tipv=smooth((noise(5)+.1)*3)
silver=np.array([44,72,170])*(.84+.1*cloud[:,None]+.06*hammer[:,None])   # mavi plaka zırh
silver=silver*(1-stitch[:,None]*.0)
trim=np.array([168,92,18])*(.84+.12*cloud[:,None]+.06*hammer[:,None])
inlay=smooth((.015-np.abs(np.mod(p[:,2]*4+.3*np.sin(p[:,0]*9),1)-.5)*.12)*300)
trim=trim*(1-inlay[:,None]*.7)+np.array([90,60,170])*inlay[:,None]*.7   # mor mine işleme
ang=np.arctan2(p[:,0],p[:,1])
fr=np.floor(p[:,2]*24);fu=np.mod(ang*11/np.pi+.5*np.mod(fr,2),1)-.5;fv=np.mod(p[:,2]*24,1)
edge=smooth((np.hypot(fu*1.2,(fv-.9)*.9)-.42)*12)                 # üst üste binen tüy pulları
robe=np.array([104,66,176])*(.9+.1*(1-edge[:,None]))*(.93+.07*barb[:,None])
robe=robe*(1-edge[:,None]*.18)+np.array([60,36,110])*edge[:,None]*.18
col=np.zeros((len(k),3))
for i,c in enumerate([robe,silver,void,trim]):col[k==i]=c[k==i]
col[k==4]=[255,225,140];col[k==5]=[230,210,150]
col*=np.clip(1+.015*n,.95,1.05)[:,None]
def mixc(A,c,w):
 w=np.clip(w,0,1)[:,None];return A*(1-w)+np.array(c)*w
def nearc(c,rx,ry,rz,pw=1.5):return np.exp(-(((x-c[0])/rx)**2+((y-c[1])/ry)**2+((z-c[2])/rz)**2)**pw)
PO=np.load(r/'pos.npy')
bow=(k==3)&(np.abs(x-PO[0,0])<.12)&(y>PO[0,1]-.0)&(np.abs(z-PO[0,2])<1.1)
bow|=(k==3)&(np.abs(x-PO[0,0])<.05)&(y>PO[0,1]-.3)&(np.abs(z-PO[0,2])>.3)
col=np.where(bow[:,None],np.array([240,226,190])*(.94+.06*cloud[:,None]),col)
for e in PO[1:3]:
 sh=(k==3)&(np.abs(x-e[0])<.34)&(np.abs(y-e[1])<.3)&(np.abs(z-e[2])<.3)&~bow
 col=np.where(sh[:,None],np.array([66,150,222])*(.92+.08*cloud[:,None]),col)
hm=(k==3)&(np.sqrt(((p-PO[3])**2).sum(1))<.3)
col=np.where(hm[:,None],np.array([224,150,58])*(.94+.06*cloud[:,None]),col)
glow=np.zeros((len(k),3))

glow+=((k==0)*.06*(1-edge)*fv)[:,None]*np.array([.7,.4,1])   # tüy uçları mor ışır
glow+=((k==3)*.06)[:,None]*np.array([1,.8,.45])
glow+=((k==4)*.9)[:,None]*np.array([1,.9,.6])
rough=np.choose(k,[.7,.55,.6,.28,.4,.2])+.04*n
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
