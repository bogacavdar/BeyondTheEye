# Kurulum görselleri: oyunun fragmanındaki amblem ve sahneden. python gorsel.py <son.png> <sahne.png>
import sys
from PIL import Image, ImageDraw, ImageFilter
son=Image.open(sys.argv[1]).convert('L'); cx,cy,r=960,315,282
a=son.crop((cx-r,cy-r,cx+r,cy+r)).resize((1024,1024),Image.LANCZOS)
hi=a.getextrema()[1]; a=a.point(lambda v:min(255,int(max(0,v-10)/(hi*0.62-10)*255)))
k=Image.new('L',(1024,1024),0); ImageDraw.Draw(k).ellipse((8,8,1016,1016),fill=255)
zem=Image.new('RGB',(1024,1024)); p=zem.load()
for y in range(1024):
    for x in range(1024):
        d=min(1,((x-512)**2+(y-512)**2)**.5/512); p[x,y]=(int(34-22*d),int(38-25*d),int(92-52*d))
zem.paste(Image.new('RGB',(1024,1024),(255,222,150)),(0,0),a); zem.putalpha(k)
zem.resize((256,256),Image.LANCZOS).save('ikon.png')
# küçük boylarda halka okunmaz: ay ve göze yaklaş
ic=zem.crop((110,110,914,914)); m=Image.new('L',(804,804),0); ImageDraw.Draw(m).ellipse((4,4,800,800),fill=255); ic.putalpha(m)
boy=[(ic if s<=48 else zem).resize((s,s),Image.LANCZOS) for s in(16,20,24,32,40,48,64,128,256)]
boy[-1].save('ikon.ico',sizes=[(b.width,b.height) for b in boy],append_images=boy[:-1])
W,H=1520,860
f=Image.open(sys.argv[2]).convert('RGB').crop((250,200,1350,822)).resize((W,H),Image.LANCZOS)
g=Image.new('L',(W,1)); [g.putpixel((x,0),int(255*max(0.0,min(1.0,1.5-x/W*2.3)))) for x in range(W)]
f.paste(Image.new('RGB',(W,H),(9,10,26)),(0,0),g.resize((W,H)))
ImageDraw.Draw(f); f.save('arka.jpg',quality=88)
