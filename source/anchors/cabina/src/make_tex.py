"""Draws every texture of the cabina (PIL + numpy, nothing downloaded or copied). Usage: python make_tex.py <cabina folder>"""
import sys, json, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1] + '/tex/'; R = np.random.default_rng(7); random.seed(7); FD = 'C:/Windows/Fonts/'
def font(n, s): return ImageFont.truetype(FD + n + '.ttf', s)
def fbm(h, w, p=1.6, lo=1, sx=1, sy=1):   # seamless fractal noise, 0..1, mean .5
    f = np.fft.fft2(R.standard_normal((h, w))); y = np.fft.fftfreq(h)[:, None] * h * sy; x = np.fft.fftfreq(w)[None] * w * sx
    r = np.hypot(x, y); r[0, 0] = 1; f *= np.where(r < lo, 0, r ** -p); f[0, 0] = 0; n = np.fft.ifft2(f).real; return np.clip(.5 + n / n.std() * .17, 0, 1)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a * (1 - t[..., None]) + np.array(b, float) * t[..., None]
def save(a, n, q=90): Image.fromarray(np.clip(a, 0, 255).astype('u1')).save(OUT + n + '.jpg', quality=q)
def normal(h, n, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; z = np.ones_like(h); l = np.sqrt(dx * dx + dy * dy + 1)
    save(np.stack([-dx / l, dy / l, z / l], -1) * 127.5 + 127.5, n)
def full(h, w, c): return np.ones((h, w, 3)) * np.array(c, float)
S = 1024
# ---- brick, 1.8 m: 16 courses x 7
yy, xx = np.mgrid[0:S, 0:S]; wx = (fbm(S, S, 1.3) - .5) * 16; wy = (fbm(S, S, 1.3) - .5) * 14
v = (yy + wy) / S * 16; r_ = np.floor(v).astype(int); u = (xx + wx) / S * 7 + (r_ % 2) * .5; c_ = np.floor(u).astype(int); fu, fv = u - c_, v - r_
ed = np.minimum(np.minimum(fu, 1 - fu) * S / 7, np.minimum(fv, 1 - fv) * S / 16); b = ss(4, 9, ed); pr = R.random((16, 7, 3)); p = pr[r_ % 16, c_ % 7]; g = fbm(S, S, .9)
a = full(S, S, (164, 98, 70)) * (.74 + .4 * p[..., :1]) + (p[..., 1:2] - .5) * np.array([22, 26, 26]); a = mix(a, (92, 62, 54), (p[..., 2] > .86) * .55); a *= (.72 + .56 * g)[..., None]
m = full(S, S, (150, 143, 132)) * (.72 + .5 * fbm(S, S, .8))[..., None]; a = a * b[..., None] + m * (1 - b[..., None])
a = mix(a, (158, 150, 138), ss(.62, .8, fbm(S, S, 1.7)) * .75); a = mix(a, (120, 104, 92), np.full((S, S), .22)); a = (a * .62 + a.mean(2, keepdims=True) * .38) * (1.02, .97, .92); save(a, 'brick'); normal(b * .8 + g * .5, 'brick_n', 3.2)
# ---- concrete, 3 m
g = fbm(S, S, 1.5); a = full(S, S, (142, 137, 128)) * (.70 + .6 * g)[..., None]; a *= (.88 + .24 * fbm(S, S, .5))[..., None]; a = mix(a, (84, 78, 70), ss(.62, .85, fbm(S, S, 1.5, 1, 1, 6)) * .5); save(a, 'conc')
# ---- ceiling, 4 m: whitewash with damp rings
a = full(S, S, (216, 213, 202)) * (.92 + .16 * fbm(S, S, 1.2))[..., None]; g = fbm(S, S, 2.1); ring = np.exp(-((g - .70) / .012) ** 2); a = mix(a, (150, 118, 74), ring * .34 + ss(.70, .8, g) * .14); a = mix(a, (140, 136, 124), ss(.6, .9, fbm(S, S, 1.8)) * .3); save(a, 'ceil')
# ---- floor, 2.4 m: 8x8 ceramic tiles, worn
t = S // 8; r_, c_ = yy // t, xx // t; e = np.minimum(np.minimum(xx % t, t - 1 - xx % t), np.minimum(yy % t, t - 1 - yy % t)); p = R.random((8, 8))[r_, c_]; k = (r_ + c_) % 2
a = np.where(k[..., None] == 0, np.array([186, 172, 146.]), np.array([132, 84, 66.])) * (.86 + .2 * p)[..., None]; g = fbm(S, S, .7); a *= (.82 + .36 * g)[..., None]
a = mix(a, (128, 112, 92), ss(.45, .8, fbm(S, S, 1.7)) * .55); a = mix(a, (58, 50, 42), ss(.63, .8, fbm(S, S, 1.9)) * .5)
im = Image.fromarray(np.clip(a, 0, 255).astype('u1')); d = ImageDraw.Draw(im, 'RGBA'); hh = Image.new('L', (S, S), 255); dh = ImageDraw.Draw(hh)
for _ in range(9):      # cracks stay inside one tile
    i, j = random.randrange(8), random.randrange(8); x, y = i * t + 3, j * t + random.randrange(20, 100); P = [(x, y)]
    while x < i * t + t - 14: x += random.randrange(9, 22); y = min(j * t + t - 6, max(j * t + 5, y + random.randrange(-15, 16))); P.append((x, y))
    d.line(P, (40, 32, 26, 210), 2); dh.line(P, 60, 3)
for _ in range(70): x, y, q = random.randrange(S), random.randrange(S), random.randrange(2, 6); d.ellipse((x, y, x + q, y + q), (32, 27, 24, 150))   # gum and cigarette marks
for _ in range(90): x, y = random.randrange(S), random.randrange(S); an = random.random() * 6.3; l = random.randrange(15, 70); d.line((x, y, x + l * math.cos(an), y + l * math.sin(an)), (225, 214, 190, 26), 1)
a = np.asarray(im, float); gr = 1 - ss(1.5, 4, e); a = mix(a, (70, 62, 54), gr); a *= (1 - .22 * (1 - ss(3, 16, e)))[..., None]; save(a, 'floor'); normal(ss(1, 5, e) * (np.asarray(hh) / 255.), 'floor_n', 2.2)
# ---- interior wall 5.4 x 2.7 m: oil paint dado, greasy hand band, peeling, damp foot
H, W = 1024, 2048; y, x = np.mgrid[0:H, 0:W]; z = (H - y) / H * 2.7; n1, n2 = fbm(H, W, 1.6), fbm(H, W, .8)
a = full(H, W, (205, 194, 160)) * (.86 + .28 * n1)[..., None]; dado = full(H, W, (66, 118, 116)) * (.82 + .34 * n2)[..., None]; k = z + (n2 - .5) * .012 < 1.2; a = np.where(k[..., None], dado, a)
a = mix(a, (48, 74, 72), (np.abs(z - 1.2) < .018) * .8); a = mix(a, (92, 78, 56), np.exp(-((z - 1.02) / .16) ** 2) * ss(.4, .75, fbm(H, W, 1.4)) * .55)
a = mix(a, (104, 88, 62), ss(.52, .85, fbm(H, W, 1.3, 1, 1, 9)) * ss(1.2, 2.7, z) * .55); a = mix(a, (62, 54, 44), ss(.32, 0, z) * (.35 + .5 * n1)); a = mix(a, (120, 104, 78), ss(2.35, 2.7, z) * .35)
pl = ss(.70, .715, n1 * .75 + n2 * .25 + ss(.5, 0, z) * .16); a = mix(a, (188, 178, 158), pl * .9); a = mix(a, (60, 56, 48), (np.roll(pl, 2, 0) - pl).clip(0, 1) * .6)
im = Image.fromarray(np.clip(a, 0, 255).astype('u1')); d = ImageDraw.Draw(im, 'RGBA')
for _ in range(60): X = random.randrange(W); Y = H - int(random.uniform(.7, 1.6) / 2.7 * H); l = random.randrange(10, 90); d.line((X, Y, X + l, Y + random.randrange(-8, 8)), (40, 34, 28, 60), random.choice((1, 2)))
for _ in range(7): X, Y = random.randrange(W), random.randrange(int(H * .25), int(H * .55)); q = random.randrange(28, 60); [d.polygon([(X + a_, Y + b_), (X + a_ + 12, Y + b_ + 2), (X + a_ + 2, Y + b_ + 12)], (222, 212, 176, 210)) for a_, b_ in ((0, 0), (q, 0), (0, q), (q, q))]    # tape left by old posters
im.save(OUT + 'wallin.jpg', quality=90)
# ---- whole facade 8 x 9.15 m, unique
S2 = 2048; y, x = np.mgrid[0:S2, 0:S2]; X = x / S2 * 8; z = (S2 - y) / S2 * 9.15; n1, n2, n3 = fbm(S2, S2, 1.6), fbm(S2, S2, .8), fbm(S2, S2, 1.25, 1, 1, 11)
a = np.where((z > 2.9)[..., None], np.array([132, 164, 166.]), np.array([196, 152, 78.])) * (.80 + .4 * n1)[..., None]; a *= (.90 + .2 * n2)[..., None]
a = mix(a, (112, 48, 36), (z + (n2 - .5) * .015 < .55) * .92); st = np.zeros_like(z)
for x0, x1, zz in [(.7, 2.9, 3.9), (4.9, 7.2, 3.9), (.7, 2.9, 6.55), (4.9, 7.2, 6.55), (-1, 9, 5.55), (-1, 9, 8.2), (-1, 9, 9.15), (1.4, 3, 1.0)]: st = np.maximum(st, ss(x0 - .14, x0 + .14, X) * ss(x1 + .14, x1 - .14, X) * (z < zz) * np.exp(-(zz - z) / .55))
a = mix(a, (66, 62, 56), st * ss(.38, .72, n3) * .75); a = mix(a, (74, 64, 52), ss(.5, 0, z) * (.25 + .6 * n1)); pl = ss(.745, .755, n1 * .8 + n2 * .2 + ss(.7, 0, z) * .10); a = mix(a, (168, 160, 146), pl * .92); a = mix(a, (70, 64, 56), (np.roll(pl, 3, 0) - pl).clip(0, 1) * .6)
def letter(im, x, y, s, f, size, col, shadow=None, jit=1.0, track=0):     # sign painter: every glyph gets its own baseline, tilt and size
    for ch in s:
        if ch == ' ': x += size * .32; continue
        F = font(f, int(size * random.uniform(1 - .035 * jit, 1 + .035 * jit))); w = F.getlength(ch); L = Image.new('L', (int(w + size), int(size * 2)), 0); ImageDraw.Draw(L).text((size * .5, size * .3), ch, 255, font=F)
        L = L.rotate(random.uniform(-2.2, 2.2) * jit, Image.BICUBIC); o = int(random.uniform(-.025, .025) * size * jit); p = (int(x - size * .5), int(y - size * .3 + o))
        if shadow: im.paste(shadow, (p[0] + int(size * .055) + 1, p[1] + int(size * .055) + 1), L)
        im.paste(col, p, L); x += w + track
    return x
def brushy(over, base, keep=.9):      # wear the paint of `over` where it differs from `base`
    h, w = over.shape[:2]; k = keep * (1 - ss(.66, .8, fbm(h, w, 1.2)) * .8) * (.86 + .28 * fbm(h, w, .9, 1, 1, 7)); return base * (1 - k[..., None]) + over * k[..., None]
base = np.clip(a, 0, 255); im = Image.fromarray(base.astype('u1')); pm = 2048 / 8; pz = 2048 / 9.15; Y = lambda q: int(2048 - q * pz)
letter(im, 1.46 * pm, Y(.88), 'CHAT · JUEGOS EN RED', 'arialbd', 31, (28, 44, 104)); letter(im, 1.5 * pm, Y(.725), 'IMPRESIONES - COPIAS', 'arialbd', 30, (150, 26, 22)); a = brushy(np.asarray(im, float), base); save(a, 'facade', 91)

# ================= atlas =================
IT = {}
def put(n, im, m=None): IT[n] = (np.asarray(im.convert('RGB')), m)
def paper(w, h, c, fade=.12):
    a = full(h, w, c) * (.93 + .14 * fbm(h, w, 1.3))[..., None]; return Image.fromarray(np.clip(a, 0, 255).astype('u1'))
def aged(im, k=.10):
    a = np.asarray(im.convert('RGB'), float); h, w = a.shape[:2]; a = a * (1 - k) + np.array([206, 192, 158]) * k; a *= (.90 + .2 * fbm(h, w, 1.5))[..., None]
    for q in (.5, .25): a[int(h * q) - 1:int(h * q) + 1] *= .92                 # folds
    return Image.fromarray(np.clip(a, 0, 255).astype('u1'))
def ctext(d, w, y, s, f, size, col, **k): F = font(f, size); d.text(((w - F.getlength(s)) / 2, y), s, col, font=F, **k)
PW, PH = 256, 362
def poster(n, bg, draw, age=.10): im = paper(PW, PH, bg); draw(im, ImageDraw.Draw(im)); put(n, aged(im, age))
def prices(im, d):
    d.rectangle((0, 0, PW, 62), (190, 28, 24)); ctext(d, PW, 8, 'TARIFAS', 'impact', 42, (255, 232, 60))
    for i, (s, p) in enumerate([('15 min', '0.30'), ('30 min', '0.50'), ('1 hora', '1.00'), ('3 horas', '2.50'), ('Impresión', '0.20'), ('Color', '1.00'), ('Grabar CD', '3.00'), ('Escaneo', '0.50')]): yy_ = 72 + i * 34; d.text((14, yy_), s, (20, 26, 84), font=font('arialbd', 24)); d.text((158, yy_), 'S/.' + p, (170, 20, 18), font=font('arialbd', 24)); d.line((12, yy_ + 31, 244, yy_ + 31), (150, 150, 140), 1)
poster('p_price', (244, 238, 214), prices)
def hour(im, d): ctext(d, PW, 14, 'INTERNET', 'ariblk', 40, (20, 40, 130)); d.ellipse((14, 82, 242, 262), (206, 26, 24)); ctext(d, PW, 98, 'S/.', 'impact', 44, (255, 240, 90)); ctext(d, PW, 138, '1.00', 'impact', 104, (255, 255, 250)); ctext(d, PW, 270, 'LA HORA', 'ariblk', 42, (20, 40, 130)); ctext(d, PW, 326, 'máquinas rápidas', 'comicbd', 22, (30, 30, 30))
poster('p_hour', (250, 224, 60), hour)
def amanecida(im, d):
    d.rectangle((0, 0, PW, PH), (18, 20, 58)); d.ellipse((168, 22, 228, 82), (246, 232, 160)); d.ellipse((152, 14, 212, 74), (18, 20, 58)); [d.point((random.randrange(PW), random.randrange(150)), (255, 255, 255)) for _ in range(90)]
    ctext(d, PW, 100, 'AMANECIDA', 'impact', 52, (255, 212, 40)); ctext(d, PW, 168, '11 pm a 6 am', 'arialbd', 27, (240, 240, 240)); ctext(d, PW, 204, 'S/. 5.00', 'impact', 76, (250, 70, 50)); ctext(d, PW, 304, 'Solo mayores de 18', 'arialbd', 20, (220, 220, 220)); ctext(d, PW, 330, 'traer DNI', 'arialbd', 18, (220, 220, 220))
poster('p_night', (20, 20, 58), amanecida)
def rules(im, d):
    ctext(d, PW, 8, 'PROHIBIDO', 'impact', 48, (190, 20, 20))
    for i, s in enumerate(['- comer sobre el teclado', '- gritar groserías', '- golpear el mouse', '- instalar programas', '- entrar con pelota', '- ver páginas', '  indebidas']): d.text((14, 74 + i * 33), s, (24, 24, 30), font=font('comicbd', 19))
    ctext(d, PW, 318, 'La Administración', 'comicbd', 20, (20, 40, 130))
poster('p_rules', (240, 240, 232), rules)
def credit(im, d): ctext(d, PW, 40, 'HOY', 'segoeprb', 60, (20, 30, 110)); ctext(d, PW, 118, 'NO FÍO', 'segoeprb', 56, (190, 24, 20)); ctext(d, PW, 206, 'mañana', 'segoeprb', 46, (20, 30, 110)); ctext(d, PW, 270, 'tampoco', 'segoeprb', 46, (20, 30, 110))
poster('p_credit', (238, 232, 208), credit)
def game(title, sub, sky, ink, kind):
    def f(im, d):
        a = full(PH, PW, sky[0]) + (np.array(sky[1], float) - np.array(sky[0])) * np.linspace(0, 1, PH)[:, None, None]; a *= (.62 + .75 * fbm(PH, PW, 1.9))[..., None]; im.paste(Image.fromarray(np.clip(a, 0, 255).astype('u1')), (0, 0)); B = (14, 12, 16)
        if kind == 0:      # night city and two soldiers in silhouette
            for i in range(11): h = random.randrange(40, 130); d.rectangle((i * 25 - 6, 262 - h, i * 25 + 20, 300), (34, 26, 30)); [d.rectangle((i * 25 + q, 262 - h + 8 + r * 14, i * 25 + q + 3, 262 - h + 13 + r * 14), (240, 190, 90)) for q in (0, 8) for r in range(h // 14 - 1) if random.random() < .4]
            for x, s in ((84, 1.0), (170, 1.18)): d.ellipse((x - 15 * s, 176 - 14 * s, x + 15 * s, 176 + 16 * s), B); d.polygon([(x - 34 * s, 300), (x - 30 * s, 206), (x - 12 * s, 192), (x + 14 * s, 192), (x + 31 * s, 208), (x + 34 * s, 300)], B); d.line((x - 44 * s, 250, x + 48 * s, 214), B, int(10 * s)); d.line((x + 4 * s, 232, x + 2 * s, 258), B, int(9 * s))
        elif kind == 1:    # mountain, moon and stepped fortress
            d.ellipse((150, 96, 214, 160), (250, 236, 190)); d.polygon([(-10, 300), (70, 150), (112, 206), (160, 128), (270, 300)], (40, 58, 62)); [d.polygon([(40 + i * 17, 300 - i * 24), (216 - i * 17, 300 - i * 24), (208 - i * 17, 277 - i * 24), (48 + i * 17, 277 - i * 24)], (24 + i * 9, 26 + i * 7, 30 + i * 5)) for i in range(5)]
        else:              # racing car
            d.polygon([(0, 300), (108, 170), (148, 170), (256, 300)], (44, 44, 52)); [d.polygon([(126 - w, y_), (130 + w, y_), (131 + w, y_ + 14), (125 - w, y_ + 14)], (230, 220, 160)) for y_, w in ((180, 1), (206, 2), (238, 4))]; d.polygon([(46, 286), (56, 244), (90, 214), (166, 214), (200, 244), (210, 286)], (200, 30, 26)); d.polygon([(74, 242), (96, 219), (160, 219), (182, 242)], (24, 30, 44)); d.rectangle((58, 254, 90, 266), (255, 240, 170)); d.rectangle((166, 254, 198, 266), (255, 240, 170)); d.rectangle((48, 284, 82, 304), B); d.rectangle((174, 284, 208, 304), B)
        d.rectangle((0, 300, PW, PH), (12, 12, 16)); s = 50
        while font('impact', s).getlength(title) > 236: s -= 2
        ctext(d, PW, 24, title, 'impact', s, ink, stroke_width=3, stroke_fill=(10, 8, 10)); ctext(d, PW, 314, sub, 'arialbd', 19, (230, 226, 210))
    return f
poster('p_game0', (0, 0, 0), game('COMANDO NEBLINA', 'JUEGO EN RED · 5 vs 5', ((40, 30, 60), (210, 100, 50)), (250, 210, 60), 0), .06); poster('p_game1', (0, 0, 0), game('REINO DE SILLAR', 'CONSTRUYE · DEFIENDE', ((30, 50, 90), (170, 120, 110)), (240, 240, 226), 1), .06); poster('p_game2', (0, 0, 0), game('PISTA BRAVA 3', 'CARRERAS NOCTURNAS', ((16, 22, 60), (190, 60, 110)), (90, 230, 240), 2), .06)
def calen(im, d):
    d.rectangle((14, 14, 242, 168), (70, 130, 170)); d.polygon([(14, 168), (60, 90), (104, 134), (160, 66), (242, 168)], (90, 110, 70)); d.rectangle((14, 150, 242, 168), (60, 120, 130)); ctext(d, PW, 176, 'AGOSTO 2004', 'arialbd', 25, (170, 24, 20))
    for i in range(31): q = i + 6; d.text((20 + (q % 7) * 32, 212 + (q // 7) * 23), str(i + 1), (180, 20, 20) if q % 7 == 6 else (30, 30, 40), font=font('arialbd', 16))
poster('p_cal', (246, 244, 236), calen)
def tele(im, d): d.rectangle((0, 0, PW, 92), (18, 92, 60)); ctext(d, PW, 4, 'LLAMADAS', 'impact', 48, (255, 255, 255)); ctext(d, PW, 58, 'locales y nacionales', 'arialbd', 20, (240, 230, 120)); [(d.text((12, 108 + i * 42), a_, (24, 24, 30), font=font('arialbd', 21)), d.text((158, 108 + i * 42), b_, (18, 92, 60), font=font('arialbd', 22))) for i, (a_, b_) in enumerate([('Fijo Lima', 'S/.0.20'), ('Celular', 'S/.0.60'), ('Provincia', 'S/.0.40'), ('EE. UU.', 'S/.0.30'), ('España', 'S/.0.50')])]; ctext(d, PW, 326, 'precio por minuto', 'comicbd', 18, (40, 40, 40))
poster('p_tel', (240, 242, 226), tele)
# sign
sw, sh = 1960, 186; b0 = full(sh, sw, (232, 226, 206)) * (.88 + .24 * fbm(sh, sw, 1.4))[..., None]; b0 = mix(b0, (96, 82, 62), ss(.58, .8, fbm(sh, sw, 1.2, 1, 1, 8)) * np.linspace(.75, .25, sh)[:, None]); im = Image.fromarray(np.clip(b0, 0, 255).astype('u1')); d = ImageDraw.Draw(im); d.rectangle((0, 0, sw, 9), (24, 50, 132)); d.rectangle((0, sh - 10, sw, sh), (24, 50, 132))
d.ellipse((34, 24, 170, 160), (24, 50, 132)); letter(im, 50, 18, '@', 'arialbd', 104, (250, 220, 60), jit=.3); e_ = letter(im, 205, 6, 'CABINAS', 'ariblk', 116, (198, 26, 22), (30, 22, 26), 1, 6); e_ = letter(im, e_ + 44, 6, 'INTERNET', 'ariblk', 116, (22, 48, 136), (180, 150, 60), 1, 4); print('sign end', e_)
for i, s in enumerate(['JUEGOS EN RED', 'LLAMADAS', 'TIPEOS · CD']): letter(im, e_ + 40, 24 + i * 46, s, 'arialbd', 36, ((20, 100, 50), (198, 26, 22), (22, 48, 136))[i])
put('sign', Image.fromarray(np.clip(brushy(np.asarray(im, float), b0, .97), 0, 255).astype('u1')))
im = paper(180, 330, (30, 60, 150)); d = ImageDraw.Draw(im); d.rectangle((6, 6, 173, 323), outline=(250, 220, 60), width=5); letter(im, 32, 4, '@', 'arialbd', 118, (250, 220, 60), jit=.2); [letter(im, 20, 146 + i * 40, s, 'ariblk', 30, (245, 244, 236), jit=.5) for i, s in enumerate(['INTER', 'NET', 'S/.1.00', 'x hora'])]; put('blade', aged(im, .08))
im = paper(200, 70, (18, 110, 62)); d = ImageDraw.Draw(im); d.rectangle((3, 3, 196, 66), outline=(230, 240, 230), width=3); ctext(d, 200, 10, 'SALIDA', 'arialbd', 42, (240, 246, 240)); put('salida', im)
im = paper(200, 90, (240, 236, 222)); d = ImageDraw.Draw(im); ctext(d, 200, 2, 'BAÑO', 'segoeprb', 38, (20, 30, 110)); ctext(d, 200, 56, 'solo clientes', 'comicbd', 20, (170, 20, 20)); put('bano', aged(im))
# screens
SW, SH = 300, 225
def scr(n, f):
    im = Image.new('RGB', (SW, SH), (0, 0, 0)); f(im, ImageDraw.Draw(im)); a = np.asarray(im.filter(ImageFilter.GaussianBlur(.45)), float); a[::2] *= .86; yy_, xx_ = np.mgrid[0:SH, 0:SW]; a *= (1 - .34 * (np.hypot(xx_ / SW - .5, yy_ / SH - .5) / .7) ** 2.2)[..., None]; put(n, Image.fromarray(np.clip(a, 0, 255).astype('u1')))
F9 = lambda s=10: font('tahoma', s)
def grad(im, a, b, box=(0, 0, SW, SH)): h = box[3] - box[1]; w = box[2] - box[0]; g = np.array(a, float) + (np.array(b, float) - np.array(a)) * np.linspace(0, 1, h)[:, None, None]; g = np.repeat(g, w, 1); im.paste(Image.fromarray(g.astype('u1')), box[:2])
def win(d, x0, y0, x1, y1, t, body=(236, 234, 220)): d.rectangle((x0, y0, x1, y1), body, (40, 60, 110)); d.rectangle((x0, y0, x1, y0 + 13), (56, 92, 160)); d.text((x0 + 4, y0), t, (255, 255, 255), font=F9(10)); d.rectangle((x1 - 12, y0 + 2, x1 - 3, y0 + 11), (200, 70, 50))
def bar(d, h='21:47'): d.rectangle((0, 210, SW, SH), (52, 70, 104)); d.rectangle((0, 210, 46, SH), (46, 120, 84)); d.text((8, 211), 'Menú', (255, 255, 255), font=F9(11)); d.text((266, 211), h, (255, 255, 255), font=F9(10))
def desk(im, d):
    grad(im, (30, 110, 130), (170, 200, 170)); d.polygon([(0, 210), (0, 160), (70, 128), (150, 166), (230, 120), (300, 150), (300, 210)], (60, 110, 70)); [(d.rectangle((14, 12 + i * 44, 34, 30 + i * 44), c), d.text((8, 32 + i * 44), t, (255, 255, 255), font=F9(9))) for i, (c, t) in enumerate([((220, 200, 90), 'Mi carpeta'), ((90, 160, 220), 'Red local'), ((210, 90, 60), 'Neblina')])]; win(d, 176, 24, 290, 88, 'Tiempo'); d.text((190, 44), '00:23:10', (180, 20, 20), font=font('consolab', 20)); bar(d)
scr('s0', desk)
def chat(im, d):
    grad(im, (60, 90, 140), (90, 120, 160)); win(d, 16, 10, 206, 196, 'charla - luchito_sm', (255, 255, 255))
    for i, (w, t, c) in enumerate([('luchito', 'habla causa', (180, 30, 30)), ('yo', 'ya estoy en la cabina', (30, 60, 160)), ('luchito', 'separa 2 maquinas', (180, 30, 30)), ('yo', 'apura q se llena', (30, 60, 160)), ('luchito', '5 min llego', (180, 30, 30)), ('yo', 'jajaja ya', (30, 60, 160))]): d.text((22, 30 + i * 19), w + ':', c, font=font('tahomabd', 10)); d.text((66, 30 + i * 19), t, (20, 20, 20), font=F9(11))
    d.rectangle((22, 166, 170, 188), (250, 250, 240), (120, 120, 120)); win(d, 216, 20, 290, 170, 'Amigos', (240, 246, 250)); [(d.ellipse((222, 42 + i * 17, 230, 50 + i * 17), (60, 170, 60) if i < 4 else (150, 150, 150)), d.text((234, 39 + i * 17), s, (20, 20, 60), font=F9(10))) for i, s in enumerate(['luchito', 'kari_88', 'chino', 'percy', 'pam', 'el_zurdo', 'mayra'])]; bar(d)
scr('s1', chat)
def fps(im, d):
    grad(im, (120, 140, 160), (190, 180, 160), (0, 0, SW, 110)); grad(im, (150, 128, 94), (92, 74, 52), (0, 110, SW, SH)); d.polygon([(0, 20), (88, 66), (88, 134), (0, 176)], (150, 112, 80)); d.polygon([(300, 0), (206, 62), (206, 138), (300, 190)], (118, 92, 72)); d.rectangle((88, 66, 206, 128), (168, 140, 104)); d.rectangle((128, 80, 166, 128), (40, 34, 32)); d.polygon([(20, 60), (50, 72), (50, 112), (20, 120)], (52, 42, 38)); d.rectangle((176, 104, 204, 134), (112, 82, 46)); d.line((176, 104, 204, 134), (80, 56, 30), 2); d.line((204, 104, 176, 134), (80, 56, 30), 2)
    d.ellipse((143, 88, 151, 97), (150, 110, 84)); d.rectangle((140, 97, 154, 114), (60, 74, 54)); d.rectangle((141, 114, 146, 128), (44, 44, 48)); d.rectangle((148, 114, 153, 128), (44, 44, 48)); d.polygon([(300, 225), (196, 225), (168, 146), (178, 140), (238, 176), (300, 196)], (46, 46, 50)); d.polygon([(214, 225), (222, 188), (256, 194), (270, 225)], (168, 126, 96)); d.polygon([(166, 146), (150, 136), (160, 158)], (255, 220, 120))
    for a_ in ((150, 96, 150, 104), (150, 118, 150, 126), (135, 111, 143, 111), (157, 111, 165, 111)): d.line(a_, (90, 255, 90), 1)
    d.text((8, 204), '+ 78', (250, 200, 60), font=font('consolab', 17)); d.text((236, 204), '24 / 90', (250, 200, 60), font=font('consolab', 15)); d.text((132, 4), '1:36', (250, 200, 60), font=font('consolab', 15)); d.rectangle((6, 6, 56, 56), (30, 50, 34), (120, 200, 120)); d.line((16, 50, 16, 24, 44, 24, 44, 12), (120, 200, 120), 2)
scr('s2', fps)
def fps2(im, d):
    grad(im, (20, 26, 44), (50, 56, 76), (0, 0, SW, 100)); grad(im, (52, 54, 60), (22, 24, 28), (0, 100, SW, SH)); [d.rectangle((i * 44, 100 - h, i * 44 + 38, 104), (30, 32, 44)) for i, h in enumerate((50, 76, 40, 66, 84, 46, 60))]; [d.rectangle((i * 9 % 300, 40 + i * 7 % 50, i * 9 % 300 + 3, 44 + i * 7 % 50), (240, 200, 110)) for i in range(5, 40, 3)]
    d.rectangle((60, 40, 240, 180), (10, 14, 20), (120, 150, 120)); d.text((70, 44), 'PUNTAJE   ronda 9', (240, 210, 90), font=font('consolab', 13)); [d.text((70, 64 + i * 14), s, c, font=font('consola', 11)) for i, (s, c) in enumerate([('chino      21   8', (120, 180, 255)), ('percy      17  11', (120, 180, 255)), ('kari_88    15   9', (120, 180, 255)), ('manco       4  15', (120, 180, 255)), ('zurdo      19  10', (255, 120, 100)), ('luchito    14  12', (255, 120, 100)), ('bot_Tito    9  14', (255, 120, 100))])]
scr('s3', fps2)
def rts(im, d):
    a = full(SH, SW, (92, 118, 58)) * (.7 + .6 * fbm(SH, SW, 1.3))[..., None]; im.paste(Image.fromarray(np.clip(a, 0, 255).astype('u1'))); d.line([(0, 130), (90, 110), (170, 150), (300, 120)], (70, 120, 150), 20)
    for x, y_ in ((60, 50), (110, 40), (84, 78), (210, 64), (240, 90)): d.polygon([(x, y_ + 14), (x + 14, y_ + 6), (x + 28, y_ + 14), (x + 14, y_ + 22)], (170, 150, 118)); d.polygon([(x, y_ + 14), (x + 14, y_ - 10), (x + 28, y_ + 14), (x + 14, y_ + 22)], (170, 60, 46))
    for i in range(26): x, y_ = 130 + (i % 7) * 9, 84 + i // 7 * 9; d.rectangle((x, y_, x + 3, y_ + 6), (40, 60, 190))
    d.rectangle((0, 172, SW, SH), (84, 66, 46)); d.rectangle((4, 176, 60, 221), (40, 60, 34), (190, 160, 90)); [d.rectangle((150 + i % 6 * 23, 178 + i // 6 * 22, 170 + i % 6 * 23, 197 + i // 6 * 22), (130, 104, 70), (40, 30, 20)) for i in range(12)]; d.rectangle((0, 0, SW, 14), (84, 66, 46)); d.text((8, 0), 'Oro 1240   Papa 860   Piedra 415   62/100', (250, 230, 160), font=F9(11))
scr('s4', rts)
def web(im, d):
    win(d, 0, 0, 299, 210, 'Portal Costa Verde', (255, 255, 255)); d.rectangle((1, 14, 298, 30), (214, 210, 196)); d.rectangle((60, 17, 250, 28), (255, 255, 255), (120, 120, 120)); d.text((64, 16), 'www.portal-inventado', (40, 40, 40), font=F9(10)); d.rectangle((1, 31, 298, 56), (220, 120, 30)); d.text((10, 33), 'COSTA VERDE', (255, 255, 255), font=font('ariblk', 16)); [(d.rectangle((8, 66 + i * 46, 60, 104 + i * 46), c), [d.line((68, 70 + i * 46 + j * 9, 200 - j * 9, 70 + i * 46 + j * 9), (30, 50, 160) if j == 0 else (120, 120, 120), 3 if j == 0 else 2) for j in range(4)]) for i, c in enumerate([(120, 160, 190), (190, 140, 100), (110, 150, 100)])]; d.rectangle((214, 66, 292, 196), (250, 230, 80)); d.text((222, 90), 'RINGTONES', (200, 30, 30), font=font('tahomabd', 11)); d.text((230, 120), '¡GRATIS!', (20, 40, 160), font=font('tahomabd', 12)); bar(d)
scr('s5', web)
def doc(im, d): win(d, 0, 0, 299, 210, 'Tarea de historia - Texto', (150, 156, 166)); d.rectangle((1, 14, 298, 34), (222, 218, 204)); d.rectangle((44, 42, 256, 209), (255, 255, 255)); ctext(d, 300, 50, 'La Independencia', 'timesbd' if 0 else 'arialbd', 14, (10, 10, 10)); [d.line((58, 76 + i * 9, 240 - (i * 37 % 60 if i % 5 == 4 else 0), 76 + i * 9), (90, 90, 90), 2) for i in range(14)]; bar(d, '16:05')
scr('s6', doc)
def lock(im, d): grad(im, (16, 34, 90), (8, 14, 40)); ctext(d, SW, 40, 'TIEMPO TERMINADO', 'arialbd', 25, (255, 220, 60)); ctext(d, SW, 88, 'Acérquese al mostrador', 'arialbd', 18, (255, 255, 255)); d.rectangle((70, 130, 230, 156), (240, 240, 240)); ctext(d, SW, 170, 'CABINA LIBRE', 'arialbd', 22, (110, 230, 120))
scr('s7', lock)
# objects
im = paper(256, 96, (206, 200, 180)); d = ImageDraw.Draw(im)
for r in range(5):
    x = 8
    while x < 178: w = 11 if not (r == 4 and 50 < x < 60) else 66; d.rectangle((x, 16 + r * 15, x + w - 2, 28 + r * 15), (232, 228, 212), (120, 114, 100)); x += w + 1
[d.rectangle((196 + i * 13, 16 + r * 15, 206 + i * 13, 28 + r * 15), (232, 228, 212), (120, 114, 100)) for i in range(4) for r in range(5)]; put('kbd', aged(im, .06)); put('kbd2', Image.fromarray((np.asarray(aged(im)) * .26).astype('u1')))
for n, c in (('tower', (204, 198, 178)), ('tower2', (44, 45, 50))):
    im = paper(110, 240, c); d = ImageDraw.Draw(im); k = tuple(int(v_ * .72) for v_ in c); [d.rectangle((10, 12 + i * 32, 100, 36 + i * 32), tuple(int(v_ * .93) for v_ in c), k) for i in range(3)]; d.rectangle((30, 24, 80, 28), k); d.rectangle((20, 114, 90, 124), (40, 40, 42)); d.ellipse((42, 146, 68, 172), k, (90, 90, 90)); d.ellipse((22, 156, 28, 162), (70, 240, 90)); d.ellipse((82, 156, 88, 162), (250, 160, 40)); [d.line((18, 190 + i * 7, 92, 190 + i * 7), k, 3) for i in range(6)]; put(n, im)
im = paper(160, 160, (240, 238, 228)); d = ImageDraw.Draw(im); d.ellipse((2, 2, 158, 158), (250, 250, 244), (30, 30, 34), 6); [d.text((80 + 58 * math.sin(i * math.pi / 6) - (9 if i > 9 else 5), 80 - 58 * math.cos(i * math.pi / 6) - 10), str(i), (20, 20, 24), font=font('arialbd', 17)) for i in range(1, 13)]; d.line((80, 80, 58, 48), (10, 10, 10), 6); d.line((80, 80, 34, 100), (10, 10, 10), 3); put('clock', im)
W0 = 420; yy_, xx_ = np.mgrid[0:W0, 0:W0]; g = np.sin((xx_ + fbm(W0, W0, 1.8, 1, 1, .12) * 170) * .17) * .5 + .5; a = full(W0, W0, (150, 104, 62)) * (.80 + .16 * g + .22 * fbm(W0, W0, .9, 1, 5, .3))[..., None]; put('wood', Image.fromarray(np.clip(a, 0, 255).astype('u1')), 1.3); put('woodd', Image.fromarray(np.clip(a * (.62, .52, .46), 0, 255).astype('u1')).resize((300, 300)), 1.0)
im = Image.new('RGB', (230, 420), (24, 30, 36)); d = ImageDraw.Draw(im)
BC = [(150, 20, 16), (236, 196, 40), (60, 120, 50), (226, 110, 24), (70, 130, 190), (52, 24, 18)]
for r in range(5):
    y1 = 78 + r * 82; d.rectangle((0, y1, 230, y1 + 5), (170, 174, 176))
    for i in range(9): x = 3 + i * 25; c = BC[(i // 2 + r) % 6]; h = 66 if r % 2 else 58; d.rounded_rectangle((x, y1 - h + 18, x + 21, y1), 4, c); d.rectangle((x + 7, y1 - h, x + 14, y1 - h + 20), c); d.rectangle((x + 6, y1 - h - 4, x + 15, y1 - h + 1), (235, 235, 230)); d.rectangle((x, y1 - 30, x + 21, y1 - 14), (240, 236, 224)); d.line((x + 4, y1 - h + 20, x + 4, y1 - 2), tuple(min(255, v_ + 70) for v_ in c), 2)
put('bottles', im)
im = paper(230, 60, (24, 80, 160)); d = ImageDraw.Draw(im); ctext(d, 230, 4, '¡HELADAS!', 'ariblk', 34, (250, 250, 250)); put('fridge', im)
for i, (c, s) in enumerate([((214, 40, 30), 'PAPÍN'), ((240, 190, 30), 'CHIFLO'), ((40, 120, 60), 'YUKITA'), ((230, 110, 30), 'KANCHÍN'), ((90, 50, 130), 'UVITO'), ((40, 110, 180), 'SALTÓN')]):
    im = Image.new('RGB', (72, 96), c); d = ImageDraw.Draw(im); d.rectangle((0, 0, 72, 7), tuple(int(v_ * .7) for v_ in c)); d.rectangle((0, 89, 72, 96), tuple(int(v_ * .7) for v_ in c)); d.ellipse((14, 44, 58, 84), (244, 226, 150)); d.ellipse((24, 52, 48, 72), (226, 176, 80)); q = 24
    while font('impact', q).getlength(s) > 64: q -= 1
    ctext(d, 72, 14, s, 'impact', q, (255, 255, 255), stroke_width=1, stroke_fill=(20, 20, 20)); [d.line((x, 0, x + random.randrange(-6, 6), 96), tuple(min(255, v_ + 26) for v_ in c), 1) for x in range(6, 72, 13)]; put(f'bag{i}', im)
im = paper(200, 460, (112, 82, 58)); d = ImageDraw.Draw(im); [d.rectangle((24, a_, 176, b_), (100, 72, 50), (70, 48, 34), 4) for a_, b_ in ((24, 200), (230, 432))]; d.ellipse((172, 214, 190, 232), (190, 176, 120)); put('door', aged(im, .05))
a = full(440, 220, (72, 80, 84)) * (.75 + .5 * fbm(440, 220, 1.4))[..., None]; a = mix(a, (122, 66, 36), ss(.6, .8, fbm(440, 220, 1.2)) * .8); im = Image.fromarray(np.clip(a, 0, 255).astype('u1')); d = ImageDraw.Draw(im); [d.rectangle((14, q, 206, q + 124), outline=(46, 52, 56), width=4) for q in (14, 156, 298)]; d.rectangle((186, 210, 202, 240), (150, 146, 130)); put('mdoor', im)
im = paper(90, 120, (30, 32, 36)); d = ImageDraw.Draw(im); [d.rounded_rectangle((18 + i * 20, 40 + r * 18, 32 + i * 20, 53 + r * 18), 2, (210, 208, 196)) for i in range(3) for r in range(4)]; d.rectangle((16, 10, 74, 30), (130, 150, 120)); put('phone', im)
im = Image.new('RGB', (160, 40), (30, 32, 36)); d = ImageDraw.Draw(im); [(d.rectangle((8 + i * 18, 20, 22 + i * 18, 32), (8, 8, 10)), d.rectangle((10 + i * 18, 10, 14 + i * 18, 14), (70, 250, 90) if i % 3 else (250, 170, 40))) for i in range(8)]; put('switch', im)
for i in range(1, 15): im = Image.new('RGB', (44, 44), (244, 226, 70)); ctext(ImageDraw.Draw(im), 44, 5, str(i), 'arialbd', 28, (20, 20, 24)); put(f'n{i}', im)
SWC = dict(white=(224, 220, 208), cream=(208, 200, 178), black=(38, 38, 42), rubber=(26, 26, 28), grey=(130, 132, 134), dark=(62, 62, 66), iron=(52, 44, 40), alu=(168, 170, 172), galv=(150, 156, 160), blue=(38, 78, 150), red=(176, 40, 34), green=(40, 116, 74), yellow=(222, 178, 48), orange=(206, 98, 36), cwhite=(222, 220, 212), cblue=(40, 84, 160), cred=(172, 36, 32), cgreen=(30, 104, 72),
           curt=(178, 168, 146), curt2=(84, 92, 120), curt3=(140, 104, 84), room=(34, 31, 30), cable=(24, 24, 26), cableb=(52, 88, 160), cableg=(150, 150, 146), tank=(34, 36, 38), rust=(120, 72, 46), paper=(232, 226, 208), skin=(120, 74, 44), brass=(178, 144, 74), glassy=(120, 146, 140), candy=(214, 70, 100), wtrim=(112, 76, 46), mortar=(150, 144, 134))
for n, c in SWC.items():
    a = full(44, 44, c) * np.linspace(1.05, .80, 44)[:, None, None]; a *= (.94 + .12 * fbm(44, 44, .8))[..., None]; put('c_' + n, Image.fromarray(np.clip(a, 0, 255).astype('u1')))
A = 2048; P = 5; at = np.zeros((A, A, 3), 'u1'); J = {}; x = y = rowh = 0
for n, (a, m) in sorted(IT.items(), key=lambda k: -k[1][0].shape[0]):
    h, w = a.shape[:2]
    if x + w + 2 * P > A: x = 0; y += rowh; rowh = 0
    assert y + h + 2 * P <= A, ('atlas full', n)
    at[y:y + h + 2 * P, x:x + w + 2 * P] = np.pad(a, ((P, P), (P, P), (0, 0)), 'edge'); J[n] = [(x + P + .5) / A, 1 - (y + P + h - .5) / A, (x + P + w - .5) / A, 1 - (y + P + .5) / A, m, w / h]; x += w + 2 * P; rowh = max(rowh, h + 2 * P)
Image.fromarray(at).save(OUT + 'atlas.png'); json.dump(J, open(OUT + 'atlas.json', 'w')); print('atlas used to row', y + rowh, 'items', len(J))
