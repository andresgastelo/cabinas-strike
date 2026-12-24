"""Original textures and signs for the hostal_dorado anchor (PIL only, nothing taken from references)."""
import os, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
random.seed(5)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex') + os.sep
F = 'C:/Windows/Fonts/'
def font(n, s): return ImageFont.truetype(F + n, s)
def noise(sz, cells):          # seamless value noise, 0..255
    s = Image.new('L', (cells, cells)); s.putdata([random.randrange(256) for _ in range(cells * cells)])
    t = Image.new('L', (cells * 3, cells * 3))
    for i in range(3):
        for j in range(3): t.paste(s, (i * cells, j * cells))
    return t.resize((sz * 3, sz * 3), Image.BICUBIC).crop((sz, sz, sz * 2, sz * 2))
def stucco(name, col, dirt=.22, streak=True, sz=1024):
    im = Image.new('RGB', (sz, sz), col)
    for cells, k, c in ((5, dirt, (70, 60, 48)), (17, dirt * .7, (90, 80, 68)), (260, .10, (60, 55, 50))):
        m = noise(sz, cells).point(lambda v: int(max(0, v - 118) * 1.8 * k))
        im.paste(Image.new('RGB', (sz, sz), c), (0, 0), m)
    if streak:
        m = Image.new('L', (sz, sz), 0); d = ImageDraw.Draw(m)
        for i in range(70):
            x, y, L = random.randrange(sz), random.randrange(sz), random.randrange(60, 300)
            for t in range(L): d.line([(x, (y + t) % sz), (x + random.randrange(2, 5), (y + t) % sz)], fill=int(38 * (1 - t / L)))
        im.paste(Image.new('RGB', (sz, sz), (55, 48, 40)), (0, 0), m.filter(ImageFilter.GaussianBlur(2)))
    im.save(OUT + name + '.jpg', quality=88)
for n, c in dict(cream=(214, 188, 150), white=(214, 212, 205), ochre=(204, 148, 66), pink=(196, 48, 66), red=(182, 44, 36), grey=(176, 176, 170), sage=(150, 164, 112), tan=(166, 128, 104), oldwhite=(198, 193, 180)).items():
    stucco(n, c)
# metal cladding panels
im = Image.open(OUT + 'grey.jpg').point(lambda v: min(255, int(v * 1.1))); d = ImageDraw.Draw(im)
for x in range(0, 1024, 205): d.line([(x, 0), (x, 1024)], fill=(120, 120, 118), width=4); d.line([(x + 5, 0), (x + 5, 1024)], fill=(220, 220, 215), width=2)
for y in range(0, 1024, 512): d.line([(0, y), (1024, y)], fill=(130, 130, 126), width=3)
im.save(OUT + 'panel.jpg', quality=88)
# concrete apron with slab joints and stains
stucco('apron', (150, 142, 132), .5, False); im = Image.open(OUT + 'apron.jpg'); d = ImageDraw.Draw(im)
for x in range(0, 1024, 341): d.line([(x, 0), (x, 1024)], fill=(92, 86, 80), width=5); d.line([(0, x), (1024, x)], fill=(92, 86, 80), width=5)
for i in range(14):
    x, y = random.randrange(1000), random.randrange(1000); r = random.randrange(8, 34); d.ellipse([x, y, x + r * 1.6, y + r], fill=(84, 78, 72))
im.save(OUT + 'apron.jpg', quality=88)
stucco('grass', (86, 104, 46), .9, False, 512)
stucco('road', (82, 80, 78), .35, False)
im = Image.open(OUT + 'road.jpg'); d = ImageDraw.Draw(im)
for i in range(26000):
    x, y = random.randrange(1024), random.randrange(1024); v = random.randrange(45, 140); d.point([(x, y), (x + 1, y)], fill=(v, v, v - 3))
im.save(OUT + 'road.jpg', quality=88)
# ---- alpha decals
def decal(name, m, col=(58, 48, 36)):
    im = Image.new('RGBA', m.size, col + (0,)); im.putalpha(m); im.save(OUT + name + '.png')
m = Image.new('L', (512, 256), 0); d = ImageDraw.Draw(m)
for i in range(130):
    x = random.randrange(10, 500); L = random.randrange(30, 240); a = random.randrange(35, 150); w = random.randrange(1, 6)
    for t in range(L): d.line([(x, t), (x + w, t)], fill=int(a * (1 - t / L)))
