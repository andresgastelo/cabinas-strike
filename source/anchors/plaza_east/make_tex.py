"""Self-drawn tiling textures for plaza_east (no photo pixels)."""
import os, random
from PIL import Image, ImageDraw, ImageFilter
random.seed(5); D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(D, exist_ok=True)
def base(c, amp=8, S=1024):
    n = Image.effect_noise((S, S), 40).point(lambda v: 128 + (v - 128) // 2)
    b = Image.effect_noise((64, 64), 60).resize((S, S), 3)
    ch = [Image.eval(Image.blend(n, b, .5), lambda v, k=k: max(0, min(255, int(k + (v - 128) * amp / 16)))) for k in c]
    return Image.merge('RGB', ch)
def stains(im, n, a=40):
    S = im.width; L = Image.new('L', (S, S), 0); d = ImageDraw.Draw(L)
    for _ in range(n):
        x, y = random.randrange(S), random.randrange(S); w = random.randint(3, 14); h = random.randint(40, 300)
        d.ellipse([x, y, x + w, y + h], fill=random.randint(a // 2, a))
    return Image.composite(Image.new('RGB', (S, S), (70, 62, 52)), im, L.filter(ImageFilter.GaussianBlur(9)))
def save(im, n): im.save(f'{D}/{n}.jpg', quality=87)
def joints(im, nx, ny, col, w=4):
    d = ImageDraw.Draw(im); S = im.width
    for i in range(nx): d.line([i * S // nx, 0, i * S // nx, S], fill=col, width=w)
    for i in range(ny): d.line([0, i * S // ny, S, i * S // ny], fill=col, width=w)
    return im
save(stains(base((226, 128, 40), 3), 30, 22), 'orange')
save(joints(stains(base((214, 215, 210), 3), 40, 35), 3, 5, (150, 152, 150)), 'panel')          # 6 x 6 m
save(stains(base((150, 146, 138), 7), 60, 55), 'conc')
p = base((160, 140, 124), 10); joints(p, 8, 8, (105, 95, 88), 3); save(stains(p, 25, 30), 'paving')     # 3.2 m
g = base((74, 108, 40), 40); d = ImageDraw.Draw(g)
for _ in range(9000):
    x, y = random.randrange(1024), random.randrange(1024); d.line([x, y, x + random.randint(-4, 4), y - random.randint(4, 12)], fill=random.choice([(98, 134, 50), (58, 88, 30), (118, 130, 62)]), width=2)
save(g, 'grass')
t = base((150, 155, 158), 8); d = ImageDraw.Draw(t)
for x in range(0, 1024, 64): d.rectangle([x, 0, x + 20, 1023], fill=(120, 126, 130)); d.line([x + 22, 0, x + 22, 1023], fill=(188, 192, 194), width=4)
save(stains(joints(t, 1, 3, (90, 94, 98), 5), 40, 60), 'metal')
k = base((48, 40, 38), 10); save(joints(k, 8, 4, (22, 18, 18), 4), 'dark')
r = base((128, 62, 52), 12); d = ImageDraw.Draw(r)
for x in range(0, 1024, 40): d.rectangle([x, 0, x + 12, 1023], fill=(92, 44, 38)); d.line([x + 14, 0, x + 14, 1023], fill=(166, 92, 76), width=3)
save(stains(r, 30), 'ribroof')
# shop interior: shelves of goods, warm and dim
s = Image.new('RGB', (1024, 512), (70, 64, 58)); d = ImageDraw.Draw(s)
for x in range(60, 1024, 220): d.rectangle([x, 8, x + 110, 22], fill=(255, 244, 214))
for bay in range(0, 1024, 256):
    d.rectangle([bay + 14, 90, bay + 240, 470], fill=(52, 46, 42))
    for y in range(160, 471, 62):
        x = bay + 20
        while x < bay + 225:
            w = random.randint(9, 24); d.rectangle([x, y - random.randint(22, 48), x + w, y], fill=random.choice([(150, 50, 40), (190, 150, 60), (50, 90, 130), (190, 185, 170), (60, 110, 70), (120, 80, 110)])); x += w + 3
        d.rectangle([bay + 14, y, bay + 240, y + 6], fill=(170, 160, 145))
d.rectangle([0, 470, 1023, 511], fill=(110, 100, 90)); s = Image.blend(s, Image.new('RGB', s.size, (48, 44, 40)), .3); save(s, 'shop')
