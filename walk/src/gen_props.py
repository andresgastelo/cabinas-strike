"""Places street props along the streets of walk/zone.json (run after gen_zone.py).   python gen_props.py REPO_GLB"""
import json, math, random, sys
F = sys.argv[1] + '/walk/zone.json'; Z = json.load(open(F, encoding='utf-8')); random.seed(21); R = Z['roads']; out = []; names = []
SIZE = dict(KIOSK=1.3, BUS_STOP=2.4, HELADERO_CART=1.2, EMOLIENTE_CART=1.1, SECURITY_BOOTH=1.3, TRASH_BAGS=.8, CRATES=.8, BENCH=1, PLANTER=.8, CONES=.8)
def seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; q = dx * dx + dy * dy or 1; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / q)); return math.dist(p, (a[0] + t * dx, a[1] + t * dy))
for r in R: xs, ys = zip(*r['pts']); r['bb'] = (min(xs), min(ys), max(xs), max(ys))
def rd(p, r):                                     # distance to a street; far ones are only bounded, which is all the callers need
    b = r['bb']; d = math.hypot(max(b[0] - p[0], 0, p[0] - b[2]), max(b[1] - p[1], 0, p[1] - b[3]))
    return d if d > 30 else min(seg(p, a, b) for a, b in zip(r['pts'], r['pts'][1:]))
