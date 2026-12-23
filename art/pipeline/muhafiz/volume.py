import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Aynakalkan Muhafız: Hunyuan çıktısında ön +z yönündedir. Voksel parmaklar ve omuz dikenleri kesilir; eldivenli yumruklar,
# vizör, göğüs çekirdeği ve sol koldaki ayna kalkan forge.py'de yapılır. Kollar omuzdan ayrılır.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'guard.obj').open() if l.startswith('v ')])
v=v[~((abs(v[:,0])>.5)&(v[:,1]<-.1))]    # voksel parmaklar
v=v[~((v[:,1]>.86)&(abs(v[:,0])>.3))]     # omuz dikenleri
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
# Çizme arkasındaki boşluklar: üç eksende de dilim dilim doldur.
for i in range(160):grid[i]=nd.binary_fill_holes(grid[i]);grid[:,:,i]=nd.binary_fill_holes(grid[:,:,i])
x,y,z=(np.indices(grid.shape)-80)/72
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),1.12)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
# Hunyuan sağ bacağı delik bıraktı: muhafız simetrik, sol yarı sağa aynalanır (kalkan forge.py'de eklenir).
for i in range(81,160):grid[i]=grid[160-i]
arms=(abs(x)>.53)&(y<.4)&(y>-.32)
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
