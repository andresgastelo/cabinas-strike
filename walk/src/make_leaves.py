"""Leaf cluster cards (ficus and molle) and small wall posters, all drawn here.   python make_leaves.py TEX_DIR"""
import random, math, sys
from PIL import Image, ImageDraw, ImageFilter
D = sys.argv[1]; random.seed(4); S = 1024
im = Image.new('RGBA', (S * 2, S), (44, 60, 24, 0))
for card, (n, ln, wd) in enumerate(((210, 92, 40), (420, 74, 15))):
    c = Image.new('RGBA', (S, S), (44, 60, 24, 0)); d = ImageDraw.Draw(c)
    for k in range(9):
        a = random.uniform(0, 6.28); d.line((S / 2, S / 2, S / 2 + math.cos(a) * 400, S / 2 + math.sin(a) * 400), fill=(62, 48, 34, 255), width=7)
    for k in range(n):
        a = random.uniform(0, 6.28); r = (random.random() ** .6) * 415; x, y = S / 2 + r * math.cos(a), S / 2 + r * math.sin(a); t = a + random.uniform(-1.1, 1.1); l = ln * random.uniform(.7, 1.15); w = wd * random.uniform(.8, 1.1)
        v = .55 + .65 * k / n; g = random.choice(((58, 82, 30), (70, 92, 36), (48, 72, 28), (88, 100, 44))); col = tuple(int(q * v) for q in g) + (255,)
        P = [(x + math.cos(t) * l * s + math.cos(t + 1.57) * w / 2 * math.sin(math.pi * (s + .5)) * e, y + math.sin(t) * l * s + math.sin(t + 1.57) * w / 2 * math.sin(math.pi * (s + .5)) * e) for e, ss in ((1, range(-5, 6)), (-1, range(5, -6, -1))) for s in (q / 10 for q in ss)]
        d.polygon(P, fill=col); d.line((x - math.cos(t) * l / 2, y - math.sin(t) * l / 2, x + math.cos(t) * l / 2, y + math.sin(t) * l / 2), fill=tuple(min(255, int(q * 1.3)) for q in col[:3]) + (255,), width=2)
    im.paste(c, (S * card, 0))
im.save(D + '/leaves.png')