class Grid(dict):                                 # points by 12 m squares
    def put(s, p, v): s.setdefault((int(p[0] // 12), int(p[1] // 12)), []).append(v)
    def around(s, p): i, j = int(p[0] // 12), int(p[1] // 12); return [v for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1) for v in s.get((a, b), ())]
near = Grid(); busy = Grid(); [near.put(p, p[:2]) for p in Z['poles'] + Z['trees']]; heroes = list(Z['stops'].values()); C = Z['cabina']; busy.put(C, ((C[0], C[1]), 4.2))      # keep the cabina door clear
def free(p, k, hero=19):
    s = SIZE.get(k, .5)
    return all(math.dist(p, q) > s + .5 for q in near.around(p)) and all(math.dist(p, q[0]) > s + q[1] + .6 for q in busy.around(p)) and all(math.dist(p, h) > hero for h in heroes) and all(rd(p, r) > r['w'] / 2 + min(s, .75) * .9 for r in R)
def add(k, p, a, h=0.0): out.append(('PROP_' + k, round(p[0], 2), round(p[1], 2), round(a, 3), h)); busy.put(p, (p, SIZE.get(k, .5)))
def line(r):
    P = r['pts']; L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + math.dist(a, b))
    def at(s):
        i = max(i for i in range(len(P) - 1) if L[i] <= s or i == 0); t = (s - L[i]) / (L[i + 1] - L[i] or 1); a, b = P[i], P[i + 1]; l = math.dist(a, b) or 1
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
    return L[-1], at
AVE = ('Avenida La Paz', 'Avenida Costanera', 'Prolongación Lima', 'Avenida Lima')
# corner signs first: they matter most
seen = []
for r in R:
    if r['cls'] == 'service' or not r['name']: continue
    n, at = line(r); hits = []
    for q in R:                                  # crossings with other named streets, also in the middle of a way
        if not q['name'] or q['name'] == r['name'] or q['cls'] == 'service' or q['bb'][0] > r['bb'][2] + 3 or q['bb'][2] < r['bb'][0] - 3 or q['bb'][1] > r['bb'][3] + 3 or q['bb'][3] < r['bb'][1] - 3: continue
        d, s0 = min((rd(at(k * 2)[0], q), k * 2) for k in range(int(n / 2) + 1))
        if d < 2.5: hits.append((s0, q))
    for s0, q in hits:
        for d in (1, -1):
            back = q['w'] / 2 + 2.6; s1 = s0 - d * back
            if not 3 < s1 < n - 3: continue
            p, t = at(s1); t = (t[0] * d, t[1] * d)
            if any(math.dist(p, z) < 7 for z in seen): continue
            seen.append(p); o = r['w'] / 2 + .55; rt = (t[1], -t[0]); a = (p[0] + rt[0] * o, p[1] + rt[1] * o); b = (p[0] - rt[0] * o, p[1] - rt[1] * o)
            if q['w'] >= r['w'] and r['name'] not in AVE and free(a, 'STOP_SIGN', 12): add('STOP_SIGN', a, math.atan2(-t[0], t[1]))
            if free(b, 'STREET_SIGN', 12): th = math.atan2(-t[1], -t[0]); add('STREET_SIGN', b, th); names.append((round(b[0], 2), round(b[1], 2), round(th, 3), r['name']))
for r in R:
    if r['cls'] == 'service': continue
    n, at = line(r); ave = r['name'] in AVE or r['cls'] in ('primary', 'secondary', 'tertiary'); o = r['w'] / 2
    for side in (1, -1):
        s = random.uniform(9, 20)
        while s < n - 8:
            c, t = at(s); nx, ny = -t[1] * side, t[0] * side; road = math.atan2(-nx, ny)          # front towards the road
            k = random.choices(('BUS_STOP', 'KIOSK', 'EMOLIENTE_CART', 'HELADERO_CART', 'TRASH_BIN', 'PLANTER', 'CRATES', 'BENCH'), (2, 3, 2, .5, 4, 2, 2, 2))[0] if ave else random.choices(('TRASH_BIN', 'TRASH_BAGS', 'PLANTER', 'PLASTIC_CHAIR', 'SECURITY_BOOTH', 'CONES', 'HELADERO_CART'), (5, 4, 4, 3, .7, 1, .1))[0]
            off = dict(BUS_STOP=.95, KIOSK=.8, EMOLIENTE_CART=.7, HELADERO_CART=.95, SECURITY_BOOTH=1.0, PLASTIC_CHAIR=1.7, TRASH_BAGS=.55, CONES=.5, CRATES=1.55).get(k, .5); p = (c[0] + nx * (o + off), c[1] + ny * (o + off))
            face = road if k in ('BUS_STOP', 'SECURITY_BOOTH', 'PLASTIC_CHAIR', 'CRATES') else road + math.pi
            if k == 'HELADERO_CART': face = road + math.pi / 2
            if free(p, k): add(k, p, face + random.uniform(-.06, .06) if k not in ('BUS_STOP', 'KIOSK', 'BENCH') else face)
            s += random.uniform(14, 26) if ave else random.uniform(17, 38)
    if r['cls'] == 'residential' and 70 < n:
        c, t = at(n * .5)
        if all(rd(c, q) > q['w'] / 2 + 5 for q in R if q is not r and q['name'] != r['name']): add('SPEED_BUMP', c, math.atan2(t[0], -t[1]), -.12)
    for s in range(20, int(n) - 10, 55): c, t = at(s); add('MANHOLE', (c[0] - t[1] * 1.6, c[1] + t[0] * 1.6), 0, -.119)
for i in range(3, len(Z['edge']) - 3):      # malecon: benches looking at the sea, a heladero now and then
    x, y = Z['edge'][i]
    if i % 5 == 0 and free((x + 8, y + 9), 'HELADERO_CART'): add('HELADERO_CART', (x + 8, y + 9), 2.6)
    e2 = Z['edge'][i + 1]; sl = (e2[1] - y) / 30
    for dx in (0, 15):
        if free((x + dx, y + 5.5 + dx * sl), 'BENCH'): add('BENCH', (x + dx, y + 5.5 + dx * sl), math.atan(sl))
[r.pop('bb') for r in R]; Z['props'] = out; Z['signs'] = names; json.dump(Z, open(F, 'w'), separators=(',', ':'))
from collections import Counter; print(len(out), 'props', Counter(k[0][5:] for k in out).most_common(), '| named corners', len(names))
