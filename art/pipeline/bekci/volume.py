import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Bekci: Hunyuan çıktısında ön +z (konsept s1). Zemin, soldaki asa ve küre, iki el kesilir; iki tunç kılıçlı yeşim
# eller forge.py'de kollar olarak kurulur. Taçlı tunç maske, omuzluklar ve cüppe Hunyuan'dan kalır.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'keeper.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.8]                                              # kaide ve ayaklar
v=v[~((v[:,0]<-.3)&(v[:,2]>.2)&(v[:,1]>.3))]                 # asa başındaki disk
v=v[~((v[:,0]<-.34)&(v[:,1]>-.3)&(v[:,1]<=.3))]             # asa sapı ve sol el
v=v[~((v[:,0]>.36)&(v[:,2]>.15)&(v[:,1]<.0)&(v[:,1]>-.5))]   # sağ elde sarkan kefe
v=v[~((v[:,0]>.52)&(v[:,1]<.12))]                            # sağ el
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
# Kolların önünde kalan göğüs oyuğu: her x sütununda göğüs önü, bel satırının önüyle aynı derinliğe doldurulur.
j0=int(round(-.02*72+80))
ref=grid[:,j0,:]
for jj in range(j0+1,int(round(.44*72+80))):
 for xi in range(160):
  zs=np.nonzero(ref[xi])[0]
  cur=np.nonzero(grid[xi,jj])[0]
  if len(zs) and len(cur):grid[xi,jj,cur.min():zs.max()+1]=True
jm=int(round(-.3*72+80))
base=nd.binary_fill_holes(grid[:,jm,:])
for jj in range(int(round(-.94*72+80)),jm):
 grid[:,jj,:]=nd.binary_dilation(base,iterations=max(0,int((jm-jj)*.2)))
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),1.12)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
for j,mask in enumerate([grid]):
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