decal('streak', m.filter(ImageFilter.GaussianBlur(2.2)))
m = Image.new('L', (1024, 256), 0); n = noise(1024, 40).crop((0, 0, 1024, 256))
for y in range(256):
    k = (y / 255) ** 2.2
    for x in range(1024): m.putpixel((x, y), int(min(105, k * n.getpixel((x, y)) * .8)))
decal('grime', m.filter(ImageFilter.GaussianBlur(3)))
# ---- signs
def canvas(w, h, c): im = Image.new('RGB', (w, h), c); return im, ImageDraw.Draw(im)
def center(d, xy, t, f, fill, **k): d.text(xy, t, font=f, fill=fill, anchor='mm', **k)
def save(im, n, wear=.10):
    w = noise(max(im.size), 9).crop((0, 0) + im.size).point(lambda v: int(max(0, v - 120) * wear * 2))
    im.paste(Image.new('RGB', im.size, (110, 98, 82)), (0, 0), w); im.save(OUT + n + '.png')
# Shimaya round badge (RGBA)
im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.ellipse([8, 8, 504, 504], fill=(236, 232, 224, 255)); d.ellipse([34, 34, 478, 478], fill=(24, 26, 40, 255))
d.pieslice([100, 120, 412, 420], 0, 180, fill=(232, 228, 215, 255)); d.ellipse([100, 232, 412, 308], fill=(190, 52, 40, 255))
for i in range(9): d.arc([130 + i * 14, 244, 270 + i * 14, 296], 190, 350, fill=(240, 200, 100, 255), width=7)
d.line([(150, 110), (390, 250)], fill=(170, 120, 70, 255), width=14); d.line([(190, 88), (420, 235)], fill=(170, 120, 70, 255), width=14)
center(d, (256, 440), 'RAMEN', font('arialbd.ttf', 46), (240, 236, 228, 255)); im.save(OUT + 'badge.png')
im, d = canvas(300, 220, (176, 24, 26)); center(d, (150, 92), 'ラーメン', font('msgothic.ttc', 66), (250, 244, 232), stroke_width=2, stroke_fill=(20, 14, 14))
center(d, (150, 170), 'SHIMAYA', font('arialbd.ttf', 36), (250, 244, 232))
for x in (100, 200): d.line([(x, 0), (x, 28)], fill=(90, 10, 12), width=4)
save(im, 'noren')
im, d = canvas(320, 260, (234, 230, 220)); center(d, (160, 46), 'MENÚ', font('impact.ttf', 70), (184, 28, 30)); center(d, (160, 108), 'EJECUTIVO', font('arialbd.ttf', 42), (30, 30, 34))
for i, t in enumerate(('ENTRADA + SEGUNDO', 'REFRESCO', 'LUN - VIE')): center(d, (160, 152 + i * 28), t, font('arial.ttf', 23), (40, 40, 44))
center(d, (160, 236), 'S/ 19', font('impact.ttf', 40), (184, 28, 30)); save(im, 'menu')
im, d = canvas(1024, 512, (205, 202, 193))
d.ellipse([250, 90, 790, 420], fill=(244, 242, 236)); center(d, (515, 220), 'BRÜLÉE', font('arialbd.ttf', 108), (24, 22, 20)); center(d, (515, 320), 'BEAUTY & BAR', font('arialbd.ttf', 48), (44, 40, 36))
save(im, 'brulee')
im, d = canvas(1024, 256, (232, 232, 226)); center(d, (480, 100), 'Probeka', font('BRUSHSCI.TTF', 170), (30, 36, 34)); center(d, (500, 208), 'P R O T E I N   B A R', font('arial.ttf', 34), (50, 56, 52)); save(im, 'probeka')
im, d = canvas(256, 256, (150, 164, 112)); center(d, (128, 108), 'Probeka', font('BRUSHSCI.TTF', 76), (26, 34, 24)); center(d, (128, 170), 'PROTEIN BAR', font('arial.ttf', 24), (30, 40, 26)); save(im, 'probeka_sq')
for i, (t, bg, fg) in enumerate((('WIFI', (240, 240, 236), (20, 24, 40)), ('TV CABLE', (240, 240, 236), (180, 30, 30)), ('STREAMING', (236, 232, 228), (150, 16, 24)), ('YAPE·PLIN', (96, 40, 130), (250, 250, 250)), ('COCHERA', (240, 240, 236), (30, 60, 150)), ('VISA', (244, 244, 240), (24, 42, 120)))):
    im, d = canvas(256, 150, bg); d.rectangle([6, 6, 249, 143], outline=(150, 150, 150), width=4); f = font('arialbd.ttf', 64)
    f = font('arialbd.ttf', min(64, int(64 * 220 / d.textlength(t, font=f)))); center(d, (128, 75), t, f, fg); save(im, f'chip{i}')
