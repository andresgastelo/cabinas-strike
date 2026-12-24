# Cabinas Strike - Parque Media Luna. blender --background --factory-startup --python build_media_luna.py -- ROOT samples view,view
# Local frame: X = s (across, ~ENE), Y = t (long axis, toward the north street), metres from the site centre.
import sys, math, random
from mathutils import Vector, geometry
ROOT = sys.argv[sys.argv.index('--') + 1]
src = open(ROOT + '/tools/kit.py', encoding='utf-8').read()
src = src.replace("export_image_format='JPEG'", "export_image_format='AUTO'").replace('1600, 1000', '960, 540')   # keep leaf alpha; preview limit
exec(src)
random.seed(23)
HERE = ROOT + '/anchors/media_luna/'; MT = HERE + 'tex/'
for n, tile, ro in (('paver', 4, .9), ('brick', 3.2, .9), ('grass', 12, .97), ('soil', 3, .98), ('conc', 2.5, .9), ('stucco', 3, .9), ('roof', 3, .75), ('wood', 1.2, .7)):
    mat('p_' + n, tex=MT + n + '.jpg', tile=tile, rough=ro, nrm=sn if n in ('conc', 'stucco') else None, ns=.3)
add_image_mat('p_sign', MT + 'sign.jpg', rough=.6)
def cutout(name, path, rough=.85):
    mat(name, tex=path, rough=rough); m = MATS[name]; t = m.node_tree; b = t.nodes['Principled BSDF']
    i = next(x for x in t.nodes if x.type == 'TEX_IMAGE'); k = t.nodes.new('ShaderNodeMath'); k.operation = 'GREATER_THAN'; k.inputs[1].default_value = .5
    t.links.new(i.outputs['Alpha'], k.inputs[0]); t.links.new(k.outputs[0], b.inputs['Alpha']); m.use_backface_culling = False
cutout('p_leaf', ROOT + '/repo_glb/walk/tex/leaves.png'); cutout('p_frond', MT + 'frond.png')
mat('p_bin', (.03, .14, .07), .5, .2); mat('p_flower', (.55, .07, .09), .8)

# ---------- site ----------
O = Vector((917.15, -998.05)); E = Vector((.882, -.4715)).normalized(); N = Vector((-E.y, E.x))
QUAD = [((Vector(p) - O).dot(E), (Vector(p) - O).dot(N)) for p in ((923.1, -948.3), (954.7, -965.2), (910.9, -1047.5), (879.9, -1031.2))]
print('QUAD st', [(round(a, 2), round(b, 2)) for a, b in QUAD])
B = Side('BLD_Park', 0); W = Side('BLD_Walls', 0); K = Side('BLD_Kiosk', 0)
P = Side('PROP_Furniture', 0); T = Side('PROP_Trees', 0); F = Side('PROP_Fences', 0)
G = Side('PROP_Street', 0)    # kit tube() writes here

# ---------- footprints: nothing may leave a 0.3..0.9 m slot ----------
OBS = []   # (group, p, q, radius)
def segd(p, a, b):
    ab = b - a; t = 0 if ab.length_squared < 1e-9 else max(0, min(1, (p - a).dot(ab) / ab.length_squared)); return (p - a - ab * t).length
def gap(o1, o2):
    _, a, b, r = o1; _, c, d, q = o2
    if geometry.intersect_line_line_2d(a, b, c, d) is not None: return -1
    return min(segd(a, c, d), segd(b, c, d), segd(c, a, b), segd(d, a, b)) - r - q
def foot(g, a, b=None, r=.1): a = Vector(a); OBS.append((g, a, Vector(b) if b is not None else a.copy(), r))
def fits(a, b=None, r=.1, g=None):
    o = (g, Vector(a), Vector(b if b is not None else a), r)
    return all(k[0] == g or not (.28 < gap(o, k) < .92) for k in OBS)
def claim(a, b=None, r=.1, clear=True):
    """take a spot only if it neither overlaps nor leaves a trap gap."""
    o = (None, Vector(a), Vector(b if b is not None else a), r)
    if any(gap(o, k) < .92 for k in OBS): return False
    foot(len(OBS) + 1000, a, b, r); return True

