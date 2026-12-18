import numpy as np
from scipy import ndimage as nd
from pathlib import Path
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'kor.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.835]
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
grid=nd.binary_erosion(grid,iterations=1)
grid=nd.gaussian_filter(grid.astype(float),1.12)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
x,y,z=(np.indices(grid.shape)-80)/72
arms=(y<.362)&(abs(x)>.435-.16*y)&((y>-.27)|(abs(x)>.48))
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
 np.savez(path/('vol%d.npz'%j),v=(np.array(list(vert))-80.5)/72,f=np.array(faces))
 print(j,len(vert))
