import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Hasır Dev: Hunyuan çıktısında ön +z. Başın üstündeki saman dikenleri, ince boynuzlar ve sarkan kollar kesilir;
# örgü boynuzlar, saman perçemleri ve kalın örgü kollar forge.py'de kurulur.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'wicker.obj').open() if l.startswith('v ')])
v=v[v[:,1]<.66]                                              # saman dikenleri
v=v[~((np.abs(v[:,0])>.5)&(v[:,1]>.3))]                      # boynuzlar
v=v[~((np.abs(v[:,0])>.52)&(v[:,1]<.25))]                    # sarkan kollar
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
# Saman arası oyuklar peynir deliği gibi durmasın: bacakların üstünde güçlü kapama.
up=int(round(-.55*72+80))
top=nd.binary_closing(grid,iterations=7)
grid[:,up:,:]=top[:,up:,:]
for i in range(160):grid[i]=nd.binary_fill_holes(grid[i]);grid[:,:,i]=nd.binary_fill_holes(grid[:,:,i])
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),1.5)>.5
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
