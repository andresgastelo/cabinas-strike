"""Walk-in cabina de internet. blender --background --factory-startup --python-exit-code 1 --python build_cabina.py -- ROOT 1 x
Facade looks to -Y, X -4..4, Y 0..12, floor Z = 0, metres. Writes only inside ROOT/anchors/cabina."""
import sys, json, math, random; exec(open(sys.argv[sys.argv.index('--') + 1] + '/tools/kit.py', encoding='utf-8').read())
OUT = ROOT + '/anchors/cabina/'; T_ = OUT + 'tex/'; AT = json.load(open(T_ + 'atlas.json')); random.seed(5); U = random.uniform
# ---------- 13 materials ----------
for n, rough, metal, tile, nrm in (('brick', .95, 0, 1.8, 1), ('conc', .95, 0, 3, 0), ('ceil', .95, 0, 4, 0), ('floor', .55, 0, 2.4, 1), ('wallin', .7, 0, 1, 0), ('facade', .9, 0, 1, 0)):
    mat('CAB_' + n, tex=T_ + n + '.jpg', nrm=T_ + n + '_n.jpg' if nrm else None, rough=rough, metal=metal, tile=tile)
mat('CAB_atlas', tex=T_ + 'atlas.png', rough=.78); mat('CAB_plastic', tex=T_ + 'atlas.png', rough=.38); mat('CAB_metal', tex=T_ + 'atlas.png', rough=.42, metal=.55)
mat('CAB_screen', tex=T_ + 'atlas.png', rough=.2, emit=1.5); mat('CAB_tube', (.95, .97, .92), .3); mat('CAB_darkglass', (.05, .065, .07), .08); mat('CAB_clearglass', (.62, .74, .72), .06)
b = MATS['CAB_tube'].node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (.93, 1, .90, 1); b.inputs['Emission Strength'].default_value = 6
m = MATS['CAB_clearglass']; m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .16; m.surface_render_method = 'BLENDED'
KITMAP = dict(alu='c_alu+m', iron='c_iron', conc='CAB_conc', concr='CAB_conc', room='c_room', curt='c_curt', curt2='c_curt2', curt3='c_curt3', glass='CAB_darkglass', cable='c_cable')
SUF = {'': 'CAB_atlas', 'p': 'CAB_plastic', 'm': 'CAB_metal', 's': 'CAB_screen'}

class F(Side):
    """Kit Side with offset + yaw (nestable). Material 'item' or 'item+p|m|s' goes to the atlas; 'CAB_*' is a real material."""
    def __init__(s, g, x=0, y=0, z=0, yaw=0, parent=None): s.g, s.p, s.o3, s.c, s.k = g, parent, (x, y, z), math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    def T(s, p):
        x, y, z = p; q = (s.o3[0] + x * s.c - y * s.k, s.o3[1] + x * s.k + y * s.c, s.o3[2] + z); return s.p.T(q) if s.p else q
    def sub(s, x=0, y=0, z=0, yaw=0, g=None): return F(g or s.g, x, y, z, yaw, s)
    def on(s, g): f = F(g); f.p, f.o3, f.c, f.k = s.p, s.o3, s.c, s.k; return f
    def q(s, m, pts, uv=None):
        if m != 'CAB_floor' and all(abs(s.T(p)[2]) < 1e-6 for p in pts): return     # undersides lying on the floor would flicker
        m = KITMAP.get(m, m); a, b, c = (Vector(p) for p in pts[:3]); n = (b - a).cross(c - b); k = max(range(3), key=lambda i: abs(n[i]))
        h = [p[1] if k == 0 else p[0] for p in pts]; v = [p[1] if k == 2 else p[2] for p in pts]
        if m.startswith('CAB_'):
            if m == 'CAB_wallin': uv = [((h[i] + (1.3 if k == 0 else 0)) / 5.4, v[i] / 2.7 if k != 2 else .9) for i in range(len(pts))]
            elif m == 'CAB_facade': uv = [((h[i] + 4 if k != 0 else pts[i][0] + 4 + pts[i][1] * .5) / 8, (v[i] if k != 2 else pts[i][2] - .02 + pts[i][1] * .3) / 9.15) for i in range(len(pts))]
            elif uv is None or m in ('CAB_conc',): t = TILE[m]; uv = [(h[i] / t, v[i] / t) for i in range(len(pts))]
            real = m
        else:
            m, _, suf = m.partition('+'); u0, v0, u1, v1, met, asp = AT[m]; real = SUF[suf]
            h0, hr, z0, vr = min(h), max(max(h) - min(h), 1e-6), min(v), max(max(v) - min(v), 1e-6)
            if m.startswith('c_'): e = [(.2 + .6 * (h[i] - h0) / hr, .12 + .76 * (v[i] - z0) / vr) for i in range(len(pts))]
            elif met:                                   # wood: true scale, random window of the sheet, grain along the long side
                sw = vr > hr; A_, B_, a_, b_ = (v, h, z0, h0) if sw else (h, v, h0, z0); L, W = (vr, hr) if sw else (hr, vr); L_, W_ = max(met, L), max(met, W); r1, r2 = U(0, 1 - L / L_), U(0, 1 - W / W_); e = [(r1 + (A_[i] - a_) / L_, r2 + (B_[i] - b_) / W_) for i in range(len(pts))]
            else: e = uv or [((h[i] - h0) / hr, (v[i] - z0) / vr) for i in range(len(pts))]
            uv = [(u0 + (u1 - u0) * x, v0 + (v1 - v0) * y) for x, y in e]
        V, Fc, Uv = ACC.setdefault((s.g, real), ([], [], [])); i = len(V); V += [s.T(p) for p in pts]; Fc.append(tuple(range(i, i + len(pts)))); Uv += uv
    def pic(s, m, u0, u1, z0, z1, d): s.q(m, [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    def loft(s, m, A, B, caps=(1, 1)):
        n = len(A)
        for i in range(n): j = (i + 1) % n; s.q(m, [A[i], A[j], B[j], B[i]])
        if caps[0]: s.q(m, A[::-1])
        if caps[1]: s.q(m, B)
    def cbox(s, m, u0, u1, d0, d1, z0, z1, c=.015):      # box with chamfered vertical and top edges
        R = lambda e, z, k: [(u0 + e + k, d0 + e, z), (u1 - e - k, d0 + e, z), (u1 - e, d0 + e + k, z), (u1 - e, d1 - e - k, z), (u1 - e - k, d1 - e, z), (u0 + e + k, d1 - e, z), (u0 + e, d1 - e - k, z), (u0 + e, d0 + e + k, z)]
        s.loft(m, R(0, z0, c), R(0, z1 - c, c), (1, 0)); s.loft(m, R(0, z1 - c, c), R(c, z1, c * .5), (0, 1))
    def tube(s, P, r, m, n=5):
        global G; o = G; G = s; tube(P, r, m, n); G = o
    def cable(s, a, b, sag, r=.006, m='c_cable', k=8): s.tube([tuple(a[j] + (b[j] - a[j]) * t / k - (sag * 4 * (t / k) * (1 - t / k) if j == 2 else 0) for j in range(3)) for t in range(k + 1)], r, m, 4)

SH = F('BLD_CABINA_Shell'); UP = F('BLD_CABINA_Upper'); DF = F('DECO_CABINA_Facade'); DI = F('DECO_CABINA_Interior'); CB = F('DECO_CABINA_Cables'); TB = F('DECO_CABINA_Tubes')
CO = F('PROP_CABINA_Counter'); FX = F('PROP_CABINA_Fixtures'); ST = F('PROP_CABINA_Stations'); CH = F('PROP_CABINA_Chairs')
H0, FH, TOP, HC, B_ = 2.9, 2.65, 8.2, 2.7, 12.0; IX = 3.82; YM = 8.7; CX = (.9, 2.35); XB = (1.0, 2.2)
DOOR, WINB, OPEN = (-3.72, -2.92, 0, 2.15), (-2.6, -1.0, 1.0, 2.2), (0, 3.2, 0, 2.5)
# ---------- shell ----------
SH.wall('CAB_facade', -4, 4, 0, H0, [DOOR, WINB, OPEN], 0, .2)
def inner(p0, p1, holes=(), z1=HC, m='CAB_wallin'):    # inside skin from p0 to p1, visible from the left of the direction; holes in metres along it
    L = math.dist(p0, p1); f = SH.sub(*p0, 0, math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))); f.wall(m, 0, L, 0, z1, list(holes), 0, 0)
