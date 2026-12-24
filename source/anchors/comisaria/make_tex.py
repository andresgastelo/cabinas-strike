# Own textures for the comisaria anchor (PIL only, no external images).
import os, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
random.seed(5)
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(D, exist_ok=True)
S = 1024
def noise(s, cell, lo=0, hi=255):
    n = max(2, s // cell)
    im = Image.new('L', (n, n)); im.putdata([random.randint(lo, hi) for _ in range(n * n)])
    # tile-safe upsample
    big = Image.new('L', (n * 3, n * 3)); [big.paste(im, (i * n, j * n)) for i in range(3) for j in range(3)]
    return big.resize((s * 3, s * 3), Image.BICUBIC).crop((s, s, 2 * s, 2 * s))
def wall(name, rgb, dirt=.55):
    base = Image.new('RGB', (S, S), rgb)
    for cell, amp in ((220, .10), (60, .07), (6, .05)):
        n = noise(S, cell)
        base = Image.composite(Image.new('RGB', (S, S), tuple(int(c * (1 - amp)) for c in rgb)), base, n)
    blot = noise(S, 130).point(lambda v: int(max(0, v - 140) * 1.6 * dirt))
    base = Image.composite(Image.new('RGB', (S, S), (105, 98, 84)), base, blot)
    st = Image.new('L', (S, S), 0); d = ImageDraw.Draw(st)
    for _ in range(90):
        x, y, l = random.randrange(S), random.randrange(S), random.randrange(40, 260)
        d.line([(x, y), (x, y + l)], fill=random.randrange(15, 55), width=random.randrange(1, 6))
    st = st.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: int(v * dirt))
    base = Image.composite(Image.new('RGB', (S, S), (95, 92, 82)), base, st)
    base.save(f'{D}/{name}.jpg', quality=90)
wall('w_green', (172, 192, 160), .45); wall('w_white', (214, 214, 206), .55); wall('w_beige', (206, 196, 170), 1.0)
wall('w_yellow', (208, 180, 112), .6); wall('w_tan', (170, 134, 88), .6); wall('w_apt', (200, 192, 176), .7)
# dark green veined stone
m = Image.new('RGB', (S, S), (50, 84, 70))
m = Image.composite(Image.new('RGB', (S, S), (24, 52, 44)), m, noise(S, 90))
m = Image.composite(Image.new('RGB', (S, S), (82, 112, 96)), m, noise(S, 24).point(lambda v: max(0, v - 130) * 2))
d = ImageDraw.Draw(m)
for _ in range(420):
    x, y = random.randrange(S), random.randrange(S); p = [(x, y)]
    for k in range(6): x += random.randrange(-18, 34); y += random.randrange(-24, 26); p.append((x, y))
    d.line(p, fill=random.choice(((112, 142, 126), (140, 162, 150), (18, 38, 30))), width=random.choice((1, 2, 3)))
for x in range(0, S, 256): d.line([(x, 0), (x, S)], fill=(20, 30, 26), width=3)
m.filter(ImageFilter.GaussianBlur(.8)).save(f'{D}/marble.jpg', quality=90)
# grime streak decal (hangs from top edge)
a = Image.new('L', (512, 256), 0); d = ImageDraw.Draw(a)
for _ in range(150):
    x, l = random.randrange(512), int(random.random() ** 2 * 240) + 10
    d.line([(x, 0), (x + random.randrange(-4, 5), l)], fill=random.randrange(30, 120), width=random.randrange(1, 9))
a = a.filter(ImageFilter.GaussianBlur(3))
fade = Image.linear_gradient('L').resize((512, 256)).point(lambda v: 255 - v)
a = ImageChops.multiply(a, fade)
Image.merge('RGBA', [Image.new('L', (512, 256), c) for c in (70, 62, 48)] + [a]).save(f'{D}/streak.png')
# ball net: thin diamond mesh, tileable (1 tile = 1.2 m, 6 cells)
k = 4; a = Image.new('L', (512 * k, 512 * k), 0); d = ImageDraw.Draw(a); W = 512 * k; st = W // 6
for i in range(-6, 13):
    d.line([(i * st, 0), (i * st + W, W)], fill=255, width=17); d.line([(i * st, W), (i * st + W, 0)], fill=255, width=17)
a = a.resize((512, 512), Image.LANCZOS)
Image.merge('RGBA', [Image.new('L', (512, 512), c) for c in (60, 62, 66)] + [a]).save(f'{D}/net.png')
# small street advert on the corner pole (original artwork, generic)
p = Image.new('RGB', (256, 400), (172, 36, 40)); d = ImageDraw.Draw(p)
d.rectangle([20, 20, 236, 120], fill=(225, 225, 220)); d.ellipse([60, 160, 196, 296], fill=(40, 90, 170)); d.ellipse([100, 200, 156, 256], fill=(230, 232, 235))
for y in (40, 70, 96, 320, 350): d.rectangle([40, y, random.randrange(150, 215), y + 12], fill=(40, 40, 45) if y < 200 else (235, 225, 220))
p.save(f'{D}/advert.jpg', quality=90)
a = Image.new('RGB', (S, S), (104, 102, 98))
for cell, c, t in ((200, (84, 82, 78), 0), (40, (122, 118, 110), 90), (4, (60, 60, 60), 110), (3, (160, 156, 148), 165)):
    a = Image.composite(Image.new('RGB', (S, S), c), a, noise(S, cell).point(lambda v: int(max(0, v - t) * 1.4) if t else v))
a.save(f'{D}/asph.jpg', quality=90)
print('textures ok')