# ---------- ground layout (traced from the satellite; north-west quarter is hidden by the map pin) ----------
def spline(pts, n=6):
    out = []; L = len(pts)
    for i in range(L):
        p0, p1, p2, p3 = (Vector(pts[(i + k - 1) % L]) for k in range(4))
        for j in range(n):
            t = j / n
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out
def corners(pts, n=5, c=.18):   # keeps sides nearly straight, rounds the corners
    out = []; L = len(pts)
    for i in range(L):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % L]); out += [a.lerp(b, c), a.lerp(b, .5), a.lerp(b, 1 - c)]
    return spline(out, 3)
LAWNS = {
  'ne':  corners([(6.6, 42), (12.8, 42.4), (13.8, 30), (13.4, 19.6), (10.2, 19.2), (8.2, 28), (6.4, 35)]),
  'nw':  corners([(-14.6, 20), (-8.5, 18.6), (-4.2, 24), (-3.8, 34), (-7.5, 42), (-14.8, 42)]),          # guess (under pin)
  'wm':  corners([(-13.8, 10.8), (-7.5, 8.8), (-4.6, 6), (-.9, -3), (-5.6, -11.4), (-14.6, -9.2), (-15.2, -6.5)]),
  'es':  corners([(2.0, 5.2), (8.6, 11.4), (13.4, 10.6), (13.6, 1.2), (5.4, -.4)]),
  'eb':  corners([(6.2, -5.4), (12, -6.8), (14, -14), (14.8, -31), (11.6, -35), (5.2, -27), (-1.2, -18), (-1.3, -12.5), (1.6, -8.6)]),
  'sw':  corners([(-14.8, -17.8), (-8.2, -19), (-4.8, -24.6), (-6.2, -27.4), (-12.6, -34.6), (-14.6, -33.6)]),
  'st':  corners([(-2.4, -29.4), (4.8, -37.8), (6.4, -43.4), (-8.8, -43.8), (-8.0, -37.6)]),
}
KC = Vector((-2.0, 13.8))     # red-roofed thing seen on the satellite -> kiosk
def circle(c, r, n): return [c + Vector((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n))) * r for i in range(n)]
def inside(p, poly):
    c = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]): c = not c
    return c
PLAZA = circle(KC, 7.2, 56)
MOON_OUT = circle(KC, 6.4, 56); MOON_IN = circle(KC + Vector((0, 2.1)), 5.6, 56)
OUT = [Vector(p) for p in ((-17.12, -46.65), (17.68, -46.45), (17.53, 46.55), (-18.1, 46.55))]

def ground():
    loops = [OUT, PLAZA, MOON_OUT, MOON_IN] + list(LAWNS.values()); V, Ed = [], []
    for lp in loops:
        i0 = len(V); V += [Vector((p[0], p[1])) for p in lp]; Ed += [(i0 + i, i0 + (i + 1) % len(lp)) for i in range(len(lp))]
    res = geometry.delaunay_2d_cdt(V, Ed, [], 0, 1e-5); v2 = res[0]
    for f in res[2]:
        p = [v2[i] for i in f]; c = sum(p, Vector((0, 0))) / len(p)
        if not inside(c, OUT): continue
        if any(inside(c, l) for l in LAWNS.values()): m, z = 'p_grass', .062
        elif inside(c, MOON_OUT) and not inside(c, MOON_IN): m, z = 'p_brick', .05
        elif inside(c, PLAZA): m, z = 'p_conc', .05
        else: m, z = 'p_paver', .05
        if (p[1] - p[0]).cross(p[2] - p[0]) < 0: p = p[::-1]
        B.q(m, [(q.x, q.y, z) for q in p], [(q.x / TILE[m], q.y / TILE[m]) for q in p])
    for a, b in zip(OUT, OUT[1:] + OUT[:1]):
        B.q('p_conc', [(a.x, a.y, 0), (b.x, b.y, 0), (b.x, b.y, .05), (a.x, a.y, .05)])