sx = -2.85; sy = 3.7
inner((IX, .2), (sx, .2), [(IX - 3.2, IX, 0, 2.5), (IX + 1.0, IX + 2.6, 1.0, 2.2)]); inner((sx, .2), (sx, sy)); inner((sx, sy), (-IX, sy)); inner((-IX, sy), (-IX, YM))
inner((-IX, YM), (IX, YM), [(CX[0] + IX, CX[1] + IX, 0, 2.2)]); inner((IX, YM), (IX, .2))
inner((CX[0], YM + .14), (CX[0], 11.8)); inner((CX[1], 11.8), (CX[1], YM + .14)); inner((CX[0], 11.8), (CX[1], 11.8), [(XB[0] - CX[0], XB[1] - CX[0], 0, 2.15)])
for x, a, b in ((CX[0], 0, 1), (CX[1], 1, 0)): SH.q('CAB_wallin', [(x, YM + .14 * a, 0), (x, YM + .14 * b, 0), (x, YM + .14 * b, 2.7), (x, YM + .14 * a, 2.7)])
SH.q('CAB_wallin', [(CX[0], YM + .14, 2.2), (CX[1], YM + .14, 2.2), (CX[1], YM, 2.2), (CX[0], YM, 2.2)]); SH.face('CAB_wallin', *CX, 2.2, 2.7, YM + .14)
SH.q('CAB_floor', [(-4, 0, 0), (4, 0, 0), (4, B_, 0), (-4, B_, 0)]); SH.q('CAB_ceil', [(-4, B_, HC), (4, B_, HC), (4, .0, HC), (-4, .0, HC)])
R = SH.sub(4, B_, 0, 180); R.wall('CAB_brick', 0, 8, 0, TOP + .95, [(4 - XB[1], 4 - XB[0], 0, 2.15)], .03, .17)       # back wall, exit is an open doorway
for x, s_ in ((-3.97, 1), (3.97, -1)):
    P = [(x, B_ - .03, 0), (x, 0, 0), (x, 0, TOP + .95), (x, B_ - .03, TOP + .95)]; SH.q('CAB_brick', P if s_ == 1 else P[::-1]); a, b = sorted((x, x - s_ * .03))
    for y in (0, 3.9, 7.8, 11.7): SH.box('CAB_conc', a, b, y, y + .3, 0, TOP + .35)
    for z in (H0, H0 + FH, TOP): SH.box('CAB_conc', a, b, .3, 11.7, z - .26, z)
for x in (-4, 3.7): SH.box('CAB_conc', x, x + .3, B_ - .03, B_, 0, TOP + .35)
for z in (H0, H0 + FH, TOP): SH.box('CAB_conc', -3.7, 3.7, B_ - .03, B_, z - .26, z)
# ---------- upper floors and roof ----------
UW = [(-3.3, -1.1), (.9, 3.2)]
for f in (0, 1):
    z = H0 + f * FH; UP.wall('CAB_facade', -4, 4, z, z + FH, [(a, b, z + 1, z + 2.2) for a, b in UW], 0, .2)
    for a, b in UW:
        c, e = z + 1, z + 2.2; D = DF; D.face('c_room', a, b, c, e, .5); n = 3; w = (b - a) / n; cm = random.choice(('c_curt', 'c_curt3', 'c_curt2')); x, i = a, 0
        for xx in (a, b): D.q('c_room', [(xx, .2, c), (xx, .5, c), (xx, .5, e), (xx, .2, e)])
        D.q('c_room', [(a, .2, e), (b, .2, e), (b, .5, e), (a, .5, e)])
        while x < a + (b - a) * (.55, 1, .8, .95)[f * 2 + (a > 0)] - .01: y = min(x + .11, b); p, r = (.27, .33) if i % 2 else (.33, .27); D.q(cm, [(x, p, c), (y, r, c), (y, r, e), (x, p, e)]); x = y; i += 1
        D.face('CAB_clearglass', a, b, c, e, .17)
        for i in range(n + 1): D.box('c_white', max(a, a + i * w - .025), min(b, a + i * w + .025), .14, .18, c, e)
        for q in (c, e - .05): D.box('c_white', a, b, .14, .18, q, q + .05)
        UP.box('CAB_conc', a - .08, b + .08, -.06, .12, c - .08, c)
        x = a - .02                                             # bars with a belly at the bottom, as the smiths make them
        while x < b + .05: D.box('c_iron', x - .008, x + .008, -.10, -.084, c - .02, e + .05); x += .135
        for q in (c + .02, c + .42, (c + e) / 2 + .2, e): D.box('c_iron', a - .04, b + .04, -.105, -.08, q - .011, q + .011)
        for q in (c + .02, e):
            for x in (a - .03, b + .03): D.box('c_iron', x - .01, x + .01, -.10, 0, q - .01, q + .01)
    UP.box('CAB_conc', -4, 4, -.06, 0, z + FH - .1, z + FH + .06)
