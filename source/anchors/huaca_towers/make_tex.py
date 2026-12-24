import os,random
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
random.seed(5); os.makedirs('tex',exist_ok=True)
S=[((180,166,140),(150,136,104)),((164,154,138),(136,128,112)),((198,182,150),(166,140,108)),((154,144,120),(138,130,96))]
def noise(w,h,col,amt=10):
    n=Image.effect_noise((w//4,h//4),40).resize((w,h),Image.BILINEAR).filter(ImageFilter.GaussianBlur(2))
    f=Image.effect_noise((w,h),7)
    im=Image.merge('RGB',[n.point(lambda v,c=c:int(max(0,min(255,c+(v-128)*amt/40)))) for c in col])
    return ImageChops.add(im,Image.merge('RGB',[f]*3),1,-128)
def streaks(d,w,h,n,col):
    for _ in range(n):
        x=random.randrange(w);y=random.randrange(h);d.line([(x,y),(x,min(h,y+random.randrange(15,90)))],fill=col,width=random.randrange(1,4))
def window(d,x0,y0,x1,y1,kind):
    d.rectangle([x0,y0,x1,y1],fill=(38,36,34))
    ix0,iy0,ix1,iy1=x0+5,y0+5,x1-5,y1-5; m=(ix0+ix1)//2
    for k,(a,b) in enumerate(((ix0,m-2),(m+2,ix1))):
        base=random.choice([(58,70,82),(44,54,66),(72,86,98)])
        d.rectangle([a,iy0,b,iy1],fill=base); d.polygon([(a,iy1),(a,iy0+(iy1-iy0)//2),(b,iy0),(b,iy0+10)],fill=tuple(c+16 for c in base))
    cur=random.choice([(196,188,170),(170,150,128),(120,60,52),(214,210,200),(80,100,130)])
    if kind in (1,4,6):
        a,b=(ix0,ix1) if kind==6 else ((ix0,m-2) if kind==1 else (m+2,ix1))
        d.rectangle([a,iy0,b,iy1],fill=cur)
        for x in range(a,b,9): d.line([(x,iy0),(x,iy1)],fill=tuple(c*4//5 for c in cur),width=3)
    if kind in (2,5): d.rectangle([ix0 if kind==2 else m+2,iy0,m-2 if kind==2 else ix1,iy1],fill=(14,13,12))
    if kind in (3,5): d.rectangle([ix0,iy0,ix1,iy0+(iy1-iy0)*2//5],fill=cur)
    d.line([(m,iy0),(m,iy1)],fill=(30,28,26),width=5)
# 4 bays x 4 floors: 3.2 m x 2.6 m each, 80 px/m.  (window x0,x1,z0,z1) in metres, mirrored in build script
BAY=[[(0.8,2.4,1.0,2.2)],[(0.35,1.55,1.0,2.2),(2.05,2.85,1.55,2.2)],[(0.55,2.65,0.95,2.25)],[(0.55,1.25,1.5,2.15),(1.95,2.65,1.5,2.15)]]
for i,(up,lo) in enumerate(S):
    im=noise(1024,832,up); d=ImageDraw.Draw(im); streaks(d,1024,832,150,tuple(c-16 for c in up))
    for f in range(4):
        yb=832-f*208
        d.line([(0,yb-1),(1024,yb-1)],fill=tuple(c-50 for c in up),width=4); d.line([(0,yb-7),(1024,yb-7)],fill=tuple(min(255,c+22) for c in up),width=4)
        for k,W in enumerate(BAY):
            for x0,x1,z0,z1 in W:
                a,b=k*256+int(x0*80),k*256+int(x1*80); t,bt=yb-int(z1*80),yb-int(z0*80)
                d.rectangle([a-6,t-6,b+6,bt+6],fill=tuple(c-30 for c in up))
                window(d,a,t,b,bt,random.choice((0,0,1,2,3,4,5,6)))
                d.rectangle([a-8,bt,b+8,bt+7],fill=tuple(min(255,c+40) for c in up)); d.rectangle([a-8,bt+7,b+8,bt+11],fill=tuple(c-55 for c in up))
            if random.random()<.45:   # vent
                x=k*256+random.choice((14,222)); y=yb-int(random.uniform(1.7,2.2)*80); d.ellipse([x,y,x+15,y+15],fill=(40,36,32),outline=(200,195,185),width=2)
    im.save(f'tex/fac{i}.jpg',quality=86)
    for n,c in (('up',up),('lo',lo)):
        im=noise(512,512,c,14); d=ImageDraw.Draw(im); streaks(d,512,512,70,tuple(v-18 for v in c))
        d.line([(0,3),(512,3)],fill=tuple(v-30 for v in c),width=2); d.line([(3,0),(3,512)],fill=tuple(v-22 for v in c),width=2)
        im.save(f'tex/{n}{i}.jpg',quality=85)
im=Image.new('RGB',(1024,512)); d=ImageDraw.Draw(im)
for k in range(8): window(d,(k%4)*256,(k//4)*256,(k%4)*256+255,(k//4)*256+255,k%7)
im.save('tex/win.jpg',quality=88)
# doors atlas, 4 cells of 256x512: lobby, bin room, booth window, louvre
im=Image.new('RGB',(1024,512),(60,58,55)); d=ImageDraw.Draw(im)
d.rectangle([0,0,255,511],fill=(40,36,32))
for a,b in ((14,124),(132,242)): d.rectangle([a,70,b,500],fill=(46,62,70)); d.polygon([(a,420),(b,200),(b,280),(a,500)],fill=(62,80,90)); d.rectangle([a,300,b,310],fill=(120,118,112))
d.rectangle([14,10,242,58],fill=(52,68,78))
d.rectangle([266,6,501,505],fill=(92,96,98))
for y in range(40,200,18): d.rectangle([290,y,478,y+8],fill=(50,54,56))
d.rectangle([380,6,386,505],fill=(52,54,56)); d.rectangle([350,270,372,290],fill=(30,30,30)); streaks(d,1,1,0,0)
for _ in range(60): x=random.randrange(268,495); y=random.randrange(380,500); d.ellipse([x,y,x+7,y+5],fill=(66,60,52))
d.rectangle([512,0,767,511],fill=(30,28,26)); d.rectangle([526,14,753,497],fill=(34,46,54)); d.polygon([(526,380),(753,90),(753,180),(526,470)],fill=(52,68,78)); d.rectangle([636,14,642,497],fill=(30,28,26))
d.rectangle([768,0,1023,511],fill=(70,64,56))
for y in range(8,512,26): d.rectangle([776,y,1015,y+12],fill=(34,30,26))
im.save('tex/door.jpg',quality=88)
im=noise(512,512,(204,160,82),10); d=ImageDraw.Draw(im); streaks(d,512,512,60,(184,142,70)); d.rectangle([0,490,512,512],fill=(140,104,52)); im.save('tex/ochre.jpg',quality=87)
im=noise(512,512,(132,128,120),22); d=ImageDraw.Draw(im); streaks(d,512,512,90,(104,100,92)); im.save('tex/conc.jpg',quality=85)
f=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',78)
im=Image.new('RGB',(512,192),(26,24,22)); d=ImageDraw.Draw(im); d.text((256,56),'7ma Etapa',font=f,fill=(232,226,208),anchor='mm'); d.text((256,140),'140',font=f,fill=(232,226,208),anchor='mm'); im.save('tex/sign.jpg',quality=90)
# fence, 2 m x 2.4 m with alpha
im=Image.new('RGBA',(512,512),(0,0,0,0)); d=ImageDraw.Draw(im); c=(168,164,150,255)
for x in range(10,512,32): d.rectangle([x,30,x+7,511],fill=c); d.polygon([(x-2,32),(x+3,4),(x+9,32)],fill=c)
for y in (70,440): d.rectangle([0,y,511,y+14],fill=c)
im.save('tex/fence.png')
# laundry / cloth atlas
im=Image.new('RGB',(256,64)); d=ImageDraw.Draw(im)
for k,c in enumerate([(190,190,186),(60,80,130),(150,50,45),(40,40,44),(196,160,70),(90,120,90),(170,130,150),(210,205,190)]): d.rectangle([k*32,0,k*32+31,63],fill=c)
im.save('tex/cloth.jpg',quality=90)
print('tex ok')
