from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
r=Path(__file__).parent
N=1024
tris=np.load(r/'uvseahorse.npy')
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
# Deniz Atı (Balık yüzeyi: pul ve sedef; çatlak ağı yok). k: 0 sedef gövde halkaları, 1 lila tül yüzgeç ve dikenler,
# 3 aqua-inci karın plakaları. Deniz atının kemik halkaları: dikey eksende sıra sıra boğumlu sedef halkalar, boğum
# araları koyu; her halkada lila-aqua sedef geçişi ve küçük inci yumru sırası.
ring=z*11+.25*noise(4)
fr=ring-np.floor(ring)
groove=np.exp(-((fr-.5)/.09)**2)
ang=np.arctan2(x,y)
knob=np.exp(-(((fr-.05)%1)/.12)**2)*(.5+.5*np.cos(ang*9))
iri=.5+.5*np.sin(ang*2+z*3+noise(5)*2)
lil=np.array([196,172,236]);aq=np.array([150,226,224]);pearl=np.array([240,234,248])
body=np.array([150,104,222])*(1-iri[:,None])+np.array([70,214,204])*iri[:,None]
body=body*(1-.6*groove[:,None])+pearl*(.35*knob)[:,None]
# Revizyon 3 (Astra: gövde tekdüze): sırttan karına ton geçişi, mor benekler, sırt boyunca koyu şerit, parlak boğumlar.
side=.5+.5*np.cos(ang)
spot=smooth((.3-np.sqrt((((ang*4+.5*np.floor(ring))%1)-.5)**2+((fr-.02+.5)%1-.5)**2))*12)
dors=smooth((np.cos(ang)-.85)*8)
body=body*(.78+.3*side[:,None])
body=body*(1-.8*spot[:,None])+np.array([255,226,150])*(.8*spot)[:,None]   # halka başına açık altın benek sırası
body=body*(1-.5*dors[:,None])+np.array([80,48,130])*(.5*dors)[:,None]
body=body+np.array([40,36,30])*(.6*knob)[:,None]
stone=np.array([[200,176,236],[226,206,252],[255,150,196],[170,232,226],[184,244,255],[213,66,18]])[k].astype(float)
stone[k==0]=body[k==0]
belly=np.array([255,236,206])
stone[k==3]=(belly*(1-.35*groove[:,None]))[k==3]
ray=.5+.5*np.sin(np.arctan2(z-1.0,-y)*40+noise(6)*2)
stone[k==1]*=(.84+.2*ray[k==1])[:,None]
stone*=np.clip(1+.03*cloud+.03*n,.9,1.1)[:,None]
def mixc(A,c,w):
 w=np.clip(w,0,1)[:,None];return A*(1-w)+np.array(c)*w
def nearc(c,rx,ry,rz,pw=1.5):return np.exp(-(((x-c[0])/rx)**2+((y-c[1])/ry)**2+((z-c[2])/rz)**2)**pw)
FA=np.load(r/'face.npy');ec=FA[:2].mean(0);tp=FA[2]
hw=(k==0)*smooth((z-ec[2]+.24)*7)*smooth((y-ec[1]+.26)*7)
stone=mixc(stone,[246,226,255],.9*hw)
for e in FA[:2]:stone=mixc(stone,[52,22,96],.92*nearc(e,.1,.125,.115,3)*(k==0))
stone=mixc(stone,[70,30,120],.9*nearc(tp,.2,.1,.14,2)*((k==0)|(k==3)))
heat=np.zeros(len(k))
albedo=stone
glow=np.zeros((len(k),3))
glow+=(hw*.035)[:,None]*np.array([.9,.8,1.])
glow+=(k==4)[:,None]*np.array([.6,.95,1.0])
rough=sat(.26+.04*n+.25*groove*(k!=1)+.25*(k==1))
glassm=np.zeros(len(k))
for name,data in [('Rock',sat(albedo/255)),('Magma',np.power(glow,1/2.2)),('Polish',np.stack([rough]*3,1))]:
 a=np.zeros((N,N,4),np.float32);a[ok,:3]=data;a[:,:,3]=1
 np.save(r/(name+'.npy'),a[near])
print(len(k),np.bincount(k))
