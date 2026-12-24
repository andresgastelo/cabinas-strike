import sys; exec(open(sys.argv[sys.argv.index('--')+1]+'/tools/kit.py',encoding='utf-8').read())
HERE = ROOT + '/anchors/hostal_dorado/'; T = HERE + 'tex/'
random.seed(312)

# ---------- frame: facade is the plane Y=D; camera is yawed 10 deg (reference heading 107, facade heading 117) ----------
D = 10.34; CH = 100.0; PITCH = math.radians(6); FOC = 500.0
def P(sx, sy, d=0):
    """reference pixel -> (x, z) on the plane Y = D + d"""
    a, b = (sx - 800) / FOC, (500 - sy) / FOC; h = math.radians(CH); cp, sp = math.cos(PITCH), math.sin(PITCH); c = cp - b * sp
    dx = math.sin(h) * a + math.cos(h) * c; dy = -math.cos(h) * a + math.sin(h) * c; t = (D + d) / dy
    return t * dx, 2.5 + t * (sp + b * cp)
def R(sx0, sx1, sy0, sy1, d=0):
    mx, my = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    return P(sx0, my, d)[0], P(sx1, my, d)[0], P(mx, sy1, d)[1], P(mx, sy0, d)[1]
def X(sx, d=0, sy=560): return P(sx, sy, d)[0]
def Z(sy, sx, d=0): return P(sx, sy, d)[1]

# ---------- materials ----------
sn = PBR + 'stucco_wall/stucco_wall_normal.jpg'
for n in 'cream white ochre pink red grey sage tan oldwhite'.split(): mat('p_' + n, tex=T + n + '.jpg', nrm=sn, tile=4.0, rough=.92, ns=.5)
mat('panel', tex=T + 'panel.jpg', tile=3.0, rough=.6, metal=.15)
mat('apron', tex=T + 'apron.jpg', tile=3.6, rough=.92); mat('grass', tex=T + 'grass.jpg', tile=3, rough=.95)
def amat(n):                                            # alpha decal
    mat(n, rough=.95); m = MATS[n]; t = m.node_tree; b = t.nodes['Principled BSDF']; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(T + n + '.png')
    i.extension = 'EXTEND'; t.links.new(i.outputs[0], b.inputs['Base Color']); t.links.new(i.outputs[1], b.inputs['Alpha']); b.inputs['Specular IOR Level'].default_value = 0
for n in ('streak', 'grime', 'badge'): amat(n)
for n in ('noren', 'menu', 'brulee', 'probeka', 'probeka_sq', 'blade_small', 'chifa', 'wafun', 'banner', 'poster_y', 'int_a', 'int_b') + tuple(f'chip{i}' for i in range(6)):
    add_image_mat(n, T + n + '.png', emit=.05 if n.startswith('int') else .04)
mat('clear', (.10, .15, .16), .04); b = MATS['clear'].node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = .28
mat('roofred', (.20, .065, .03), .8); mat('tile', (.27, .085, .045), .8); mat('timber', (.23, .085, .035), .65); mat('dtimber', (.045, .040, .038), .7); mat('brick', (.30, .075, .045), .9)
mat('lred', (.55, .018, .02), .35, emit=0); mat('lyel', (.78, .42, .02), .35); mat('lwhite', (.82, .81, .77), .5); mat('steel', (.025, .027, .03), .5, .6); mat('rust', (.12, .055, .028), .8, .3)
mat('vanblue', (.028, .040, .062), .3, .4); mat('road', tex=T + 'road.jpg', tile=7, rough=.93)
mat('gdoor', (.33, .36, .37), .5, .4); mat('green', (.04, .16, .10), .6); mat('paintb', (.02, .04, .26), .7)

def shell(s, m, x0, x1, z1, d0, d1, z0=0, roof='conc'):
    """sides, back and roof of a mass (no front)"""
    s.q(m, [(x0, d1, z0), (x0, d0, z0), (x0, d0, z1), (x0, d1, z1)]); s.q(m, [(x1, d0, z0), (x1, d1, z0), (x1, d1, z1), (x1, d0, z1)])
    s.q(m, [(x1, d1, z0), (x0, d1, z0), (x0, d1, z1), (x1, d1, z1)]); s.q(roof, [(x0, d0, z1), (x1, d0, z1), (x1, d1, z1), (x0, d1, z1)])
def win(s, a, b, c, e, n, fm, d=.14, curt=True, sill=True):
    """recessed framed window; wall hole must already exist"""
    s.face('room', a, b, c, e, d + .35)
    if curt:
        cm = random.choice(('curt', 'curt', 'curt3')); x = a; i = 0; x1 = a + (b - a) * random.choice((1, .65, .45))
        while x < x1 - .01:
            y = min(x + .09, x1); p, q = (.10, .17) if i % 2 else (.17, .10); s.q(cm, [(x, d + p, c), (y, d + q, c), (y, d + q, e), (x, d + p, e)]); x = y; i += 1
    w = (b - a) / n
    for i in range(n):
        x = a + i * w
        if random.random() < .7: s.face('glass', x, x + w, c, e, d + .06)
        for u0, u1, z0, z1 in ((x, x + .045, c, e), (x + w - .045, x + w, c, e), (x, x + w, c, c + .05), (x, x + w, e - .05, e), (x, x + w, c + (e - c) * .72, c + (e - c) * .72 + .03)):
            s.box(fm, u0, u1, d, d + .06, z0, z1)
    if sill: s.box('conc', a - .06, b + .06, -.07, .12, c - .07, c)
def streaks(s, a, b, ztop, h, d=-.006): s.face('streak', a, b, ztop - h, ztop, d, True)
def grime(s, a, b, h=.7, z0=.15, d=-.008): s.face('grime', a, b, z0, z0 + h, d, True)
def pipe(pts, r=.035, m='conc'):
    tube([(x, D + d, z) for x, d, z in pts], r, m, 7)
def lattice(s, a, b, c, e, d=0):
    """square timber lattice screen over a dark recess"""
    s.face('room', a, b, c, e, d + .22); nx = round((b - a) / .17); nz = round((e - c) / .17)
    for i in range(nx + 1): x = a + (b - a) * i / nx; s.box('timber', x - .028, x + .028, d + .02, d + .09, c, e)
    for i in range(nz + 1): z = c + (e - c) * i / nz; s.box('timber', a, b, d + .03, d + .08, z - .028, z + .028)
    for u0, u1, z0, z1 in ((a - .07, a, c - .07, e + .07), (b, b + .07, c - .07, e + .07), (a, b, c - .07, c), (a, b, e, e + .07)): s.box('timber', u0, u1, d - .04, d + .06, z0, z1)
def tank(s, x, d, z, r=.55, h=1.15, m='tank'):
    for k in (-1, 1):
        for j in (-1, 1): s.box('steel', x + k * r * .6 - .03, x + k * r * .6 + .03, d + j * r * .6 - .03, d + j * r * .6 + .03, z, z + .45)
    z += .45; s.cyl(m, x, d, z, z + h, r, r, 20)
    for q in (.3, .65): s.cyl(m, x, d, z + h * q, z + h * q + .05, r + .025, r + .025, 20)
    s.cyl(m, x, d, z + h, z + h + .28, r, .2, 20)
