"""Draws atlas.png (2048 px) for the street props. All names are invented. Run with system python (needs PIL)."""
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
random.seed(7); HERE = os.path.dirname(os.path.abspath(__file__)); A = Image.new('RGB', (2048, 2048), (90, 88, 84))
def font(s, b='arialbd.ttf'): return ImageFont.truetype('C:/Windows/Fonts/' + b, s)
def noise(w, h, amp, scale):
    n = Image.effect_noise((max(2, w // scale), max(2, h // scale)), amp).resize((w, h), Image.BICUBIC)
    return Image.merge('RGB', (n, n, n))
def grime(im, k=1.0):
    w, h = im.size
    for amp, sc in ((8, 24), (11, 3)): im = ImageChops.add(im, noise(w, h, int(amp * k), sc), 1.0, -128)
    dust = Image.new('RGB', (w, h), (116, 100, 80)); m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m)
    for _ in range(int(w * h / 2600 * k)):
        x, y = random.randrange(w), int(h * random.random() ** .5); r = random.randrange(1, 4); d.ellipse((x - r, y - r, x + r, y + r), fill=random.randrange(40, 130))
    for _ in range(int(w / 48 * k)):
        x, y = random.randrange(w), random.randrange(h); d.line((x, y, x + random.randrange(-2, 3), y + random.randrange(20, 110)), fill=random.randrange(14, 38), width=random.randrange(1, 4))
    return Image.composite(dust, im, m.filter(ImageFilter.GaussianBlur(1)))
# ---- swatches: 16 x 2 strips, 128 x 384; strip bottom = ground level (dirtier) ----
SW = dict(yellow=(196,154,44), green=(52,92,62), blue=(46,78,122), red=(142,50,42), white=(198,195,184), cream=(184,170,138), dkgrey=(62,62,62), grey=(122,120,114),
          alu=(154,156,156), rubber=(34,33,32), black=(24,24,25), wood=(132,96,62), wooddk=(88,62,42), concrete=(146,141,130), concdk=(104,100,92), soil=(64,48,36),
          leaf=(62,92,44), leaf2=(94,116,52), bagblk=(36,37,40), bagblue=(58,84,116), orange=(196,96,32), banana=(196,166,56), apple=(150,44,36), mandarin=(206,116,30),
          lime=(120,142,48), glass=(48,60,66), brown=(112,66,44), teal=(48,108,110), rust=(116,70,44), card=(150,118,80), tarp=(66,104,142), amber=(150,88,28))
for i, (n, c) in enumerate(SW.items()):
    t = grime(Image.new('RGB', (128, 384), c), .55 if n in ('black', 'rubber', 'bagblk', 'glass') else .8)
    g = Image.new('L', (128, 384), 0); d = ImageDraw.Draw(g)
    for y in range(312, 384): d.line((0, y, 128, y), fill=int((y - 312) / 72 * 120))
    g = ImageChops.multiply(g, noise(128, 384, 60, 6).convert('L').point(lambda v: min(255, v * 2)))
    A.paste(Image.composite(Image.new('RGB', (128, 384), (108, 92, 72)), t, g), (i % 16 * 128, i // 16 * 384))
# ---- artwork ----
def art(x, y, w, h, bg, draw, k=.6):
    im = Image.new('RGB', (w, h), bg); draw(ImageDraw.Draw(im), w, h); A.paste(grime(im, k), (x, y))
def txt(d, x, y, s, f, c): d.text((x, y), s, font=f, fill=c, anchor='mm')
def helados(d, w, h):
    d.rectangle((14, 14, w - 14, h - 14), outline=(150, 46, 40), width=10)
    txt(d, 456, 108, 'HELADOS', font(108, 'ariblk.ttf'), (150, 46, 40)); txt(d, 456, 204, 'DON ELMER  ·  lúcuma · fresa', font(38), (44, 70, 116))
    d.polygon([(58, 118), (122, 118), (90, 208)], fill=(176, 120, 58))
    for cx, cy, c in ((74, 104, (214, 120, 130)), (108, 104, (226, 200, 140)), (91, 70, (110, 70, 46))): d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=c)
art(0, 768, 768, 256, (196, 154, 44), helados)
def emol(d, w, h):
    d.rectangle((8, 8, w - 8, h - 8), outline=(220, 214, 190), width=6)
    txt(d, w / 2, 70, 'EMOLIENTE', font(88, 'ariblk.ttf'), (228, 222, 196)); txt(d, w / 2, 148, 'quinua · maca · linaza · S/ 1.50', font(40), (228, 196, 90))
art(768, 768, 768, 192, (52, 92, 62), emol)
art(1536, 768, 512, 128, (142, 50, 42), lambda d, w, h: (txt(d, w / 2, 48, 'KIOSKO LA TÍA NENA', font(40, 'ariblk.ttf'), (232, 222, 190)), txt(d, w / 2, 100, 'periódicos · golosinas · recargas', font(26), (232, 222, 190))))
def mags(d, w, h):
    T = ['EL VECINO', 'LA COMBI', 'OJITO', 'EL BARRIO', 'PUNTO SUR', 'LA YAPA', 'CANCHA 7', 'CHISPA', 'EL MALECÓN', 'FARÁNDULA', 'CRUCIGRAMA', 'AVISOS', 'DIARIO SOL', 'MI COCINA', 'GOL NORTE', 'LA PREVIA']
    for i in range(16):
        x, y = i % 4 * 128, i // 4 * 128; c = random.choice([(214, 208, 192), (206, 190, 130), (200, 204, 196)]); d.rectangle((x + 6, y + 5, x + 122, y + 123), fill=c)
        d.rectangle((x + 8, y + 8, x + 120, y + 36), fill=random.choice([(150, 40, 36), (36, 62, 110), (30, 30, 30)])); txt(d, x + 64, y + 22, T[i], font(16), (232, 228, 215))
        d.rectangle((x + 12, y + 42, x + random.randrange(64, 116), y + 90), fill=random.choice([(120, 90, 70), (80, 110, 130), (150, 80, 60), (90, 110, 70)]))
        for k in range(5): d.line((x + 14, y + 96 + k * 5, x + random.randrange(70, 116), y + 96 + k * 5), fill=(80, 76, 70), width=2)
art(0, 1024, 512, 512, (60, 52, 44), mags, .5)
def pare(d, w, h):
    d.rectangle((0, 0, w, h), fill=(148, 36, 32)); c = w / 2
    import math
    P = [(c + 176 * math.cos(math.pi / 8 + i * math.pi / 4), c + 176 * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
    d.line(P + P[:2], fill=(222, 218, 205), width=10); txt(d, c, c, 'PARE', font(92, 'ariblk.ttf'), (226, 222, 208))
art(512, 1024, 384, 384, (148, 36, 32), pare, .45)
def paradero(d, w, h):
    d.rectangle((10, 10, w - 10, h - 10), outline=(225, 222, 210), width=8)
    d.rounded_rectangle((190, 30, 322, 140), 20, outline=(228, 225, 212), width=8); d.rectangle((208, 50, 304, 96), fill=(228, 225, 212))
    for x in (218, 280): d.ellipse((x, 122, x + 20, 156), fill=(228, 225, 212))
    txt(d, w / 2, 212, 'PARADERO', font(78, 'ariblk.ttf'), (232, 228, 212)); txt(d, w / 2, 284, 'AV. LOS ARRAYANES', font(40), (232, 200, 90)); txt(d, w / 2, 336, 'rutas 14 · 27 · 8B', font(36), (220, 216, 204))
art(896, 1024, 512, 384, (40, 72, 112), paradero)
def manhole(d, w, h):
    d.ellipse((0, 0, w, h), fill=(78, 70, 62)); d.ellipse((16, 16, w - 16, h - 16), outline=(46, 40, 36), width=12); d.ellipse((46, 46, w - 46, h - 46), outline=(112, 100, 88), width=6)
    for y in range(72, h - 60, 34):
        for x in range(72, w - 60, 34):
            if (x - 192) ** 2 + (y - 192) ** 2 < 130 ** 2 and abs(y - 192) > 36: d.line((x - 9, y - 9, x + 9, y + 9) if (x + y) // 34 % 2 else (x - 9, y + 9, x + 9, y - 9), fill=(132, 118, 102), width=8)
    txt(d, 192, 192, 'DESAGÜE', font(44), (142, 128, 110))
    for x in (70, 314): d.ellipse((x - 10, 182, x + 10, 202), fill=(30, 26, 24))
art(1408, 1024, 384, 384, (70, 64, 58), manhole, 1.0)
art(1792, 1024, 256, 256, (184, 182, 170), lambda d, w, h: (txt(d, 128, 90, 'LIMPIEZA', font(40, 'ariblk.ttf'), (44, 82, 54)), txt(d, 128, 140, 'PÚBLICA', font(40, 'ariblk.ttf'), (44, 82, 54)), txt(d, 128, 200, 'Nº 0427', font(34), (60, 60, 56))), 1.0)
def snacks(d, w, h):
    for row in range(3):
        x = 8; y = row * 128
        d.rectangle((0, y + 118, w, y + 128), fill=(120, 110, 96))
        while x < w - 30:
            ww = random.randrange(26, 52); hh = random.randrange(60, 108); c = random.choice([(160, 52, 42), (196, 154, 44), (46, 90, 130), (60, 110, 66), (206, 196, 172), (130, 60, 110), (196, 96, 32)])
            d.rectangle((x, y + 118 - hh, x + ww, y + 117), fill=c); d.rectangle((x + 4, y + 118 - hh * 2 // 3, x + ww - 4, y + 118 - hh // 3), fill=(216, 208, 188)); x += ww + 5
art(0, 1536, 512, 384, (48, 40, 34), snacks, .4)
def poster(d, w, h):
    d.rectangle((18, 18, w - 18, h - 18), fill=(196, 176, 130)); txt(d, w / 2, 90, 'POLLERÍA', font(58, 'ariblk.ttf'), (142, 44, 36)); txt(d, w / 2, 152, 'EL FOGÓN AZUL', font(36), (40, 62, 104))
    d.ellipse((72, 196, 312, 380), fill=(170, 96, 40)); d.ellipse((110, 214, 250, 300), fill=(196, 122, 52))
    txt(d, w / 2, 424, '1/4 + papas  S/ 14', font(34), (40, 40, 36)); txt(d, w / 2, 470, 'Jr. Las Gaviotas 215', font(24), (60, 56, 50))
art(512, 1536, 384, 512, (60, 76, 96), poster, .8)
art(896, 1536, 512, 160, (40, 62, 104), lambda d, w, h: (txt(d, w / 2, 62, 'VIGILANCIA', font(66, 'ariblk.ttf'), (230, 226, 210)), txt(d, w / 2, 128, 'junta vecinal · cuadra 4', font(30), (232, 196, 90))), .8)
A.save(os.path.join(HERE, 'atlas.png'))
print('atlas ok', len(SW), ','.join(SW))
