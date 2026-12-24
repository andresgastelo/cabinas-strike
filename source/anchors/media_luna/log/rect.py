from PIL import Image, ImageDraw
im=Image.open("E:/Cabinas Strike - San Miguel/refs/satellite/sat_r3c2.png").convert("RGB")
O=(917.15,-998.05);e=(.882,-.472);n=(.472,.882);S=10
W,H=480,1040
def src(px,py):
    s=(px-W/2)/S; t=(H/2-py)/S
    x=O[0]+s*e[0]+t*n[0]; y=O[1]+s*e[1]+t*n[1]
    return (800+.857*(x-653), 500-.857*(y+1271))
o=src(0,0);a=src(1,0);b=src(0,1)
r=im.transform((W,H),Image.AFFINE,(a[0]-o[0],b[0]-o[0],o[0],a[1]-o[1],b[1]-o[1],o[1]),Image.BICUBIC)
c=Image.new("RGB",(1000,1060),(0,0,0));c.paste(r,(0,0))
g=r.copy();d=ImageDraw.Draw(g)
for s in range(-20,21,5):
    x=W/2+s*S;d.line([(x,0),(x,H)],fill=(255,255,0) if s==0 else (120,120,60));d.text((x+2,2),str(s),fill=(255,255,0))
for t in range(-50,51,5):
    y=H/2-t*S;d.line([(0,y),(W,y)],fill=(255,255,0) if t==0 else (120,120,60));d.text((2,y+1),str(t),fill=(255,255,0))
d.rectangle([W/2-179,H/2-466,W/2+179,H/2+466],outline=(255,0,0))
c.paste(g,(500,0));c.save("rect.png")