im, d = canvas(220, 420, (32, 34, 40))
for i, t in enumerate(('HOSTAL', 'DORADO', 'VIP', '24 HORAS', 'N° 312')): center(d, (110, 50 + i * 80), t, font('arialbd.ttf', 40), (236, 190, 60) if i % 2 == 0 else (240, 240, 236))
save(im, 'blade_small')
im, d = canvas(768, 260, (222, 220, 214)); center(d, (384, 130), 'Chifa', font('BRUSHSCI.TTF', 250), (178, 32, 34), stroke_width=5, stroke_fill=(178, 32, 34)); save(im, 'chifa', .25)
im, d = canvas(768, 200, (222, 220, 214)); center(d, (384, 100), 'WA FUN', font('impact.ttf', 150), (30, 116, 70)); save(im, 'wafun', .25)
im, d = canvas(300, 420, (218, 232, 244))
d.rectangle([0, 340, 300, 420], fill=(22, 76, 150))
for i in range(90): x, y = random.randrange(300), random.randrange(300); d.ellipse([x, y, x + 5, y + 5], fill=(255, 255, 255))
d.polygon([(150, 20), (100, 100), (200, 100)], fill=(30, 120, 66)); d.polygon([(150, 55), (85, 145), (215, 145)], fill=(30, 120, 66)); d.ellipse([60, 190, 130, 260], fill=(190, 34, 40)); d.ellipse([175, 200, 235, 260], fill=(236, 180, 40))
center(d, (150, 180), 'Feliz', font('BRUSHSCI.TTF', 70), (20, 60, 130)); center(d, (150, 292), 'Navidad', font('BRUSHSCI.TTF', 80), (180, 26, 34)); center(d, (150, 376), 'SAN MIGUEL', font('arialbd.ttf', 36), (255, 255, 255)); save(im, 'banner')
im, d = canvas(260, 340, (232, 196, 60)); center(d, (130, 40), 'DELIVERY', font('arialbd.ttf', 40), (30, 24, 14))
for y in range(80, 320, 24): d.line([(24, y), (24 + random.randrange(120, 212), y)], fill=(90, 66, 20), width=7)
save(im, 'poster_y')
# shop interiors
def interior(n, wall, seed):
    random.seed(seed); im, d = canvas(768, 640, wall)
    d.rectangle([0, 0, 768, 60], fill=(60, 54, 48))
    for x in (130, 384, 640): d.ellipse([x - 26, 46, x + 26, 78], fill=(255, 238, 190))
    for x0 in (40, 520):
        for y in (180, 270, 360):
            d.rectangle([x0, y, x0 + 210, y + 10], fill=(150, 116, 80))
            x = x0 + 8
            while x < x0 + 195:
                w, h = random.randrange(10, 28), random.randrange(24, 70); d.rectangle([x, y - h, x + w, y], fill=random.choice([(230, 222, 210), (170, 90, 100), (80, 110, 90), (40, 40, 46), (200, 160, 90)])); x += w + 6
    if seed == 2:
        d.ellipse([230, 80, 560, 330], fill=(206, 212, 180))
    d.rectangle([250, 420, 540, 640], fill=(196, 180, 156)); d.rectangle([236, 404, 556, 428], fill=(70, 52, 38))
    for x in range(262, 530, 22): d.line([(x, 430), (x, 636)], fill=(150, 130, 108), width=5)
    im.save(OUT + n + '.png')
interior('int_a', (112, 98, 86), 1); interior('int_b', (156, 164, 128), 2)
print('ok', len(os.listdir(OUT)))
