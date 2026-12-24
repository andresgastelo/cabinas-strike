# Self-made textures for the mercado anchor. python make_tex.py  -> ./tex
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(7); S = 1024   # wall tile = 10 m, image bottom = ground

def noise(cells, s=S):
    a = Image.fromarray((rng.random((cells, cells)) * 255).astype(np.uint8)).resize((s, s), Image.BICUBIC)
    return np.asarray(a, np.float32) / 255 - .5
def grime(a, amount=1.0):
    h = np.linspace(10, 0, S)[:, None]                                  # metres above ground per row
    a = a * (1 + .10 * noise(6) + .08 * noise(23) + .05 * noise(180))[..., None]
    base = np.clip(1 - h / 1.0, 0, 1) * (.55 + .9 * noise(40))          # splash dirt at the foot
    a = a * (1 - (.48 * amount * np.clip(base, 0, 1))[..., None]) + (np.clip(base, 0, 1) * 16 * amount)[..., None]
    st = Image.new('L', (S, S), 0); d = ImageDraw.Draw(st)
    for _ in range(int(260 * amount)):                                  # rain streaks
        x = rng.integers(0, S); y = rng.integers(0, S - 60); d.line([(x, y), (x + rng.integers(-3, 4), y + rng.integers(25, 190))], fill=int(rng.integers(40, 130)), width=int(rng.integers(1, 7)))
    k = np.asarray(st.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255
    a = a * (1 - .36 * k[..., None])
    pm = Image.new('L', (S, S), 0); d = ImageDraw.Draw(pm)
    for _ in range(int(14 * amount)):                                   # repaint patches
        x, y = rng.integers(0, S), rng.integers(0, S); d.rectangle([x, y, x + rng.integers(20, 110), y + rng.integers(14, 60)], fill=255)
    a = a * (1 + .07 * (np.asarray(pm.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255))[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)
def save(n, a): Image.fromarray(a).save(f'{O}/{n}.jpg', quality=88)
for n, c, g in [('w_pink', (214, 126, 112), 1), ('w_coral', (190, 82, 62), 1), ('w_orange', (228, 116, 70), .8), ('w_red', (160, 66, 40), 1.6),
                ('w_mustard', (206, 142, 46), 1.3), ('w_yellow', (178, 143, 78), 1.8), ('w_green', (134, 141, 118), 1.6), ('w_green2', (146, 154, 132), 2.0),
                ('w_cream', (192, 176, 128), 1), ('w_lime', (128, 152, 58), 1.4), ('w_torange', (226, 92, 32), 1), ('w_white', (206, 202, 192), 1.3), ('w_grey', (146, 142, 134), 1.6)]:
    save(n, grime(np.ones((S, S, 3), np.float32) * np.array(c, np.float32), g))
# rough plaster normal map
h = noise(330) * 1.0 + noise(150) * .7
h = np.asarray(Image.fromarray(((h - h.min()) / np.ptp(h) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)), np.float32) / 255
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 3.0; gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * 3.0
nz = np.ones_like(h); L = np.sqrt(gx**2 + gy**2 + 1)
save('n_rough', ((np.dstack([-gx / L, -gy / L, nz / L]) * .5 + .5) * 255).astype(np.uint8))
# bricks: tile 2.4 m, 1024 px
def bricks(n, bw, bh, base, mortar, var, mort=4):
    im = Image.new('RGB', (S, S), mortar); d = ImageDraw.Draw(im); r = 0
    for y in range(0, S, bh):
        off = (bw // 2) * (r % 2); r += 1
        for x in range(-off, S, bw):
            k = rng.uniform(1 - var, 1 + var); d.rectangle([x + mort, y + mort, x + bw - 1, y + bh - 1], fill=tuple(int(min(255, v * k)) for v in base))
    a = np.asarray(im, np.float32) * (1 + .18 * noise(9) + .12 * noise(200))[..., None]; save(n, np.clip(a, 0, 255).astype(np.uint8))
bricks('brick', 102, 43, (168, 92, 62), (158, 150, 138), .18)
bricks('paver', 85, 43, (150, 88, 78), (112, 100, 92), .16, 3)
bricks('tiles', 64, 64, (188, 170, 130), (108, 96, 76), .14)
# wooden / metal planks
def planks(n, c, pw):
    a = np.ones((S, S, 3), np.float32) * np.array(c, np.float32)
    for x in range(0, S, pw): a[:, x:x + 3] *= .45; a[:, x:x + pw] *= rng.uniform(.88, 1.1)
    save(n, grime(a, 1.0))
planks('garage', (168, 82, 40), 21)

# ---------- signs ----------
F = 'C:/Windows/Fonts/'
def font(s, f='ariblk.ttf'): return ImageFont.truetype(F + f, s)
def fit(d, box, text, fill, f='ariblk.ttf', stroke=0, sf=None):
    x0, y0, x1, y1 = box; s = y1 - y0
    fo = font(s, f); bb = d.textbbox((0, 0), text, font=fo, stroke_width=stroke)
    w, hh = bb[2] - bb[0], bb[3] - bb[1]
    im = Image.new('RGBA', (w + 4, hh + 4), (0, 0, 0, 0)); ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), text, font=fo, fill=fill, stroke_width=stroke, stroke_fill=sf)
    nw = min(x1 - x0, int(w * (y1 - y0) / hh)); im = im.resize((nw, y1 - y0), Image.LANCZOS)
    d._image.paste(im, ((x0 + x1 - nw) // 2, y0), im)
def weather(im, n):
    a = np.asarray(im, np.float32); s = max(im.size)
    k = np.asarray(Image.fromarray(((noise(14, s) + .5) * 255).astype(np.uint8)).resize(im.size), np.float32) / 255 - .5
    a = a * (1 + .16 * k)[..., None] * (1 - .12 * np.linspace(0, 1, im.size[1])[:, None, None]) + 6
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{O}/{n}.jpg', quality=92)
def canvas(w, h, c): im = Image.new('RGB', (w, h), c); d = ImageDraw.Draw(im); d._image = im; return im, d
im, d = canvas(1400, 580, (232, 232, 222))
d.rectangle([0, 205, 1400, 580], fill=(46, 140, 62))
fit(d, (110, 22, 1290, 70), 'ASOCIACIÓN DE COMERCIANTES DEL', (190, 30, 30), 'arialbd.ttf')
fit(d, (60, 86, 1340, 190), 'MERCADO MODELO DE', (200, 28, 32))
fit(d, (110, 195, 1290, 340), '“SAN MIGUEL”', (245, 245, 240), 'impact.ttf', 7, (30, 40, 30))
fit(d, (130, 357, 1270, 397), 'OFRECEMOS PRODUCTOS DE CALIDAD A', (240, 240, 232), 'arialbd.ttf')
fit(d, (170, 408, 1230, 448), 'NUESTRA DISTINGUIDA CLIENTELA', (240, 240, 232), 'arialbd.ttf')
fit(d, (330, 462, 1070, 512), 'AV. LA PAZ 830', (245, 205, 40))
fit(d, (500, 522, 900, 565), 'PUERTA 1', (245, 205, 40))
d.rectangle([0, 0, 1399, 579], outline=(120, 120, 110), width=8); weather(im, 's_mercado')
def shop(n, bg, fg, a, b, ac):
    im, d = canvas(1024, 220, bg); d.rectangle([0, 185, 1024, 220], fill=ac)
    fit(d, (40, 22, 984, 126), a, fg); fit(d, (90, 138, 934, 176), b, fg, 'arialbd.ttf'); weather(im, n)
shop('s_pronto', (200, 32, 92), (255, 255, 255), 'Pronto Abarrotes', 'BEBIDAS  •  GOLOSINAS  •  RECARGAS', (245, 200, 40))
shop('s_jugos', (244, 188, 28), (150, 20, 20), 'JUGUERÍA ROSITA', 'DESAYUNOS Y MENÚ DIARIO', (30, 120, 60))
shop('s_botica', (240, 242, 240), (20, 90, 160), 'BOTICA SAN JOSÉ', 'ATENCIÓN TODOS LOS DÍAS', (20, 150, 90))
shop('s_ferre', (24, 60, 130), (250, 230, 60), 'FERRETERÍA LA PAZ', 'PINTURAS • GASFITERÍA • ELECTRICIDAD', (210, 40, 30))
shop('s_pollo', (170, 28, 24), (255, 235, 180), 'POLLERÍA EL BUEN SABOR', 'POLLOS A LA BRASA • DELIVERY', (245, 170, 30))
shop('s_bazar', (40, 130, 140), (255, 255, 255), 'BAZAR Y LIBRERÍA NELLY', 'COPIAS • IMPRESIONES • ÚTILES', (230, 90, 30))
im, d = canvas(512, 640, (238, 212, 96))
fit(d, (30, 20, 482, 90), 'PERIÓDICOS', (180, 30, 30))
for i in range(12):
    x, y = 24 + (i % 3) * 160, 110 + (i // 3) * 132
    d.rectangle([x, y, x + 144, y + 120], fill=(236, 232, 220)); d.rectangle([x + 6, y + 6, x + 138, y + 34], fill=[(200, 40, 40), (30, 80, 160), (20, 20, 20)][i % 3])
    d.rectangle([x + 8, y + 42, x + 76, y + 96], fill=tuple(int(v) for v in rng.integers(40, 200, 3)))
    for j in range(8): d.line([(x + 84, y + 44 + j * 8), (x + 136, y + 44 + j * 8)], fill=(90, 90, 90), width=2)
weather(im, 's_kiosk')
im, d = canvas(300, 420, (236, 234, 226))
fit(d, (20, 24, 280, 76), 'SE ALQUILA', (190, 30, 30))
for j in range(9): d.line([(30, 120 + j * 28), (270 - int(rng.integers(0, 80)), 120 + j * 28)], fill=(70, 70, 80), width=6)
weather(im, 's_notice')
print('ok', len(os.listdir(O)))

# ---------- ground ----------
def ground(n, c, amp, stains, cracks, s=1024):
    a = np.ones((s, s, 3), np.float32) * np.array(c, np.float32)
    a *= (1 + amp * noise(300, s) + .14 * noise(64, s) + .16 * noise(7, s))[..., None]
    im = Image.new('L', (s, s), 0); d = ImageDraw.Draw(im)
    for _ in range(stains):
        x, y = rng.integers(0, s), rng.integers(0, s); r = int(rng.integers(4, 40)); d.ellipse([x - r, y - r * .7, x + r, y + r * .7], fill=int(rng.integers(30, 120)))
    im = im.filter(ImageFilter.GaussianBlur(5)); d = ImageDraw.Draw(im)
    for _ in range(cracks):
        x, y = rng.integers(0, s), rng.integers(0, s)
        for k in range(int(rng.integers(5, 30))):
            nx, ny = x + rng.integers(-16, 17), y + rng.integers(2, 18); d.line([(x, y), (nx, ny)], fill=120, width=1); x, y = nx, ny
    a *= (1 - .5 * np.asarray(im, np.float32) / 255)[..., None]
    save(n, np.clip(a, 0, 255).astype(np.uint8))
ground('g_road', (104, 102, 99), .5, 90, 45); ground('g_side', (132, 126, 116), .3, 650, 45)
im, d = canvas(360, 480, (32, 40, 34))
fit(d, (20, 18, 340, 66), 'OFERTAS', (245, 220, 80))
for j, t in enumerate(('Papa amarilla  S/ 4.50', 'Limón  S/ 5.00', 'Pollo kg  S/ 9.80', 'Huevos kg  S/ 7.20', 'Arroz kg  S/ 3.90', 'Palta  S/ 8.00')): fit(d, (24, 96 + j * 60, 336, 128 + j * 60), t, (235, 235, 228), 'arialbd.ttf')
weather(im, 's_ofertas')
