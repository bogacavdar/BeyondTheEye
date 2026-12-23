import numpy as np
from scipy import ndimage as nd
from pathlib import Path
# Deniz Atı (Balık sıçrayanı): Hunyuan çıktısı yassı kabartma ve topak; gövde analitik kurulur. Ön -x (burun sola), yan
# basık S eğrisi: öne bükük at başı ve uzun boru burun, ince boyun, öne şişkin karın, arkaya inip öne doğru sarmal yapan
# kuyruk (deniz atı silüeti). Konsept s1 yalnız renk ve duruş için. Taç dikenleri, göz, burun ucu ve yüzgeç forge.py'de.
path=Path(__file__).parent
x,y,z=(np.indices((160,160,160))-80)/72
P=[(-.76,.5,.07),(-.64,.54,.075),(-.52,.58,.085),(-.44,.62,.13),(-.32,.66,.17),(-.24,.66,.16),(-.16,.54,.15),(-.14,.4,.16),
   (-.14,.22,.24),(-.12,.04,.3),(-.07,-.16,.3),(.04,-.34,.26),(.16,-.48,.2),(.3,-.56,.16)]
C=(.3,-.74)
for i in range(1,17):
 t=i/16;th=.5*np.pi-t*1.9*np.pi;r=.18*(1-.55*t)
 P.append((C[0]+r*np.cos(th),C[1]+r*np.sin(th),.14*(1-.7*t)))
grid=np.zeros(x.shape,bool)
for (a,b,r0),(c,d,r1) in zip(P[:-1],P[1:]):
 for s in np.linspace(0,1,8):
  px,py,r=a+(c-a)*s,b+(d-b)*s,r0+(r1-r0)*s
  grid|=((x-px)**2+(y-py)**2+(z/.85)**2)<r*r
grid=nd.gaussian_filter(grid.astype(float),1.4)>.5
ids,n=nd.label(grid)
grid=ids==np.argmax(np.bincount(ids.ravel())[1:])+1
mask=nd.binary_fill_holes(grid)
vert={};faces=[]
for axis in range(3):
 for dd in [-1,1]:
  a=np.argwhere(mask&~np.roll(mask,-dd,axis=axis))
  for pt in a:
   f=[]
   for u,w in [(0,0),(1,0),(1,1),(0,1)]:
    b=list(pt);b[axis]+=int(dd>0);b[(axis+1)%3]+=u;b[(axis+2)%3]+=w
    f.append(vert.setdefault(tuple(b),len(vert)))
   faces.append(f if dd<0 else f[::-1])
vv=(np.array(list(vert))-80.5)/72
np.savez(path/'vol0.npz',v=vv,f=np.array(faces),feet=np.array([]),nose=np.zeros(3))
print(0,len(vert),vv.min(0).round(2),vv.max(0).round(2))