UP.face('CAB_facade', -4, 4, TOP, TOP + .95, 0); UP.box('CAB_conc', -4, 4, -.05, .15, TOP + .95, TOP + 1.03); UP.q('CAB_conc', [(-3.97, 0, TOP + .02), (3.97, 0, TOP + .02), (3.97, B_ - .03, TOP + .02), (-3.97, B_ - .03, TOP + .02)])
UP.box('CAB_brick', .2, 3.7, 6, 10.8, TOP, TOP + 2.3); UP.box('CAB_conc', .05, 3.85, 5.85, 10.95, TOP + 2.3, TOP + 2.42); UP.pic('mdoor', 1.2, 2.1, TOP + .02, TOP + 2.0, 5.985)
UP.box('CAB_brick', -2.9, -1.5, 1.6, 3.0, TOP, TOP + 1.15); UP.box('CAB_conc', -3.0, -1.4, 1.5, 3.1, TOP + 1.15, TOP + 1.25)
tz = TOP + 1.25; prof = [(.0, .55), (.12, .58), (.42, .55), (.47, .58), (.80, .55), (.85, .58), (1.14, .55), (1.30, .42), (1.36, .22), (1.44, .22)]
for (a, r0), (b, r1) in zip(prof, prof[1:]):
    N = 20; ring_ = lambda r, z: [(-2.2 + r * math.cos(i * 2 * math.pi / N), 2.3 + r * math.sin(i * 2 * math.pi / N), z) for i in range(N)]; DF.loft('c_tank+p', ring_(r0, tz + a), ring_(r1, tz + b), (0, b > 1.4))
DF.tube([(-1.62, 2.3, tz + .1), (-1.3, 2.3, tz + .1), (-1.3, 2.3, TOP + .06), (-1.3, .3, TOP + .06)], .016, 'c_white', 6)
for x in (-3.85, -3.72, 3.72, 3.85): DF.tube([(x, .1, TOP + 1), (x + U(-.04, .04), .1, TOP + U(1.5, 1.9))], .008, 'c_rust', 4)
DF.cable((-3.6, 5, TOP + 1.7), (.2, 6.3, TOP + 1.9), .12, .004)
for k, c in enumerate(('c_white', 'c_blue', 'c_red', 'c_curt')): x = -3.1 + k * .75; z = TOP + 1.68 - .1 * math.sin((k + .5) * .8); y = 5.02 + (x + 3.6) * .34; DF.q(c, [(x, y, z - U(.5, .8)), (x + .5, y + .17, z - U(.5, .8)), (x + .5, y + .17, z), (x, y, z)])
DF.tube([(3.0, 6.4, TOP + 2.4), (3.0, 6.4, TOP + 4.0)], .016, 'c_alu+m'); [DF.tube([(3 - w, 6.4 + i * .16, TOP + 3.9), (3 + w, 6.4 + i * .16, TOP + 3.9)], .007, 'c_alu+m', 4) for i, w in enumerate((.42, .36, .32, .28, .24))]; DF.tube([(3, 6.3, TOP + 3.9), (3, 7.1, TOP + 3.9)], .01, 'c_alu+m', 4)
# ---------- facade fittings ----------
D = DF; sh = D.sub(0, -.075, 2.62, 0); bx = SH.sub(0, 0, 0); bx.box('c_wtrim', -3.8, 3.75, -.06, 0, 2.6, 3.32); D.pic('sign', -3.75, 3.7, 2.63, 3.29, -.068)
for x in (-2.4, 0, 2.4): D.tube([(x, 0, 3.42), (x, -.25, 3.60), (x, -.5, 3.56)], .012, 'c_iron', 5); D.loft('c_iron', [(x + .04 * math.cos(a), -.5 + .04 * math.sin(a), 3.58) for a in [i * math.pi / 5 for i in range(10)]], [(x + .11 * math.cos(a), -.5 + .11 * math.sin(a), 3.48) for a in [i * math.pi / 5 for i in range(10)]], (0, 0)); TB.box('CAB_tube', x - .035, x + .035, -.535, -.465, 3.47, 3.53)
bl = D.sub(3.86, -.12, 3.62, 90); [bl.box('c_blue', -.62, .0, -.05, .05, -.0, 1.12), bl.pic('blade', .0, -.62, 0, 1.12, .053), bl.pic('blade', -.62, .0, 0, 1.12, -.053)]
for z in (3.75, 4.6): D.box('c_iron', 3.84, 3.87, -.14, 0, z, z + .03)
a, b = OPEN[:2]                                                 # raised shutter: last slats, bottom rail, side channels, coil housing
s_ = SH.sub(0, .06); z = 2.36
while z < 2.52: s_.q('c_galv+m', [(a, 0, z), (b, 0, z), (b, .02, z + .035), (a, .02, z + .035)]); s_.q('c_galv+m', [(a, .02, z + .035), (b, .02, z + .035), (b, 0, z + .07), (a, 0, z + .07)]); z += .07
s_.box('c_galv+m', a, b, -.015, .035, 2.31, 2.36); [s_.box('c_iron', x, x + .05, -.02, .05, 0, 2.5) for x in (a, b - .05)]; [D.box('c_iron', x, x + .12, .03, .05, 2.33, 2.35) for x in (.7, 2.4)]
SH.box('c_galv+m', a - .1, b + .1, .2, .62, 2.36, HC); DI.box('CAB_conc', a, b, .0, .2, .001, .004)
SH.box('c_iron', DOOR[0], DOOR[1], .1, .14, 0, 2.15); SH.pic('mdoor', DOOR[0] + .03, DOOR[1] - .03, .01, 2.12, .098); D.box('c_brass+m', -3.02, -2.98, .05, .1, 1.0, 1.12); D.box('c_white', -2.86, -2.78, -.025, 0, 1.3, 1.45)
a, b, c, e = WINB; D.face('CAB_clearglass', a, b, c, e, .12); [D.box('c_alu+m', x - .02, x + .02, .09, .13, c, e) for x in (a + .02, (a + b) / 2, b - .02)]; [D.box('c_alu+m', a, b, .09, .13, q, q + .04) for q in (c, e - .04)]; SH.box('CAB_conc', a - .06, b + .06, -.05, .2, c - .07, c); SH.box('c_glassy', a, b, .12, .14, c, e) if 0 else None
x = a - .02
while x < b + .04: SH.box('c_iron', x - .009, x + .009, -.05, -.032, c - .03, e + .04); x += .13
for q in (c, (c + e) / 2, e): SH.box('c_iron', a - .05, b + .05, -.055, -.03, q - .012, q + .012)
def poster(f, n, u, z, w=.42, d=-.012, tilt=0):
    h = w / AT[n][5]; t = math.radians(tilt); R_ = lambda p, q: (u + p * math.cos(t) - q * math.sin(t), d - U(0, .004), z + p * math.sin(t) + q * math.cos(t)); f.q(n, [R_(-w / 2, -h / 2), R_(w / 2, -h / 2), R_(w / 2, h / 2), R_(-w / 2, h / 2)], [(0, 0), (1, 0), (1, 1), (0, 1)])
