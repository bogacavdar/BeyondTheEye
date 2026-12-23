import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Dağ Keçisi: Hunyuan çıktısında baş +x yönündedir; x aynalanır, baş -x olur (Kor Koçu düzeni).
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'koc.obj').open() if l.startswith('v ')])
v[:,0]*=-1
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
# Yana dönük Hunyuan başı ve boynuzlar kesilir; simetrik baş, buz boynuzlar ve sakal forge.py'de kurulur.
# Toynak uçları da kesilir, toynaklar forge.py'de.
grid&=~((y>.5)&(x<-.02))
grid&=~((x<-.6)&(y>.3))
grid&=~(x>.86)
grid&=~(y<-.84)
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),1.12)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
mask=nd.binary_fill_holes(grid)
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
# Bacak uçları: her bacağın en alt voksel kümesi toynak yeri olarak kaydedilir.
feet=[]
legs,nl=nd.label(mask&(y<-.42))
for i in range(1,nl+1):
 p=np.argwhere(legs==i)
 if len(p)<40:continue
 lo=p[:,1].min();tip=p[p[:,1]<=lo+3]
 c=(tip.mean(0)-80)/72;c[1]=(lo-80)/72
 feet.append(c)
print('feet',np.round(feet,2))
np.savez(path/'vol0.npz',v=vv,f=np.array(faces),feet=np.array(feet))
print(0,len(vert),vv.min(0).round(2),vv.max(0).round(2))
