# Self-made textures for anchor estacio_117 (no Google imagery used). Run: python make_tex.py
import os, random, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(7); random.seed(7); N = 1024

def noise(cell, sx=1, sy=1):
    w, h = max(2, int(N / cell / sx)), max(2, int(N / cell / sy))
    a = Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8))
    big = Image.new('L', (w * 3, h * 3))
    for i in range(3):
        for j in range(3): big.paste(a, (i * w, j * h))
    big = big.resize((N * 3, N * 3), Image.BICUBIC).crop((N, N, 2 * N, 2 * N))
    return np.asarray(big, np.float32) / 255 - .5
def save(n, a): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{O}/{n}.jpg', quality=90)
def normal(n, height, k):
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * k; gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * k
    v = np.dstack([-gx, gy, np.ones_like(gx)]); v /= np.linalg.norm(v, axis=2, keepdims=True); save(n, (v * .5 + .5) * 255)

def stucco(n, rgb, dirt=1.0):
    a = np.ones((N, N, 3), np.float32) * np.array(rgb, np.float32)
    a *= (1 + .10 * noise(256) + .07 * noise(64) + .09 * noise(4))[..., None]
    drip = np.clip(noise(12, 1, 22) + noise(90) * .8 - .15, 0, 1)          # vertical water streaks
    a *= (1 - .42 * dirt * drip)[..., None]
    patch = np.clip(noise(150) - .18, 0, 1); a = a * (1 - patch[..., None] * dirt * .5) + np.array((120, 108, 94)) * patch[..., None] * dirt * .5
    save(n, a)
for n, c, d in (('pink', (222, 148, 132), 1), ('pinkl', (232, 170, 154), .8), ('blue', (160, 192, 218), 1), ('beige', (190, 180, 150), 1.1), ('band', (196, 122, 82), .8),
                ('white', (214, 210, 200), 1), ('cream', (222, 199, 148), 1), ('orange', (193, 110, 62), 1), ('conc', (146, 141, 130), 1.4), ('grime', (105, 98, 86), 1.6)): stucco(n, c, d)

