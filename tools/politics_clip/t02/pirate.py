from PIL import Image, ImageDraw, ImageFilter
W,H=300,300
im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im)
# прапор, що звисає складками: темні вертикальні смуги
for x in range(W):
    import math
    s=int(18+14*math.sin(x/22))
    d.line([(x,0),(x,H)],fill=(s,s,s+2,255))
cx,cy=150,120
d.ellipse([cx-48,cy-55,cx+48,cy+35],fill=(235,235,230,255))
d.rectangle([cx-28,cy+20,cx+28,cy+52],fill=(235,235,230,255))
for ex in (-20,20): d.ellipse([cx+ex-15,cy-20,cx+ex+15,cy+10],fill=(20,20,22,255))
d.polygon([(cx,cy+12),(cx-8,cy+26),(cx+8,cy+26)],fill=(20,20,22,255))
for tx in range(-20,25,10): d.line([(cx+tx,cy+36),(cx+tx,cy+52)],fill=(20,20,22,255),width=3)
for a,b in (((cx-90,cy+70),(cx+90,cy+150)),((cx+90,cy+70),(cx-90,cy+150))):
    d.line([a,b],fill=(235,235,230,255),width=22)
    for p in (a,b):
        d.ellipse([p[0]-16,p[1]-16,p[0]+16,p[1]+16],fill=(235,235,230,255))
im=im.filter(ImageFilter.GaussianBlur(1.2))
im.save('pirate.png')
