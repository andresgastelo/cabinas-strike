"""Draws every texture for open_plaza. No photo pixels. Run: python -I make_tex.py"""
import os, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(T, exist_ok=True)
random.seed(5)

def noise(n, s, amp):
    im = Image.effect_noise((n // s, n // s), amp).resize((n, n), Image.BICUBIC)
    return im

def base(n, col, grain=14, blotch=20):
    im = Image.new('RGB', (n, n), col)
    for s, a in ((2, grain), (32, blotch)):
        nz = noise(n, s, a * 3).point(lambda v: int(128 + (v - 128) * 0.22))
        d = Image.merge('RGB', (nz, nz, nz))
        im = ImageChops.add(im, d, scale=1, offset=-128)
    return im

def streaks(im, count, strength, top=0, length=260):
    n = im.width; ov = Image.new('L', (n, n), 0); d = ImageDraw.Draw(ov)
    for _ in range(count):
        x = random.randrange(n); y = top + random.randrange(40); l = random.randrange(40, length)
        d.line([(x, y), (x + random.randrange(-3, 4), y + l)], fill=random.randrange(20, strength), width=random.randrange(2, 9))
    ov = ov.filter(ImageFilter.GaussianBlur(3))
    return Image.composite(Image.new('RGB', (n, n), (52, 48, 42)), im, ov)

def save(im, name): im.convert('RGB').save(os.path.join(T, name + '.jpg'), quality=86)

# grey ribbed cladding, tile 6 m
im = base(1024, (132, 136, 140), 8, 12); d = ImageDraw.Draw(im)
for y in range(0, 1024, 51):
    d.line([(0, y), (1024, y)], fill=(92, 95, 100), width=4); d.line([(0, y + 5), (1024, y + 5)], fill=(168, 171, 175), width=3)
for x in (0, 512):
    d.line([(x, 0), (x, 1024)], fill=(80, 83, 88), width=4)
    for y in range(25, 1024, 102): d.ellipse([x + 8, y, x + 15, y + 7], fill=(90, 92, 96))
save(streaks(im, 45, 70), 'clad')
# painted concrete plaster for back and sides, tile 8 m
im = base(1024, (176, 172, 162), 16, 26); d = ImageDraw.Draw(im)
for x in range(0, 1024, 256): d.line([(x, 0), (x, 1024)], fill=(132, 128, 118), width=3)
for y in (0, 384, 768): d.line([(0, y), (1024, y)], fill=(132, 128, 118), width=3)
for _ in range(14):
    x, y = random.randrange(1024), random.randrange(1024); p = [(x, y)]
    for i in range(12): x += random.randrange(-9, 10); y += random.randrange(2, 16); p.append((x, y))
    d.line(p, fill=(125, 120, 110), width=1)
save(streaks(im, 110, 110, 0, 420), 'plaster')
# dark soffit panels, tile 4 m
im = base(512, (46, 48, 52), 6, 8); d = ImageDraw.Draw(im)
for v in range(0, 512, 128): d.line([(v, 0), (v, 512)], fill=(24, 25, 28), width=4); d.line([(0, v), (512, v)], fill=(70, 72, 76), width=2)
save(im, 'soffit')
# roof membrane, tile 10 m
im = base(1024, (128, 129, 127), 18, 30); d = ImageDraw.Draw(im)
for v in range(0, 1024, 102): d.line([(v, 0), (v, 1024)], fill=(104, 105, 103), width=4)
for _ in range(60):
    x, y, r = random.randrange(1024), random.randrange(1024), random.randrange(8, 50)
    d.ellipse([x, y, x + r, y + r * 0.6], fill=(random.randrange(95, 140),) * 3)
save(im.filter(ImageFilter.GaussianBlur(1)), 'roof')
# roller shutter, tile 3 m
im = base(512, (112, 118, 122), 10, 16); d = ImageDraw.Draw(im)
for y in range(0, 512, 18):
    d.line([(0, y), (512, y)], fill=(60, 64, 68), width=4); d.line([(0, y + 6), (512, y + 6)], fill=(150, 155, 160), width=3)
save(streaks(im, 30, 120), 'shutter')
# roof unit casing with louvres, tile 1.5 m
im = base(512, (182, 184, 180), 9, 18); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 511, 511], outline=(105, 108, 108), width=12)
for y in range(80, 440, 30): d.rectangle([60, y, 450, y + 14], fill=(72, 76, 78))
save(streaks(im, 25, 100), 'unit')
# forecourt / gallery floor tiles, tile 4 m
im = base(512, (170, 164, 152), 10, 14); d = ImageDraw.Draw(im)
for v in range(0, 512, 64): d.line([(v, 0), (v, 512)], fill=(122, 118, 108), width=2); d.line([(0, v), (512, v)], fill=(122, 118, 108), width=2)
save(im, 'floor')
# plinth and kerb concrete, tile 3 m
im = base(512, (138, 134, 126), 22, 34)
save(streaks(im, 50, 130, 0, 200), 'conc')
# interior gallery backdrop, 16 m wide x 8 m high, one picture (not tiled)
W, H = 2048, 1024
im = Image.new('RGB', (W, H), (226, 226, 218)); d = ImageDraw.Draw(im)
vx, vy = 1024, 620
d.polygon([(0, H), (W, H), (vx + 130, vy + 60), (vx - 130, vy + 60)], fill=(188, 180, 166))
for x in range(-1024, W + 1024, 180): d.line([(x, H), (vx, vy)], fill=(150, 142, 130), width=3)
for y in (700, 740, 800, 890, 1000): d.line([(0, y), (W, y)], fill=(160, 152, 140), width=2)
d.polygon([(0, 0), (W, 0), (vx + 130, vy - 120), (vx - 130, vy - 120)], fill=(240, 241, 238))
for k in range(1, 9):
    f = 0.88 ** (k * 2); y = int((vy - 120) * (1 - f)); hw = int(130 + (1024 - 130) * f)
    d.rectangle([vx - hw * 0.7, y, vx + hw * 0.7, y + max(3, int(26 * f))], fill=(255, 255, 250))
