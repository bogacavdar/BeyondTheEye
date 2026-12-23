import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Orakçı: Hunyuan çıktısında ön +z. Zemin, sağdaki başak asası ve önde duran eller kesilir; yenler, porselen eller
# ve orak forge.py'de kurulur. Kapüşon ve cüppe Hunyuan'dan kalır.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'reaper.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.95]                                             # zemin
v=v[~((v[:,0]>.3)&(v[:,2]>.08))]                             # başak asası ve sağ el
v=v[~((v[:,0]>.4)&(v[:,1]>.2))]
v=v[~((abs(v[:,0])>.14)&(v[:,2]>.05)&(v[:,1]>.18)&(v[:,1]<.5))]   # önde kavuşan eller
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
# Elleri kesilen göğüs oyuğu: her x sütununda göğüs önü, hemen alttaki satırın önüyle aynı derinliğe doldurulur.
j0=int(round(.12*72+80))
ref=grid[:,j0,:]
for jj in range(j0+1,int(round(.52*72+80))):
 for xi in range(160):
  zs=np.nonzero(ref[xi])[0]
  cur=np.nonzero(grid[xi,jj])[0]
  if len(zs) and len(cur):grid[xi,jj,cur.min():zs.max()+1]=True
# Etek: belden aşağısı tek bir çan gibi yeniden kurulur; yırtık kenar kalkar, etek düzgün biter.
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
