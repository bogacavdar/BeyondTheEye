import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Avcı Şahin: Hunyuan çıktısında şahin +x yönüne bakıyor, kanatlar ±z boyunca açık (konsept s2). Kanatlar ve ince ayak
# parmakları kesilir, figür ön +z olacak şekilde döndürülür; gövde (vol0) ve baş (vol1) ayrı çıkar. Tüylü kanatlar ve
# pençeler forge.py'de kurulur.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'hawk.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.42]                          # bacaklar ve pençeler: forge.py'de kurulur
v=np.stack([-v[:,2],v[:,1],v[:,0]],1)     # ön +z
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
grid&=(abs(x)<.33)&(((x/.33)**2+((y-.05)/.78)**2<1)|(y>.56))   # kanatlar: kabuk dolduktan sonra yuvarlak kesilir
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),1.12)>.5
ids,n=nd.label(grid)
cnt=np.bincount(ids.ravel());cnt[0]=0
print('parts',sorted(cnt)[-4:])
grid=np.isin(ids,np.nonzero(cnt>cnt.max()*.15)[0])
head=(y>.56)&(abs(x)<.32)&(z>-.12)
for j,mask in enumerate([grid&~head,grid&head]):
 mask=nd.binary_fill_holes(mask)
 ids,n=nd.label(mask)
 cnt=np.bincount(ids.ravel());cnt[0]=0
 mask=np.isin(ids,np.nonzero(cnt>cnt.max()*.15)[0])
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
