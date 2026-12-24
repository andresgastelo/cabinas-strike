"""Street layout of the whole map from OpenStreetMap (ODbL). Writes walk/zone.json.   python gen_zone.py ROOT REGISTRY174"""
import json, math, os, sys, struct, random, heapq
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
ROOT, REG = sys.argv[1], sys.argv[2]; random.seed(7); G = ROOT + '/repo_glb/'
K = math.cos(math.radians(-12.0835)) * 111320; xy = lambda p: ((p['lon'] + 77.0885) * K, (p['lat'] + 12.0835) * 110540)
X0, Y0, X1, Y1, S = -1260, -1240, 1420, 1030, .5; WI, HE = int((X1 - X0) / S), int((Y1 - Y0) / S)
px = lambda x, y: ((x - X0) / S, (y - Y0) / S)
blank = lambda: Image.new('L', (WI, HE), 0)
dist = lambda m: nd.distance_transform_edt(~m[::2, ::2]).astype('f4').repeat(2, 0).repeat(2, 1)[:m.shape[0], :m.shape[1]] * S * 2      # half resolution is plenty and four times faster
OSM = json.load(open(ROOT + '/data/osm_sanmiguel.json', encoding='utf-8'))['elements']; REGS = {s['osm_name']: s['street_id'] for s in json.load(open(REG, encoding='utf-8'))['streets']}
ways = [e for e in OSM if 'geometry' in e and 'tags' in e]
# ---- land: the agreed border with a small margin; the south side is the real cliff top (Costanera first, then the OSM cliff line)
LM = json.load(open(ROOT + '/data/landmarks.json')); isin = lambda x, y: X0 < x < X1 and Y0 < y < Y1
cos = [xy(p) for e in ways if e['tags'].get('name') == 'Avenida Costanera' and 'highway' in e['tags'] for p in e['geometry']]
rim = {round(x): y - 27 for x, y in sorted(cos, key=lambda q: -q[1]) if x < 397}
for e in ways:
    if e['tags'].get('natural') == 'cliff':
        for x, y in map(xy, e['geometry']):
            if x > 400: rim[round(x)] = y + 3
cx = sorted(rim); cy = [rim[x] for x in cx]
edge = [(x, float(np.interp(x, cx, cy))) for x in range(-1210, 1101, 30)]
land = edge + [(1400, -60), (1000, 1010), (-1050, 690)]; im = blank(); ImageDraw.Draw(im).polygon([px(*p) for p in land], fill=1); LAND = np.array(im, bool)
for l in LM: assert all(LAND[int(px(*p)[1]), int(px(*p)[0])] for p in l['site']), ('outside the land', l['id'])
# ---- hero buildings: ground footprint read from the finished GLBs
FILE = lambda b, part: f'libreria_block_887/cs_libreria_block_{part}_v003.glb' if b == 'libreria_block_887' else f'{b}/{b}_{part}.glb'
DONE = [b for b in ('estacio_117', 'comisaria', 'mercado', 'hostal_dorado', 'libreria_block_887', *(l['id'] for l in LM), *(l['id'] for l in json.load(open(ROOT + '/data/landmarks2.json', encoding='utf-8')))) if os.path.exists(G + FILE(b, 'buildings'))]; CEN = {}
HM_ = np.zeros((HE, WI), bool)
def mat4(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    m = np.eye(4); x, y, z, w = n.get('rotation', (0, 0, 0, 1)); m[:3, 3] = n.get('translation', (0, 0, 0))
    m[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]) * np.array(n.get('scale', (1, 1, 1))); return m
