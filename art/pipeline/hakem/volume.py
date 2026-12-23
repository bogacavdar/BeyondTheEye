import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Hakem: Hunyuan çıktısında ön +z (konsept s1). Zemin, soldaki asa ve küre, iki el kesilir; iki tunç kılıçlı yeşim
# eller forge.py'de kollar olarak kurulur. Taçlı tunç maske, omuzluklar ve cüppe Hunyuan'dan kalır.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'arbiter.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.96]                                             # zemin
v=v[~((v[:,0]<-.33)&(v[:,2]>.15))]                           # asa
v=v[~((v[:,0]<-.29)&(v[:,1]>.38)&(v[:,2]>.12))]              # sol el ve küre
v=v[~((v[:,0]>.43)&(v[:,1]>.38)&(v[:,2]>.15))]               # sağ el
v=v[v[:,1]<.66]                                              # baş: forge.py'de taçlı tunç maske kurulur
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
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
