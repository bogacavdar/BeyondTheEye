import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Yelkanat Habercisi: Hunyuan çıktısında ön +z yönündedir. Yuvarlak kaide ve voksel eller (sol eldeki alev) kesilir;
# eller, asa, başlık kanatları forge.py'de yapılır. Kollar omuzdan ayrılır, cüppe gövdede kalır.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'herald.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.86]                          # kaide
v=v[~((abs(v[:,0])>.4)&(v[:,1]<-.1))]    # voksel eller ve sol eldeki alev
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
# Omuz örtüsü başı yutmasın: başlık sütununun dışında kalan kambur indirilir, omuzlar daralır.
hr=np.sqrt(((x-.16)/.2)**2+((z-.2)/.24)**2)
grid&=~((hr>1)&(y>np.maximum(.44,.64-.3*(hr-1))))
grid&=~((y>.3)&(abs(x-.08)>.5))
# Etek: belden aşağısı tek bir çan gibi yeniden kurulur; yırtık kenar kalkar, etek düzgün biter.
jm=int(round(-.55*72+80))
base=nd.binary_fill_holes(grid[:,jm,:])
for jj in range(int(round(-.85*72+80)),jm):
 grid[:,jj,:]=nd.binary_dilation(base,iterations=max(0,int((jm-jj)*.22)))
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),1.12)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
# Geniş yenler omuzdan ayrılır; aşağı indikçe sınır dışa kayar ve cüppe gövdede kalır.
arms=(y<.3)&(y>-.32)&(abs(x)>.34+.06*np.clip((.3-y)/.6,0,1))
for j,mask in enumerate([grid&~arms,grid&arms&(x<0),grid&arms&(x>0)]):
 mask=nd.binary_fill_holes(mask)
 ids,n=nd.label(mask)
 mask=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
 vert={};faces=[]
 for axis in range(3):
  for d in [-1,1]:
   a=np.argwhere(mask&~np.roll(mask,-d,axis=axis))
   for pt in a:
    f=[]
    for u,w in [(0,0),(1,0),(1,1),(0,1)]:
     b=list(pt);b[axis]+=int(d>0);b[(axis+1)%3]+=u;b[(axis+2)%3]+=w
     f.append(vert.setdefault(tuple(b),len(vert)))
    faces.append(f if d<0 else f[::-1])
 vv=(np.array(list(vert))-80.5)/72
 np.savez(path/('vol%d.npz'%j),v=vv,f=np.array(faces))
 print(j,len(vert),vv.min(0).round(2),vv.max(0).round(2))