def area(p): return sum(a.x * b.y - b.x * a.y for a, b in zip(p, p[1:] + p[:1])) / 2
def offset(path, d, closed):
    out = []; L = len(path)
    for i in range(L):
        a = path[(i - 1) % L] if closed or i else path[i]; b = path[(i + 1) % L] if closed or i < L - 1 else path[i]
        t = (b - a).normalized(); out.append(path[i] + Vector((-t.y, t.x)) * d)
    return out
def band(S, m, path, d0, d1, z0, z1, closed=False, cap=True):
    """solid strip following a 2D path, between lateral offsets d0<d1 (left positive)."""
    A, C = offset(path, d0, closed), offset(path, d1, closed); n = len(path); L = 0; t = TILE[m]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; l = (path[j] - path[i]).length; u0, u1 = L / t, (L + l) / t; L += l
        Q = lambda p, z: (p.x, p.y, z)
        S.q(m, [Q(A[i], z1), Q(A[j], z1), Q(C[j], z1), Q(C[i], z1)], [(u0, 0), (u1, 0), (u1, (d1 - d0) / t), (u0, (d1 - d0) / t)])
        S.q(m, [Q(A[i], z0), Q(A[j], z0), Q(A[j], z1), Q(A[i], z1)], [(u0, z0 / t), (u1, z0 / t), (u1, z1 / t), (u0, z1 / t)])
        S.q(m, [Q(C[j], z0), Q(C[i], z0), Q(C[i], z1), Q(C[j], z1)], [(u1, z0 / t), (u0, z0 / t), (u0, z1 / t), (u1, z1 / t)])
    if cap and not closed:
        for i, r in ((0, False), (n - 1, True)):
            f = [(A[i].x, A[i].y, z0), (A[i].x, A[i].y, z1), (C[i].x, C[i].y, z1), (C[i].x, C[i].y, z0)]
            S.q(m, f[::-1] if r else f, [(0, 0), (0, .3), (.2, .3), (.2, 0)])
ground()
for l in LAWNS.values(): band(B, 'p_conc', l, -.08, .08, .04, .07, closed=True)

# ---------- seating walls: low, with coping, on the lawn side of chosen edges ----------
def arc(c, r, a0, a1, n=18): return [c + Vector((math.cos(math.radians(a0 + (a1 - a0) * i / n)), math.sin(math.radians(a0 + (a1 - a0) * i / n)))) * r for i in range(n + 1)]
def seat_wall(path, g):
    band(W, 'p_stucco', path, -.17, .17, .04, .42); band(W, 'p_conc', path, -.22, .22, .42, .49)
    for a, b in zip(path, path[1:]): foot(g, a, b, .22)
    for a, b in zip(path[2::5], path[3::5]):     # expansion joints
        m = (a + b) / 2; t = (b - a).normalized() * .006; band(W, 'iron', [m - t, m + t], -.224, .224, .06, .492)
def stretch(name, p0, p1, inset):
    l = LAWNS[name]; i0 = min(range(len(l)), key=lambda i: (l[i] - Vector(p0)).length); i1 = min(range(len(l)), key=lambda i: (l[i] - Vector(p1)).length)
    idx = [(i0 + k) % len(l) for k in range((i1 - i0) % len(l) + 1)]
    s = 1 if area(l) > 0 else -1
    return offset([l[i] for i in idx], s * inset, False)
seat_wall(stretch('eb', (-1.3, -12), (9, -31), .45), 'w_eb')       # concave west side of the big lawn
seat_wall(stretch('wm', (-4.6, 6), (-3.5, -7.5), .45), 'w_wm')
seat_wall(stretch('sw', (-6.4, -22), (-10, -31.5), .45), 'w_sw')
seat_wall(arc(KC, 6.9, 194, 236), 'w_m1'); seat_wall(arc(KC, 6.9, 304, 346), 'w_m2')   # crescent bench walls south of the kiosk