def brick(n, base, mortar):
    ch, bl = N // 20, N // 8                                   # 2 m tile: 0.10 m courses, 0.25 m bricks
    a = np.ones((N, N, 3), np.float32) * np.array(mortar, np.float32); hgt = np.zeros((N, N), np.float32)
    for r in range(20):
        y = r * ch; off = (bl // 2) * (r % 2)
        for i in range(8):
            x = i * bl + off; col = np.array(base, np.float32) * random.uniform(.86, 1.11)
            if random.random() < .12: col = col * np.array((.75, .68, .7))
            xs = np.arange(x + 4, x + bl - 3) % N
            a[y + 4:y + ch - 3, xs] = col; hgt[y + 4:y + ch - 3, xs] = 1
    a *= (1 + .16 * noise(5) + .14 * noise(120))[..., None]; a *= (1 - .3 * np.clip(noise(14, 1, 20) - .05, 0, 1))[..., None]
    save(n, a); normal(n + '_n', np.asarray(Image.fromarray((hgt * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32) / 255 + noise(5) * .15, 3)
brick('brick', (172, 92, 64), (172, 160, 142)); brick('brick2', (204, 110, 62), (188, 160, 132))

def planks(n, rgb, pw=.11):                                                 # 1 m tile, vertical boards
    a = np.ones((N, N, 3), np.float32) * np.array(rgb, np.float32); hgt = np.ones((N, N), np.float32)
    k = round(1 / pw); w = N / k
    for i in range(k):
        x0, x1 = int(i * w), int((i + 1) * w); a[:, x0:x1] *= random.uniform(.85, 1.12); a[:, x0:x0 + 5] *= .35; hgt[:, x0:x0 + 5] = 0
    a *= (1 + .35 * noise(6, 1, 30) + .15 * noise(200) + .06 * noise(3))[..., None]
    save(n, a); normal(n + '_n', hgt, 2.5)
planks('garage', (84, 40, 28)); planks('woodor', (172, 96, 46)); planks('wooddoor', (190, 130, 66), .25); planks('woodred', (128, 46, 26), .2); planks('woodbr', (118, 70, 40), .2)

def stone(n, cols, rows, joint, ch_rng):
    a = Image.new('RGB', (N, N), joint); d = ImageDraw.Draw(a); hg = Image.new('L', (N, N), 0); dh = ImageDraw.Draw(hg); y = 0
    while y < N:
        h = random.randint(*ch_rng); h = N - y if N - y - h < ch_rng[0] else h; x = -random.randint(0, 120)
        while x < N:
            w = random.randint(*rows); c = tuple(int(v * random.uniform(.85, 1.12)) for v in random.choice(cols))
            for off in (0, N): d.rectangle([x + off + 3, y + 3, x + off + w - 3, y + h - 3], fill=c); dh.rectangle([x + off + 3, y + 3, x + off + w - 3, y + h - 3], fill=255)
            x += w
        y += h
    arr = np.asarray(a, np.float32) * (1 + .22 * noise(24) + .15 * noise(5))[..., None]; save(n, arr)
    normal(n + '_n', np.asarray(hg.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255 + noise(20) * .5, 3)
stone('stone', [(146, 130, 110), (124, 108, 94), (162, 148, 126), (116, 112, 104), (142, 114, 94)], (110, 260), (190, 178, 156), (90, 170))

m = np.ones((N, N, 3), np.float32) * np.array((150, 68, 52), np.float32)     # polished reddish stone cladding
m *= (1 + .45 * noise(7) + .35 * noise(26) + .2 * noise(140))[..., None]
for v in range(0, N, 341): m[v:v + 4] *= .5; m[:, v:v + 4] *= .6
save('marble', m)
t = np.ones((N, N, 3), np.float32) * np.array((164, 92, 62), np.float32); t *= (1 + .4 * noise(90) + .3 * noise(18) + .2 * noise(4))[..., None]
lich = np.clip(noise(40) + noise(10) - .22, 0, 1)[..., None]; t = t * (1 - lich) + np.array((92, 84, 72)) * lich; save('tile', t)
s = np.ones((N, N, 3), np.float32) * np.array((158, 152, 140), np.float32)    # 3 m sidewalk tile
s *= (1 + .14 * noise(200) + .1 * noise(40) + .14 * noise(3))[..., None]; s *= (1 - .45 * np.clip(noise(130) + noise(30) * .6 - .2, 0, 1))[..., None]
for v in range(0, N, N // 3): s[v:v + 5] *= .55
for v in range(0, N, N // 2): s[:, v:v + 5] *= .55
save('sidewalk', s)
r = np.ones((N, N, 3), np.float32) * np.array((96, 94, 90), np.float32); r *= (1 + .22 * noise(160) + .12 * noise(30) + .3 * noise(3))[..., None]; save('road', r)

def font(sz): 
    try: return ImageFont.truetype('arialbd.ttf', sz)
    except Exception: return ImageFont.load_default()
im = Image.new('RGB', (256, 128), (226, 224, 214)); d = ImageDraw.Draw(im); d.rectangle([4, 4, 251, 123], outline=(40, 40, 40), width=4); d.text((128, 66), '117', font=font(86), fill=(25, 25, 25), anchor='mm'); im.save(f'{O}/plate117.jpg')
im = Image.new('RGB', (200, 300), (225, 222, 212)); d = ImageDraw.Draw(im); d.ellipse([20, 20, 180, 180], outline=(176, 30, 24), width=18); d.text((100, 100), 'E', font=font(100), fill=(20, 20, 20), anchor='mm'); d.line([45, 45, 155, 155], fill=(176, 30, 24), width=16)
d.text((100, 220), 'NO ESTACIONAR', font=font(20), fill=(20, 20, 20), anchor='mm'); d.text((100, 255), 'GARAJE', font=font(30), fill=(176, 30, 24), anchor='mm'); im.save(f'{O}/noparking.jpg')
print('textures ok', len(os.listdir(O)))