for b in DONE:
    im = blank(); dr = ImageDraw.Draw(im)
    d = open(G + FILE(b, 'buildings'), 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); B = d[28 + n:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); c = {'SCALAR': 1, 'VEC3': 3}[a['type']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]
        return np.frombuffer(B, t, a['count'] * c, o).reshape(-1, c)
    def walk(i, M):
        nn = j['nodes'][i]; M = M @ mat4(nn)
        if 'mesh' in nn:
            for p in j['meshes'][nn['mesh']]['primitives']:
                P = acc(p['attributes']['POSITION']) @ M[:3, :3].T + M[:3, 3]
                for t in P[acc(p['indices']).reshape(-1, 3)]:
                    if t[:, 1].min() < 1.5: dr.polygon([px(q[0], -q[2]) for q in t], fill=1, outline=1)
        for c in nn.get('children', []): walk(c, M)
    for r in j['scenes'][0]['nodes']: walk(r, np.eye(4))
    M = np.array(im, bool); HM_ |= M; v, u = np.nonzero(M); CEN[b] = (round(float(u.mean() * S + X0), 1), round(float(v.mean() * S + Y0), 1))
HERO = nd.binary_fill_holes(nd.binary_closing(np.pad(HM_, 8), iterations=4))[8:-8, 8:-8]; HD = dist(HERO)
im = blank(); dr = ImageDraw.Draw(im); wl = blank(); dw = ImageDraw.Draw(wl); walled = []      # SITE: malls, schools, clubs, clinics: no invented houses inside
for e in ways:
    t = e['tags']; P = [xy(p) for p in e['geometry']]
    if len(P) < 4 or not any(isin(*p) for p in P): continue
    w = t.get('amenity') in ('school', 'college', 'university', 'hospital') or t.get('leisure') in ('sports_centre', 'stadium', 'track', 'recreation_ground') or t.get('landuse') in ('greenfield', 'construction')
    if w or t.get('amenity') in ('fuel', 'clinic', 'marketplace', 'townhall', 'police') or t.get('shop') in ('mall', 'supermarket', 'department_store', 'doityourself') or t.get('landuse') in ('retail', 'commercial'):
        dr.polygon([px(*p) for p in P], fill=1)
        if w and 'building' not in t: walled.append(P)
im2 = blank(); d2 = ImageDraw.Draw(im2)
for l in LM: d2.polygon([px(*p) for p in l['site']], fill=1)
LMS = np.array(im2, bool); SITE = np.array(im, bool) | LMS
# ---- roads
WID = dict(residential=7.6, living_street=5.5, tertiary=8.4, secondary=8.0, primary=8.0, primary_link=6, service=4.6, unclassified=7.6, secondary_link=6, tertiary_link=6, trunk_link=6, trunk=9, pedestrian=5); lost = {}; roads = []; warn = []
def put(run, w, t):
    if len(run) < 4: return
    near = float(min(HD[int(px(*q)[1])][int(px(*q)[0])] for q in run)); ww = w
    if near < w / 2 + 1.0: ww = max(3.6, 2 * (near - 1.0)); warn.append((t.get('name', t['highway']), round(w, 1), '->', round(ww, 1), 'building at', round(near, 1)))
    roads.append(dict(id=REGS.get(t.get('name'), ''), name=t.get('name', ''), cls=t['highway'], w=round(ww, 2), pts=[(round(x, 2), round(y, 2)) for i, (x, y) in enumerate(run) if i % 3 == 0 or i == len(run) - 1]))
for e in ways:
    t = e['tags']; c = t.get('highway')
    P = [xy(p) for p in e['geometry']]
    if c not in WID or t.get('service') or t.get('tunnel') or t.get('bridge') or t.get('area') == 'yes':
        if c: lost[c] = lost.get(c, 0) + sum(math.dist(a, b) for a, b in zip(P, P[1:]) if isin(*a) and LAND[int(px(*a)[1]), int(px(*a)[0])])
        continue
    if c == 'service' and sum(map(math.dist, P, P[1:])) < 45: continue
    Q = []; run = []; w = WID[c]
    for a, b in zip(P, P[1:]): n = max(1, int(math.dist(a, b) / 2)); Q += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    Q.append(P[-1])
    if c in ('primary', 'secondary', 'tertiary') and t.get('lanes'): w = max(w, int(t['lanes']) * 3.3 + .4)
    for q in Q:
        u, v = px(*q)
        if 2 <= u < WI - 2 and 2 <= v < HE - 2 and LAND[int(v), int(u)] and not (c == 'service' and LMS[int(v), int(u)]): run.append(q)
        else: put(run, w, t); run = []
    put(run, w, t)