def clutter(s, x0, x1, d0, d1, z, n=6):
    for k in range(n): x = random.uniform(x0, x1); s.cyl('rust', x, random.uniform(d0, d1), z, z + random.uniform(.35, 1.3), .012, n=5)
    for k in range(2): x = random.uniform(x0, x1 - 1); d = random.uniform(d0, d1); s.box('alu', x, x + .8, d, d + .35, z, z + .55); s.box('rubber', x + .08, x + .5, d - .01, d, z + .08, z + .47)
    x = random.uniform(x0, x1); d = random.uniform(d0, d1); s.cyl('iron', x, d, z, z + 2.6, .022, n=6)
    for k in range(5): s.box('iron', x - .35 + k * .03, x + .35 - k * .03, d - .012, d + .012, z + 1.7 + k * .18, z + 1.72 + k * .18)

def text3d(name, txt, mname, x, y, z, height, width=None, depth=.05, rot=0, fnt='timesbd.ttf'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.font = bpy.data.fonts.load('C:/Windows/Fonts/' + fnt, check_existing=True); cu.align_x = 'CENTER'; cu.size = 1; cu.extrude = .5; cu.resolution_u = 3
    o = bpy.data.objects.new(name + '_c', cu); sc.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    kz = height / (max(ys) - min(ys)); kx = width / (max(xs) - min(xs)) if width else kz
    for v in me.vertices: v.co.x, v.co.y, v.co.z = (v.co.x - cx) * kx, (v.co.y - cy) * kz, v.co.z * depth
    me.materials.clear(); me.materials.append(MATS[mname]); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.location = (x, y, z); ob.rotation_euler = (math.radians(90), 0, rot); return ob

# =====================================================================================================
# 1. SHIMAYA (cream house, no. 316): ground floor, timber slat parapet, set-back dark gable
# =====================================================================================================
S = Side('BLD_HostalDorado_Shimaya', D)
SX0, SX1 = X(420), X(766); top = Z(513, 590)
g1 = R(461, 550, 554, 601); g2 = R(680, 756, 553, 602); dr = R(573, 621, 553, 668); dr = (dr[0], dr[1], .15, dr[3])
S.wall('p_cream', SX0, SX1, 0, top, [g1, g2, dr], rev=.24)
for g in (g1, g2): lattice(S, *g, d=.04); S.box('p_cream', g[0] - .1, g[1] + .1, -.05, .02, g[2] - .16, g[2] - .08); streaks(S, g[0] - .1, g[1] + .1, g[2] - .16, .6, -.012)
S.face('room', dr[0], dr[1], dr[2], dr[3], .6); S.box('dtimber', dr[0], dr[1], .2, .26, dr[2], dr[2] + 1.05)
for x in (dr[0], (dr[0] + dr[1]) / 2, dr[1] - .05): S.box('timber', x, x + .05, .18, .24, dr[2], dr[3])
S.face('noren', dr[0] + .04, dr[1] - .04, dr[3] - .82, dr[3] - .04, .12, True)
m = R(635, 664, 561, 590); S.box('alu', m[0] - .03, m[1] + .03, -.03, 0, m[2] - .03, m[3] + .03); S.face('menu', *m, -.034, True)
text3d('BLD_HostalDorado_316', '316', 'iron', X(628), D - .02, Z(553, 628), .15, depth=.02, fnt='arialbd.ttf')
for a in ((422, 437, 570, 598), (421, 436, 611, 641)):
    q = R(*a); S.box('steel', q[0], q[1], -.09, 0, q[2], q[3]); S.box('alu', q[0] + .05, q[1] - .05, -.1, -.09, q[2] + .08, q[3] - .05)
q = R(725, 752, 633, 655); S.box('lwhite', q[0], q[1], -.03, 0, q[2], q[3])
q = R(562, 571, 573, 590); S.box('lred', q[0], q[1], -.02, 0, q[2], q[3])
grime(S, SX0, dr[0] - .06, .75); grime(S, dr[1] + .06, SX1, .75); streaks(S, SX0, SX1, top, .5)
S.box('p_oldwhite', X(766), X(778), -.1, .3, 0, top + .1)                       # white end pier
shell(S, 'p_cream', SX0, SX1, top, 0, 3.0)
S.box('conc', SX0 - .03, SX1 + .03, -.06, .2, top, top + .08)
# slat screen
s0, s1, sz0, sz1 = R(421, 767, 462, 514)
nsl = 7
for i in range(nsl): z = sz0 + .1 + i * (sz1 - sz0 - .1) / (nsl - 1); S.box('timber', s0, s1, -.09, -.04, z - .032, z + .032)
x = s0
while x <= s1: S.box('timber', x - .025, x + .025, -.04, .02, sz0 + .05, sz1 + .03); x += (s1 - s0) / 7.0
q = R(490, 538, 466, 517); c = ((q[0] + q[1]) / 2, (q[2] + q[3]) / 2); r = (q[3] - q[2]) / 2
S.cyl('iron', c[0], c[1], -.16, -.11, r * .98, n=28, axis='y'); S.face('badge', c[0] - r, c[0] + r, c[1] - r, c[1] + r, -.166, True)
q = R(541, 681, 476, 502); text3d('BLD_HostalDorado_shimaya', 'SHIMAYA', 'lred', (q[0] + q[1]) / 2, D - .14, (q[2] + q[3]) / 2, q[3] - q[2], q[1] - q[0], .08, fnt='arialbd.ttf')
q = R(575, 645, 503, 515); text3d('BLD_HostalDorado_ramen', 'ramen', 'lwhite', (q[0] + q[1]) / 2, D - .12, (q[2] + q[3]) / 2, q[3] - q[2], q[1] - q[0], .05, fnt='arialbd.ttf')
for a, b in ((548, 568), (652, 678)): q = R(a, b, 508, 511); S.box('lwhite', q[0], q[1], -.13, -.11, q[2], q[3])

# gable house behind the screen
dg = 1.2; G2 = Side('BLD_HostalDorado_Shimaya', D + dg)
apex = P(701, 377, dg); el = P(596, 437, dg); er = P(778, 420, dg); zb = top - .1
gx0, gx1 = el[0] + .12, er[0] - .1
wn = R(659, 748, 412, 466, dg); br = R(622, 658, 420, 512, dg)
G2.wall('p_oldwhite', gx0, gx1, zb, el[1] - .05, [(wn[0], wn[1], wn[2], el[1] - .05)], rev=.2)
# upper triangle as strips, leaving the window head open
def roofz(x): return el[1] + (apex[1] - el[1]) * (x - el[0]) / (apex[0] - el[0]) if x < apex[0] else apex[1] + (er[1] - apex[1]) * (x - apex[0]) / (er[0] - apex[0])
xs = sorted({gx0, wn[0], apex[0], wn[1], gx1})
for a, b in zip(xs, xs[1:]):
    lo = wn[3] if (a >= wn[0] - 1e-6 and b <= wn[1] + 1e-6) else el[1] - .05
    G2.q('p_oldwhite', [(a, 0, lo), (b, 0, lo), (b, 0, max(roofz(b) - .05, lo)), (a, 0, max(roofz(a) - .05, lo))])
for x0_, x1_, z0_, z1_ in ((wn[0], wn[1], el[1] - .05, wn[3]),):
    G2.q('p_oldwhite', [(x0_, 0, z1_), (x0_, .2, z1_), (x1_, .2, z1_), (x1_, 0, z1_)])
win(G2, *wn, 4, 'timber', d=.12, sill=False)
G2.box('dtimber', wn[0] - .06, wn[1] + .06, -.05, .06, wn[3], wn[3] + .12); G2.box('timber', wn[0] - .08, wn[1] + .08, -.06, .1, wn[2] - .08, wn[2])
for i in range(18):                                                      # brick panel, slanted top
    a = br[0] + i * (br[1] - br[0]) / 18; G2.box('brick', a, a + (br[1] - br[0]) / 18, -.06, 0, zb, roofz(a) - .2)
for k in range(14): z = zb + k * .16; G2.box('p_tan', br[0], br[1], -.064, -.06, z, z + .012) if z < roofz(br[0]) - .2 else None
def rake(a, b, m='tile'):
    (ax, az), (bx, bz) = a, b; o, i = -.35, 2.6
    G2.q(m, [(ax, o, az + .1), (bx, o, bz + .1), (bx, i, bz + .1), (ax, i, az + .1)] if bx > ax else [(bx, o, bz + .1), (ax, o, az + .1), (ax, i, az + .1), (bx, i, bz + .1)])
    G2.q('dtimber', [(ax, o, az - .14), (bx, o, bz - .14), (bx, o, bz + .1), (ax, o, az + .1)])
    G2.q('dtimber', [(ax, i, az - .02), (bx, i, bz - .02), (bx, o, bz - .02), (ax, o, az - .02)])
    n = int(((bx - ax) ** 2 + (bz - az) ** 2) ** .5 / .2)
    for k in range(n):                                                   # barrel tile ridges along the verge
        t = (k + .5) / n; x = ax + (bx - ax) * t; z = az + (bz - az) * t; G2.cyl('tile', x, z + .13, o - .03, o + .5, .06, n=8, axis='y')
xa, xb = wn[0] - .1, wn[1] + .1
for a, b in zip(sorted({xa, apex[0], xb}), sorted({xa, apex[0], xb})[1:]):
    G2.q('dtimber', [(a, -.012, wn[3] + .1), (b, -.012, wn[3] + .1), (b, -.012, max(roofz(b) - .12, wn[3] + .1)), (a, -.012, max(roofz(a) - .12, wn[3] + .1))])
rake(el, apex); rake(apex, er)
shell(G2, 'p_oldwhite', gx0, gx1, el[1] - .05, 0, 2.6, zb, 'conc')
q = R(596, 621, 462, 498, dg - .2); G2.box('lwhite', q[0], q[1], -.3, -.05, q[2], q[3]); G2.cyl('iron', (q[0] + q[1]) / 2, (q[2] + q[3]) / 2, -.32, -.3, (q[1] - q[0]) * .3, n=14, axis='y')

# tall white block behind (lower white storey + metal clad top storey)
db = 3.6; B = Side('BLD_HostalDorado_BackBlock', D + db)
bx0, bx1 = X(555, db, 340), X(806, db, 340); zm = Z(345, 680, db); zt = Z(258, 680, db)
w1 = R(551, 629, 356, 404, db); w2 = R(661, 702, 356, 404, db); w3 = R(706, 763, 273, 318, db)
B.wall('p_white', bx0, bx1, 2.5, zm, [w1, w2]); win(B, *w1, 4, 'alu', sill=True); win(B, *w2, 2, 'alu')
B.wall('panel', bx0, bx1, zm, zt, [w3], d=-.06, rev=.2); win(B, *w3, 2, 'alu', d=.08, sill=False)
shell(B, 'p_white', bx0, bx1, zm, 0, 6, 0); shell(B, 'panel', bx0, bx1, zt, -.06, 6, zm)
B.box('conc', bx0 - .05, bx1 + .05, -.12, .1, zm - .08, zm + .04)
B.box('green', bx0 - .08, bx1 + .08, -.16, .3, zt, zt + .1)
streaks(B, bx0, bx1, zm - .08, .9); streaks(B, bx0, w3[0] - .1, zt, 1.3, -.07); streaks(B, w1[0], w1[1], w1[2] - .07, .7)
q = P(540, 322, db - .2); G2.cyl('alu', q[0], db - dg - .2, top, q[1], .11, n=12); G2.cyl('alu', q[0], db - dg - .2, q[1], q[1] + .1, .16, n=12)
tank(B, bx0 + 1.1, 3.0, zt, .55, 1.0, 'tankb'); clutter(B, bx0 + .3, bx1 - .3, .5, 4, zt, 5)

# =====================================================================================================
# 2. YELLOW HOUSE and the four storey cream building further left (lower detail)
# =====================================================================================================
Y_ = Side('BLD_HostalDorado_YellowHouse', D)
yx0, yx1 = X(340, 0, 600), SX0; yt = Z(531, 380)
dy1 = R(348, 366, 565, 668);
Y_.wall('p_ochre', yx0, yx1, 0, yt, [(dy1[0], dy1[1], .15, dy1[3])]); Y_.face('timber', dy1[0], dy1[1], .15, dy1[3], .2); grime(Y_, yx0, yx1); shell(Y_, 'p_ochre', yx0, yx1, yt, 0, 8)
x = yx0 + .1
while x < yx1 - .1: Y_.box('iron', x, x + .025, .02, .045, yt, yt + .75); x += .13
Y_.box('iron', yx0, yx1, .02, .05, yt + .72, yt + .76)
du = .9; U = Side('BLD_HostalDorado_YellowHouse', D + du)
ux0, um, ux1 = X(368, du, 470), X(480, du, 470), X(590, du, 450); uz1 = Z(422, 420, du)
w = R(403, 474, 430, 482, du)
U.wall('p_ochre', ux0, um, yt - .2, uz1, [w]); win(U, *w, 4, 'timber')
U.face('p_tan', um, ux1, yt - .2, uz1, -.25); q = R(481, 545, 428, 468, du - .25); U.face('room', *q, -.254); U.box('dtimber', q[0], q[1], -.29, -.255, q[2], q[2] + .06)
shell(U, 'p_ochre', ux0, um, uz1, 0, 6, yt - .2); shell(U, 'p_tan', um, ux1, uz1, -.25, 6, yt - .2)
def eave(s, a, b, z, out=.45, rise=.28):
    s.q('tile', [(a, -out, z), (b, -out, z), (b, .3, z + rise), (a, .3, z + rise)]); s.box('p_oldwhite', a, b, -out + .02, 0, z - .1, z - .02)
    x = a + .1
    while x < b:
        for k in range(3): d = -out + k * (out + .3) / 3; s.cyl('tile', x, z + .015 + rise * k / 3, d, d + (out + .3) / 3 - .02, .055, .045, n=6, axis='y')
        x += .2
eave(U, X(348, du, 420), ux1, uz1 + .02)

du = 1.6; A_ = Side('BLD_HostalDorado_LeftBlock', D + du)
ax0, ax1 = X(36, du, 420), X(352, du, 420); zt = Z(284, 200, du)
rows = [(Z(326, 180, du), Z(292, 180, du)), (Z(428, 180, du), Z(385, 180, du)), (Z(492, 180, du), Z(446, 180, du))]
cols = [(X(a, du, 400), X(b, du, 400)) for a, b in ((55, 115), (130, 205), (222, 268), (284, 330))]
H = [(a, b, c, e) for c, e in rows for a, b in cols]
dd = R(140, 225, 545, 668, du)
A_.wall('p_cream', ax0, ax1, 0, zt, H + [(dd[0], dd[1], 0, dd[3])])
for h in H: win(A_, *h, 2 if h[1] - h[0] < 1.6 else 4, 'timber' if random.random() < .5 else 'alu')
A_.face('room', dd[0], dd[1], 0, dd[3], .7); gate(A_, dd[0], dd[1], dd[3], 'green', .15)
for zz in (rows[0][0] - .5, rows[1][0] - .25, rows[2][0] - .25):
    A_.box('conc', ax0, ax1 - .8, -.55, 0, zz - .12, zz)
    x = ax0
    while x < ax1 - .8: A_.box('iron', x, x + .02, -.53, -.51, zz, zz + .55); x += .14
    A_.box('iron', ax0, ax1 - .8, -.54, -.5, zz + .53, zz + .57); streaks(A_, ax0, ax1 - .8, zz - .12, .55)
shell(A_, 'p_oldwhite', ax0, ax1, zt, 0, 8); A_.box('dtimber', ax0, ax1 - 1.5, -.3, .5, zt, zt + .22); grime(A_, ax0, dd[0]); grime(A_, dd[1], ax1)
tank(A_, ax0 + 9, 2.4, zt); clutter(A_, ax0 + 6, ax1 - .5, .4, 3, zt, 8)

# =====================================================================================================
# 3. HOSTAL DORADO (no. 312): Brulee + Probeka shopfronts, terrace with pergola, white gable, roof sign
# =====================================================================================================
H_ = Side('BLD_HostalDorado_Hostal', D)
HX0, HX1 = X(778), X(1190)
zf = Z(484, 900)                                                                 # terrace floor
door = R(833, 969, 548, 668); door = (door[0], door[1], .15, door[3])
shop = R(984, 1115, 545, 668); shop = (shop[0], shop[1], .15, shop[3])
side = R(1131, 1183, 550, 668); side = (side[0], side[1], .15, side[3])
H_.wall('p_white', HX0, X(983), 0, zf, [door], rev=.3); H_.wall('p_sage', X(983), HX1, 0, zf, [shop, side], rev=.3)
def room(s, a, b, z1, depth, back, wm):
    s.face(back, a - .05, b + .05, .15, z1, depth, True)
    s.q(wm, [(a, depth, .15), (a, .3, .15), (a, .3, z1), (a, depth, z1)]); s.q(wm, [(b, .3, .15), (b, depth, .15), (b, depth, z1), (b, .3, z1)])
    s.q('lwhite', [(a, depth, z1), (b, depth, z1), (b, .3, z1), (a, .3, z1)]); s.q('apron', [(a, 0, .155), (b, 0, .155), (b, depth, .155), (a, depth, .155)])
    for k in (.3, .7): x = a + (b - a) * k; s.box('lightp', x - .25, x + .25, .7, .8, z1 - .04, z1 - .005)
room(H_, door[0], door[1], door[3], 2.6, 'int_a', 'p_tan'); room(H_, shop[0], shop[1], shop[3], 2.4, 'int_b', 'p_sage'); room(H_, side[0], side[1], side[3], 3.0, 'room', 'room')
# glazed door: alu frames and clear glass
w = door[1] - door[0]
for k in (0, .27, .64, 1): x = door[0] + w * k; H_.box('alu', x - .03, x + .03, .04, .11, .15, door[3])
for z in (.17, door[3] - .42, door[3] - .03): H_.box('alu', door[0], door[1], .045, .1, z - .025, z + .025)
H_.face('clear', door[0], door[0] + w * .27, .15, door[3], .08); H_.face('clear', door[0] + w * .64, door[1], .15, door[3], .08)
H_.box('steel', door[0] + w * .6, door[0] + w * .62, 0, .03, 1.0, 1.55)
H_.box('timber', door[0] + .08, door[0] + w * .25, .5, .9, .15, 1.25)
# Probeka counter, stools, A-board
H_.box('lwhite', shop[0] + .15, shop[0] + 1.25, .55, 1.0, .15, 1.1); H_.box('timber', shop[0] + .1, shop[0] + 1.3, .5, 1.05, 1.1, 1.16)
for k in range(7): H_.cyl(f'g{(3, 4, 7)[k % 3]}', shop[0] + .25 + k * .13, .7, 1.16, 1.16 + random.uniform(.12, .3), .045, n=8)
q = R(1001, 1030, 590, 640); H_.box('green', q[0], q[1], -.35, -.3, q[2], q[3]); H_.box('lwhite', q[0] + .06, q[1] - .06, -.36, -.35, q[2] + .15, q[3] - .1)
for x in (q[0] + .03, q[1] - .07): H_.box('timber', x, x + .04, -.34, -.3, .15, q[2])
# roller shutter box above Probeka
q = R(983, 1121, 524, 546)
for k in range(6): z = q[2] + k * (q[3] - q[2]) / 6; H_.cyl('steel', z + .03, -.05, q[0], q[1], .0, n=3, axis='y') if False else H_.box('steel', q[0], q[1], -.12 + (k % 2) * .015, .02, z, z + (q[3] - q[2]) / 6)
H_.box('p_sage', X(1115), X(1131), -.12, 0, .15, q[2]); H_.box('steel', side[0], side[0] + .05, -.02, .2, .15, side[3]); gate(H_, side[0] + .06, side[1], side[3] - .1, 'iron', .2)
# fascias
a = R(769, 982, 486, 545); a2 = R(770, 885, 545, 560)
H_.box('p_oldwhite', a[0], a[1], -.22, 0, a[2], a[3]); H_.face('brulee', a[0], a[1], a[2], a[3], -.224, True)
x = a[0]; i = 0                                                                  # irregular plaster drip edge
prof = [.8, 1, .85, .9, .55, .35, .3, .45, .6, .5, .35, .2, .15, .2, .25, .1]
step = (a[1] - a[0]) / len(prof)
for k in prof:
    H_.box('p_oldwhite', x, x + step + .002, -.222, -.02, a[2] - (a[2] - a2[2]) * k, a[2] + .01); x += step
b = R(983, 1170, 481, 525); H_.box('lwhite', b[0], b[1], -.2, 0, b[2], b[3]); H_.face('probeka', b[0], b[1], b[2], b[3], -.204, True)
b = R(1148, 1172, 474, 521); H_.box('steel', b[0], b[1], -.42, -.22, b[2], b[3]); H_.face('blade_small', b[0], b[1], b[2], b[3], -.424, True)
# white pier: meters, number, intercom
for a_ in ((782, 795, 594, 618), (799, 814, 593, 618)):
    q = R(*a_); H_.box('steel', q[0], q[1], -.07, 0, q[2], q[3]); H_.box('alu', q[0] + .04, q[1] - .04, -.08, -.07, q[2] + .07, q[3] - .07)
q = R(820, 831, 558, 570); H_.box('lred', q[0], q[1], -.03, 0, q[2], q[3])
text3d('BLD_HostalDorado_312', '312', 'iron', X(808), D - .02, Z(567, 808), .15, depth=.02, fnt='arialbd.ttf')
grime(H_, HX0, door[0] - .02, .8); grime(H_, door[1] + .02, shop[0] - .02, .6)
pipe([(X(828), -.05, .2), (X(828), -.05, a[2] - .1)], .03, 'alu')
shell(H_, 'p_white', HX0, HX1, zf, 0, 3.0)
# ---- terrace
dt = 2.6; tx0, tx1 = X(776, 0, 450), X(1186, 0, 450)
H_.box('conc', tx0, tx1, -.3, .1, zf - .07, zf + .09); streaks(H_, tx0, tx1, zf - .07, .25, -.305)
zr = Z(430, 980)
x = tx0
for sx in (777, 840, 903, 985, 1045, 1110, 1183):
    x = X(sx, -.2, 450); H_.box('steel', x - .03, x + .03, -.24, -.18, zf, Z(380, sx, -.2))
for a_, b_ in zip((777, 840, 903, 985, 1045, 1110), (840, 903, 985, 1045, 1110, 1183)):
    H_.face('clear', X(a_, -.2, 450) + .06, X(b_, -.2, 450) - .06, zf + .14, zr - .05, -.21)
H_.box('alu', tx0, tx1, -.24, -.18, zr - .04, zr + .02); H_.box('steel', tx0, tx1, -.25, -.19, zf + .08, zf + .14)
# back wall of terrace with door, windows, plant mural panel
T2 = Side('BLD_HostalDorado_Hostal', D + dt)
bz = Z(424, 980, dt); b0, b1 = X(776, dt, 450), X(1192, dt, 450)
h1 = R(800, 860, 436, 486, dt); h2 = R(1075, 1150, 436, 486, dt)
T2.wall('p_white', b0, b1, zf, bz, [(h1[0], h1[1], zf, h1[3]), (h2[0], h2[1], zf, h2[3])]); win(T2, h1[0], h1[1], zf + .02, h1[3], 2, 'alu', sill=False); win(T2, h2[0], h2[1], zf + .02, h2[3], 3, 'alu', sill=False)
q = R(878, 918, 440, 482, dt); T2.face('probeka_sq', *q, -.02, True)
q = R(990, 1062, 430, 490, dt); T2.face('p_sage', q[0], q[1], zf, q[3], -.012)
H_.q('conc', [(b0, 0, zf), (b1, 0, zf), (b1, dt, zf), (b0, dt, zf)])
for sx in (830, 930, 1025, 1120):                                                 # tables, chairs
    x = X(sx, 1.0, 470); H_.cyl('iron', x, 1.0, zf, zf + .7, .025); H_.cyl('timber', x, 1.0, zf + .7, zf + .74, .32)
    for k in (-.5, .5): H_.box('timber', x + k - .17, x + k + .17, .85, 1.2, zf + .42, zf + .46); H_.box('timber', x + k * 1.3 - .03, x + k * 1.3 + .03, .85, 1.2, zf, zf + .92)
for sx in (815, 1010, 1165): x = X(sx, .4, 470); H_.cyl('tankb', x, .4, zf, zf + .35, .14, .19); H_.cyl('leaf', x, .4, zf + .35, zf + .95, .24, .05, 9)
# pergola: front beam high, red-brown roof falling to the back wall
zfr = Z(380, 980, -.3); zbk = Z(420, 980, dt); p0, p1 = X(774, -.3, 390), X(1186, -.3, 390)
H_.box('steel', p0, p1, -.34, -.24, zfr - .08, zfr + .05)
H_.q('roofred', [(p0, -.3, zfr - .03), (p0, dt, zbk), (p1, dt, zbk), (p1, -.3, zfr - .03)]); H_.q('rust', [(p0, -.3, zfr + .02), (p1, -.3, zfr + .02), (p1, dt, zbk + .06), (p0, dt, zbk + .06)])
for i in range(8):
    x = p0 + (p1 - p0) * i / 7
    for k in range(6):
        d0 = -.3 + k * (dt + .3) / 6; z = zfr - .03 + (zbk - zfr) * (k + .5) / 6
        H_.box('steel', x - .03, x + .03, d0, d0 + (dt + .3) / 6, z - .09, z - .01)
    if 0 < i < 7: pipe([(x, -.24, zfr - .1), (x + (p1 - p0) / 14, dt * .5, zbk + .1)], .022, 'steel') if i % 2 else None
for k in (.35, .75): d = -.3 + (dt + .3) * k; z = zfr + (zbk - zfr) * k - .08; H_.box('steel', p0, p1, d - .03, d + .03, z - .06, z)
def lights(a, b, sag, n):
    cable(a, b, sag, .006)
    for i in range(1, n):
        t = i / n; x, y, z = (a[j] + (b[j] - a[j]) * t for j in range(3)); z -= sag * 4 * t * (1 - t); ball(H_, 'lightp', x, y - D, z - .04, .03, 6)
for a_, b_ in ((777, 903), (903, 1045), (1045, 1183)): lights((X(a_, -.2, 430), D - .26, Z(447, a_, -.2)), (X(b_, -.2, 430), D - .26, Z(447, b_, -.2)), .18, 14)
# ---- white gable with glazing
dw = 2.8; W_ = Side('BLD_HostalDorado_Hostal', D + dw)
ap = P(938, 315, dw); l = P(822, 357, dw); r = P(1047, 357, dw); zb = bz - .1
wl = R(836, 899, 338, 392, dw); wr = R(946, 1040, 338, 392, dw)
def rz(x): return l[1] + (ap[1] - l[1]) * (x - l[0]) / (ap[0] - l[0]) if x < ap[0] else ap[1] + (r[1] - ap[1]) * (x - ap[0]) / (r[0] - ap[0])
wx0, wx1 = l[0] + .15, r[0] - .15
xs = sorted({wx0, wl[0], wl[1], ap[0], wr[0], wr[1], wx1} | {wl[0] + (wl[1] - wl[0]) * k / 4 for k in range(5)} | {wr[0] + (wr[1] - wr[0]) * k / 4 for k in range(5)})
for a_, b_ in zip(xs, xs[1:]):
    m_ = (a_ + b_) / 2; hole = next((h for h in (wl, wr) if h[0] < m_ < h[1]), None)
    ta, tb = rz(a_) - .1, rz(b_) - .1
    if hole:
        W_.face('p_white', a_, b_, zb, hole[2], 0)
        ha, hb = min(hole[3], ta), min(hole[3], tb)
        W_.q('glass', [(a_, .1, hole[2]), (b_, .1, hole[2]), (b_, .1, hb), (a_, .1, ha)])
        W_.q('p_white', [(a_, 0, ha), (b_, 0, hb), (b_, 0, tb), (a_, 0, ta)])
    else: W_.q('p_white', [(a_, 0, zb), (b_, 0, zb), (b_, 0, tb), (a_, 0, ta)])
for h in (wl, wr):
    for k in range(5): x = h[0] + (h[1] - h[0]) * k / 4; W_.box('alu', x - .025, x + .025, .02, .1, h[2], min(h[3], rz(x) - .1))
    W_.box('alu', h[0], h[1], .02, .1, h[2], h[2] + .05); W_.box('alu', h[0], h[1], .03, .09, h[2] + .5, h[2] + .54)
    W_.box('p_white', h[0] - .05, h[1] + .05, -.08, .05, h[2] - .07, h[2])
for (x0_, z0_), (x1_, z1_) in ((l, ap), (ap, r)):
    W_.q('lwhite', [(x0_, -.3, z0_ - .14), (x1_, -.3, z1_ - .14), (x1_, -.3, z1_ + .06), (x0_, -.3, z0_ + .06)])
    W_.q('conc', [(x0_, -.3, z0_ + .06), (x1_, -.3, z1_ + .06), (x1_, 1.6, z1_ + .06), (x0_, 1.6, z0_ + .06)])
    W_.q('p_oldwhite', [(x0_, 1.6, z0_ - .06), (x1_, 1.6, z1_ - .06), (x1_, -.3, z1_ - .06), (x0_, -.3, z0_ - .06)])
shell(W_, 'p_white', wx0, wx1, l[1] - .1, 0, 1.6, zb)
streaks(W_, wl[0], wl[1], wl[2] - .07, .5); streaks(W_, wr[0], wr[1], wr[2] - .07, .5)
T2.box('p_white', b0, X(822, dt, 390), .1, 3, zf, Z(372, 800, dt))              # flank walls beside the gable
shell(T2, 'p_white', b0, b1, bz, 0, 5, zf)
# ---- roof sign panel on a steel frame
db = 3.3; Bd = Side('BLD_HostalDorado_Hostal', D + db)
bx0, bx1 = X(801, db, 270), X(1060, db, 270); z0 = Z(322, 930, db); z1 = Z(216, 930, db)
Bd.box('p_oldwhite', bx0, bx1, 0, .12, z0, z1); Bd.box('steel', bx0 - .03, bx1 + .03, .01, .14, z1, z1 + .05); Bd.box('steel', bx0 - .03, bx1 + .03, .01, .14, z0 - .05, z0)
streaks(Bd, bx0, bx1, z1, .9)
under = Z(385, 930, db) - .3
for i in range(5):
    x = bx0 + .08 + (bx1 - bx0 - .16) * i / 4
    for d in (.2, 1.7): Bd.box('rust', x - .04, x + .04, d - .04, d + .04, bz, z0 + (z1 - z0) * (.8 if d > 1 else 0))
    pipe([(x, db + 1.7, z0 + (z1 - z0) * .8), (x, db + .2, z0)], .025, 'rust')
    if i < 4: pipe([(x, db + .2, bz), (x + (bx1 - bx0 - .16) / 4, db + .2, z0)], .022, 'rust')
Bd.box('rust', bx0, bx1, .12, .24, z0 - .3, z0 - .2)
Bd.box('rust', bx0, bx1, .3, 1.8, z0 - .12, z0 - .06)
q = R(822, 1034, 232, 260, db); n = 'HOSTAL'
for i, ch in enumerate(n):
    cx = q[0] + (q[1] - q[0]) * (i + .5) / 6; text3d(f'BLD_HostalDorado_L{i}', ch, 'lred', cx, D + db - .06, (q[2] + q[3]) / 2, q[3] - q[2], min((q[1] - q[0]) / 6 * .74, .7), .09)
for i, (a_, b_) in enumerate(((814, 836), (851, 874), (891, 914), (941, 966), (983, 1006), (1024, 1048))):
    q = R(a_, b_, 296, 311, db); Bd.box('alu', q[0] - .02, q[1] + .02, -.035, 0, q[2] - .02, q[3] + .02); Bd.face(f'chip{i}', *q, -.04, True)
# ---- blade sign: horizontal box perpendicular to the facade, over the sidewalk; HOSTAL row above DORADO
bx = 1.15; y0, y1 = 8.8, D + db; zb0, zb1 = 9.1, 10.42; d0, d1 = y0 - D, y1 - D
BL = Side('BLD_HostalDorado_BladeSign', D)
BL.box('steel', bx - .1, bx + .1, d0, d1, zb0, zb1)
for z in (zb0, zb1, (zb0 + zb1) / 2): BL.box('lyel', bx - .115, bx + .115, d0 - .02, d1, z - .018, z + .018)
BL.box('lyel', bx - .115, bx + .115, d0 - .03, d0, zb0, zb1)
for sgn in (-1, 1):
    for row, (txt, mn) in enumerate((('HOSTAL', 'lred'), ('DORADO', 'lyel'))):
        text3d(f'BLD_HostalDorado_V{sgn}{row}', txt, mn, bx + sgn * .13, (y0 + y1) / 2, zb1 - (zb1 - zb0) * (.25 + .5 * row), .48, (y1 - y0) - .5, .07, sgn * math.radians(90), 'arialbd.ttf')
for xx, zz in ((bx0, z1), (bx1, z1), (bx0, z0 + .4), (bx1, z0 + .4)): cable((bx, y0 + .15, zb1), (xx, D + db, zz), 0, .006)
# roof behind
Bd.box('p_white', X(1062, db, 300), X(1100, db, 300), .2, 3, zf, Z(300, 1080, db))
clutter(T2, X(1060, dt, 300), X(1160, dt, 300), .3, 3, bz, 9); clutter(Bd, bx0, bx1, 2.0, 4, bz, 6)
for k in range(5): x = X(1062 + k * 9, db, 320); Bd.box('rust', x, x + .04, .1, .14, bz, Z(285, 1070, db))
Bd.box('rust', X(1062, db, 300), X(1100, db, 300), .08, .16, Z(290, 1080, db), Z(286, 1080, db))

# =====================================================================================================
# 4. PINK BUILDING with Chifa ground floor
# =====================================================================================================
K = Side('BLD_HostalDorado_PinkBuilding', D)
px0, px1 = HX1, HX1 + 11.0
def XK(sx, sy=560, d=0): return X(sx, d, sy)
zg = Z(550, 1330); zfas = Z(457, 1330)
g1 = (XK(1222), XK(1405), .15, Z(568, 1300)); g2 = (XK(1455), XK(1530), Z(622, 1490), Z(567, 1490)); g3 = (XK(1600), XK(1700), .15, Z(568, 1600))
K.wall('p_red', px0, px1, 0, zg, [g1, g2, g3], rev=.25)
def rolldoor(s, a, b, z1, n):
    s.face('gdoor', a, b, .15, z1, .18); x = a
    while x <= b + .001: s.box('gdoor', x - .02, x + .02, .13, .18, .15, z1); x += (b - a) / n
    for z in (.17, z1 * .52, z1 - .03): s.box('gdoor', a, b, .12, .18, z - .03, z + .03)
    s.box('steel', (a + b) / 2 - .06, (a + b) / 2 + .06, .10, .14, 1.05, 1.15)
rolldoor(K, g1[0], g1[1], g1[3], 14); rolldoor(K, g3[0], g3[1], g3[3], 7)
win(K, *g2, 3, 'alu');
x = g2[0]
while x < g2[1]: K.box('iron', x, x + .018, -.03, -.01, g2[2] - .05, g2[3] + .05); x += .12
for z in (g2[2], g2[3]): K.box('iron', g2[0] - .05, g2[1] + .05, -.04, -.01, z, z + .025)
q = R(1531, 1590, 569, 628); K.box('lwhite', q[0] - .03, q[1] + .03, -.04, 0, q[2] - .03, q[3] + .03); K.face('poster_y', *q, -.045, True)
q = R(1297, 1310, 567, 582); K.box('lred', q[0], q[1], .09, .13, q[2], q[3])
for sx0, sx1 in ((1190, 1222), (1405, 1455)): grime(K, XK(sx0), XK(sx1), .9)
pipe([(XK(1208), -.05, .2), (XK(1208), -.05, zg - .1)], .03, 'alu')
# tiled eave + white slatted fascia with script
eave(K, px0, px1, zg - .02, .5, .22)
K.box('p_oldwhite', px0, px1, -.12, .1, zg + .22, zfas)
z = zg + .3
while z < zfas - .05: K.box('p_white', px0, px1, -.14, -.12, z, z + .09); z += .13
q = R(1428, 1575, 478, 520); K.face('chifa', q[0], q[1], q[2], q[3], -.15, True)
q = R(1610, 1720, 486, 516); K.face('wafun', q[0], q[1], q[2], q[3], -.15, True)
streaks(K, px0, px1, zfas, .55, -.147)
shell(K, 'p_pink', px0, px1, zfas, 0, 9)
K.box('conc', px0, px1, -.2, .1, zfas, zfas + .08)
# terrace with dark grille, set-back pink floor
dp = 1.1; K2 = Side('BLD_HostalDorado_PinkBuilding', D + dp)
zr2 = Z(408, 1330); x = px0 + .05
while x < px1: K.box('iron', x, x + .022, -.1, -.078, zfas + .08, zr2); x += .14
for z in (zfas + .2, zr2 - .04): K.box('iron', px0, px1, -.11, -.07, z, z + .045)
for i in range(9): x = px0 + i * 1.35; K.box('steel', x, x + .05, -.11, -.05, zfas, Z(392, 1330))
K.box('steel', px0, px1, -.11, -.05, Z(394, 1330), Z(392, 1330) + .02)
z2 = Z(362, 1330, dp)
H = [(X(a, dp, 420), X(b, dp, 420), Z(455, 1330, dp), Z(405, 1330, dp)) for a, b in ((1215, 1262), (1300, 1390), (1420, 1520), (1545, 1680))]
H = [(a, b, max(c, zfas + .1), e) for a, b, c, e in H]
K2.wall('p_pink', px0, px1 - .2, zfas, z2, H)
for h in H: win(K2, *h, 4, 'iron', sill=False)
K2.box('p_pink', px0 - .05, px1, -.55, .1, z2, z2 + .28); K2.box('lwhite', px0 - .05, px1, -.57, -.55, z2 + .2, z2 + .3); streaks(K2, px0, px1, z2, .5)
# top floor
dq = .7; K3 = Side('BLD_HostalDorado_PinkBuilding', D + dq)
z3 = Z(285, 1330, dq)
H = [(X(a, dq, 330), X(b, dq, 330), Z(352, (a + b) / 2, dq), Z(304, (a + b) / 2, dq)) for a, b in ((1204, 1296), (1388, 1502), (1530, 1640))]
slot = (X(1318, dq, 330), X(1350, dq, 330), z2 + .35, Z(298, 1330, dq))
K3.wall('p_pink', px0, px1 - .2, z2 + .28, z3, H + [slot])
for h in H: win(K3, *h, 3, 'alu', sill=True); streaks(K3, h[0], h[1], h[2] - .07, .35)
win(K3, *slot, 1, 'alu', curt=False, sill=False)
x = slot[0]
while x < slot[1]: K3.box('iron', x, x + .018, -.03, -.01, slot[2], slot[3]); x += .11
K3.box('lwhite', px0 - .05, px1, -.5, .1, z3, z3 + .16); K3.box('p_pink', px0 - .05, px1, -.35, .15, z3 + .16, z3 + .62); K3.box('lwhite', px0 - .06, px1, -.38, .18, z3 + .62, z3 + .7); streaks(K3, px0, px1, z3 + .62, .4, -.355)
shell(K2, 'p_pink', px0, px1, z3, 0, 7, zfas); K3.q('conc', [(px0, 0, z3 + .2), (px1, 0, z3 + .2), (px1, 6, z3 + .2), (px0, 6, z3 + .2)])
tank(K3, px0 + 7.5, 2.5, z3 + .2); clutter(K3, px0 + .5, px1 - .5, .4, 4, z3 + .2, 9)
q = R(1470, 1590, 190, 262, 4.0); Kr = Side('BLD_HostalDorado_PinkBuilding', D + 4.0); Kr.box('p_grey', q[0], q[1], 0, 3, z3, q[3]); Kr.box('dtimber', q[0] - .1, q[1] + .1, -.2, 3.1, q[3], q[3] + .12)

# ---------- extra weathering on the facades ----------
for a, b in ((X(420), X(766)),): streaks(S, a, b, Z(513, 590), 1.1, -.012)
for _ in range(3): x = random.uniform(px0, px1 - 2.5); streaks(K, x, x + 2.2, zfas - .02, .9, -.148)
streaks(H_, HX0, HX1, zf - .07, .9, -.012); grime(K, XK(1222), XK(1405), .5, .15, .10)
streaks(W_, wx0, wx0 + 1.0, l[1], .5, -.012); streaks(B, bx0, w1[0], zm - .1, 1.8, -.012); streaks(A_, ax0, ax1, zt, 1.4, -.012)
streaks(U, ux0, um, uz1, .7, -.012); streaks(Y_, yx0, yx1, yt, .9, -.012)

# ---------- plain masses further along the block so the street does not end in sky (context only) ----------
C_ = Side('CTX_FarBlock', D)
for x0, w, h, m in ((-36, 9, 7.5, 'p_oldwhite'), (-46, 10, 10.5, 'p_tan'), (-60, 14, 8, 'p_white'), (px1, 7, 8.2, 'p_oldwhite'), (px1 + 7, 9, 6.0, 'p_ochre'), (px1 + 16, 12, 11, 'p_white')):
    H = [(x0 + .8 + i * 2.2, x0 + 2.2 + i * 2.2, z, z + 1.3) for i in range(int((w - 1) / 2.2)) for z in (3.4, 6.2) if z + 1.6 < h]
    C_.wall(m, x0, x0 + w, 0, h, H); shell(C_, m, x0, x0 + w, h, 0, 8)
    for a, b, c, e in H: C_.face('glass', a, b, c, e, .2); C_.box('alu', (a + b) / 2 - .02, (a + b) / 2 + .02, .17, .2, c, e)
    C_.box('conc', x0, x0 + w, -.15, 0, 2.9, 3.05); shutter(C_, x0 + .5, x0 + w - .5, .15, 2.5, random.choice(('alu', 'blue', 'brown')), -.04)

# =====================================================================================================
# props: poles, banner, cables, motorbikes, bins
# =====================================================================================================
ppx = X(262, -1.7, 500)
pole(ppx, D - 1.7, lamp=-1); pole(px1 - 1.0, D - 1.7, lamp=-1)
B_ = Side('PROP_Banner', D - 1.9)
q = R(224, 296, 436, 548, -1.9); B_.box('steel', q[0] - .03, q[1] + .03, 0, .05, q[2] - .03, q[3] + .03); B_.face('banner', *q, -.006, True)
def wire(sx0, sy0, sx1, sy1, sag, d=-1.7, r=.011):
    a = P(sx0, sy0, d); b = P(sx1, sy1, d); cable((a[0], D + d, a[1]), (b[0], D + d, b[1]), sag, r * 1.35)
for sy0, sym, sy1, r in ((338, 352, 336, .016), (349, 358, 345, .011), (356, 370, 352, .022), (372, 382, 366, .018), (384, 392, 381, .012), (366, 374, 358, .008), (319, 342, 317, .007), (344, 362, 341, .03), (378, 392, 374, .009)):
    wire(262, sy0, 1000, sym - 3, .08, -1.7, r); wire(1000, sym - 3, 1660, sy1, .1, -1.7, r); wire(-80, sy0 - 8, 262, sy0, .15, -1.7, r)
for sx, sy in ((520, 510), (700, 430), (950, 420), (1180, 470)): a = P(262, 352, -1.7); b = P(sx, sy, -.1); cable((a[0], D - 1.7, a[1]), (b[0], D - .1, b[1]), .35, .006)
for k in range(3): ring(ppx + .25 + k * .05, D - 1.75, 5.6 - .12 * k, .26)
pipe([(ppx + .2, -1.7, .2), (ppx + .2, -1.7, 6.2)], .03, 'cable')

def moto(u, v, ang, col):
    s = Side('VEH_moto', 0); G_ = Side('tmp', 0)
    global G; keep = G; G = Side('VEH_moto', 0)
    c, q = math.cos(ang), math.sin(ang); W = lambda l, z, o=0: (u + (c * l - q * o) * 1.27, v + (q * l + c * o) * 1.27, z * 1.22)
    for l in (-.65, .65):
        for r_, rr, m in ((.29, .06, 'rubber'), (.18, .018, 'rim')): tube([W(l + r_ * math.cos(t * math.pi / 8), .36 + r_ * math.sin(t * math.pi / 8)) for t in range(17)], rr, m, 6)
        for t in range(6): tube([W(l, .36), W(l + .18 * math.cos(t * 1.05), .36 + .18 * math.sin(t * 1.05))], .01, 'rim', 4)
    tube([W(-.65, .36), W(-.3, .5), W(.2, .45), W(.65, .36)], .05, 'steel', 6)
    tube([W(.65, .36), W(.45, .95), W(.38, 1.05)], .035, 'alu', 6); tube([W(.38, 1.04, -.32), W(.4, 1.06), W(.38, 1.04, .32)], .02, 'rubber', 6)
    tube([W(-.12, .42), W(.15, .42)], .14, 'steel', 8)
    tube([W(-.05, .72), W(.2, .82), W(.34, .78)], .15, col, 8); tube([W(-.7, .76), W(-.35, .72), W(0, .72)], .085, 'rubber', 8)
    tube([W(-.85, .74), W(-.55, .66), W(-.2, .6)], .08, col, 8); tube([W(.4, .9), W(.55, .88)], .1, col, 8); tube([W(-.1, .35, .15), W(-.75, .3, .15)], .045, 'alu', 8)
    G = keep
for i, (sx, col) in enumerate(((90, 'car2'), (150, 'car4'), (205, 'car3'), (268, 'car4'))):
    moto(X(sx, -2.0, 690), D - 2.75, math.radians(-35 - i * 3), col)
for sx, m in ((28, 'painty'),):
    x = X(sx, -2.3, 640); V_ = Side('VEH_cart', D - 2.3); V_.box('painty', x - .5, x + .5, -.35, .35, .45, 1.15); [V_.cyl('rubber', x + k, .26, -.4, .4, .2, n=14, axis='y') for k in (-.35, .35)]

# ---------- parked cars ----------
def parked(name, sx0, sx1, y, paint, suv=False, sz=1.0, sy=1.0):
    x0 = X(sx0, y - D, 690); x1 = X(sx1, y - D, 690); r = car(name, x0, y, 0, paint, suv); r.scale = ((x1 - x0) / 4.35, sy, sz); r.location.z = .02
parked('VEH_van', 402, 735, 6.9, 'vanblue', True, 1.20, 1.02)
parked('VEH_white', 853, 1208, 6.3, 'car6', False, 1.02, .97)
parked('VEH_suv', 1292, 1730, 6.0, 'car1', True, 1.0, 1.04)

# ---------- ground (context) ----------
R_ = Side('CTX_Road', 0)
R_.q('road', [(-70, -2.5, 0), (70, -2.5, 0), (70, 4.9, 0), (-70, 4.9, 0)])
R_.box('apron', -70, 70, 4.9, D - 1.7, -.2, .02); R_.box('sidewalk', -70, 70, D - 1.7, D + 9, -.2, .15)
R_.q('brick', [(X(330, -5, 760), 5.0, .025), (X(470, -5, 760), 5.0, .025), (X(500, -4, 740), 6.2, .025), (X(380, -4, 740), 6.2, .025)])
for sx in (330, 700, 915): x = X(sx, -4.3, 740); stripe(R_, x, x + .14, 5.6, 1.4, 'painty', .03)
for k in range(8): stripe(R_, -40 + k * 11, -36 + k * 11, 2.2, .12, 'paintw')
R_.box('curb', -70, 70, -2.75, -2.5, -.1, .16); R_.box('painty', -70, 70, -2.76, -2.49, .12, .163)
R_.box('grass', -70, 70, -10, -2.75, -.2, .1); R_.q('road', [(-70, -18, 0), (70, -18, 0), (70, -10, 0), (-70, -10, 0)])
keep = G; G = Side('CTX_Trees', 0)
for x in (-17, -6, 9, 21): tree(x, -5.5, 5.5)
G = keep
for k in range(90):                                                               # litter and oil stains
    x = random.uniform(-18, 14); y = random.uniform(4.6, D - .4); z = .024 if y < D - 1.7 else .154; e = random.uniform(.015, .06)
    R_.q(random.choice(('curb', 'paintw', 'conc', 'trunk', 'rubber')), [(x, y, z), (x + e, y + e * .3, z), (x + e * .6, y + e, z), (x - e * .2, y + e * .7, z)])

finish('hostal_dorado', -12.0797041, -77.0876422, 207, {'front': ((0, 0, 2.5), 100, 90, 6), 'eye': ((-10.6, 8.9, 1.80), 25, 68, 11)})
