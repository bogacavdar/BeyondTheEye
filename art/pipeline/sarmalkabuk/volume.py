import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Sarmalkabuk Yengeci: Hunyuan çıktısında ön +z. Alttaki kaide ve havaya kalkmış kıskaçlar kesilir; kıskaçlar
# forge.py'de iri ezici kıskaçlar olarak omuzdan öne uzanır. Gövde, kabuk ve bacaklar tek parça kalır.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'hermit.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.71]                         # kaide
v=v[~((abs(v[:,0])>.6)&(v[:,1]>.18))]   # havadaki kıskaçlar
v=v[~((abs(v[:,0])>.56)&(v[:,1]>-.08)&(v[:,2]>.25))]   # kıskaç dipleri
v=v[v[:,1]<.02]                            # erimiş kubbe kabuk: forge.py'de sarmal deniz kabuğu (conch) kurulur
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
# Çizme arkasındaki boşluklar: üç eksende de dilim dilim doldur.
for i in range(160):grid[i]=nd.binary_fill_holes(grid[i]);grid[:,:,i]=nd.binary_fill_holes(grid[:,:,i])
x,y,z=(np.indices(grid.shape)-80)/72
grid|=(((x/.52)**2+((y+.08)/.2)**2+((z-.22)/.5)**2)<1)&(y>-.2)   # kesik düz sırt yerine yuvarlak kabuk-gövde (karapaks)
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),1.12)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
arms=np.zeros_like(grid)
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