poster(D, 'p_hour', -.5, 1.72, .62, tilt=1.2); poster(D, 'p_price', -.5, .98, .40, tilt=-1); poster(D, 'p_night', 3.6, 1.62, .52, tilt=-1.5); poster(D, 'p_tel', 3.6, .98, .34, tilt=2); poster(D, 'p_game0', -1.28, 1.92, .30, .112, 2); poster(D, 'p_game2', -2.3, 1.9, .30, .112, -2); [D.box('c_paper', u - .155, u + .155, .113, .117, z - .215, z + .215) for u, z in ((-1.28, 1.92), (-2.3, 1.9))]
D.box('c_grey', -3.94, -3.76, -.09, 0, 1.2, 1.62); D.tube([(-3.85, -.04, 1.62), (-3.85, -.04, 2.6)], .014, 'c_white', 6)          # meter box
for i in range(3): D.cable((-3.9 + i * .05, -.02, 3.4 + i * .5), (3.6 - i * .2, -.02, 3.38 + i * .06), .10 + i * .05, .007, k=12)
D.tube([(3.55, -.02, 3.4), (3.55, -.02, 9.1)], .012, 'c_cable', 4); D.tube([(-.05, -.03, 3.5), (-.02, -.03, 5.4), (-.05, -.03, 9.1)], .025, 'c_grey', 6)
# a-frame price board leaning on the wall, bottle crates
# ---------- lights ----------
EMP = []
def empty(n, x, y, z, yaw=0, t='PLAIN_AXES'): o = bpy.data.objects.new(n, None); sc.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler[2] = math.radians(yaw); o.empty_display_size = .3; o.empty_display_type = t; EMP.append(o)
TUBES = [(1.5, 1.9, 0), (-1.75, 1.6, 0), (-1.95, 5.4, 90), (1.95, 5.4, 90), (0, 7.8, 0), (1.62, 10.2, 90)]
for i, (x, y, r) in enumerate(TUBES):
    f = DI.sub(x, y, 0, r); f.box('c_white', -.63, .63, -.06, .06, HC - .06, HC); f.box('c_white', -.62, -.585, -.02, .02, HC - .12, HC - .06); f.box('c_white', .585, .62, -.02, .02, HC - .12, HC - .06); TB.sub(x, y, 0, r).tube([(-.585, 0, HC - .10), (.585, 0, HC - .10)], .016, 'CAB_tube', 8); empty(f'LIGHT_{i + 1:02d}', x, y, HC - .2, r)
for i, x in enumerate((-2.4, 0, 2.4)): empty(f'LIGHT_{7 + i:02d}', x, -.5, 3.4)
# ---------- monitor, tower, chair, station ----------
SCR = ['s2', 's1', 's0', 's4', 's5', 's7', 's3', 's2', 's6', 's4', 's1', 's2', 's7', 's3']
def crt(f, scr, k='c_cream', w=.40, h=.35):       # f origin: centre of the foot, screen looks to -d
    f.cbox(k + '+p', -.12, .12, -.11, .11, 0, .025, .012); f.cyl(k + '+p', 0, .0, .02, .06, .07, .05, 10); f = f.sub(0, 0, .055); hw = w / 2; k += '+p'; iw, z0, z1, d0 = hw - .036, .052, h - .034, -.19
    O = [(-hw + .012, d0, .012), (hw - .012, d0, .012), (hw - .012, d0, h - .012), (-hw + .012, d0, h - .012)]; O2 = [(-hw, d0 + .02, 0), (hw, d0 + .02, 0), (hw, d0 + .02, h), (-hw, d0 + .02, h)]; I = [(-iw, d0, z0), (iw, d0, z0), (iw, d0, z1), (-iw, d0, z1)]; I2 = [(-iw + .012, d0 + .016, z0 + .01), (iw - .012, d0 + .016, z0 + .01), (iw - .012, d0 + .016, z1 - .01), (-iw + .012, d0 + .016, z1 - .01)]
    f.loft(k, O, I, (0, 0)); f.loft(k, O2, O, (0, 0)); f.loft('c_dark+p', I, I2, (0, 0))
    B1 = [(-hw, d0 + .09, 0), (hw, d0 + .09, 0), (hw, d0 + .09, h), (-hw, d0 + .09, h)]; B2 = [(-hw + .02, d0 + .10, .012), (hw - .02, d0 + .10, .012), (hw - .02, d0 + .10, h - .012), (-hw + .02, d0 + .10, h - .012)]; B3 = [(-hw * .62, d0 + .30, .03), (hw * .62, d0 + .30, .03), (hw * .62, d0 + .30, h * .80), (-hw * .62, d0 + .30, h * .80)]; B4 = [(-hw * .5, d0 + .40, .04), (hw * .5, d0 + .40, .04), (hw * .5, d0 + .40, h * .68), (-hw * .5, d0 + .40, h * .68)]
    f.loft(k, B1, O2, (0, 0)); f.loft(k, B2, B1, (0, 0)); f.loft(k, B3, B2, (0, 0)); f.loft(k, B4, B3, (1, 0))
    for i in range(5): q = -.09 + i * .045; f.on('DECO_CABINA_Interior').box('c_dark', q - .008, q + .008, d0 + .135, d0 + .20, h - .034, h - .018)
    n = 5; x0, x1, y0, y1 = -iw + .012, iw - .012, z0 + .01, z1 - .01; sc_ = f.on('DECO_CABINA_Screens'); W_ = lambda a, b_: (x0 + (x1 - x0) * a, d0 + .016 - .013 * (1 - (2 * a - 1) ** 2) * (1 - (2 * b_ - 1) ** 2), y0 + (y1 - y0) * b_)
    for i in range(n):
        for j in range(n): c = [(i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n)]; sc_.q(scr + '+s', [W_(*p) for p in c], c)
    dd = f.on('DECO_CABINA_Interior'); dd.box('c_green+p', hw - .06, hw - .045, d0 - .003, d0, .022, .032); [dd.box('c_dark+p', -.05 + i * .025, -.036 + i * .025, d0 - .003, d0, .02, .03) for i in range(4)]
