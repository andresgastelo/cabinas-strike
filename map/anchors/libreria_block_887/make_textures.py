# Self-made/CC0-based textures: ambientCG CC0 bases + procedural staining; signs drawn from scratch.
import sys,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.ndimage import gaussian_filter as G
R=sys.argv[1]; P=R+'/assets/assets_src/textures/pbr/'; O=R+'/blender/tex/'; N=1024; rng=np.random.default_rng(7)
def noise(sx,sy): 
    a=G(rng.standard_normal((N,N)),(sy,sx),mode='wrap'); a-=a.min(); return a/a.max()
def base(n): return np.asarray(Image.open(P+f'{n}/{n}_diffuse.jpg').convert('L').resize((N,N)),float)/255
def save(a,n): Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save(O+n+'.jpg',quality=90)
st=base('stucco_wall'); st=st/st.mean()
def wall(n,c,dirt):
    m=(0.75+0.25*st)[...,None]*np.array(c)/255
    blot=noise(60,60); streak=noise(5,130); fine=noise(3,3)
    k=1-dirt*(0.55*np.clip(streak-.45,0,1)*2+0.5*np.clip(blot-.5,0,1)*2+0.12*(fine-.5))
    m=m*k[...,None]*np.array([1,.985,.95])
    chip=G((noise(9,7)>.80).astype(float),1.0)*(blot>.52)
    save(m*(1-chip[...,None]*.55)+chip[...,None]*.55*np.array([.62,.60,.56]),n)
wall('cream',(216,198,160),.26); wall('white',(218,214,204),.20); wall('terra',(184,112,92),.24); wall('greenw',(150,176,140),.4); wall('conc',(150,147,140),.5)
a=base('asphalt_lima'); a=a/a.mean(); b=noise(70,70); c=noise(18,18)
save((.45*(.55+.45*a)*(1+.09*(b-.5)+.10*(c-.5))*(1-.35*(np.abs(noise(26,26)-.5)<.0035))*(1-.10*(noise(45,120)>.62)))[...,None]*np.array([1,.965,.915]),'asphalt')
s=base('concrete_sidewalk'); s=s/s.mean(); save((.60*(.55+.45*s)*(1-.35*np.clip(b-.4,0,1)))[...,None]*np.array([1,.97,.91]),'sidewalk')
F='C:/Windows/Fonts/'
def font(f,s): return ImageFont.truetype(F+f,s)
def sign(n,w,h,bg,items,border=None):
    im=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(im)
    if border: d.rectangle((4,4,w-5,h-5),outline=border,width=8)
    for t,f,s,x,y,col,*o in items: d.text((x*w,y*h),t,font=font(f,s),fill=col,anchor='mm',stroke_width=o[0] if o else 0,stroke_fill=o[1] if o else None)
    x=np.asarray(im,float)/255; g=np.asarray(Image.fromarray((noise(12,60)*255).astype('uint8')).resize((w,h)),float)/255
    save(x*(1-.28*g[...,None])+.05*g[...,None],n)