# ---------- kiosk: octagon, closed, tiled roof ----------
def kiosk():
    R = 2.0; V = circle(KC, R, 8)
    K.cyl('p_conc', KC.x, KC.y, .04, .20, 2.55, 2.55, 8)          # one 0.15 step
    for i in range(8):
        a, b = V[i], V[(i + 1) % 8]; t = (b - a).normalized(); n = Vector((t.y, -t.x)); L = (b - a).length
        def q(m, u0, u1, z0, z1, d=0, uv=None):
            p0, p1 = a + t * u0 + n * d, a + t * u1 + n * d
            K.q(m, [(p0.x, p0.y, z0), (p1.x, p1.y, z0), (p1.x, p1.y, z1), (p0.x, p0.y, z1)], uv or [(u0 / TILE[m], z0 / TILE[m]), (u1 / TILE[m], z0 / TILE[m]), (u1 / TILE[m], z1 / TILE[m]), (u0 / TILE[m], z1 / TILE[m])])
        q('p_stucco', 0, L, .2, 1.1); q('p_stucco', 0, L, 2.35, 2.95); q('p_stucco', 0, .18, 1.1, 2.35); q('p_stucco', L - .18, L, 1.1, 2.35)
        win = i % 2 == 0
        q('room', .18, L - .18, 1.1, 2.35, -.35); q('glass' if not win else 'iron', .18, L - .18, 2.0 if win else 1.1, 2.35, -.08)
        for u in (.18, L / 2, L - .18): band(K, 'alu', [a + t * (u - .025), a + t * (u + .025)], -.07, 0.02, 1.1, 2.35)
        band(K, 'wood' if win else 'p_conc', [a + t * .08, a + t * (L - .08)], -.18 if win else -.08, .1, 1.04, 1.12)
        band(K, 'p_conc', [a, b], -.03, .06, .2, .34)
        if win:                                                    # awning flap over the counter
            p, r = a + t * .1, a + t * (L - .1); o = n * .55
            K.q('p_bin', [(p.x, p.y, 2.45), (r.x, r.y, 2.45), ((r + o).x, (r + o).y, 2.2), ((p + o).x, (p + o).y, 2.2)])
        A0, B0 = circle(KC, 3.1, 8)[i], circle(KC, 3.1, 8)[(i + 1) % 8]; h = 4.05
        K.q('p_roof', [(A0.x, A0.y, 2.85), (B0.x, B0.y, 2.85), (KC.x, KC.y, h)], [(0, 0), (L * 1.5 / 3, 0), (L * .75 / 3, .9)])
        K.q('wood', [(B0.x, B0.y, 2.78), (A0.x, A0.y, 2.78), (a.x, a.y, 2.92), (b.x, b.y, 2.92)])
        band(K, 'wood', [A0, B0], -.05, .03, 2.76, 2.88)
        tube([(A0.x, A0.y, 2.87), (KC.x, KC.y, h + .02)], .06, 'p_roof', 5)
    K.cyl('iron', KC.x, KC.y, 4.0, 4.35, .14, .02, 10)
    foot('kiosk', KC, None, 2.55)
kiosk()

# ---------- railings ----------
def railing(a, b, g, h=1.05, curb=True):
    a, b = Vector(a), Vector(b); L = (b - a).length; t = (b - a) / L; foot(g, a, b, .1)
    if curb: band(W, 'p_conc', [a, b], -.12, .12, .04, .16)
    n = int(L / 2.0) + 1
    for i in range(n + 1):
        p = a + t * (L * i / n); P.__class__.box(F, 'iron', p.x - .04, p.x + .04, p.y - .04, p.y + .04, .05, h + .08); F.cyl('iron', p.x, p.y, h + .08, h + .14, .06, .01, 6)
    for z in (.28, h - .12, h): band(F, 'iron', [a, b], -.022, .022, z, z + .035)
    k = int(L / .13)
    for i in range(1, k):
        p = a + t * (L * i / k); F.cyl('iron', p.x, p.y, .28, h - .1, .011, n=4)
