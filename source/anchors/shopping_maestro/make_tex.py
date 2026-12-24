# Self-drawn textures for shopping_maestro. python make_tex.py -> ./tex
import os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(5); S = 1024
def noise(c, s=S): return np.asarray(Image.fromarray((rng.random((c, c)) * 255).astype(np.uint8)).resize((s, s), Image.BICUBIC), np.float32) / 255 - .5
def save(n, a, q=86): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{O}/{n}.jpg', quality=q)
def stained(c, amt=1.0, streaks=200):
    a = np.ones((S, S, 3), np.float32) * np.array(c, np.float32)
    a *= (1 + .12 * noise(5) + .09 * noise(19) + .06 * noise(200))[..., None]
    st = Image.new('L', (S, S), 0); d = ImageDraw.Draw(st)
    for _ in range(int(streaks * amt)):
        x = int(rng.integers(0, S)); y = int(rng.integers(0, S)); d.line([(x, y), (x + int(rng.integers(-3, 4)), y + int(rng.integers(30, 220)))], fill=int(rng.integers(30, 120)), width=int(rng.integers(1, 7)))
    return a * (1 - .32 * amt * np.asarray(st.filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255)[..., None]
save('cream', stained((190, 182, 162))); save('grey', stained((140, 138, 132), 1.2)); save('orange', stained((196, 100, 38), .8))
save('base', stained((60, 64, 68), 1.4, 300)); save('red', stained((150, 62, 52), .9)); save('roof', stained((112, 108, 102), 1.5))
# corrugated sheet: tile 2.4 m, 16 ribs, one lap joint, rust and dust
x = np.arange(S); rib = np.sin(2 * np.pi * x * 16 / S)
a = stained((112, 115, 118), .9, 160) * (1 + .045 * rib)[None, :, None]; a[:6] *= .6; a[:, :3] *= .7; save('corr', a)
gx = -np.cos(2 * np.pi * x * 16 / S) * .8; L = np.sqrt(gx ** 2 + 1); n = np.dstack([np.tile(gx / L, (S, 1)), np.zeros((S, S)), np.tile(1 / L, (S, 1))]); save('corr_n', (n * .5 + .5) * 255, 90)
# paving: tile 2.4 m
im = Image.new('RGB', (S, S), (104, 100, 96)); d = ImageDraw.Draw(im)
for y in range(0, S, 256):
    for x0 in range(0, S, 256):
        k = rng.uniform(.9, 1.08); d.rectangle([x0 + 4, y + 4, x0 + 255, y + 255], fill=(int(146 * k), int(141 * k), int(134 * k)))
save('paving', np.asarray(im, np.float32) * (1 + .2 * noise(8) + .14 * noise(220))[..., None])

# ---------- shop interiors: 4 x 2 cells of 512 ----------
im = Image.new('RGB', (2048, 1024), (40, 36, 34)); d = ImageDraw.Draw(im)
C = [(220, 40, 50), (30, 110, 220), (240, 200, 40), (40, 170, 90), (235, 235, 230), (210, 60, 160), (30, 30, 34), (80, 200, 220), (240, 130, 30)]
def col(): return C[int(rng.integers(len(C)))]
for k in range(8):
    ox, oy = (k % 4) * 512, (k // 4) * 512; wall = [(205, 200, 190), (36, 44, 90), (190, 196, 204), (60, 40, 70)][k % 4]
    d.rectangle([ox, oy, ox + 511, oy + 511], fill=wall); d.rectangle([ox, oy, ox + 511, oy + 46], fill=(250, 248, 235))
    for s in range(5):
        y = oy + 70 + s * 88; xx = ox + 14
        while xx < ox + 480:
            w = int(rng.integers(18, 46)); h = int(rng.integers(34, 70)); c = col(); d.rectangle([xx, y + 74 - h, xx + w, y + 74], fill=c, outline=(20, 20, 20)); d.rectangle([xx + 4, y + 80 - h, xx + w - 4, y + 90 - h], fill=(245, 245, 245)); xx += w + int(rng.integers(4, 12))
        d.rectangle([ox + 6, y + 75, ox + 505, y + 81], fill=(225, 228, 232))
    if k % 2: [d.rectangle([ox + i, oy + 46, ox + i + 7, oy + 511], fill=(60, 110, 255)) for i in (6, 252, 498)]
a = np.asarray(im, np.float32); yy = (np.arange(1024) % 512) / 511
a = a * (1.0 - .5 * yy)[:, None, None] * (.75 + .5 * noise(11, 2048)[:1024] + .1)[..., None]
save('shop', a, 84)

# ---------- sign + poster atlas 2048 x 2048 ----------
F = 'C:/Windows/Fonts/'; A = Image.new('RGB', (2048, 2048), (128, 128, 128)); R = {}
def text(d, box, t, fill, f='ariblk.ttf'):
    x0, y0, x1, y1 = box; fo = ImageFont.truetype(F + f, 100); bb = d.textbbox((0, 0), t, font=fo)
    w, h = bb[2] - bb[0], bb[3] - bb[1]; im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), t, font=fo, fill=fill)
    nh = y1 - y0; nw = min(x1 - x0, int(w * nh / h))
    if nw < x1 - x0: pass
    else: nh = min(nh, int(h * nw / w * 1.6))
    im = im.resize((nw, nh), Image.LANCZOS); d._image.paste(im, ((x0 + x1 - nw) // 2, (y0 + y1 - nh) // 2), im)
def cell(name, x, y, w, h, bg):
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im); d._image = im; R[name] = [x, y, x + w, y + h]; return im, d
def put(name, im):
    a = np.asarray(im, np.float32); k = noise(14, max(im.size))[:im.size[1], :im.size[0]]
    A.paste(Image.fromarray(np.clip(a * (1 + .14 * k)[..., None] + 4, 0, 255).astype(np.uint8)), tuple(R[name][:2]))
SG = [('EL PAISITA', 'ACCESORIOS · CELULARES', (18, 18, 20), (245, 200, 30)), ('MUNDO FUNDA', 'CASES Y MICAS · TDA. B-12', (96, 30, 120), (245, 240, 250)),
      ('TECNI YARA', 'SERVICIO TÉCNICO', (190, 30, 34), (255, 240, 220)), ('CAMBIOS LUCERITO', 'DÓLARES · EUROS', (24, 110, 60), (245, 245, 230)),
      ('COMPRO ORO', 'DOÑA PILI · AL PESO', (30, 90, 40), (250, 220, 60)), ('NOVA CHIP', 'LIBERACIÓN · REPUESTOS', (30, 40, 50), (90, 220, 240)),
      ('CELULAR KIKE', 'VENTA Y REPARACIÓN', (200, 170, 120), (80, 40, 30)), ('AUDIO CHASKI', 'PARLANTES · CABLES', (20, 50, 140), (255, 255, 255)),
      ('RELOJES TINCHO', 'PILAS Y CORREAS', (232, 230, 220), (150, 30, 30)), ('BAZAR LA NUBE', 'REGALOS Y ÚTILES', (240, 140, 30), (40, 20, 10)),
      ('PIXEL ANDINO', 'CÓMPUTO · IMPRESIONES', (16, 100, 120), (240, 250, 250)), ('ÓPTICA MIRLA', 'MEDIDA DE VISTA', (235, 238, 245), (20, 60, 150))]
for i, (t, s, bg, fg) in enumerate(SG):
    im, d = cell(f's{i}', (i % 4) * 512, (i // 4) * 128, 512, 128, bg); text(d, (16, 10, 496, 78), t, fg); text(d, (30, 88, 482, 116), s, fg, 'arialbd.ttf'); put(f's{i}', im)
# posters 256 x 384
P = []
def poster(bg): 
    n = len(P); im, d = cell(f'p{n}', (n % 8) * 256, 384 + (n // 8) * 384, 256, 384, bg); P.append((f'p{n}', im)); return d
d = poster((214, 218, 218)); text(d, (20, 140, 236, 235), 'LIBRE', (70, 74, 78)); text(d, (30, 260, 226, 295), 'SE ALQUILA', (70, 74, 78), 'arialbd.ttf')
d = poster((46, 52, 58)); [text(d, (16, 30 + i * 70, 240, 80 + i * 70), t, (235, 235, 235)) for i, t in enumerate(('CIGARROS', 'VAPEO'))]; d.rectangle([40, 210, 216, 350], fill=(120, 130, 140))
d = poster((40, 60, 52)); text(d, (16, 24, 240, 92), 'SPA LUNA', (190, 240, 90)); d.ellipse([50, 120, 206, 276], fill=(120, 220, 170)); d.ellipse([92, 108, 230, 246], fill=(40, 60, 52)); text(d, (20, 310, 236, 350), 'UÑAS · CEJAS', (235, 245, 230))
d = poster((200, 226, 244)); text(d, (30, 16, 226, 72), 'TU PRÓXIMA', (20, 70, 170)); text(d, (16, 90, 240, 140), 'AVENTURA', (20, 70, 170)); d.ellipse([70, 160, 186, 276], outline=(20, 70, 170), width=9); d.polygon([(40, 250), (210, 190), (130, 240), (150, 300)], fill=(240, 120, 40)); text(d, (16, 320, 240, 356), 'VIAJES KILLA', (20, 70, 170))
d = poster((246, 240, 232))
for i in range(14):
    x, y = int(rng.integers(0, 200)), int(rng.integers(40, 260)); d.polygon([(x, y + 50), (x + 28, y), (x + 56, y + 50), (x + 28, y + 70)], fill=C[int(rng.integers(len(C)))], outline=(20, 20, 20))
d.rectangle([0, 0, 255, 50], fill=(30, 20, 30)); text(d, (14, 8, 242, 44), 'OTAKU KUMO', (255, 90, 120)); text(d, (14, 330, 242, 366), 'MANGA Y FIGURAS', (30, 20, 30))
d = poster((240, 240, 236)); text(d, (20, 14, 236, 62), 'COSTURA ROSITA', (20, 20, 30)); text(d, (60, 72, 196, 104), 'PUESTO B-4', (20, 20, 30))
d.polygon([(80, 140), (176, 140), (156, 220), (182, 300), (74, 300), (100, 220)], fill=(25, 25, 35)); d.line([(128, 300), (128, 356)], fill=(25, 25, 35), width=8); d.line([(90, 360), (166, 360)], fill=(25, 25, 35), width=8)
d = poster((28, 34, 48)); d.rounded_rectangle([70, 90, 186, 310], 18, fill=(200, 205, 215)); d.rectangle([80, 112, 176, 282], fill=(60, 140, 230)); text(d, (16, 20, 240, 66), 'PANTALLAS', (250, 250, 250)); text(d, (16, 326, 240, 366), 'AL TOQUE', (250, 200, 40))
d = poster((170, 150, 118)); [d.rectangle([20, 30 + i * 86, 236, 100 + i * 86], fill=(150 + i * 14, 130 + i * 10, 96)) for i in range(4)]
d = poster((60, 120, 90)); text(d, (16, 40, 240, 110), 'VERÁ', (235, 250, 240)); text(d, (16, 140, 240, 186), 'IMPORTA', (235, 250, 240)); [d.ellipse([40 + i * 62, 240, 90 + i * 62, 290], fill=(220, 240, 225)) for i in range(3)]
d = poster((232, 60, 90)); text(d, (16, 60, 240, 150), 'OFERTA', (255, 255, 255)); text(d, (16, 180, 240, 260), '2 x 1', (255, 240, 80)); text(d, (16, 300, 240, 345), 'EN MICAS', (255, 255, 255))
d = poster((20, 24, 30)); [d.line([(20, 60 + i * 34), (236, 40 + i * 34)], fill=C[i], width=10) for i in range(8)]; text(d, (16, 330, 240, 372), 'GAMER RUMI', (255, 255, 255))
d = poster((222, 214, 196)); text(d, (16, 30, 240, 90), 'NOTARÍA', (60, 40, 30)); text(d, (16, 100, 240, 140), 'TRÁMITES', (60, 40, 30)); [d.line([(30, 180 + i * 28), (226, 180 + i * 28)], fill=(110, 90, 70), width=6) for i in range(6)]
for n, im in P: put(n, im)
# Maestro + small plates
im, d = cell('maestro', 0, 1280, 1536, 384, (240, 196, 30)); text(d, (50, 50, 1486, 334), 'Maestro', (34, 30, 28)); put('maestro', im)
for name, x, y, w, h, bg, t, fg in [('dept', 0, 1664, 1024, 96, (150, 52, 44), 'PISOS · PINTURA · FERRETERÍA · BAÑOS', (245, 235, 220)), ('entrada', 1024, 1664, 512, 96, (240, 196, 30), 'INGRESO', (34, 30, 28)),
                                     ('salida', 1536, 1664, 256, 96, (40, 140, 80), 'SALIDA', (245, 250, 245)), ('carga', 1792, 1664, 256, 96, (232, 232, 224), 'DESCARGA', (30, 30, 30)),
                                     ('center', 0, 1760, 1536, 128, (222, 216, 200), 'C.C. SHOPPING CENTER SAN MIGUEL', (120, 40, 34))]:
    im, d = cell(name, x, y, w, h, bg); text(d, (16, int(h * .18), w - 16, int(h * .82)), t, fg); put(name, im)
A.save(f'{O}/signs.jpg', quality=90); json.dump(R, open(f'{O}/atlas.json', 'w'))
