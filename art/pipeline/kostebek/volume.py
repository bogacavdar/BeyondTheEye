import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Gülburun Köstebek: konsept üç çeyrek açıdan çizildi, Hunyuan çıktısında baş -x ve biraz +z yönündedir.
# Zemin plakası kesilir, gövde başı +z'ye (öne) bakacak biçimde döndürülür ve kameranın gördüğü yarı
# aynalanır. Ön pençeler kol olarak ayrılır; tırnaklar, burun, kristaller ve gözler forge.py'de yapılır.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'mole.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.585]  # zemin plakası
snout=np.array([-.96,.41]);tail=np.array([.99,-.22])
d=snout-tail;a=np.pi/2-np.arctan2(d[1],d[0])
c,s=np.cos(a),np.sin(a)
x,z=v[:,0]*c-v[:,2]*s,v[:,0]*s+v[:,2]*c
v=np.stack([x,v[:,1],z],1)
head=v[(v[:,2]>v[:,2].max()-.35)]
v[:,0]-=np.median(head[:,0])
keep=v[v[:,0]>=0]
v=np.concatenate([keep,keep*[-1,1,1]])
v[:,2]-=(v[:,2].max()+v[:,2].min())/2
v[:,1]-=v[:,1].min()+.0
v[:,1]-=.62
print('points',len(v),v.min(0).round(2),v.max(0).round(2))
grid=np.zeros((160,160,160),bool)
grid[tuple(np.clip(np.rint(v*72+80).astype(int),0,159).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),1.12)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
# Aynalamada ikiye ayrılan voksel burun kesilir; tek parça gül burun forge.py'de yapılır.
grid&=~((z>.78)&(y<.02))
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
# Kalça ve kuyruk yerde yanlara yayılıp erimiş gibi durmasın: alt kısım gövde genişliğinde kalır, yassı kuyruk kesilir.
grid&=~((y<-.38)&(abs(x)>.44-.1*np.clip((y+.38)/-.24,0,1)))
grid&=~((y<-.42)&(z<-.72))
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
# Ön ayak kökleri kol olur (ArmL/ArmR); kürek pençeler forge.py'de bunlara eklenir.
arms=(abs(x)>.2)&(y<-.45)&(z>.04)&(z<.34)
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