# south (avenue side, cliff beyond): open where the two paths reach the edge
for i, (x0, x1) in enumerate(((-16.9, -12.9), (-9.9, 8.6), (12.6, 17.6))): railing((x0, -46.0), (x1, -46.0), f'rs{i}', 1.1)
# north (street): corner pieces + name wall in the middle -> two wide entrances
railing((-18.0, 46.0), (-12.6, 46.0), 'rn0', .95); railing((12.4, 46.0), (17.45, 46.0), 'rn1', .95)
band(W, 'p_stucco', [Vector((-4, 45.4)), Vector((4, 45.4))], -.2, .2, .04, 1.15); band(W, 'p_conc', [Vector((-4.1, 45.4)), Vector((4.1, 45.4))], -.26, .26, 1.15, 1.27)
for x in (-4.2, 4.2): W.box('p_brick', x - .3, x + .3, 45.1, 45.7, .04, 1.45); W.box('p_conc', x - .36, x + .36, 45.04, 45.76, 1.45, 1.55); foot('sign', (x, 45.4), None, .34)
foot('sign', (-4, 45.4), (4, 45.4), .26)
P.q('p_sign', [(3.2, 45.62, .42), (-3.2, 45.62, .42), (-3.2, 45.62, 1.06), (3.2, 45.62, 1.06)], [(0, 0), (1, 0), (1, 1), (0, 1)])
P.q('p_sign', [(-3.2, 45.18, .42), (3.2, 45.18, .42), (3.2, 45.18, 1.06), (-3.2, 45.18, 1.06)], [(0, 0), (1, 0), (1, 1), (0, 1)])
for x in (-9.4, -7.6, 7.4, 9.2):
    if claim((x, 46.0), None, .1): P.cyl('iron', x, 46.0, .05, .8, .075, .06, 8); ball(P, 'iron', x, 46.0, .84, .085, 8)

