import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Rüya Balığı: Hunyuan çıktısı üç çeyrek açıyla yere yapışık ve kullanılamaz; gövde analitik olarak kurulur (ön -x, yan
# basık, kör iri baş, incelen kuyruk sapı) ve ağız açık bir V oyuk olarak kesilir. Yüzgeçler, kuyruk, gözler ve dişler
# forge.py'de. Konsept s1 yalnız renk ve duruş için.
path=Path(__file__).parent
x,y,z=(np.indices((160,160,160))-80)/72
t=(x+.78)/1.28
hf=.4*np.sqrt(np.clip(1-((t-.38)/.4)**2,0,1))
hb=.4-.31*np.clip((t-.38)/.62,0,1)**1.3
h=np.where(t<.38,hf,hb)*((t>=0)&(t<=1))
w=.7*h
yc=.03*np.sin(t*3)
grid=((y-yc)/np.maximum(h,1e-3))**2+(z/np.maximum(w,1e-3))**2<1
k_=.55*np.clip(-.56-x,0,None)
grid&=~((x<-.56)&(np.abs(y+.04)<k_)&(np.abs(z)<.85*np.maximum(w,1e-3)))   # açık ağız
grid=nd.gaussian_filter(grid.astype(float),1.2)>.5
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
feet=[];nose=np.zeros(3)
np.savez(path/'vol0.npz',v=vv,f=np.array(faces),feet=np.array(feet),nose=nose)
print(0,len(vert),vv.min(0).round(2),vv.max(0).round(2))