im = blank(); dr = ImageDraw.Draw(im)
for r in roads:
    dr.line([px(*p) for p in r['pts']], fill=1, width=max(1, round(r['w'] / S)))
    for p in r['pts']: u, v = px(*p); k = r['w'] / 2 / S; dr.ellipse((u - k, v - k, u + k, v + k), fill=1)
ROAD = np.array(im, bool)
im = blank(); dr = ImageDraw.Draw(im)
for r in roads:
    if r['cls'] in ('primary', 'secondary', 'tertiary', 'trunk'): dr.line([px(*p) for p in r['pts']], fill=1, width=max(1, round(r['w'] / S)))
A = np.array(im, bool); MED = (dist(~(dist(A) <= 13)) > 13.5) & ~ROAD      # strips between the two sides of an avenue: never built on
im = blank(); dr = ImageDraw.Draw(im); parks = []
for e in ways:
    t = e['tags']
    if t.get('leisure') in ('park', 'pitch', 'garden', 'playground') or t.get('landuse') == 'grass':
        P = [xy(p) for p in e['geometry']]
        if len(P) > 3 and all(isin(x, y) for x, y in P) and any(LAND[int(px(x, y)[1]), int(px(x, y)[0])] for x, y in P): dr.polygon([px(*p) for p in P], fill=1); parks.append([(round(x, 2), round(y, 2)) for x, y in P[:-1]])
PARK = np.array(im, bool); south = (np.arange(HE)[:, None] * S + Y0) < np.interp(np.arange(WI) * S + X0, cx, cy)[None] + 26
RD = dist(ROAD); im = blank(); dr = ImageDraw.Draw(im)
if 'libreria_block_887' in DONE:                 # this block stands back from the street: keep its whole forecourt free (local frame of its README)
    ca, sa = math.cos(math.radians(62.8)), math.sin(math.radians(62.8))
    for x0, x1 in ((-77, 73),): dr.polygon([px(1206.26 + ca * x - sa * y, -92.88 + sa * x + ca * y) for x, y in ((x0, -26), (x1, -26), (x1, 26), (x0, 26))], fill=1)
LBK, _ = nd.label(RD > .3); own = np.unique(LBK[LMS & (RD > .3)]); FORE = np.array(im, bool) | (np.isin(LBK, own[own > 0]) & (dist(LMS) < 30))      # keep the forecourts of the malls open
BLOCK = FORE | (RD <= 1.7) | (HD < .5) | PARK | ~LAND | south | SITE | MED; OCC = np.zeros_like(BLOCK)
# ---- real outlines from OSM for big or tall buildings and for everything inside a site; walls around schools and clubs
blocks = []; walls = []
for e in ways:
    t = e['tags']
    if 'building' not in t: continue
    P = [xy(p) for p in e['geometry']][:-1]
    if len(P) < 3 or not all(isin(*p) for p in P): continue
    ar = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2; lv = t.get('building:levels', ''); lv = int(lv) if lv.isdigit() else 0
    x0, x1, y0, y1 = [int(f(q)) for q in ([px(*p)[0] for p in P], [px(*p)[1] for p in P]) for f in (min, max)]; sl = np.s_[max(0, y0 - 1):y1 + 2, max(0, x0 - 1):x1 + 2]; im = Image.new('L', (sl[1].stop - sl[1].start, sl[0].stop - sl[0].start), 0); ImageDraw.Draw(im).polygon([(px(*p)[0] - sl[1].start, px(*p)[1] - sl[0].start) for p in P], fill=1); M = np.array(im, bool)
    if not M.any() or not (ar > 420 or lv >= 5 or (SITE[sl] & M).mean() > .5 * M.mean()): continue
    if (LMS[sl] & M).any() or (HD[sl][M] < 1).any() or not LAND[sl][M].all() or (OCC[sl] & M).any() or (ROAD[sl] & M).sum() > .02 * M.sum(): continue
    OCC[sl] |= M; blocks.append([[(round(x, 2), round(y, 2)) for x, y in P], round(lv * 2.75 + .6 if lv else (7.5 if ar > 1500 else random.choice((6.1, 8.9, 11.6))), 2)])
