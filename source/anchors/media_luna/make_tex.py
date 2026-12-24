# Self-made textures for the media_luna anchor. python make_tex.py -> ./tex
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(5); S = 1024
def noise(c, s=S): return np.asarray(Image.fromarray((rng.random((c, c)) * 255).astype(np.uint8)).resize((s, s), Image.BICUBIC), np.float32) / 255 - .5
def col(c, *n):
    a = np.ones((S, S, 3), np.float32) * np.array(c, np.float32); k = 1
    for cells, amp in n: k = k + amp * noise(cells)
    return a * np.asarray(k)[..., None]
def save(n, a): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{O}/{n}.jpg', quality=88)
def pavers(base, nx, ny, var, joint):
    a = col(base, (7, .16), (31, .10), (300, .12)); w, h = S / nx, S / ny
    for j in range(ny):
        off = (j % 2) * w / 2
        for i in range(nx + 1):
            x0, x1 = int(max(0, i * w - off)), int(min(S, (i + 1) * w - off))
            a[int(j * h):int((j + 1) * h), x0:x1] *= 1 + rng.uniform(-var, var)
            if x0 < S: a[int(j * h):int((j + 1) * h), x0:x0 + 3] *= joint
        a[int(j * h):int(j * h) + 3] *= joint
    st = Image.new('L', (S, S), 0); d = ImageDraw.Draw(st)
    for _ in range(90):
        x, y, r = rng.integers(0, S), rng.integers(0, S), rng.integers(3, 26); d.ellipse([x, y, x + r, y + r * rng.uniform(.5, 1)], fill=int(rng.integers(30, 110)))
    return a * (1 - .3 * np.asarray(st.filter(ImageFilter.GaussianBlur(4)), np.float32)[..., None] / 255)
save('paver', pavers((168, 160, 147), 10, 20, .09, .72))      # 4 m tile
save('brick', pavers((158, 92, 68), 16, 32, .14, .68))        # 3.2 m tile
g = col((88, 104, 48), (6, .35), (24, .3), (128, .35), (512, .5))
worn = np.clip((noise(5) + .6 * noise(17) + .3 * noise(70) - .16) * 4, 0, 1)[..., None]
g = g * (1 - worn) + col((150, 126, 88), (60, .25), (400, .35)) * worn
save('grass', g)                                               # 12 m tile
save('soil', col((86, 66, 46), (20, .4), (200, .7)))
save('conc', col((178, 172, 160), (8, .18), (40, .12), (400, .14)))
s = col((214, 190, 142), (6, .14), (30, .08), (300, .08)); s[int(S * .82):] *= np.linspace(1, .74, S - int(S * .82))[:, None, None]; save('stucco', s)
r = col((156, 66, 46), (20, .25), (200, .2))
for j in range(10):
    y = j * S // 10; r[y:y + 14] *= .55
    for i in range(14): x = i * S // 14; r[y:y + S // 10, x:x + 12] *= .7; r[y:y + S // 10, x + 30:x + 44] *= 1.18
save('roof', r)
w = col((132, 84, 46), (4, .1))
w *= (1 + .35 * (np.asarray(Image.fromarray((rng.random((256, 8)) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255 - .5))[..., None]
save('wood', w)
im = Image.new('RGB', (1024, 192), (38, 74, 54)); d = ImageDraw.Draw(im); d.rectangle([12, 12, 1011, 179], outline=(228, 222, 200), width=6)
def font(n):
    for f in ('arialbd.ttf', 'arial.ttf'):
        try: return ImageFont.truetype('C:/Windows/Fonts/' + f, n)
        except Exception: pass
    return ImageFont.load_default()
d.text((512, 96), 'PARQUE MEDIA LUNA', font=font(80), fill=(240, 235, 215), anchor='mm')
a = np.asarray(im, np.float32) * (1 + .1 * noise(40, 1024)[:192, :, None]); save('sign', a)
# palm frond, alpha cut-out: stem along the middle, leaflets slanting toward the tip
W, H = 512, 256; p = Image.new('RGBA', (W, H), (74, 104, 42, 0)); d = ImageDraw.Draw(p)
for i in range(34):
    x = 14 + i * 13.5; L = 120 * (1 - (i / 36) ** 2) * min(1, .45 + i / 10)
    for sg in (-1, 1):
        c = (int(rng.integers(62, 100)), int(rng.integers(98, 135)), int(rng.integers(30, 52)), 255)
        d.polygon([(x, 128), (x + 14, 128), (x + 60 + rng.uniform(-6, 6), 128 + sg * L)], fill=c)
d.line([(0, 128), (W - 20, 128)], fill=(146, 140, 66, 255), width=7); p.save(f'{O}/frond.png')
