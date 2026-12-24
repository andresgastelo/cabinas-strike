"""Lima street props -> street_props.glb.   python -I tex/make_atlas.py   first, then
blender --background --factory-startup --python-exit-code 1 --python build_street_props.py -- ROOT 1 x
Front of every prop is -Y (Blender), origin at ground centre, metres."""
import sys; exec(open(sys.argv[sys.argv.index('--') + 1] + '/tools/kit.py', encoding='utf-8').read())
import bmesh
from mathutils import Matrix, noise as mnoise
HERE = ROOT + '/anchors/street_props'
mat('M_STREET_ATLAS', tex=HERE + '/tex/atlas.png', rough=.84)
mat('M_STREET_PLATE_BLANK', (.012, .055, .17), rough=.7)
AT = 'M_STREET_ATLAS'
NAMES = 'yellow green blue red white cream dkgrey grey alu rubber black wood wooddk concrete concdk soil leaf leaf2 bagblk bagblue orange banana apple mandarin lime glass brown teal rust card tarp amber'.split()
ART = dict(helados=(0,768,768,256), emol=(768,768,768,192), kiosk=(1536,768,512,128), mags=(0,1024,512,512), pare=(512,1024,384,384), paradero=(896,1024,512,384),
           manhole=(1408,1024,384,384), muni=(1792,1024,256,256), snacks=(0,1536,512,384), poster=(512,1536,384,512), vigil=(896,1536,512,160))
XF = [Matrix.Identity(4)]
class push:
    def __init__(s, loc=(0, 0, 0), rz=0, rx=0, ry=0): s.m = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
    def __enter__(s): XF.append(XF[-1] @ s.m)
    def __exit__(s, *a): XF.pop()
def auv(px, py): return (px / 2048, 1 - py / 2048)
def f(pts, sw, uv=None, m=AT):
    """polygon, counter-clockwise seen from outside. sw = colour strip, or art name with uv in 0..1."""
    W = [XF[-1] @ Vector(p) for p in pts]
    if m == AT:
        if sw in ART:
            x, y, w, h = ART[sw]; uv = [auv(x + 3 + a * (w - 6), y + h - 3 - b * (h - 6)) for a, b in uv]
        else:
            i = NAMES.index(sw); x, y = i % 16 * 128, i // 16 * 384; c = sum(W, Vector()) / len(W)
            n = (W[1] - W[0]).cross(W[2] - W[0]); k = 0 if abs(n.x) > abs(n.y) else 1; off = (c.x * 37.1 + c.y * 53.7 + c.z * 11.3) % 1
            uv = []
            for p in W:
                h = p[1 - k] - c[1 - k]; flat = (p.y - c.y) * 60 if abs(n.z) > max(abs(n.x), abs(n.y)) else 0; uv.append(auv(x + 64 + max(-54, min(54, h * 120 + (off - .5) * 60)), y + 376 - max(0, min(1, p.z / 2.6)) * 366 - max(-14, min(14, flat))))
    G.q(m, [tuple(p) for p in W], uv)
def fo(pts, n, sw):
    """flat polygon from unordered convex points, facing n"""
    P = [Vector(p) for p in pts]; n = Vector(n).normalized(); c = sum(P, Vector()) / len(P); a = (P[0] - c).normalized(); b = n.cross(a)
    P.sort(key=lambda p: math.atan2((p - c).dot(b), (p - c).dot(a))); f(P, sw)