for P in walled:
    for a, b in zip(P, P[1:]):
        n = max(1, round(math.dist(a, b) / 6))
        for i in range(n):
            p, q = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in (i, i + 1)]
            if all(isin(*z) and LAND[int(px(*z)[1]), int(px(*z)[0])] and RD[int(px(*z)[1]), int(px(*z)[0])] > 1.2 and HD[int(px(*z)[1]), int(px(*z)[0])] > 2 and not OCC[int(px(*z)[1]), int(px(*z)[0])] for z in (p, q)): walls.append([round(z, 2) for z in (*p, *q)])
paths = []
for e in ways:
    if e['tags'].get('highway') in ('footway', 'path', 'cycleway'):
        P = [xy(p) for p in e['geometry']]
        for a, b in zip(P, P[1:]):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if all(isin(*z) and PARK[int(px(*z)[1]), int(px(*z)[0])] for z in (m,)): paths.append([round(z, 2) for z in (*a, *b)])
# ---- lots along every street front, plus poles and trees on the sidewalk
HM = json.load(open(G + 'walk/houses.json')); SHOP = [i for i, h in enumerate(HM) if h['shop']]; HOME = [i for i, h in enumerate(HM) if not h['shop']]; LOW = [i for i, h in enumerate(HM) if h['floors'] < 3 and not h['back']]
lots = []; trees = []; poles = []; ORDER = ('residential', 'tertiary', 'secondary', 'primary', 'trunk')
def cells(x, y, tx, ty, nx, ny, f, d):
    A, B = np.meshgrid(np.arange(-f / 2 + .1, f / 2, .45), np.arange(.1, d, .45)); u, v = px(x + tx * A + nx * B, y + ty * A + ny * B); return v.astype(int), u.astype(int)
# ---- the walk-in cabina takes the free lot on Manuel Estacio nearest to the hero block, with a 4 m yard behind its back door
best = None
for r in [r for r in roads if r['name'] == 'Calle Manuel Estacio']:
    for a, b in zip(r['pts'], r['pts'][1:]):
        l = math.dist(a, b)
        if l < 1: continue
        tx, ty = (b[0] - a[0]) / l, (b[1] - a[1]) / l
        for side in (1, -1):
            for q in np.arange(0, l, 1.0):
                nx, ny = -ty * side, tx * side; o = r['w'] / 2 + 2.1; x, y = a[0] + tx * q + nx * o, a[1] + ty * q + ny * o; v, u = cells(x, y, tx, ty, nx, ny, 8.2, 16.2); d = math.dist((x, y), (412, -400))
                if u.min() < 1 or v.min() < 1 or u.max() >= WI - 1 or v.max() >= HE - 1 or BLOCK[v, u].any() or (best and d >= best[0]): continue
                best = (d, x, y, math.atan2(-nx, ny), v, u)