def tower(f, dark): m = 'c_black' if dark else 'c_cream'; f.cbox(m + '+p', -.092, .092, 0, .42, .01, .42, .008); f.pic('tower2+p' if dark else 'tower+p', -.086, .086, .016, .41, -.0015)
def chair(x, y, yaw, col):         # monobloc plastic chair; sitter looks to +d
    f = CH.sub(x, y, 0, yaw); L = f.on('DECO_CABINA_ChairLegs'); m = col + '+p'
    P = [(.23, .415, .20), (.215, .437, .215), (.16, .442, .22), (0, .425, .22), (-.13, .43, .215), (-.185, .455, .205), (-.215, .52, .20), (-.235, .60, .20), (-.262, .71, .20), (-.283, .80, .185), (-.288, .835, .15)]; N = 9
    pt = lambda i, j: (lambda d, z, w, t: (w * t, d + (.035 * t * t if i > 5 else 0), z + (.018 * t * t if 1 < i < 6 else 0)))(P[i][0], P[i][1], P[i][2], 2 * j / N - 1)
    for i in range(len(P) - 1):
        for j in range(N):
            if 6 <= i <= 7 and j in (1, 3, 5, 7): continue
            f.q(m, [pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j)])
    for s_ in (-1, 1):
        for (a, b), (c, e) in (((.19, .20), (.23, .235)), ((.19, -.17), (.235, -.27))):
            A_ = [(s_ * a + p, b + q, .43) for p, q in ((-.028, -.02), (.028, -.02), (.028, .02), (-.028, .02))]; B2 = [(s_ * c + p, e + q, 0) for p, q in ((-.017, -.014), (.017, -.014), (.017, .014), (-.017, .014))]; L.loft(m, B2, A_)
        L.tube([(s_ * .215, .20, .43), (s_ * .245, .19, .62), (s_ * .25, .12, .655), (s_ * .245, -.10, .65), (s_ * .205, -.235, .64)], .016, m, 6); L.cyl(m, s_ * .204, .64, -.247, -.234, .013, .0165, 6, axis='y')
CC = ['c_cwhite', 'c_cblue', 'c_cwhite', 'c_cred', 'c_cwhite', 'c_cgreen', 'c_cblue']; PW_ = .8; cnt = 0
def board(f, u, d0, d1, h, t=.018):          # wooden divider with a rounded front corner
    P = [(d1, 0), (d0, 0), (d0, h - .16), (d0 + .02, h - .08), (d0 + .07, h - .025), (d0 + .15, h), (d1, h)]; f.q('wood', [(u - t / 2, d, z) for d, z in P]); f.q('wood', [(u + t / 2, d, z) for d, z in P[::-1]])
    for (a, b), (c, e) in zip(P[1:], P[2:]): f.q('c_wtrim', [(u + t / 2, a, b), (u - t / 2, a, b), (u - t / 2, c, e), (u + t / 2, c, e)])
