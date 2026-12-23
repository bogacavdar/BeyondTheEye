import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Gül Dikeni: Hunyuan çıktısında ön +z yönündedir. Zemin plakası ve gül başı kesilir; gül forge.py'de yaprak yaprak kurulur.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'thorn.obj').open() if l.startswith('v ')])
v=v[(v[:,1]>-.85)&(v[:,1]<.62)]
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
# Elin ince voksel pençeleri kesilir; pençeler forge.py'de eğri diken olarak yapılır.
grid&=~(((x>.52)|(x<-.38))&(y<-.53))
grid=nd.binary_erosion(grid,iterations=1)
grid=nd.gaussian_filter(grid.astype(float),1.0)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
# Kollar omuzdan ayrılır; aşağıda bacağa yaklaşan el bölgesi için sınır dışa kayar.
right=(x>np.where(y>-.2,.45,.555))&(y<.24)
left=(x<-np.where(y>-.2,.3,.38))&(y<.24)
for j,mask in enumerate([grid&~right&~left,grid&left,grid&right]):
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
 extra={}
 if j==0:
  # Bacak uçları: her bacağın en alt voksel kümesi pençeli ayak yeri olarak kaydedilir.
  feet=[]
  legs,nl=nd.label(mask&(y<-.68))
  for i in range(1,nl+1):
   p=np.argwhere(legs==i)
   if len(p)<30:continue
   lo=p[:,1].min();tip=p[p[:,1]<=lo+3]
   c=(tip.mean(0)-80)/72;c[1]=(lo-80)/72
   feet.append(c)
  extra['feet']=np.array(feet);print('feet',np.round(feet,2))
 np.savez(path/('vol%d.npz'%j),v=vv,f=np.array(faces),**extra)
 print(j,len(vert),vv.min(0).round(2),vv.max(0).round(2))
