# prep.py <görüntü.png> <çıktı klasörü> <ad>: zemini keser; <ad>_cut.png (saydam, kırpık) ve Hunyuan girdisi urn<i>.png
# (beyaz kare, %8 pay). Kırpık görüntü Blender'da ön yansıtma dokusu olarak kullanılır.
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
def cut(p):
    im=Image.open(p).convert('RGB');a=np.asarray(im).astype(float);h,w=a.shape[:2]
    # zemin rengi kenarlardan yumuşak geçişle hesaplanır, yalnız kenara bağlı alan silinir
    yy,xx=np.mgrid[0:h,0:w];e=np.zeros((h,w),bool);e[:26]=e[-8:]=e[:,:12]=e[:,-12:]=True
    X=np.stack([np.ones(e.sum()),xx[e]/w,yy[e]/h],1);bg=np.stack([np.stack([np.ones(h*w),xx.ravel()/w,yy.ravel()/h],1)@np.linalg.lstsq(X,a[e][:,c],rcond=None)[0] for c in range(3)],1).reshape(h,w,3)
    d=np.abs(a-bg).max(2);m=Image.fromarray(((d<20)*255).astype('uint8'));f=m.copy()
    for s in ((0,0),(w-1,0),(0,h-1),(w-1,h-1)):
        if f.getpixel(s)==255:ImageDraw.floodfill(f,s,128)
    al=Image.fromarray(((np.asarray(f)!=128)*255).astype('uint8')).filter(ImageFilter.MedianFilter(5))
    # kulp gibi kapalı boşluklarda kalan zemin
    H=Image.fromarray((((d<11)&(np.asarray(f)!=128))*255).astype('uint8')).filter(ImageFilter.MedianFilter(5));A0=np.asarray(al).copy();h4=H.copy()
    for yy0 in range(0,h,12):
        for xx0 in range(0,w,12):
            if h4.getpixel((xx0,yy0))==255:
                ImageDraw.floodfill(h4,(xx0,yy0),90);k=np.asarray(h4)==90
                if k.sum()>700:A0[np.asarray(Image.fromarray((k*255).astype('uint8')).filter(ImageFilter.MaxFilter(5)))>0]=0
                h4=Image.fromarray(np.where(k,0,np.asarray(h4)).astype('uint8'))
    al=Image.fromarray(A0)
    # en büyük parça dışındaki kırıntılar atılır
    s=al.resize((w//4,h//4));best=None;arr=np.asarray(s).copy();seen=0
    t=s.point(lambda v:255 if v>127 else 0);n=0
    while True:
        q=np.argwhere(np.asarray(t)==255)
        if len(q)==0:break
        ImageDraw.floodfill(t,(int(q[0][1]),int(q[0][0])),100);k=np.asarray(t)==100
        if k.sum()>12*1 and (best is None or k.sum()>best.sum()):best=k.copy()
        t=t.point(lambda v:0 if v==100 else v)
    keep=Image.fromarray((best*255).astype('uint8')).resize((w,h)).filter(ImageFilter.MaxFilter(9))
    al=Image.fromarray(np.minimum(np.asarray(al),np.asarray(keep))).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
    o=im.convert('RGBA');o.putalpha(al);return o.crop(al.getbbox())

if __name__ == '__main__':
    src, out, ad = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    out.mkdir(parents=True, exist_ok=True)
    c = cut(src)
    # zemin gölgesi: alt %35'teki gri (doygunluğu düşük, beyaz olmayan) pikseller atılır, sonra en büyük parça kalır
    hsv = np.asarray(c.convert('RGB').convert('HSV')).astype(float) / 255
    al = np.asarray(c.getchannel('A')).copy()
    yy = np.arange(c.height)[:, None] / c.height
    import os
    gray = (hsv[..., 1] < .13) & (hsv[..., 2] < .8) & (yy > float(os.environ.get('SHADOW_Y', .65)))
    al[gray] = 0
    m = Image.fromarray(al).point(lambda v: 255 if v > 127 else 0).filter(ImageFilter.MinFilter(5))
    t = m.resize((c.width // 4, c.height // 4))
    best = None
    while True:
        q = np.argwhere(np.asarray(t) == 255)
        if len(q) == 0:
            break
        ImageDraw.floodfill(t, (int(q[0][1]), int(q[0][0])), 100)
        k = np.asarray(t) == 100
        if best is None or k.sum() > best.sum():
            best = k.copy()
        t = t.point(lambda v: 0 if v == 100 else v)
    keep = np.asarray(Image.fromarray((best * 255).astype('uint8')).resize(c.size).filter(ImageFilter.MaxFilter(9)))
    al = np.minimum(al, keep)
    c.putalpha(Image.fromarray(al))
    c = c.crop(c.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox())
    c.save(out / (ad + '_cut.png'))
    s = int(max(c.size) * 1.16)
    sq = Image.new('RGB', (s, s), (255, 255, 255))
    sq.paste(c, ((s - c.width) // 2, (s - c.height) // 2), c)
    sq.resize((1024, 1024), Image.LANCZOS).save(out / sys.argv[4] if len(sys.argv) > 4 else out / 'urn0.png')
    print('cut', c.size)
