# Self-drawn textures for plaza_west. python make_tex.py -> ./tex
import os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(3); S = 1024
def noise(c, w=S, h=S):
    a = Image.fromarray((rng.random((c, c)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(a, np.float32) / 255 - .5
def panels(col, cols, rows, var, joint, jw=3, streak=.08, name='x', vjoint=None, rain=0):
    a = np.ones((S, S, 3), np.float32) * np.array(col, np.float32)
    for j in range(rows):
        for i in range(cols):
            a[j*S//rows:(j+1)*S//rows, i*S//cols:(i+1)*S//cols] *= 1 + rng.uniform(-var, var)
    st = Image.new('L', (S, S), 0); d = ImageDraw.Draw(st)
    for _ in range(170):
        x, y = int(rng.integers(0, S)), int(rng.integers(0, S)); d.line([(x, y), (x, y + int(rng.integers(30, 200)))], fill=int(rng.integers(50, 150)), width=int(rng.integers(1, 6)))
    k = np.asarray(st.filter(ImageFilter.GaussianBlur(2)), np.float32) / 255
    a *= (1 + .09*noise(7) + .05*noise(40) + .03*noise(300) - streak*k)[..., None]
    if rain:
        st = Image.new('L', (S, S), 0); d = ImageDraw.Draw(st)
        for _ in range(rain):
            x, y = int(rng.integers(20, S-20)), int(rng.integers(0, S//2)); d.line([(x, y), (x+int(rng.integers(-3, 4)), y+int(rng.integers(260, 500)))], fill=int(rng.integers(150, 255)), width=int(rng.integers(3, 11)))
        k = np.asarray(st.filter(ImageFilter.GaussianBlur(3.5)), np.float32) / 255; a *= (1 - .2*k)[..., None]
    for j in range(rows): a[j*S//rows:j*S//rows+jw] *= joint
    for i in range(cols): a[:, i*S//cols:i*S//cols+jw] *= vjoint or joint
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{O}/{name}.jpg', quality=87)
panels((168, 98, 64), 8, 10, .018, .74, name='terra', vjoint=.9, rain=16)          # 12 m tile
panels((226, 205, 160), 4, 4, .025, .86, name='cream', rain=22)         # 12 m
panels((170, 128, 82), 6, 6, .035, .8, name='brown')           # 12 m
panels((190, 188, 182), 4, 4, .07, .7, 6, .14, name='stone')   # 2.4 m
panels((34, 102, 184), 10, 3, .04, .7, 6, name='blue')         # 12 m
panels((150, 144, 136), 8, 8, .09, .72, 4, .02, name='paving') # 4 m
g = np.ones((512, 512, 3), np.float32)*np.array((76, 104, 42), np.float32)*(1+.5*noise(30, 512, 512)+.6*noise(220, 512, 512))[..., None]
Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).save(f'{O}/grass.jpg', quality=85)
# interior cards atlas, 4 rows of 8 m x 4 m: cinema lobby, restaurant, clothing shop, blinds/dark office
def lamp(d, x, y, r, c): d.ellipse([x-r, y-r*.5, x+r, y+r*.5], fill=c)
def glow(base, spots):
    g = Image.new('RGB', base.size, (0, 0, 0)); d = ImageDraw.Draw(g)
    for x, y, r, c in spots: d.ellipse([x-r, y-r, x+r, y+r], fill=c)
    from PIL import ImageChops
    return ImageChops.add(base, g.filter(ImageFilter.GaussianBlur(22)))
def card(bg): im = Image.new('RGB', (1024, 512), bg); return im, ImageDraw.Draw(im)
im, d = card((20, 32, 70)); d.rectangle([0, 0, 1024, 60], fill=(12, 20, 46)); d.rectangle([0, 440, 1024, 512], fill=(48, 44, 52))
for x in range(40, 990, 190):
    d.rectangle([x, 110, x+160, 215], fill=(150, 196, 232)); d.rectangle([x+12, 124, x+148, 140], fill=(240, 196, 70))
    for y in (158, 178, 196): d.rectangle([x+20, y, x+int(rng.integers(80, 140)), y+7], fill=(40, 70, 120))
d.rectangle([30, 330, 994, 450], fill=(30, 62, 128)); d.rectangle([20, 318, 1004, 336], fill=(214, 218, 226))
for x in range(90, 960, 150): d.rectangle([x, 278, x+52, 316], fill=(14, 14, 20)); d.rectangle([x-30, 370, x+90, 380], fill=(240, 196, 70))
for x in range(70, 1000, 128): lamp(d, x, 38, 16, (255, 226, 160))
cine = glow(im, [(x, 46, 26, (90, 66, 30)) for x in range(70, 1000, 128)])
im, d = card((54, 30, 18))
for x in range(0, 1024, 64): d.rectangle([x, 0, x+4, 440], fill=(34, 18, 11))
d.rectangle([0, 440, 1024, 512], fill=(40, 26, 18))
for x in (60, 400, 740): d.rectangle([x, 90, x+200, 200], fill=(26, 20, 16)); d.rectangle([x+14, 104, x+186, 186], fill=(120, 86, 48))
for x in range(20, 1024, 256):
    for bx in (x, x+160): d.rounded_rectangle([bx, 285, bx+55, 450], 18, fill=(112, 30, 24))
    d.rectangle([x+62, 362, x+153, 376], fill=(150, 100, 56)); d.rectangle([x+102, 376, x+114, 448], fill=(24, 16, 12))
for x in range(127, 1024, 256): d.line([x, 0, x, 205], fill=(12, 8, 6), width=4); d.pieslice([x-38, 205, x+38, 281], 180, 360, fill=(196, 124, 44)); lamp(d, x, 246, 24, (255, 222, 150))
rest = glow(im, [(x, 275, 55, (86, 52, 16)) for x in range(127, 1024, 256)])
im, d = card((196, 190, 178)); d.rectangle([0, 0, 1024, 56], fill=(168, 164, 156)); d.rectangle([0, 430, 1024, 512], fill=(134, 122, 108))
pal = [(96, 104, 120), (150, 120, 104), (120, 132, 108), (188, 170, 144), (72, 70, 76), (152, 92, 88), (210, 206, 198)]
for x0 in (30, 370, 710):
    d.rectangle([x0, 196, x0+210, 202], fill=(70, 66, 62))
    for x in (x0, x0+208): d.rectangle([x, 196, x+4, 440], fill=(70, 66, 62))
    x = x0+10
    while x < x0+190:
        w = int(rng.integers(14, 24)); c = pal[int(rng.integers(len(pal)))]; h = int(rng.integers(100, 170)); d.line([x+w//2, 202, x+w//2, 216], fill=(60, 60, 60), width=2)
        d.polygon([(x+2, 216), (x+w-2, 216), (x+w+2, 216+h), (x-2, 216+h)], fill=c); x += w+5
for x, c in ((300, pal[5]), (640, pal[0]), (978, pal[2])):
    d.ellipse([x-15, 168, x+15, 204], fill=(222, 214, 204)); d.polygon([(x-36, 214), (x+36, 214), (x+20, 310), (x+28, 372), (x-28, 372), (x-20, 310)], fill=c)
    d.rectangle([x-4, 372, x+4, 430], fill=(90, 86, 80)); d.rectangle([x-36, 428, x+36, 446], fill=(112, 104, 94))
for x in range(60, 1000, 112): lamp(d, x, 32, 13, (255, 250, 232))
shop = glow(im, [(x, 40, 22, (50, 44, 30)) for x in range(60, 1000, 112)])
im, d = card((30, 36, 42))
for x in range(0, 1024, 128):
    if rng.random() < .65:
        low = int(rng.integers(150, 430)); base = int(rng.integers(130, 176))
        for y in range(0, low, 22): d.rectangle([x+6, y, x+122, y+17], fill=(base, base-6, base-20))
        d.line([x+108, 0, x+108, low+30], fill=(90, 86, 78), width=3)
    else: d.rectangle([x+20, 330, x+110, 345], fill=(70, 66, 60)); d.rectangle([x+44, 270, x+90, 325], fill=(52, 66, 82))
atlas = Image.new('RGB', (1024, 2048))
for i, c in enumerate((cine, rest, shop, im)): atlas.paste(c.filter(ImageFilter.GaussianBlur(1.2)), (0, i*512))
atlas.save(f'{O}/int.jpg', quality=85)
# dust and splash band (alpha), 3 m x 0.6 m, bottom = ground
al = np.clip(np.linspace(0, 1, 128)[:, None]**1.3 * (.55 + .5*noise(14, 512, 128) + .6*noise(90, 512, 128)), 0, 1)
al[:4] = 0
rgba = np.dstack([np.full((128, 512), v, np.float32) for v in (74, 60, 44)] + [al*175])
Image.fromarray(rgba.astype(np.uint8), 'RGBA').save(f'{O}/grime.png')
# sign atlas (plain lettering only)
A = Image.new('RGB', (2048, 1024), (200, 200, 200)); d = ImageDraw.Draw(A); R = {}
def font(f, s): return ImageFont.truetype('C:/Windows/Fonts/' + f, s)
def sign(k, x, y, w, h, bg, fg, text, f='arialbd.ttf', sp=0):
    d.rectangle([x, y, x+w, y+h], fill=bg); s = int(h*.8)
    while True:
        F = font(f, s); tw = sum(F.getlength(c) for c in text) + sp*(len(text)-1)
        if tw < w*.92: break
        s -= 4
    cx = x + (w-tw)/2
    for c in text: d.text((cx, y+h/2), c, font=F, fill=fg, anchor='lm'); cx += F.getlength(c)+sp
    R[k] = [x/2048, 1-(y+h)/1024, (x+w)/2048, 1-y/1024]
sign('ripley', 0, 0, 1024, 224, (196, 204, 198), (38, 40, 44), 'RIPLEY', 'times.ttf', 46)
sign('fridays', 1024, 0, 1024, 224, (222, 206, 168), (176, 18, 28), 'FRIDAYS', 'impact.ttf', 8)
sign('cineplanet', 0, 232, 1400, 260, (34, 102, 184), (245, 248, 252), 'cineplanet', 'ARLRDBD.TTF' if os.path.exists('C:/Windows/Fonts/ARLRDBD.TTF') else 'arialbd.ttf')
sign('mall', 0, 500, 1400, 150, (74, 62, 52), (246, 240, 226), 'PLAZA SAN MIGUEL', 'arialbd.ttf', 8)
for i, (k, bg, fg, t) in enumerate([('skechers', (30, 44, 90), (240, 240, 240), 'SKECHERS'), ('tous', (24, 22, 22), (236, 230, 220), 'TOUS'), ('ilaria', (90, 24, 34), (236, 222, 200), 'ILARIA'), ('boleteria', (20, 60, 130), (250, 214, 40), 'BOLETERÍA')]):
    sign(k, i*350, 660, 342, 100, bg, fg, t)
# tall banner: header + plain colour tiles
bx, by = 1420, 232; d.rectangle([bx, by, bx+260, by+600], fill=(232, 232, 236)); d.rectangle([bx, by, bx+260, by+80], fill=(92, 62, 140)); d.text((bx+130, by+40), 'TIENDAS', font=font('arialbd.ttf', 42), fill='white', anchor='mm')
for j in range(6):
    for i in range(2): d.rectangle([bx+25+i*115, by+110+j*78, bx+120+i*115, by+165+j*78], fill=tuple(int(v) for v in rng.integers(40, 210, 3)))
R['banner'] = [bx/2048, 1-(by+600)/1024, (bx+260)/2048, 1-by/1024]
A.save(f'{O}/sign.jpg', quality=90); json.dump(R, open(f'{O}/sign.json', 'w'))
