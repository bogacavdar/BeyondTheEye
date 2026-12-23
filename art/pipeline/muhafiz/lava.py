from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvguard.npy')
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
# Aynakalkan Muhafız: cilalı gümüş zırh (levha kenarlarında ince koyu çizgiler), gece mavisi bel, kol ve baldır zırhı;
# kalkan yüzü açık gümüş ayna, vizör ve göğüs çekirdeği buz mavisi ışır.
seam=smooth((.035-v)*30)
silver=np.array([214,222,236])*np.ones((len(k),1))
night=np.array([26,36,78])*(.96+.04*cloud[:,None])
void=np.array([18,22,36])*np.ones((len(k),1))
trim=np.array([232,240,252])*np.ones((len(k),1))
# Revizyon 6: fasetlerin her biri göğün başka bir tonunu yansıtır (koyu gece mavisinden parlak beyaza).
MR=np.load(r/'mirror.npy');dq=p-MR[:3];u1=dq@MR[3:6];u2=dq@MR[6:9];mr=np.hypot(u1,u2);an=np.mod(np.arctan2(u2,u1),2*np.pi)/(2*np.pi)
tone=np.array([[44,84,170],[250,253,255],[104,150,220],[176,190,244],[26,50,122],[214,234,255],[74,118,200],[150,206,250]],float)
i8=np.floor(an*8).astype(int)%8;i16=np.floor(an*16).astype(int)%16
fid=np.where(mr<.145,1,np.where(mr<.28,(i16*3+2)%8,(i16*5+i8)%8))
ism=(k==3)&(mr<.45);trim[ism]=tone[fid[ism]]*(.86+.22*sat(.5+u2[ism]*1.2+u1[ism]*.8))[:,None]
col=np.zeros((len(k),3))
for i,c in enumerate([silver,night,void,trim]):col[k==i]=c[k==i]
col[k==4]=[191,230,255];col[k==5]=[159,182,216]
col*=np.where(k==0,1.0,np.clip(1+.04*cloud+.04*n+.04*grain,.85,1.15))[:,None]   # gümüş plakalarda pütür yok
ice=np.array([.55,.75,1.0])
glow=np.zeros((len(k),3))
glow+=((k==3)*.04)[:,None]*ice
glow+=((k==4)*.9)[:,None]*np.array([.7,.88,1])
rough=np.choose(k,[.18,.6,.9,.08,.4,.25])+.01*n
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
col,rough,metalm=matup(col,rough,{0:.5,3:.5,5:.5},.12)
for name,data in [('Rock',np.clip(col/255,0,1)),('Magma',np.power(np.clip(glow,0,1),1/2.2)),('Polish',np.stack([np.clip(rough,0,1)]*2+[np.clip(metalm,0,1)],1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