OCC[best[4], best[5]] = True; CAB = [round(best[1], 2), round(best[2], 2), round(best[3], 4)]; print('cabina at', CAB, 'metres from the hero block', round(best[0]))
for r in sorted(roads, key=lambda r: ORDER.index(r['cls']) if r['cls'] in ORDER else 9):
    L = [0]; P = r['pts']
    for a, b in zip(P, P[1:]): L.append(L[-1] + math.dist(a, b))
    at = lambda s: (float(np.interp(s, L, [p[0] for p in P])), float(np.interp(s, L, [p[1] for p in P])))
    for side in (1, -1):
        s = 1.0
        while s < L[-1] - 4:
            ok = False
            for f in (random.uniform(7, 9.4), 6.4, 5.4):
                if s + f > L[-1]: continue
                a, b = at(s), at(s + f); l = math.dist(a, b)
                if l < 3: continue
                tx, ty = (b[0] - a[0]) / l, (b[1] - a[1]) / l; nx, ny = -ty * side, tx * side; o = r['w'] / 2 + 2.1; x, y = (a[0] + b[0]) / 2 + nx * o, (a[1] + b[1]) / 2 + ny * o
                for d in (14, 12, 9, 6.5):
                    v, u = cells(x, y, tx, ty, nx, ny, f, d)
                    if u.min() < 1 or v.min() < 1 or u.max() >= WI - 1 or v.max() >= HE - 1 or (BLOCK[v, u] | OCC[v, u]).any(): continue
                    OCC[v, u] = True; ok = True; k = random.choice(SHOP if random.random() < (.6 if r['cls'] in ORDER[1:] else .08) else HOME)
                    if d < 10 and (HM[k]['back'] or d < 7): k = random.choice(LOW)
                    lots.append((round(x, 2), round(y, 2), round(math.atan2(-nx, ny), 4), round(f / 8, 3), round(d / 12, 3), k)); break   # angle: house back axis (+Y) turned onto (nx, ny)
                if ok: break
            s += f if ok else 1.0
        if r['cls'] == 'service': continue
        for q in np.arange(9, L[-1] - 6, 17):
            a, b = at(q), at(q + 1); l = math.dist(a, b) or 1; nx, ny = -(b[1] - a[1]) / l * side, (b[0] - a[0]) / l * side; o = r['w'] / 2 + .55; x, y = a[0] + nx * o, a[1] + ny * o; u, v = map(int, px(x, y))
            if not (1 < u < WI - 1 and 1 < v < HE - 1) or ROAD[v, u] or HD[v, u] < 9 or not LAND[v, u] or OCC[v, u] or LMS[v, u] or FORE[v, u]: continue
            if side == 1 and round((q - 9) / 17) % 2 == 0: poles.append((round(x, 2), round(y, 2), round(math.atan2(-nx, ny), 3), r['name']))
            elif random.random() < .4: trees.append((round(x, 2), round(y, 2), round(math.atan2(-nx, ny) + random.randrange(4) * 1.5708, 3), round(random.uniform(.8, 1.15), 2)))
for p in parks:
    a = np.array(p); lo, hi = a.min(0), a.max(0)
    for _ in range(int(min(60, (hi - lo).prod() / 110))):
        x, y = random.uniform(lo[0], hi[0]), random.uniform(lo[1], hi[1]); u, v = map(int, px(x, y))
        if isin(x, y) and PARK[v, u] and RD[v, u] > .6 and LAND[v, u] and HD[v, u] > 3 and not LMS[v, u]: trees.append((round(x, 2), round(y, 2), 0, round(random.uniform(.9, 1.5), 2)))