sign('s_libreria',1400,260,(96,20,34),[('LIBRERÍA','impact.ttf',120,.30,.40,(250,214,60),5,(40,5,10)),('San Miguel','ariblk.ttf',104,.70,.40,(255,255,255),4,(40,5,10)),('ÚTILES ESCOLARES  ·  Toda tu lista escolar  ·  ÚTILES DE ESCRITORIO','arialbd.ttf',36,.5,.84,(255,225,150))])
sign('s_chikigu',800,220,(150,196,196),[('Bodega','arialbi.ttf',60,.24,.30,(30,70,140)),('Chikigú','ariblk.ttf',112,.60,.58,(225,60,90),5,(255,255,255))])
sign('s_chifa',1200,200,(222,208,182),[('CHIFA','impact.ttf',140,.23,.5,(30,50,120)),('MAN HEONG','impact.ttf',140,.66,.5,(180,30,30))],(120,40,30))
sign('s_limawash',1000,280,(24,112,176),[('Lavanderías','arialbi.ttf',84,.28,.28,(255,255,255)),('Lima Wash','ariblk.ttf',92,.71,.28,(255,230,60)),('Lavado al agua y al seco · Edredones · Alfombras','arialbd.ttf',36,.5,.62,(255,255,255)),('Jr. Francisco Bolognesi · San Miguel','arialbd.ttf',34,.5,.84,(200,230,255))])
sign('s_delfin',900,300,(20,130,190),[('Lavandería','arialbi.ttf',90,.42,.28,(255,255,255)),('El Delfín','ariblk.ttf',130,.5,.66,(255,255,255),5,(10,50,110))])
sign('s_meche',900,170,(30,96,62),[('BODEGA MECHE','impact.ttf',120,.5,.5,(250,236,190))])
sign('s_inka',1200,220,(250,214,20),[('Inkafarma','ariblk.ttf',150,.5,.47,(20,120,60))])
sign('s_multi',900,190,(236,236,230),[('MULTISERVICIOS','impact.ttf',90,.5,.36,(20,60,140)),('COPIAS · RECARGAS · IMPRESIONES','arialbd.ttf',40,.5,.78,(200,40,40))])
sign('s_banner',360,900,(16,52,92),[('San','ariblk.ttf',70,.5,.10,(255,255,255)),('Miguel','ariblk.ttf',70,.5,.18,(90,210,230)),('REPARACIÓN','impact.ttf',62,.5,.36,(255,255,255)),('DE PISTAS','impact.ttf',62,.5,.44,(255,255,255)),('JIRÓN','arialbd.ttf',50,.5,.60,(90,210,230)),('BOLOGNESI','arialbd.ttf',50,.5,.67,(90,210,230))])
for i in range(6):
    t=''.join(rng.choice(list('ABCDEFHJKLMPRSTVWXYZ'),3))+'-'+''.join(rng.choice(list('0123456789'),3))
    sign(f'plate{i}',400,130,(240,240,236),[('PERÚ','arialbd.ttf',26,.5,.13,(20,20,20)),(t,'arialbd.ttf',88,.5,.60,(15,15,15))],(20,20,20))
PAL=[(168,30,32),(214,150,30),(28,70,140),(40,110,60),(226,222,208),(150,60,110),(40,120,132),(196,92,30),(60,52,48),(120,160,190)]
def pack(d,x,y,w,h):
    c=PAL[rng.integers(len(PAL))]; k=PAL[rng.integers(len(PAL))]; d.rectangle((x,y,x+w,y+h),fill=c); m=rng.integers(4)
    if m==0: d.rectangle((x,y+h*.3,x+w,y+h*.55),fill=k)
    elif m==1: d.ellipse((x+w*.2,y+h*.25,x+w*.8,y+h*.65),fill=k)
    elif m==2: d.rectangle((x+w*.12,y+h*.12,x+w*.88,y+h*.4),fill=(235,232,222)); [d.line((x+w*.2,y+h*(.18+.07*i),x+w*.8,y+h*(.18+.07*i)),fill=(60,60,60),width=1) for i in range(3)]
    d.rectangle((x,y,x+w,y+h),outline=tuple(int(v*.45) for v in c)); d.line((x+w*.15,y+h*.8,x+w*.85,y+h*.8),fill=(240,240,235),width=2)
def shelf(n,back,rows,wmin,wmax,fill=.96):
    im=Image.new('RGB',(1024,1024),back); d=ImageDraw.Draw(im); H=1024/rows
    for r in range(rows):
        y1=(r+1)*H-12; x=4
        while x<1010:
            w=int(rng.integers(wmin,wmax)); h=H*rng.uniform(.45,.80); reps=int(rng.integers(1,5))
            for _ in range(reps):
                if x+w<1020 and rng.random()<fill: pack(d,x,y1-h,w,h)
                x+=w+2
        d.rectangle((0,y1,1024,y1+12),fill=tuple(int(v*.55) for v in back))
        g=Image.new('L',(1024,int(H*.35)),0); g.putdata([int(150*(1-i//1024/(H*.35))) for i in range(1024*int(H*.35))]); im.paste((0,0,0),(0,int(r*H)),g)
    save(np.asarray(im,float)/255*.86,n)
shelf('shelf_lib',(120,96,70),7,16,44); shelf('shelf_bod',(150,150,146),6,22,50); shelf('shelf_far',(226,228,226),7,18,40,.9)
im=Image.new('RGB',(1024,512),(60,60,58)); d=ImageDraw.Draw(im)
for r in range(3):
    for c in range(9): pack(d,c*114+6,r*170+6,98,150)
save(np.asarray(im,float)/255*.9,'rack')
sign('poster',500,700,(238,240,236),[('OFERTA','impact.ttf',130,.5,.2,(210,40,40)),('2x1','ariblk.ttf',190,.5,.52,(20,120,60)),('Vitaminas','arialbd.ttf',64,.5,.82,(30,60,130))],(20,120,60))
print('textures ok')