for side in (-1, 1):
    x = vx + side * 1024
    for k in range(9):
        f0, f1 = 0.8 ** k, 0.8 ** (k + 1)
        a, b = int(vx + side * (130 + 894 * f0)), int(vx + side * (130 + 894 * f1))
        top = lambda f: int(vy - 120 - 200 * f); bot = lambda f: int(vy + 60 + 340 * f)
        col = [(158, 34, 30), (70, 140, 60), (205, 205, 200), (60, 70, 120), (215, 170, 40)][k % 5]
        d.polygon([(a, top(f0)), (b, top(f1)), (b, bot(f1)), (a, bot(f0))], fill=(52, 46, 40))
        d.polygon([(a, top(f0) - int(90 * f0)), (b, top(f1) - int(90 * f1)), (b, top(f1)), (a, top(f0))], fill=col)
        for r in range(1, 5):
            for j in range(9):
                t = (j + random.random() * .5) / 9; xx = a + (b - a) * t; ff = f0 + (f1 - f0) * t
                yy = top(ff) + (bot(ff) - top(ff)) * r / 5
                d.rectangle([xx - 8 * ff, yy - 40 * ff, xx + 8 * ff, yy], fill=tuple(random.randrange(50, 235) for _ in range(3)))
for x in range(150, W, 260):
    w = random.randrange(80, 150); y = random.randrange(700, 760)
    d.rectangle([x, y, x + w, y + 70], fill=(34, 128, 62)); d.rectangle([x, y - 12, x + w, y], fill=(40, 42, 44))
    d.line([(x + w // 2, y - 12), (x + w // 2, y - 80)], fill=(60, 60, 60), width=5); d.rectangle([x + w // 2 - 22, y - 105, x + w // 2 + 22, y - 78], fill=(34, 128, 62))
save(im.filter(ImageFilter.GaussianBlur(1.2)), 'gallery')
print('textures ok')