def box(sw, x0, x1, y0, y1, z0, z1, skip=''):
    F = dict(F=[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], B=[(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)], L=[(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)],
             R=[(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], T=[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], D=[(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0)])
    for k, p in F.items():
        if k not in skip: f(p, sw)
def cbox(sw, x0, x1, y0, y1, z0, z1, c=.012):
    lo, hi = (x0, y0, z0), (x1, y1, z1)
    def pt(s, ax): return tuple((hi[i] if s[i] > 0 else lo[i]) - (0 if i == ax else s[i] * c) for i in range(3))
    S = [(a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    for ax in range(3):
        for sg in (-1, 1): n = [0, 0, 0]; n[ax] = sg; fo([pt(s, ax) for s in S if s[ax] == sg], n, sw)
    for a in range(3):
        for b in range(a + 1, 3):
            for sa in (-1, 1):
                for sb in (-1, 1): n = [0, 0, 0]; n[a] = sa; n[b] = sb; fo([pt(s, k) for s in S if s[a] == sa and s[b] == sb for k in (a, b)], n, sw)
    for s in S: fo([pt(s, k) for k in range(3)], s, sw)
def art(name, x0, x1, z0, z1, y, back=False, u=(0, 1), v=(0, 1)):
    uv = [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])]
    a, b = (x1, x0) if back else (x0, x1); f([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], name, uv)
def rod(sw, p0, p1, r0, r1=None, n=6, caps=True):
    r1 = r0 if r1 is None else r1; p0, p1 = Vector(p0), Vector(p1); t = (p1 - p0).normalized(); x = t.orthogonal().normalized(); y = t.cross(x)
    D = [math.cos(2 * math.pi * (i + .5) / n) * x + math.sin(2 * math.pi * (i + .5) / n) * y for i in range(n)]
    for i in range(n): j = (i + 1) % n; f([p0 + D[i] * r0, p0 + D[j] * r0, p1 + D[j] * r1, p1 + D[i] * r1], sw)
    if caps: f([p1 + d * r1 for d in D], sw); f([p0 + d * r0 for d in reversed(D)], sw)
def path(sw, P, r, n=5):
    for a, b in zip(P, P[1:]): rod(sw, a, b, r, n=n, caps=False)
def lathe(sw, c, prof, n=10, jit=0, sy=1.0):
    """profile [(r, z)] bottom to top; r=0 closes. sw may be a list, one per band."""
    R = []
    for r, z in prof:
        ring_ = []
        for i in range(n):
            a = 2 * math.pi * i / n; k = 1 + (mnoise.noise(Vector((c[0] * 3 + math.cos(a) * 1.7, c[1] * 3 + math.sin(a) * 1.7, z * 6))) * jit if jit else 0)
            ring_.append(Vector((c[0] + math.cos(a) * r * k, c[1] + math.sin(a) * r * k * sy, c[2] + z)))
        R.append(ring_)
    for k in range(len(prof) - 1):
        s = sw[k] if isinstance(sw, list) else sw
        for i in range(n):
            j = (i + 1) % n
            if prof[k][0] == 0: f([R[k][i], R[k + 1][j], R[k + 1][i]], s)
            elif prof[k + 1][0] == 0: f([R[k][i], R[k][j], R[k + 1][i]], s)
            else: f([R[k][i], R[k][j], R[k + 1][j], R[k + 1][i]], s)
def torus(sw, c, R, r, n=18, m=6, axis='x'):
    ax = Vector((1, 0, 0)) if axis == 'x' else Vector((0, 1, 0)); u = Vector((0, 1, 0)) if axis == 'x' else Vector((0, 0, 1)); v = ax.cross(u); c = Vector(c)
    P = lambda a, b: c + (math.cos(a) * u + math.sin(a) * v) * (R + r * math.cos(b)) + ax * r * math.sin(b)
    for i in range(n):
        for k in range(m):
            a, a1, b, b1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n, 2 * math.pi * (k + .5) / m, 2 * math.pi * (k + 1.5) / m
            f([P(a, b), P(a1, b), P(a1, b1), P(a, b1)], sw)
def wheel(c, R, tyre=.028, spokes=8, rim='alu'):
    """axle along X"""
    c = Vector(c); torus('rubber', c, R - tyre, tyre, 18, 5); torus(rim, c, R - tyre * 2.1, .011, 18, 3)
    rod('dkgrey', c - Vector((.05, 0, 0)), c + Vector((.05, 0, 0)), .03, n=6)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes; rod(rim, c + Vector(((-1) ** i * .03, 0, 0)), c + Vector((0, math.cos(a) * (R - tyre * 2), math.sin(a) * (R - tyre * 2))), .005, n=3, caps=False)

# ====================================================================== props
def heladero():
    for x in (-.45, .45): wheel((x, -.42, .27), .27)
    wheel((0, .80, .31), .31)
    rod('dkgrey', (-.45, -.42, .27), (.45, -.42, .27), .018)
    for x in (-.34, .34):
        path('blue', [(x, -.72, .42), (x, -.05, .42), (0, .12, .36)], .022); rod('blue', (x, -.42, .27), (x, -.42, .42), .02)
        path('yellow', [(x * .12 + (.055 if x > 0 else -.055), .80, .31), (x * .2, .62, .66)], .018)
    path('blue', [(0, .12, .36), (0, .44, .34), (0, .80, .31)], .022); path('blue', [(0, .44, .34), (0, .50, .80)], .022); path('blue', [(0, .12, .36), (0, .56, .66), (0, .72, .68)], .018)
    cbox('rubber', -.07, .07, .42, .66, .80, .86, .02)
    torus('dkgrey', (0, .44, .34), .09, .008, 12, 3)
    for s in (-1, 1): rod('dkgrey', (s * .02, .44, .34), (s * .11, .44 + s * .02, .34 - s * .14), .009); box('rubber', s * .11 - .05, s * .11 + .05, .40 + s * .02, .48 + s * .02, .33 - s * .14, .355 - s * .14)
    cbox('yellow', -.40, .40, -.80, -.08, .44, 1.00, .03)
    cbox('white', -.42, .42, -.82, -.06, 1.00, 1.06, .018)
    for x0, x1 in ((-.36, -.02), (.02, .36)): cbox('cream', x0, x1, -.74, -.14, 1.06, 1.085, .008); box('dkgrey', (x0 + x1) / 2 - .07, (x0 + x1) / 2 + .07, -.70, -.67, 1.085, 1.11)
    box('red', -.405, .405, -.805, -.075, .47, .50, 'TD')
    art('helados', -.36, .36, .60, .84, -.803)
    for s in (-1, 1):
        with push((s * .403, -.44, 0), rz=s * math.pi / 2): art('helados', -.30, .30, .62, .82, 0)
    for x in (-.30, .30): path('alu', [(x, -.08, .92), (x, .04, 1.02), (x, .12, 1.08)], .014)
    path('alu', [(-.40, .12, 1.08), (.40, .12, 1.08)], .014)
    for s in (-1, 1): rod('rubber', (s * .29, .12, 1.08), (s * .41, .12, 1.08), .022, n=6)
    lathe('alu', (.22, .12, 1.094), [(.04, 0), (.038, .022), (.022, .042), (0, .048)], 8)
    rod('alu', (-.33, -.12, .9), (-.33, -.12, 2.02), .016)
    with push((-.33, -.12, 2.0), rx=.09, ry=.07):
        n = 8
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; sw = 'yellow' if i % 2 else 'white'
            P = lambda t, r, z: (math.cos(t) * r, math.sin(t) * r, z)
            m = (a + b) / 2
            f([P(a, .78, -.02), P(b, .78, -.02), P(b, .42, .16), P(a, .42, .16)], sw); f([P(a, .42, .16), P(b, .42, .16), (0, 0, .26)], sw)
            f([P(a, .78, -.10), P(m, .76, -.12), P(b, .78, -.10), P(b, .78, -.02), P(a, .78, -.02)], 'red' if i % 2 else 'blue')
            rod('dkgrey', (0, 0, .03), P(a, .76, -.025), .006, n=3, caps=False)
        rod('dkgrey', (0, 0, .24), (0, 0, .34), .014)
def kiosk():
    cbox('concdk', -.92, .92, -.62, .62, 0, .09, .02)
    box('green', -.88, .88, .54, .58, .09, 2.18)
    for s in (-1, 1): box('green', s * .88 - .02, s * .88 + .02, -.56, .58, .09, 2.18)
    box('green', -.86, .86, -.56, -.52, .09, .92); box('wood', -.90, .90, -.70, -.50, .92, .96)
    for x in (-.86, -.02, .84): box('dkgrey', x, x + .025, -.575, -.55, .09, 2.0)
    box('red', -.90, .90, -.60, -.55, 1.98, 2.22); art('kiosk', -.84, .84, 1.99, 2.21, -.602)
    cbox('dkgrey', -1.0, 1.0, -.72, .70, 2.22, 2.28, .016); box('green', -.90, .90, -.59, .60, 2.17, 2.22)
    box('black', -.86, .86, .50, .53, .96, 2.0, 'B')
    for z in (.98, 1.30, 1.62):
        box('wooddk', -.86, .86, .28, .52, z - .02, z); art('snacks', -.82, .82, z, z + .29, .34, v={.98: (0, .333), 1.30: (.333, .667), 1.62: (.667, 1)}[z])
    for x in (-.62, -.3, .02):
        lathe('glass', (x, -.60, .96), [(.075, 0), (.085, .05), (.085, .15), (.05, .19)], 8); lathe('red', (x, -.60, 1.15), [(.055, 0), (.055, .03), (0, .034)], 8)
    with push((.45, -.60, .96), rx=-.45): art('mags', -.32, .32, .02, .30, 0, u=(0, 1), v=(0, .5))
    f([(-.84, -.565, .80), (-.84, -.565, .14), (.84, -.565, .14), (.84, -.565, .80)][::1], 'mags', [(0, .75), (0, .25), (1, .25), (1, .75)])
    for z in (.14, .47, .80): rod('alu', (-.84, -.58, z), (.84, -.58, z), .007, n=4)
    for s in (-1, 1):
        with push((s * .905, 0, 0), rz=s * math.pi / 2):
            art('mags', -.46, .46, 1.05, 1.85, 0, v=(.25, 1) if s < 0 else (0, .75))
            for z in (1.06, 1.33, 1.59): rod('alu', (-.48, -.012, z), (.48, -.012, z), .006, n=4)
def emoliente():
    for s in (-1, 1): wheel((s * .68, .08, .24), .24, .03, 8, 'dkgrey')
    rod('dkgrey', (-.68, .08, .24), (.68, .08, .24), .016)
    for x in (-.55, .55):
        for y in (-.30, .30): rod('alu', (x, y, .26 if y > 0 else 0), (x, y, .60), .018)
    cbox('alu', -.62, .62, -.36, .36, .56, .92, .02); cbox('grey', -.66, .66, -.40, .40, .92, .95, .008)
    box('green', -.58, .58, -.372, -.36, .60, .89); art('emol', -.54, .54, .61, .88, -.374)
    for x, r, h in ((-.40, .15, .34), (-.07, .14, .30), (.23, .12, .26)):
        lathe('alu', (x, .08, .95), [(r * .95, 0), (r, .04), (r, h), (r * 1.05, h + .015), (r * .6, h + .05), (0, h + .06)], 12)
        lathe('rubber', (x, .08, .95 + h + .055), [(.018, 0), (.028, .025), (0, .035)], 6)
        rod('brown', (x, .08 - r, 1.0), (x, .08 - r - .06, 1.0), .014)
    for i in range(5):
        x = -.48 + i * .14; lathe(['amber', 'amber', 'glass', 'red'], (x, -.26, .95), [(.038, 0), (.040, .14), (.016, .19), (.016, .22), (0, .225)], 8)
    lathe('white', (.46, -.25, .95), [(.030, 0), (.042, .22), (0, .22)], 8); lathe('white', (.52, -.12, .95), [(.030, 0), (.042, .16), (0, .16)], 8)
    lathe('tarp', (.46, .18, .95), [(.11, 0), (.14, .12), (.12, .12), (0, .07)], 10)
    for x in (-.62, .62):
        for y in (-.36, .36): rod('alu', (x, y, .9), (x, y, 2.0 if y > 0 else 1.92), .014)
    for x in (-.62, .62): rod('alu', (x, -.36, 1.92), (x, .36, 2.0), .012)
    for i in range(8):
        a, b = -.78 + i * .195, -.78 + (i + 1) * .195; sw = 'white' if i % 2 else 'tarp'
        f([(a, -.52, 1.91), (b, -.52, 1.91), (b, .02, 2.06), (a, .02, 2.06)], sw); f([(a, .02, 2.06), (b, .02, 2.06), (b, .48, 2.02), (a, .48, 2.02)], sw)
        f([(a, -.52, 1.82), ((a + b) / 2, -.52, 1.80), (b, -.52, 1.82), (b, -.52, 1.91), (a, -.52, 1.91)], sw)
    path('alu', [(-.62, .30, .86), (-.62, .52, .92), (.62, .52, .92), (.62, .30, .86)], .016)
    cbox('blue', -.3, .3, -.22, .25, .30, .56, .02)
def trash_bin():
    def ring_(hx, hy, z, cy=0): return [(-hx, cy - hy, z), (hx, cy - hy, z), (hx, cy + hy, z), (-hx, cy + hy, z)]
    def loft(sw, a, b):
        for i in range(4): j = (i + 1) % 4; f([a[i], a[j], b[j], b[i]], sw)
    B = ring_(.23, .27, .09, -.02); T = ring_(.285, .345, .94)
    loft('green', B, T); f(B[::-1], 'green')
    loft('green', ring_(.30, .362, .90), ring_(.305, .367, .955)); f(ring_(.30, .362, .90)[::-1], 'green')
    L0 = ring_(.312, .376, .955); L1 = ring_(.305, .37, .99); L2 = ring_(.23, .29, 1.045)
    loft('green', L0, L1); loft('green', L1, L2); f(L2, 'green'); f(L0[::-1], 'green')
    for x in (-.13, 0, .13):
        f([(x - .018, -.299, .13), (x + .018, -.299, .13), (x + .018, -.327, .56), (x - .018, -.327, .56)], 'green')
    with push((0, -.336, .745), rx=.0646): art('muni', -.13, .13, -.13, .13, 0)
    for s in (-1, 1):
        rod('rubber', (s * .20, .28, .11), (s * .29, .28, .11), .11, n=12); rod('grey', (s * .29, .28, .11), (s * .298, .28, .11), .045, n=8)
        rod('dkgrey', (s * .24, .34, .97), (s * .24, .43, 1.0), .018)
    rod('dkgrey', (-.27, .43, 1.0), (.27, .43, 1.0), .02, n=8); rod('dkgrey', (-.2, .28, .11), (.2, .28, .11), .012)
    box('dkgrey', -.2, .2, -.29, -.20, .0, .09)
def bags():
    for (x, y, r, h, sw) in ((-.30, .06, .30, .46, 'bagblk'), (.24, .12, .27, .52, 'bagblk'), (.02, -.22, .24, .36, 'bagblue'), (.48, -.20, .17, .27, 'white')):
        prof = [(0, 0), (r * .82, .004), (r * 1.06, h * .2), (r * .98, h * .42), (r * .74, h * .68), (r * .36, h * .86), (r * .11, h * .96), (r * .16, h * 1.02), (r * .22, h * 1.1), (0, h * 1.07)]
        lathe(sw, (x, y, 0), prof, 12, jit=.55)
        rod('red' if sw != 'white' else 'dkgrey', (x - r * .13, y, h * .965), (x + r * .13, y, h * .965), .012, n=5)
    with push((-.45, -.33, 0), rz=.4): box('card', -.2, .2, -.13, .13, .0, .025)
    for x, y, a in ((.3, -.45, 1.1), (-.1, -.48, 2.4)):
        with push((x, y, 0), rz=a): f([(-.07, -.05, .004), (.06, -.04, .012), (.04, .05, .03), (-.05, .03, .006)], 'white')
def bus_stop():
    for x in (-1.45, 1.45):
        rod('dkgrey', (x, .45, 0), (x, .45, 2.42), .045, n=8); path('dkgrey', [(x, .45, 2.25), (x, -.55, 2.52)], .028); path('dkgrey', [(x, .45, 1.9), (x, 0, 2.40)], .016)
        cbox('concdk', x - .1, x + .1, .35, .55, 0, .05, .012)
    with push((0, 0, 2.50), rx=-.13):
        cbox('teal', -1.65, 1.65, -.72, .66, 0, .045, .012); box('dkgrey', -1.65, 1.65, -.74, -.70, -.06, .045)
        for x in (-1.1, -.55, 0, .55, 1.1): box('teal', x - .012, x + .012, -.70, .64, .045, .065, 'D')
    for x0, x1 in ((-1.41, -.02), (.02, 1.41)):
        for z in (.62, 2.08): box('dkgrey', x0, x1, .43, .47, z, z + .05)
        box('dkgrey', x0, x0 + .05, .43, .47, .67, 2.08); box('dkgrey', x1 - .05, x1, .43, .47, .67, 2.08)
    box('grey', -1.37, -.07, .448, .462, .67, 2.08); box('dkgrey', .07, 1.37, .448, .462, .67, 2.08)
    art('poster', .24, 1.20, .73, 2.01, .444); art('paradero', -1.20, -.28, 1.20, 1.89, .444); art('poster', .24, 1.20, .73, 2.01, .466, back=True)
    for x in (-1.05, 0, 1.05): path('dkgrey', [(x, .43, .42), (x, .0, .42), (x, .0, 0)], .022); path('dkgrey', [(x, .16, .42), (x, .36, .80)], .016)
    for y in (-.02, .10, .22): cbox('wood', -1.25, 1.25, y, y + .09, .44, .475, .006)
    for y, z in ((.29, .62), (.34, .73)): cbox('wood', -1.25, 1.25, y, y + .03, z, z + .085, .006)
    rod('alu', (1.95, -.35, 0), (1.95, -.35, 2.75), .03, n=8)
    box('blue', 1.64, 2.26, -.405, -.383, 2.28, 2.75); art('paradero', 1.65, 2.25, 2.29, 2.74, -.408); art('paradero', 1.65, 2.25, 2.29, 2.74, -.380, back=True)
def stop_sign():
    rod('grey', (0, 0, 0), (0, 0, 2.62), .032, n=8); cbox('concdk', -.11, .11, -.11, .11, 0, .045, .012)
    R = .40; c = Vector((0, -.045, 2.42))
    A8 = [math.pi / 8 + i * math.pi / 4 for i in range(8)]
    front = [(math.cos(a) * R, -.045, 2.42 + math.sin(a) * R) for a in A8]; back = [(x, -.037, z) for x, y, z in front]
    f(front, 'pare', [(.5 + math.cos(a) * .495, .5 + math.sin(a) * .495) for a in A8]); f(back[::-1], 'grey')
    for i in range(8): j = (i + 1) % 8; f([front[i], back[i], back[j], front[j]], 'white')
    for z in (2.22, 2.55): box('dkgrey', -.05, .05, -.037, .036, z - .018, z + .018)
def street_sign():
    rod('dkgrey', (0, 0, 0), (0, 0, 2.55), .03, n=8); cbox('concdk', -.11, .11, -.11, .11, 0, .045, .012)
    lathe('dkgrey', (0, 0, 2.55), [(.04, 0), (.035, .03), (0, .05)], 8)
    x0, x1, z0, z1, t = .035, .835, 2.24, 2.50, .011
    for y, back in ((-t, False), (t, True)):
        a, b = (x1, x0) if back else (x0, x1)
        f([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], None, [(0, 0), (1, 0), (1, 1), (0, 1)], 'M_STREET_PLATE_BLANK')
    for za, zb in ((z0 - .014, z0), (z1, z1 + .014)): box('white', x0 - .014, x1 + .014, -.015, .015, za, zb)
    for xa, xb in ((x0 - .014, x0), (x1, x1 + .014)): box('white', xa, xb, -.015, .015, z0, z1)
    for z in (z0 + .04, z1 - .04): box('grey', -.04, .04, -.04, .04, z - .015, z + .015)
def speed_bump():
    n, L, hw, hh = 16, 6.0, .24, .075
    prof = [(math.cos(a) * hw, math.sin(a) ** .8 * hh if 0 < a < math.pi - 1e-6 else 0) for a in [math.pi - i * math.pi / 8 for i in range(9)]]
    for i in range(n):
        a, b = -L / 2 + i * L / n + .004, -L / 2 + (i + 1) * L / n - .004; sw = 'yellow' if i % 2 == 0 else 'black'
        e = .08
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            f([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], sw)
        f([(a, y, z) for y, z in reversed(prof)], sw); f([(b, y, z) for y, z in prof], sw)
        for y in (-.09, .09): rod('grey', ((a + b) / 2, y, .05), ((a + b) / 2, y, .08), .018, .012, n=6)
def manhole():
    n = 24; R = .33
    A_ = [2 * math.pi * i / n for i in range(n)]
    f([(math.cos(a) * R, math.sin(a) * R, .018) for a in A_], 'manhole', [(.5 + math.cos(a) * .5, .5 + math.sin(a) * .5) for a in A_])
    lathe('concdk', (0, 0, 0), [(.44, 0), (.40, .014), (.345, .016), (.33, .018)], n)
def chair():
    W_ = 'white'
    for s in (-1, 1):
        rod(W_, (s * .25, -.24, 0), (s * .20, -.19, .44), .017, .026, n=6); rod(W_, (s * .25, .28, 0), (s * .20, .19, .44), .017, .026, n=6)
        path(W_, [(s * .20, .19, .43), (s * .21, .25, .66), (s * .20, .29, .85)], .022, 6)
        path(W_, [(s * .235, -.20, .44), (s * .255, -.19, .63), (s * .25, .22, .66)], .017, 5)
        cbox(W_, s * .255 - .035, s * .255 + .035, -.21, .23, .645, .668, .007)
    cbox(W_, -.23, .23, -.23, .22, .43, .455, .008)
    for x in (-.09, 0, .09):
        with push((x, .205, .455), rx=-.22): box(W_, -.024, .024, -.006, .006, 0, .34)
    path(W_, [(-.20, .29, .83), (-.11, .305, .865), (0, .31, .875), (.11, .305, .865), (.20, .29, .83)], .026, 6)
    for z in (.452,):
        for y in (-.14, -.05, .04, .13): box('grey', -.17, .17, y, y + .012, z, z + .0045, 'D')
def crate(sw_fruit, n, seed):
    rnd = random.Random(seed); w, d, h = .50, .36, .27
    for x in (-w / 2, w / 2 - .03):
        for y in (-d / 2, d / 2 - .03): box('wooddk', x, x + .03, y, y + .03, 0, h)
    for z in (.01, .10, .19):
        box('wood', -w / 2, w / 2, -d / 2 - .012, -d / 2, z, z + .065); box('wood', -w / 2, w / 2, d / 2, d / 2 + .012, z, z + .065)
        box('wood', -w / 2 - .012, -w / 2, -d / 2, d / 2, z, z + .065); box('wood', w / 2, w / 2 + .012, -d / 2, d / 2, z, z + .065)
    box('wooddk', -w / 2, w / 2, -d / 2, d / 2, .0, .012)
    f([(-w / 2, -d / 2, .20), (w / 2, -d / 2, .20), (w / 2, d / 2, .20), (-w / 2, d / 2, .20)], sw_fruit)
    for i in range(n):
        x = -.19 + (i % 5) * .095 + rnd.uniform(-.012, .012); y = -.11 + (i // 5 % 3) * .11 + rnd.uniform(-.015, .015); z = .205 + (i // 15) * .06 + rnd.uniform(0, .02); r = rnd.uniform(.042, .052)
        if i >= 15: x = -.14 + (i - 15) * .095; y = rnd.uniform(-.05, .05); z = .265
        lathe(sw_fruit, (x, y, z), [(0, -r * .85), (r * .9, -r * .35), (r * .9, r * .35), (0, r * .85)], 6)
def crates():
    with push((-.29, 0, 0), rz=.05): crate('mandarin', 19, 1)
    with push((.30, .03, 0), rz=-.08): crate('apple', 17, 2)
    with push((-.02, .05, .272), rz=.14): crate('lime', 18, 3)
    with push((.36, -.36, 0), rz=-.5):
        cbox('card', -.19, .19, -.13, .13, 0, .10, .008)
        for k in range(5):
            x = -.13 + k * .065; path('banana', [(x, -.10, .12), (x + .012, -.02, .145), (x + .018, .07, .14), (x + .01, .11, .12)], .022, 5)
def cones():
    for x, y, a in ((-.34, .06, .2), (.08, -.12, -.35), (.46, .14, .6)):
        with push((x, y, 0), rz=a):
            cbox('black', -.19, .19, -.19, .19, 0, .038, .012)
            z = [.038, .06, .30, .41, .50, .58, .72]; r = [.135, .125, .091, .075, .062, .050, .028]
            lathe(['orange', 'orange', 'white', 'orange', 'white', 'orange'], (0, 0, 0), list(zip(r, z)), 12)
            lathe('black', (0, 0, .72), [(.028, 0), (.022, .012), (0, .012)], 12)
def bench():
    for x in (-.75, 0, .75):
        cbox('concrete', x - .05, x + .05, -.24, .24, 0, .09, .015); cbox('concrete', x - .04, x + .04, -.20, .18, .08, .41, .012)
        with push((x, .16, .40), rx=-.2): cbox('concrete', -.035, .035, -.03, .035, 0, .48, .01)
    for y in (-.23, -.085, .06): cbox('wood', -.88, .88, y, y + .125, .41, .452, .007)
    for z in (.14, .31):
        with push((0, .16, .40), rx=-.2): cbox('wood', -.88, .88, -.065, -.03, z, z + .13, .007)
def planter():
    for y0, y1 in ((-.25, -.19), (.19, .25)): cbox('concrete', -.62, .62, y0, y1, .04, .45, .016)
    for x0, x1 in ((-.62, -.56), (.56, .62)): cbox('concrete', x0, x1, -.195, .195, .04, .448, .012)
    box('concdk', -.57, .57, -.21, .21, 0, .06)
    f([(-.57, -.2, .39), (.57, -.2, .39), (.57, .2, .39), (-.57, .2, .39)], 'soil')
    rnd = random.Random(5)
    for cx, cy, rr, hh in ((-.38, 0, .17, .30), (-.06, .02, .20, .42), (.27, -.02, .18, .32), (.47, .03, .11, .20)):
        rod('wooddk', (cx, cy, .39), (cx, cy, .39 + hh * .6), .012, n=4, caps=False)
        for i in range(70):
            a = rnd.uniform(0, 6.28); r = rnd.random() ** .5 * rr; z = .41 + rnd.random() * hh * (1 - (r / rr) ** 2 * .5); p = Vector((cx + math.cos(a) * r, cy + math.sin(a) * r * .9, z))
            b = rnd.uniform(0, 6.28); u = Vector((math.cos(b), math.sin(b), rnd.uniform(-.3, .6))) * .055; v = Vector((-math.sin(b), math.cos(b), rnd.uniform(-.2, .4))) * .028
            f([p - u, p - v, p + u, p + v], 'leaf' if i % 3 else 'leaf2')
def booth():
    h = .68
    cbox('concdk', -.74, .74, -.74, .74, 0, .10, .025)
    for y0, y1 in ((-h, -h + .05), (h - .05, h)): box('cream', -h, h, y0, y1, .10, 1.05); box('cream', -h, h, y0, y1, 2.02, 2.34); box('blue', -h - .003, h + .003, y0 - .003, y1 + .003, .10, .45, 'D')
    for x0, x1 in ((-h, -h + .05), (h - .05, h)): box('cream', x0, x1, -h + .05, h - .05, .10, 1.05); box('cream', x0, x1, -h + .05, h - .05, 2.02, 2.34); box('blue', x0 - .003, x1 + .003, -h + .05, h - .05, .10, .45, 'D')
    for x in (-h, h - .07):
        for y in (-h, h - .07): box('cream', x, x + .07, y, y + .07, 1.05, 2.02, 'TD')
    for rz in (0, math.pi / 2, math.pi, -math.pi / 2):
        with push(rz=rz):
            if rz == math.pi / 2:
                box('brown', -.36, .36, -h - .016, -h, .10, 2.02); box('glass', -.26, .26, -h - .02, -h - .016, 1.20, 1.88, 'B'); box('alu', .25, .29, -h - .045, -h - .016, 1.02, 1.08)
                box('cream', -.61, -.36, -h + .005, -h + .04, 1.05, 2.02); box('cream', .36, .61, -h + .005, -h + .04, 1.05, 2.02)
            else:
                box('glass', -.61, .61, -h + .03, -h + .04, 1.05, 2.02, 'BTD')
                for x in (-.61, -.01, .59): box('dkgrey', x, x + .022, -h + .005, -h + .03, 1.05, 2.02, 'TD')
                for z in (1.05, 1.74, 2.0): box('dkgrey', -.61, .61, -h + .002, -h + .03, z, z + .022)
                box('alu', -.62, .62, -h - .045, -h + .01, 1.015, 1.055)
    art('vigil', -.56, .56, 2.04, 2.32, -h - .006)
    cbox('dkgrey', -.90, .90, -.92, .86, 2.34, 2.43, .02); box('corr' if False else 'grey', -.76, .76, -.78, .72, 2.43, 2.47, 'D')
    lathe('amber', (.55, -.62, 2.47), [(.05, 0), (.045, .06), (0, .09)], 8)
    box('dkgrey', -.35, .05, -.12, .22, .10, .55); box('wooddk', .2, .6, -.5, -.15, .99, 1.02)

PROPS = [('HELADERO_CART', heladero), ('KIOSK', kiosk), ('EMOLIENTE_CART', emoliente), ('TRASH_BIN', trash_bin), ('TRASH_BAGS', bags), ('BUS_STOP', bus_stop), ('STOP_SIGN', stop_sign), ('STREET_SIGN', street_sign),
         ('SPEED_BUMP', speed_bump), ('MANHOLE', manhole), ('PLASTIC_CHAIR', chair), ('CRATES', crates), ('CONES', cones), ('BENCH', bench), ('PLANTER', planter), ('SECURITY_BOOTH', booth)]
G = Side('PROP', 0); made = []
for name, fn in PROPS:
    G.g = 'PROP_' + name; fn(); obs = flush()
    if len(obs) > 1:
        with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs): bpy.ops.object.join()
    o = obs[0]; o.name = G.g; o.data.name = G.g
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0002)
    for fc in bm.faces: fc.smooth = True
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(42)
    bm.to_mesh(o.data); bm.free()
    # ground-centre origin: centre the footprint in X/Y, lowest point on z=0 (signs keep their pole at the origin)
    V = o.data.vertices; lo = [min(v.co[i] for v in V) for i in range(3)]; hi = [max(v.co[i] for v in V) for i in range(3)]
    keep = name in ('STOP_SIGN', 'STREET_SIGN', 'BUS_STOP')
    o.data.transform(Matrix.Translation((0 if keep else -(lo[0] + hi[0]) / 2, 0 if keep else -(lo[1] + hi[1]) / 2, -lo[2])))
    made.append(o)
OUT = HERE + '/street_props.glb'
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=85, export_cameras=False, export_lights=False); print('SAVED', os.path.getsize(OUT) // 1024, 'KB', len(made))
