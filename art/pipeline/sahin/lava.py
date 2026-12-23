from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvhawk.npy')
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
# Avcı Şahin (Yay: tüy ve tunç): mor tüyler (tüy kenarları sıra sıra koyu), lacivert göğüs (açık tüy kenarlı), tunç gaga,
# bacaklar ve plaka; altın tüy uçları; yalnız gözler ışır. Çatlak ağı ışımaz, yalnız tüy pulu deseni olarak kullanılır.
# Düz gümüş tüy dokusu: küçük pullar halinde tüy kenarları çok hafif koyulur.
cell=crack(26)
row=smooth((.035-cell)*40)*(abs(x)<.42)
# Revizyon 3: malzeme: her tüy pulunda tel çizgileri ve uca doğru koyulaşan ton, ipeksi mor parıltı.
barb=.5+.5*np.sin(cell*240+p[:,2]*30)
tip=smooth(cell*14)
silver=np.array([112,66,182])*(.94+.06*cloud[:,None])*(1-.16*row)[:,None]*(.86+.1*barb[:,None])*(1.08-.22*tip[:,None])
# Kamera mesafesinde okunan üst üste binen tüy sıraları: koyu dip, açık leylak uç kenarı.
fa=np.arctan2(p[:,0],p[:,1]);fv=p[:,2]*11;fr=np.floor(fv);fu=np.mod(fa*5+.5*np.mod(fr,2),1)-.5
arc=np.mod(fv,1)-1.1*fu*fu*2
body=(abs(x)<.42)
rim=smooth((.2-np.abs(arc-.12))*9)*body;dark=smooth((arc-.45)*2.2)*body
silver=silver*(1-.5*dark[:,None]);silver=silver*(1-.75*rim[:,None])+np.array([196,158,250])*(.75*rim)[:,None]
night=np.array([36,52,124])*(.97+.03*cloud[:,None])+np.array([90,110,200])*(.18*row)[:,None]
night=night*(1-.4*dark[:,None]);night=night*(1-.65*rim[:,None])+np.array([112,146,236])*(.65*rim)[:,None]
void=np.array([18,22,36])*np.ones((len(k),1))
trim=np.array([176,108,34])*(.88+.12*cloud[:,None])
col=np.zeros((len(k),3))
for i,c in enumerate([silver,night,void,trim]):col[k==i]=c[k==i]
col[k==4]=[255,225,140];col[k==5]=[224,176,80]
col*=np.clip(1+.015*n,.95,1.05)[:,None]
def mixc(A,c,w):
 w=np.clip(w,0,1)[:,None];return A*(1-w)+np.array(c)*w
def nearc(c,rx,ry,rz,pw=1.5):return np.exp(-(((x-c[0])/rx)**2+((y-c[1])/ry)**2+((z-c[2])/rz)**2)**pw)
FA=np.load(r/'face.npy');hc=FA[2]
wing=np.abs(x)>.42
wb=smooth((y+.62)*2.2)
col=np.where((wing&(k==1))[:,None],np.array([58,78,176])*(1-wb[:,None])+np.array([136,100,224])*wb[:,None],col)
col=np.where((wing&(k==0))[:,None],np.array([150,112,232]),col)
hd_=(k==0)*(~wing)*smooth((z-hc[2]+.2)*8)
col=mixc(col,[244,226,196],.92*hd_)
for e in FA[:2]:col=mixc(col,[40,22,70],.95*nearc(e,.2,.17,.075)*(k<2))
glow=np.zeros((len(k),3))
glow+=((k==4)*.9)[:,None]*np.array([1,.9,.6])
rough=np.choose(k,[.32,.45,.9,.3,.4,.25])+.03*n-.08*(k==0)*barb-.12*((k==0)|(k==1))*rim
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