# ---------- leaves ----------
def card(S, m, c, size, u0, u1, up=None):
    n = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(.35, .8))).normalized()
    x = n.cross(Vector((0, 0, 1))).normalized() * size / 2; y = n.cross(x).normalized() * size / 2
    r = random.uniform(0, 6.28); x, y = x * math.cos(r) + y * math.sin(r), y * math.cos(r) - x * math.sin(r)
    S.q(m, [tuple(c - x - y), tuple(c + x - y), tuple(c + x + y), tuple(c - x + y)], [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
def canopy(c, rx, rz, n, size, half):
    u = (0, .5) if half == 0 else (.5, 1)
    for _ in range(n):
        d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized(); r = random.uniform(.45, 1) ** .5
        card(T, 'p_leaf', c + Vector((d.x * rx * r, d.y * rx * r, d.z * rz * r)), size * random.uniform(.75, 1.2), *u)
def broadleaf(x, y, h, half=0, cards=330):
    if not claim((x, y), None, .24): return
    top = Vector((x + random.uniform(-.2, .2), y + random.uniform(-.2, .2), h * .42))
    tube([(x, y, .03), (x + .06, y - .04, h * .22), tuple(top)], .17, 'trunk', 8); T.cyl('trunk', x, y, .03, .3, .28, .17, 8)
    R = h * .36
    for k in range(5):
        a = k * 1.26 + random.random(); e = top + Vector((math.cos(a) * R * .6, math.sin(a) * R * .6, h * .22 + random.uniform(-.2, .5)))
        tube([tuple(top), tuple((top + e) / 2 + Vector((0, 0, .3))), tuple(e)], .06, 'trunk', 5)
        canopy(e, R * .65, h * .15, cards // 7, .95, half)
    canopy(top + Vector((0, 0, h * .42)), R * .75, h * .17, cards // 3, .95, half)
def palm(x, y, h):
    if not claim((x, y), None, .24): return
    lx, ly = random.uniform(-.35, .35), random.uniform(-.35, .35); pts = [Vector((x + lx * (i / 10) ** 2, y + ly * (i / 10) ** 2, .03 + h * i / 10)) for i in range(11)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        r = .2 - .007 * i
        for k in range(9):
            a0, a1 = k * math.pi * 2 / 9, (k + 1) * math.pi * 2 / 9
            Q = lambda p, an, rr: (p.x + math.cos(an) * rr, p.y + math.sin(an) * rr, p.z)
            T.q('trunk', [Q(a, a0, r * 1.14), Q(a, a1, r * 1.14), Q(b, a1, r * .92), Q(b, a0, r * .92)])
    top = pts[-1]; T.cyl('p_bin', top.x, top.y, top.z - .1, top.z + .55, .16, .09, 8)
    for k in range(17):
        a = k * 2.4; el = random.uniform(-.1, 1.0); L = random.uniform(2.4, 3.2); d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0))
        p = top + Vector((0, 0, .4)); prev = None
        for i in range(8):
            u = i / 7; w = .55 * (1 - .35 * u); row = (p - side * w, p + side * w, u)
            if prev:
                m = (prev[0] + prev[1]) / 2; mm = p
                T.q('p_frond', [tuple(prev[0] - Vector((0, 0, .18))), tuple(m), tuple(mm), tuple(row[0] - Vector((0, 0, .18)))], [(prev[2], 0), (prev[2], .5), (u, .5), (u, 0)])
                T.q('p_frond', [tuple(m), tuple(prev[1] - Vector((0, 0, .18))), tuple(row[1] - Vector((0, 0, .18))), tuple(mm)], [(prev[2], .5), (prev[2], 1), (u, 1), (u, .5)])
            prev = row; e = el - 1.9 * u
            p = p + (d * math.cos(e) + Vector((0, 0, math.sin(e)))) * L / 7

# ---------- planters ----------
def planter(x, y, r):
    if not claim((x, y), None, r + .07): return
    c = Vector((x, y)); ring_ = circle(c, r, 20)
    band(P, 'p_brick', ring_, -.09, .09, .04, .44, closed=True); band(P, 'p_conc', ring_, -.11, .11, .44, .50, closed=True)
    P.q('p_soil', [(p.x, p.y, .4) for p in ring_], [(p.x / 3, p.y / 3) for p in ring_])
    for _ in range(int(r * r * 45)):
        a, d = random.uniform(0, 6.28), random.random() ** .5 * (r - .2); card(P, 'p_leaf', Vector((x + math.cos(a) * d, y + math.sin(a) * d, .55 + random.random() * .18)), .42, 0, .5)
    for _ in range(int(r * 30)):
        a, d = random.uniform(0, 6.28), random.uniform(r * .5, r - .15); ball(P, 'p_flower', x + math.cos(a) * d, y + math.sin(a) * d, .52 + random.random() * .1, .04, 5)
planter(4.6, 26, 1.3); planter(-13.8, -40.6, 1.1); planter(13.8, -41, 1.2); planter(1.0, 40.5, 1.4); planter(10.8, 14.6, .8)

# ---------- trees: on the dark clumps of the satellite, plus a few along the edges ----------
for x, y in ((9.8, -13.5), (-10.8, -4.5), (10, 5.6), (-10, 32), (-12, -23.5)): broadleaf(x, y, random.uniform(5.5, 7.0))
for x, y in ((11, 33), (10.8, -24), (-9.5, 3.2), (-9, 24), (1.2, -39.5)): broadleaf(x, y, random.uniform(4.2, 5.4), half=random.choice((0, 1)), cards=240)
for x, y in ((11, 40), (-12, 39.5), (11.8, 23), (-3.2, -41), (11.4, -30.5), (-12.5, 14.6), (16.2, 36), (-16.3, 30)): palm(x, y, random.uniform(5.5, 7.5))

# ---------- benches, lamps, bins ----------
def bench(x, y, face):   # face = direction the sitter looks, degrees
    f = Vector((math.cos(math.radians(face)), math.sin(math.radians(face)))); t = Vector((-f.y, f.x)); c = Vector((x, y))
    if not claim(c - t * .65, c + t * .65, .3): return False
    def bx(m, u0, u1, d0, d1, z0, z1):
        band(P, m, [c + t * u0 + f * ((d0 + d1) / 2), c + t * u1 + f * ((d0 + d1) / 2)], -abs(d1 - d0) / 2, abs(d1 - d0) / 2, z0, z1)
    for k in range(4): bx('p_wood', -.9, .9, -.17 + k * .115, -.17 + k * .115 + .09, .46, .50)
    for k in range(3): bx('p_wood', -.9, .9, -.26 - k * .025, -.22 - k * .025, .60 + k * .13, .70 + k * .13)
    for u in (-.82, .82):
        bx('iron', u - .03, u + .03, .2, .27, .05, .66); bx('iron', u - .03, u + .03, -.27, -.2, .05, .98); bx('iron', u - .03, u + .03, -.22, .24, .40, .46); bx('iron', u - .04, u + .04, -.24, .28, .64, .69)
    return True
nb = 0
for name, fr in (('ne', .12), ('ne', .62), ('nw', .35), ('nw', .8), ('wm', .1), ('wm', .72), ('es', .05), ('es', .55), ('eb', .02), ('eb', .2), ('eb', .72), ('sw', .1), ('sw', .75), ('st', .1), ('st', .42), ('st', .8)):
    l = LAWNS[name]; s = 1 if area(l) > 0 else -1
    for k in range(0, 12):
        i = (int(fr * len(l)) + k) % len(l); t = (l[(i + 1) % len(l)] - l[i - 1]).normalized(); n = Vector((t.y, -t.x)) * s   # outward
        p = l[i] + n * .62
        if abs(p.x) < 16 and abs(p.y) < 44 and not any(inside(p, q) for q in LAWNS.values()) and bench(p.x, p.y, math.degrees(math.atan2(n.y, n.x))): nb += 1; break
def lamp(x, y):
    if not claim((x, y), None, .12): return 0
    P.cyl('p_conc', x, y, .05, .22, .2, .16, 8); P.cyl('iron', x, y, .22, .9, .085, .07, 8); P.cyl('iron', x, y, .9, 3.6, .055, .042, 8)
    for z in (.9, 3.55): P.cyl('iron', x, y, z, z + .06, .09, .09, 8)
    P.cyl('iron', x, y, 3.6, 3.68, .08, .2, 8); P.cyl('lightp', x, y, 3.68, 4.08, .17, .23, 8); P.cyl('iron', x, y, 4.08, 4.3, .29, .04, 8); ball(P, 'iron', x, y, 4.33, .05, 6)
    for k in range(4):
        a = k * math.pi / 2 + .4; tube([(x + math.cos(a) * .175, y + math.sin(a) * .175, 3.68), (x + math.cos(a) * .235, y + math.sin(a) * .235, 4.08)], .012, 'iron', 4)
    return 1
nl = sum(lamp(x, y) for x, y in ((-16.2, 42), (15.9, 44), (3.2, 38), (-1.8, 27), (15.6, 16.5), (-15.8, 17), (6.8, 14), (-9.5, 15.8), (3.4, -3.5), (15.6, -2.5), (-6.5, -15.5), (.8, -24), (-13, -44.2), (8.6, -40), (15.8, -18), (-16, -12)))
def bin_(x, y):
    if not claim((x, y), None, .26): return 0
    P.cyl('iron', x, y, .05, .3, .05, .05, 6); P.cyl('p_bin', x, y, .3, 1.0, .2, .25, 12); P.cyl('iron', x, y, 1.0, 1.05, .265, .265, 12); P.cyl('p_bin', x, y, 1.05, 1.16, .26, .1, 12); P.cyl('iron', x, y, .62, .66, .235, .235, 12)
    return 1
nn = sum(bin_(x, y) for x, y in ((-6.2, 44), (15.8, 8), (-15.8, 12), (4, -1.5), (-3, -20), (9, -44.5), (-10.5, -44.6), (2.5, 19)))
# grit, fallen leaves, drain covers
for _ in range(1100):
    p = Vector((random.uniform(-16.8, 17), random.uniform(-45.8, 45.8)))
    if any(inside(p, l) for l in LAWNS.values()) or (p - KC).length < 2.7: continue
    e = random.uniform(.015, .06); P.q(random.choice(('p_soil', 'p_soil', 'p_grass', 'p_wood')), [(p.x - e, p.y, .052), (p.x, p.y - e * .6, .052), (p.x + e, p.y, .053), (p.x, p.y + e * .6, .052)])
for x, y in ((2, 30), (-13, -13), (4, -46 + 3), (-1, 2)):
    B.box('iron', x - .3, x + .3, y - .3, y + .3, .045, .054)
    for i in range(5): B.box('p_conc', x - .24 + i * .11, x - .2 + i * .11, y - .22, y + .22, .05, .056)
# grass tufts so the lawns are not flat (props: no collision wanted)
for l in LAWNS.values():
    xs, ys = [p.x for p in l], [p.y for p in l]
    for _ in range(int(abs(area(l)) * 1.6)):
        p = Vector((random.uniform(min(xs), max(xs)), random.uniform(min(ys), max(ys))))
        if not inside(p, l): continue
        for k in range(3):
            a = random.uniform(0, 3.14); d = Vector((math.cos(a), math.sin(a))) * .025; h = random.uniform(.03, .075); j = Vector((random.uniform(-.07, .07), random.uniform(-.07, .07)))
            q = p + j; T.q('leaf', [(q.x - d.x, q.y - d.y, .061), (q.x + d.x, q.y + d.y, .061), (q.x + j.x * .4, q.y + j.y * .4, .062 + h)])
# shrub clumps on the lawns
ns = 0
for l in LAWNS.values():
    xs, ys = [p.x for p in l], [p.y for p in l]; got = 0
    for _ in range(80):
        p = Vector((random.uniform(min(xs), max(xs)), random.uniform(min(ys), max(ys))))
        if got >= 3 or not all(inside(p + Vector(o), l) for o in ((.8, 0), (-.8, 0), (0, .8), (0, -.8))) or not claim(p, None, .45): continue
        got += 1; ns += 1; half = random.choice(((0, .5), (0, .5), (.5, 1)))
        for _ in range(38):
            d = Vector((random.gauss(0, .22), random.gauss(0, .22), abs(random.gauss(.25, .14))))
            card(T, 'p_leaf', Vector((p.x, p.y, .3)) + d, random.uniform(.28, .46), *half)
print('SHRUBS', ns)

# ---------- checks ----------
bad = []
for i, a in enumerate(OBS):
    for b in OBS[i + 1:]:
        if a[0] != b[0]:
            g = gap(a, b)
            if .3 < g < .9: bad.append((a[0], b[0], round(g, 2), tuple(round(v, 1) for v in a[1]), tuple(round(v, 1) for v in b[1])))
for a in OBS:       # slots against the (possibly built-up) site edges
    for x, edge in ((a[1], None), (a[2], None)):
        for i in range(4):
            g = segd(x, Vector(QUAD[i]), Vector(QUAD[(i + 1) % 4])) - a[3]
            if .3 < g < .9 and i in (1, 3): bad.append((a[0], 'edge', round(g, 2), tuple(round(v, 1) for v in x)))
for x0, x1 in ((-12.4, -4.6), (4.6, 12.2)):
    for k in range(int((x1 - x0) / .4)):
        p = Vector((x0 + k * .4, 46.0))
        if any(segd(p, o[1], o[2]) < o[3] - .01 and o[3] > .15 for o in OBS): bad.append(('entrance blocked', round(p.x, 1)))
print('TRAPGAPS', len(bad), bad[:20]); print('COUNT benches', nb, 'lamps', nl, 'bins', nn)

lat = O.y / 110540 - 12.0835; lon = O.x / (math.cos(math.radians(-12.0835)) * 111320) - 77.0885
VIEWS.clear()
finish('media_luna', lat, lon, math.degrees(math.atan2(E.x, E.y)), {
    'entrance': ((8.5, 52, 1.7), 258, 58, -2), 'plaza': ((1.5, -6, 1.7), 100, 60, 3),
    'south': ((-11.5, -45, 1.7), 68, 60, 0), 'top': ((0, 0, 112), 0, 46, -90)})
# context ground for previews only (not exported)
ACC.clear(); C = Side('CTX', 0); C.q('asphalt', [(-60, -80, -.02), (60, -80, -.02), (60, 80, -.02), (-60, 80, -.02)])
ctx = flush(); root = sc.objects['ANCHOR_media_luna']
for o in ctx: o.parent = root
print('MATS_USED', len({m.name for o in sc.objects if o.type == 'MESH' and o.name[:3] in ('BLD', 'PRO') for m in o.data.materials}))
for v in sys.argv[sys.argv.index('--') + 3].split(','):
    if 'CAM_' + v in bpy.data.objects:
        sc.camera = bpy.data.objects['CAM_' + v]; sc.render.filepath = HERE + f'RENDER_{v}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', v)
