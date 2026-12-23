import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Çığ Yuvarlağı: Hunyuan çıktısı üç çeyrek açıyla çapraz durur (kuyruk -x-z, baş +x+z); y ekseninde döndürülüp x aynalanır,
# baş -x olur (Kor Koçu düzeni). Zemin levhası kesilir.
path=Path(__file__).parent
v=np.array([list(map(float,l.split()[1:])) for l in (path/'aval.obj').open() if l.startswith('v ')])
v=v[v[:,1]>-.78]
a=np.arctan2(.88,1.75)+.1;c,s=np.cos(a),np.sin(a)
v=np.stack([-(v[:,0]*c+v[:,2]*s),v[:,1],-v[:,0]*s+v[:,2]*c],1)
v[:,2]+=.04
v*=.9                                                          # ızgaraya sığsın
grid=np.zeros((160,160,160),bool)
grid[tuple(np.rint(v*72+80).astype(int).T)]=True
grid=nd.binary_dilation(grid,iterations=2)
grid=nd.binary_closing(grid,iterations=3)
grid=nd.binary_fill_holes(grid)
for i in range(grid.shape[1]):grid[:,i,:]=nd.binary_fill_holes(grid[:,i,:])
x,y,z=(np.indices(grid.shape)-80)/72
# Sırttaki Hunyuan dikenleri ince ve topak; sırt yumuşatılır, buz kristal plakalar forge.py'de dikilir.
grid&=~(x<-.7)                                                 # yana dönük Hunyuan başı: simetrik baş forge.py'de
grid=nd.binary_erosion(grid,iterations=2)
grid=nd.gaussian_filter(grid.astype(float),2.4)>.5                 # kutu gibi sırt kenarları yuvarlansın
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
legs,nl=nd.label(mask&(y<-.6)&(x<.6))
for i in range(1,nl+1):
 p=np.argwhere(legs==i)
 if len(p)<40:continue
 lo=p[:,1].min();tip=p[p[:,1]<=lo+3]
 c=(tip.mean(0)-80)/72;c[1]=(lo-80)/72
 feet.append(c)
print('feet',np.round(feet,2))
hd=vv[vv[:,0]<vv[:,0].min()+.05]
nose=hd.mean(0);print('nose',nose.round(2))
np.savez(path/'vol0.npz',v=vv,f=np.array(faces),feet=np.array(feet),nose=nose)
print(0,len(vert),vv.min(0).round(2),vv.max(0).round(2))