def station(x, y, yaw, deep=.7, pull=None):
    global cnt; cnt += 1; n = cnt; f = ST.sub(x, y, 0, yaw); d = f.on('DECO_CABINA_Interior'); cab = f.on('DECO_CABINA_Cables'); h = PW_ / 2
    f.box('wood', -h + .009, h - .009, .03, deep - .01, .725, .75); d.box('c_wtrim', -h + .009, h - .009, .024, .03, .72, .752); f.box('woodd', -h + .009, h - .009, .05, .068, .635, .725); d.pic(f'n{n}', -.045, .045, .636, .722, .022)
    dark = n in (3, 6, 10, 13); mx = U(-.05, .03); crt(f.sub(mx, .44, .75, U(-8, 8)), SCR[(n - 1) % 14], 'c_black' if dark else 'c_cream')
    kb = d.sub(U(-.10, -.05), .135, .752, U(-5, 5)); kc = 'c_black' if dark else 'c_cream'; kb.box(kc + '+p', -.215, .215, -.075, .075, 0, .016); kb.q('kbd2+p' if dark else 'kbd+p', [(-.212, -.072, .018), (.212, -.072, .018), (.212, .072, .026), (-.212, .072, .026)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    ms = d.sub(.27 + U(-.02, .02), .15, .752, U(-15, 15)); ms.box(random.choice(('c_blue', 'c_dark', 'c_red')), -.095, .095, -.085, .10, 0, .004); ms.cbox(kc + '+p', -.029, .029, -.045, .05, .004, .034, .012); ko = U(-.12, .0); cab.tube([(.27, .20, .77), (.27 + U(-.02, .05), .30, .755), (.25, .45, .755), (U(.2, .3), .66, .758)], .0028, 'c_cable', 3); cab.tube([(ko, .21, .765), (ko + U(-.09, .03), .27, .755), (-.27, .36, .755), (U(-.3, -.22), .66, .758)], .003, 'c_cableg' if not dark else 'c_cable', 3)
    tower(f.sub(.24, .20, 0, U(-4, 4)), dark); fl = lambda: (U(-.3, .3), U(.35, .62), .012)
    for c in range(3): A_, B2, C_ = (mx + U(-.1, .1), .64, .80), (U(-.3, .1), .66, .45), fl(); cab.tube([A_, (A_[0] + U(-.05, .05), .675, .70), B2, (B2[0] + U(-.12, .12), .60, .15), C_, fl(), fl()], .0045, random.choice(('c_cable', 'c_cable', 'c_cableb', 'c_cableg')), 4)
    cab.box('c_white', -.34, -.06, .58, .63, .0, .035)
    if random.random() < .45: hp = d.sub(-.31, .30 + U(-.04, .04), .755, U(0, 90)); hp.tube([(.075 * math.cos(a), .075 * math.sin(a), .02) for a in [i * math.pi / 7 for i in range(8)]], .008, 'c_black', 5); [hp.cyl('c_black', s_ * .075, 0, .0, .045, .034, n=8) for s_ in (-1, 1)]
    if random.random() < .4: gl = d.sub(-.31, .12, .752); gl.cyl(random.choice(('c_yellow', 'c_orange', 'c_red')) + '+p', 0, 0, 0, .13, .028, .028, 10); gl.cyl('c_white', 0, 0, .13, .17, .013, .011, 8)
    p = pull if pull is not None else U(-.02, .06); cx, cy, _ = f.T((U(-.05, .05), -.10 - p, 0)); chair(cx, cy, yaw + U(-11, 11), CC[n % 7])
YL = 3.9; XD = IX - .7
def row(x, y0, n, yaw, wall_tag):
    f = ST.sub(x, y0, 0, yaw)
    for i in range(n + 1): board(f, i * PW_, .04, .695, 1.32)
    for i in range(n): X, Y, _ = f.T(((i + .5) * PW_, 0, 0)); station(X, Y, yaw)
row(-XD, YL, 4, 90, 0); row(XD, YL + 4 * PW_, 4, -90, 0)
row(-.71 + .0, 4.2 + 3 * PW_, 3, -90, 0); row(.71, 4.2, 3, 90, 0)
ST.box('wood', -.01, .01, 4.2, 6.6, 0, 1.32); ST.box('woodd', -.68, .68, 4.178, 4.196, 0, 1.34); ST.box('c_wtrim', -.70, .70, 4.17, 4.205, 1.34, 1.365); poster(DI, 'p_rules', -.32, .92, .46, 4.172, 1); poster(DI, 'p_game2', .30, .90, .48, 4.172, -1.5)
FX.box('c_white', -.035, .035, 6.62, 6.69, 0, HC)                                  # cable post for the island
for i in range(5): CB.tube([(U(-.03, .03), 6.7, HC), (U(-.05, .05), 6.71, 1.9), (U(-.05, .05), 6.7, 1.2), (U(-.3, .3), 6.72, .1), (U(-.4, .4), 6.64, .012)], .005, random.choice(('c_cable', 'c_cableb', 'c_cableg')), 4)
for i in range(7):                                                                 # slack nobody ever tied up
    x = U(-.1, .1); CB.tube([(x, 6.70, .012), (x + U(-.3, .3), 6.80 + U(0, .1), .012), (U(-.55, .55), 6.86 + U(-.08, .08), .012), (U(-.6, .6), 6.72 + U(-.03, .1), .012), (U(-.4, .4), 6.63, .05), (U(-.3, .3), 6.62, U(.5, 1.2))], .0055, random.choice(('c_cable', 'c_cableb', 'c_cableg')), 4)
CB.tube([(.06 * math.cos(t * .9) + .5, 6.66 - .012 * (t % 3), .95 + .10 * math.sin(t * .9)) for t in range(22)], .005, 'c_cableb', 4); DI.cyl('c_iron', .5, 1.04, 6.60, 6.66, .01, .01, 6, axis='y')
# ---------- owner's corner ----------
cx0, cx1, cy0, cy1 = -1.35, -.77, .21, 2.7; CO.box('woodd', cx0 + .02, cx1 - .02, cy0, cy1 - .02, 0, 1.0); CO.cbox('wood', cx0, cx1 + .03, cy0, cy1 + .02, 1.0, 1.04, .008)
for i in range(4): y = cy0 + .06 + i * .60; DI.box('c_wtrim', cx1 - .02, cx1 - .008, y, y + .05, .05, 1.0)
CO.box('c_rubber', cx0 + .02, cx1 - .012, cy0, cy1 - .012, 0, .08); f = DI.sub(cx1, 0, 0, 90); poster(f, 'p_price', .92, .56, .44, -.0, 1); poster(f, 'p_credit', 1.55, .56, .40, -.0, -2); poster(f, 'p_game1', 2.14, .56, .42, -.0, 1.5)
crt(CO.sub(-1.06, 2.05, 1.04, 100 - 180), 's0'); k_ = DI.sub(-1.25, 1.62, 1.042, -84); k_.box('c_cream+p', -.2, .2, -.07, .07, 0, .016); k_.q('kbd+p', [(-.2, -.07, .018), (.2, -.07, .018), (.2, .07, .026), (-.2, .07, .026)], [(0, 0), (1, 0), (1, 1), (0, 1)])
bx = CO.sub(-1.12, 1.05, 1.04, 84); bx.cbox('c_dark+m', -.17, .17, -.12, .12, 0, .12, .01); d = bx.on('DECO_CABINA_Interior'); d.tube([(-.05, 0, .12), (-.05, 0, .15), (.05, 0, .15), (.05, 0, .12)], .006, 'c_alu+m', 5); d.box('c_brass+m', -.018, .018, -.125, -.12, .05, .085)
for i, (y, c) in enumerate(((.42, 'c_candy'), (.64, 'c_yellow'))): DI.cyl(c + '+p', -.93, y, 1.045, 1.17, .068, .068, 12); DI.cyl('CAB_clearglass', -.93, y, 1.04, 1.24, .075, .075, 12); DI.cyl('c_red+p', -.93, y, 1.24, 1.27, .078, .074, 12)
ph = DI.sub(-.95, 1.42, 1.04, 100); ph.cbox('c_black+p', -.085, .085, -.11, .11, 0, .05, .012); ph.q('phone+p', [(-.03, -.10, .053), (.075, -.10, .053), (.075, .10, .056), (-.03, .10, .056)], [(0, 0), (1, 0), (1, 1), (0, 1)]); ph.cbox('c_black+p', -.082, -.035, -.115, .115, .05, .085, .012)
DI.box('c_paper', -1.28, -1.08, .55, .84, 1.042, 1.056); DI.box('c_red', -1.29, -1.07, .54, .85, 1.040, 1.043); DI.tube([(-1.2, .6, 1.062), (-1.12, .73, 1.062)], .004, 'c_blue', 5)
sf = CO.sub(sx + .02, .0, 0, 90)                       # snack shelf against the stair wall, faces the customer
for u in (.45, 1.42, 2.38): sf.box('c_white', u, u + .03, -.28, 0, 0, 2.05)
for z in (.12, .52, .90, 1.28, 1.66, 2.03): sf.box('c_white', .45, 2.41, -.28, 0, z - .02, z)
g = sf.on('DECO_CABINA_Interior')
for lv, z in enumerate((.12, .52, .90, 1.28, 1.66)):
    u = .50
    while u < 2.30:
        if abs(u + .06 - 1.435) < .11: u = 1.50; continue
        kd = (lv + int(u * 2)) % 3; w = .135
        if lv >= 2 and kd != 1: n = random.randrange(6); t = U(-.012, .012); P = [(u + t, -.245, z + .002), (u + w - .01 + t, -.245, z + .002), (u + w - .01 - t, -.20, z + .185), (u - t, -.20, z + .185)]; g.q(f'bag{n}+p', P, [(0, 0), (1, 0), (1, 1), (0, 1)]); g.q(f'bag{n}+p', [(P[1][0], -.245, z), (P[0][0], -.245, z), (P[3][0], -.20, z + .185), (P[2][0], -.20, z + .185)][::-1], [(0, 0), (1, 0), (1, 1), (0, 1)]); g.q(f'bag{(n + 1) % 6}+p', [(u + .01, -.13, z), (u + w, -.13, z), (u + w, -.10, z + .19), (u + .01, -.10, z + .19)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        elif kd == 1: c = random.choice(('c_red', 'c_yellow', 'c_green', 'c_blue', 'c_orange')); g.cyl(c + '+p', u + .05, -.20, z, z + .17, .037, .037, 9); g.cyl('c_white+p', u + .05, -.20, z + .17, z + .21, .016, .014, 7)
        else: c = random.choice(('c_red', 'c_yellow', 'c_blue', 'c_green', 'c_cwhite')); g.box(c, u, u + w - .012, -.25, -.06, z, z + U(.10, .24))
        u += w + .012
for i in range(9): n = random.randrange(6); u = .62 + i * .2; g.pic(f'bag{n}+p', u, u + .13, 2.06, 2.23, -.20 - .005 * (i % 2)) if 0 else None
sl = CO.sub(-1.62, .50, 0, -90); [sl.cyl('c_iron', p, q, 0, .60, .013, .013, 6) for p in (-.13, .13) for q in (-.13, .13)]; sl.cyl('c_red+p', 0, 0, .60, .66, .175, .175, 14)
poster(DI.sub(0, .2, 0, 180), 'p_cal', 2.72, 1.62, .0001) if 0 else None
# ---------- fridge, phone booths, waiting bench ----------
fr = FX.sub(IX - .01, .66 + .33, 0, -90); fr.cbox('c_white+p', -.33, .33, -.62, 0, .06, 1.86, .02); fr.box('c_black', -.31, .31, -.58, -.02, 0, .06); d = fr.on('DECO_CABINA_Interior'); d.pic('fridge+s', -.31, .31, 1.68, 1.84, -.624); d.pic('bottles+s', -.28, .28, .28, 1.62, -.623); d.face('CAB_clearglass', -.29, .29, .26, 1.64, -.645); [d.box('c_dark+p', x, x + .03, -.66, -.62, .24, 1.66) for x in (-.32, .29)]; [d.box('c_dark+p', -.32, .32, -.66, -.62, z, z + .03) for z in (.24, 1.64)]; d.box('c_alu+m', -.30, -.28, -.70, -.68, .8, 1.15); [d.box('c_alu+m', -.30, -.28, -.68, -.66, z, z + .02) for z in (.8, 1.13)]; [d.box('c_dark', -.27 + i * .06, -.24 + i * .06, -.623, -.62, .10, .20) for i in range(10)]
for i in range(2):
    y = 2.98 + i * .0 + (-.86 * i); bt = FX.sub(IX, y + .0, 0, -90); w = .42; dp = -.80     # booths: phone on the back wall, half-glazed door ajar
    for u in ((-w, w) if i == 0 else (w,)) if 0 else (-w, w): bt.box('wood', u - .012, u + .012, dp, 0, 0, 2.12)
    bt.box('woodd', -w - .012, w + .012, dp, 0, 2.12, 2.15); bt.box('woodd', -w, w, dp, dp + .03, 1.98, 2.12); d = bt.on('DECO_CABINA_Interior'); d.pic(f'n{i + 1}', -.06, .06, 1.99, 2.11, dp - .003)
    bt.box('wood', -w + .012, w - .012, dp, dp + .03, .02, .95); [bt.box('c_wtrim', u, u + .06, dp - .004, dp + .034, .02, 1.98) for u in (-w + .012, w - .072)]; [bt.box('c_wtrim', -w + .07, w - .07, dp - .003, dp + .033, z, z + .06) for z in (.95, 1.92)]; bt.face('CAB_clearglass', -w + .07, w - .07, 1.01, 1.92, dp + .015); d.box('c_brass+m', w - .06, w - .03, dp - .05, dp, 1.0, 1.03)
    bt.box('wood', -w + .02, w - .02, -.32, 0, .78, .80); d.box('c_black+p', -.11, .11, -.08, 0, 1.15, 1.45); d.pic('phone+p', -.01, .10, 1.19, 1.40, -.083); d.cbox('c_black+p', -.10, -.05, -.13, -.08, 1.18, 1.42, .008); d.tube([(-.07, -.1, 1.18), (-.10, -.12, 1.0), (-.02, -.1, .95), (.02, -.05, 1.15)], .006, 'c_cable', 5); poster(d, 'p_tel', .24, 1.5, .20, -.005)
# ---------- back wall, corridor ----------
bw = DI.sub(0, YM, 0, 0); cl = bw.sub(-.2, -.0, 2.28); cl.cyl('c_black+p', 0, 0, -.045, 0, .165, .165, 20, axis='y'); cl.q('clock', [(.15 * math.cos(a), -.047, .15 * math.sin(a)) for a in [i * math.pi / 12 for i in range(24)]], [(.5 + .5 * math.cos(a), .5 + .5 * math.sin(a)) for a in [i * math.pi / 12 for i in range(24)]])
for n, u, z, w, t in (('p_game2', -2.5, 1.75, .46, 1), ('p_night', -1.85, 1.7, .44, -2), ('p_cal', -.75, 1.62, .34, 0), ('p_tel', 2.78, 1.7, .42, 2), ('p_rules', 3.38, 1.66, .40, -1)): poster(bw, n, u, z, w, -.008, t)
bw.pic('salida+s', 1.33, 1.93, 2.24, 2.45, -.03); bw.box('c_dark', 1.32, 1.94, -.028, 0, 2.23, 2.46); bw.pic('bano', .40, .82, 1.5, 1.69, -.008)
tb = FX.sub(-2.9, YM, 0, 0); tb.box('wood', -.85, .75, -.48, 0, .70, .73); [tb.box('c_wtrim', u, u + .04, q, q + .04, 0, .70) for u in (-.84, .70) for q in (-.47, -.05)]; tb.cbox('c_cream+p', -.70, -.22, -.42, -.06, .73, .95, .02); d = tb.on('DECO_CABINA_Interior'); d.q('c_paper', [(-.62, -.10, .95), (-.32, -.10, .95), (-.32, -.02, 1.17), (-.62, -.02, 1.17)]); d.q('c_paper', [(-.62, -.55, .80), (-.32, -.55, .80), (-.32, -.42, .82), (-.62, -.42, .82)]); d.box('c_dark', -.66, -.26, -.423, -.42, .80, .86); d.box('c_paper', .25, .47, -.38, -.08, .73, .79); tower(tb.sub(.0, -.44, .0), 0); tower(tb.sub(.3, -.45, .0, 7), 1)
rk = bw.sub(-3.2, 0, 1.95); FX.box('woodd', -3.55, -2.75, YM - .26, YM, 1.92, 1.945); [(rk.box('c_dark+m', -.27, .13, -.24, -.03, .0 + i * .07, .055 + i * .07), rk.pic('switch+s', -.26, .12, .005 + i * .07, .05 + i * .07, -.242)) for i in range(2)]
for i in range(9): x = -3.42 + i * .042; CB.tube([(x, YM - .25, 1.98), (x + U(-.03, .03), YM - .33, 1.92), (x + U(-.05, .05), YM - .30, 1.99 + U(0, .2)), (-3.70 + U(-.03, .03), YM - .12, 2.32 + U(0, .06)), (-IX + .03 + (i % 3) * .012, YM - .25, 2.42 + (i // 3) * .013)], .0045, ('c_cableb', 'c_cableg', 'c_cable')[i % 3], 4)
for i in range(6): CB.tube([(-IX + .025 + (i % 3) * .012, YM - .25, 2.42 + (i // 3) * .013)] + [(-IX + .03 + (i % 3) * .012, y, 2.40 + (i // 3) * .013 - (.05 + .01 * i) * (k_ % 2)) for k_, y in enumerate((7.9, 7.2, 6.5, 5.8, 5.1, 4.4, 3.8))], .0045, ('c_cableb', 'c_cableg', 'c_cable')[i % 3], 4)
for i, y in enumerate((4.3, 5.1, 5.9, 6.7)): CB.tube([(-IX + .02, y, 2.38), (-IX + .02 + U(0, .03), y + U(-.06, .06), 1.7), (-IX + .03, y + U(-.08, .08), .95)], .006, 'c_cableb', 4); CB.tube([(IX - .02, y, 2.45), (IX - .025, y + U(-.06, .06), 1.6), (IX - .03, y + U(-.08, .08), .95)], .006, ('c_cable', 'c_cableg')[i % 2], 4)
DI.box('c_white', IX - .03, IX, 3.6, 8.6, 2.44, 2.48); [CB.cable((U(-.02, .02), 6.66, HC - .02), (-IX + .04, 7.2 + i * .1, 2.45), .10 + .05 * i, .005, ('c_cable', 'c_cableb', 'c_cableg')[i]) for i in range(3)]
DI.box('c_cream', IX - .07, IX, 7.45, 7.75, 1.45, 1.85); DI.box('c_dark', IX - .073, IX - .07, 7.5, 7.7, 1.6, 1.75); DI.tube([(IX - .03, 7.6, 1.85), (IX - .03, 7.6, 2.44)], .012, 'c_white', 6)
lw = DI.sub(-IX, 0, 0, 90); rw = DI.sub(IX, 0, 0, -90)
for f, n, u, z, w, t in ((lw, 'p_game1', 4.7, 1.86, .44, 1), (lw, 'p_game0', 6.3, 1.84, .44, -2), (lw, 'p_price', 7.7, 1.62, .40, 1), (rw, 'p_game2', -4.7, 1.88, .44, -1), (rw, 'p_night', -6.3, 1.86, .42, 2), (rw, 'p_hour', -5.5, 1.86, .40, -2), (rw, 'p_rules', -3.62, 1.7, .30, 0)): poster(f, n, u, z, w, -.008, t)
# wall fan: the blades are their own object with the pivot on the axle (local Y)
fx, fy, fz = -IX, 7.62, 2.18; fn = DI.sub(fx, fy, fz, 70 + 0); fn.box('c_white+p', -.06, .06, -.05, .04, -.16, .02); fn.tube([(0, -.03, -.08), (0, -.16, -.10), (0, -.20, 0)], .018, 'c_white+p', 6); fn.cyl('c_white+p', 0, 0, -.28, -.15, .06, .055, 12, axis='y')
for r, dd in ((.21, -.33), (.21, -.35), (.13, -.40), (.19, -.375)): fn.tube([(r * math.cos(i * math.pi / 10), dd, r * math.sin(i * math.pi / 10)) for i in range(21)], .0035, 'c_alu+m', 3)
for i in range(18): a = i * math.pi / 9; fn.tube([(.05 * math.cos(a), -.41, .05 * math.sin(a)), (.19 * math.cos(a), -.378, .19 * math.sin(a)), (.212 * math.cos(a), -.33, .212 * math.sin(a)), (.06 * math.cos(a), -.27, .06 * math.sin(a))], .002, 'c_alu+m', 3)
fn.cyl('c_blue+p', 0, 0, -.415, -.40, .05, .05, 10, axis='y'); FB = F('DECO_CABINA_FanBlades')
for i in range(3):
    for k in range(4): A_ = lambda t, r: (r * math.cos(i * 2.094 + t), -.02 + .05 * t, r * math.sin(i * 2.094 + t)); t0, t1 = k * .22, k * .22 + .22; FB.q('c_cblue+p', [A_(t0, .03), A_(t0, .185 - .02 * (k == 0)), A_(t1, .185 - .02 * (k == 3)), A_(t1, .03)])
FB.cyl('c_cblue+p', 0, 0, -.03, .03, .035, .03, 10, axis='y')
# corridor: bathroom door (closed), back door leaf folded flat, meter pipe, mop
co = DI.sub(CX[0], 0, 0, 90); bd = SH.sub(CX[0], 9.35, 0, 90); bd.box('c_wtrim', -.42, .42, -.03, 0, 0, 2.08); bd.pic('door', -.36, .36, .01, 2.02, -.034); co.pic('bano', 9.15, 9.55, 2.13, 2.31, -.008); co.cyl('c_brass+m', 9.64, 1.02, -.09, -.03, .025, .03, 8, axis='y')
SH.box('c_iron', CX[1] - .05, CX[1] - .012, 10.62, 11.78, .02, 2.12); lf = DI.sub(CX[1] - .052, 0, 0, -90); lf.pic('mdoor', -11.76, -10.64, .03, 2.11, -.002)
[SH.box('c_iron', x, x + .03, 11.86, 11.92, 0, 2.15) for x in (XB[0], XB[1] - .03)]; DI.tube([(CX[0] + .03, 8.95, 0), (CX[0] + .03, 8.95, HC)], .03, 'c_white', 8); bk = DI.sub(0, 11.8, 0, 0); bk.pic('salida+s', 1.35, 1.85, 2.24, 2.41, -.01)
# floor rubbish, bin, mat by the door
FX.cyl('c_blue+p', -.45, 8.45, 0, .34, .12, .15, 12); FX.cyl('c_dark', -.45, 8.45, .30, .345, .145, .145, 12)
for i in range(16): x, y = random.choice(((U(-2.2, -1.6), U(4, 8)), (U(1.4, 2.2), U(4, 8)), (U(-.4, 2.6), U(.8, 3.8)))); f = DI.sub(x, y, .003, U(0, 360)); w = U(.02, .05); f.q(random.choice(('c_paper', 'c_red', 'c_yellow', 'c_blue', 'c_paper')), [(-w, -w * .6, 0), (w, -w * .7, .003), (w * .9, w * .6, 0), (-w * .8, w * .7, .004)])
DI.box('c_dark', .6, 1.9, .75, 1.45, .002, .012)
# ---------- spawns (Blender +Y of the empty = looking direction = Godot -Z) ----------
empty('SPAWN_OWNER', -1.88, 1.9, 0, -90)
for i, (x, y, r) in enumerate(((1.6, -1.2, 0), (1.4, 2.6, 0), (-1.9, 7.5, 180), (1.9, 7.5, 180), (1.6, 10.2, 180))): empty(f'SPAWN_PLAYER_{i + 1:02d}', x, y, 0, r)
# ---------- one object per group, clean, export ----------
flush(); by = {}; import bmesh
for o in list(sc.objects):
    if o.type == 'MESH': by.setdefault(o.name.split('__')[0], []).append(o)
root = bpy.data.objects.new('CABINA', None); sc.collection.objects.link(root); [setattr(o, 'parent', root) for o in EMP]
for n, obs in sorted(by.items()):
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs):
        if len(obs) > 1: bpy.ops.object.join()
    o = obs[0]; o.name = o.data.name = n; o.parent = root; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0002)
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(9) < math.radians(42)
    for p in bm.faces: p.smooth = True
    bm.to_mesh(o.data); bm.free()
    if n.endswith('FanBlades'): o.location = fn.T((0, -.33, 0)); o.rotation_euler[2] = math.radians(70)
    print('PART', n, sum(len(p.vertices) - 2 for p in o.data.polygons), 'tris', len(o.data.materials), 'surfaces')
bpy.ops.export_scene.gltf(filepath=OUT + 'cabina.glb', export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_cameras=False, export_lights=False); print('SAVED', os.path.getsize(OUT + 'cabina.glb') // 1024, 'KB')