# ---- walk route down the streets, for the automatic test
FREE = nd.distance_transform_edt(ROAD) * S > 1.6; st = 4; F = FREE[::st, ::st]; LB, nl = nd.label(F, np.ones((3, 3))); sz = np.bincount(LB.ravel()); sz[0] = 0; main_ = int(sz.argmax()); print('street net: main part', round(100 * sz.max() / sz.sum(), 1), '%, separate pieces over 100 m2:', [(int(sz[i] * 4), [round(float(q * st * S + o)) for q, o in zip(np.argwhere(LB == i)[0][::-1], (X0, Y0))]) for i in range(1, nl + 1) if i != main_ and sz[i] > 25]); F = LB == main_; ys, xs = np.nonzero(F)
def route(a, b):
    near = lambda p: (lambda u, v: (lambda i: (int(ys[i]), int(xs[i])))(np.argmin((ys - v / st) ** 2 + (xs - u / st) ** 2)))(*px(*p))
    A, B = near(a), near(b); D = {A: 0}; pr = {}; h = [(0, A)]
    while h:
        d, c = heapq.heappop(h)
        if c == B: break
        if d > D[c]: continue
        for i in (-1, 0, 1):
            for k in (-1, 0, 1):
                q = (c[0] + i, c[1] + k)
                if (i or k) and 0 <= q[0] < F.shape[0] and 0 <= q[1] < F.shape[1] and F[q] and d + math.hypot(i, k) < D.get(q, 1e9): D[q] = d + math.hypot(i, k); pr[q] = c; heapq.heappush(h, (D[q], q))
    assert B in D, 'no street connection'
    R = [B]
    while R[-1] != A: R.append(pr[R[-1]])
    return [(round(c[1] * st * S + X0, 1), round(c[0] * st * S + Y0, 1)) for c in R[::-1]]
ST = dict(estacio=(412, -400), comisaria=(81, -666), mercado=(-262, -348))
SPOT = {l['id']: tuple(np.mean(l['site'], 0)) for l in LM}
for b in ('hostal_dorado', 'open_plaza', 'plaza_west', 'plaza_east', 'libreria_block_887', 'media_luna'):
    c = CEN.get(b) or SPOT.get(b); e = dict(plaza_west=(615, 612), plaza_east=(806, 700), open_plaza=(80, 430)).get(b, c)      # stand on the street with the best view
    if c: i = np.argmin((ys * st * S + Y0 - e[1]) ** 2 + (xs * st * S + X0 - e[0]) ** 2); ST[b] = (round(float(xs[i] * st * S + X0), 1), round(float(ys[i] * st * S + Y0), 1)); CEN.setdefault(b, (round(float(c[0]), 1), round(float(c[1]), 1)))
order = [k for k in ('estacio', 'comisaria', 'mercado', 'open_plaza', 'hostal_dorado', 'plaza_west', 'plaza_east', 'libreria_block_887', 'media_luna') if k in ST]; RT = [route(ST[a], ST[b]) for a, b in zip(order, order[1:])]
OUT = json.dumps(dict(land=[(round(x, 2), round(y, 2)) for x, y in land], edge=[(x, round(y, 2)) for x, y in edge], roads=roads, parks=parks, lots=lots, trees=trees, poles=poles, cabina=CAB, blocks=blocks, walls=walls, paths=paths, heroes=[[b, FILE(b, 'buildings'), FILE(b, 'props')] for b in DONE], centres=CEN, stops=ST, route_names=[f'{a} to {b}' for a, b in zip(order, order[1:])], route=RT), separators=(',', ':')); open(G + 'walk/zone.json', 'w').write(OUT)
km = sum(sum(map(math.dist, r['pts'], r['pts'][1:])) for r in roads) / 1000
print('roads', len(roads), 'km', round(km, 1), 'lots', len(lots), 'trees', len(trees), 'poles', len(poles), 'parks', len(parks), '| road cells inside hero buildings', int((ROAD & HERO).sum()), '| route m', [round(sum(map(math.dist, r, r[1:]))) for r in RT]); print('blocks', len(blocks), 'walls', len(walls), 'paths', len(paths), 'stops', ST); print('not built, metres inside the land:', {k: round(v) for k, v in lost.items() if v > 20})
for w in warn: print('NARROWED', *w)
C = np.zeros((HE, WI, 3), 'u1') + 40; C[LAND] = (150, 145, 135); C[PARK] = (70, 120, 60); C[SITE] = (170, 150, 190); C[MED] = (100, 130, 90); C[OCC] = (205, 165, 120); C[ROAD] = (60, 60, 65); C[HERO] = (220, 40, 40); Image.fromarray(C[::-1]).save(ROOT + '/refs/zone_map.png')
