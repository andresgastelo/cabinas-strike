# Comisaria de San Miguel (PNP), Av. Costanera 400 - street anchor. Original geometry, self-made textures.
# Local frame: origin = Street View camera ground point. X along the main (sign) facade, +Y toward it.
# +X = compass 28 deg (fitted: level roof/window/band edges across front.png and right.png). Facade plane Y = 7.5 (assumed scale).
import sys; exec(open(sys.argv[sys.argv.index('--')+1]+'/tools/kit.py',encoding='utf-8').read())
T = ROOT + '/anchors/comisaria/tex/'
sn = PBR + 'stucco_wall/stucco_wall_normal.jpg'
for n in ('w_green', 'w_white', 'w_beige', 'w_yellow', 'w_tan', 'w_apt'): mat(n, tex=T + n + '.jpg', nrm=sn, tile=5.0, rough=.93, ns=.45)
mat('marble', tex=T + 'marble.jpg', tile=2.6, rough=.28)
mat('frame', (.05, .042, .036), .45, .6); mat('gold', (.55, .39, .10), .38, .55); mat('pale', (.62, .58, .46), .45, .3); mat('shadow', (.035, .03, .02), .8)
mat('cur1', (.50, .41, .27), .95); mat('cur2', (.38, .31, .20), .95); mat('cur3', (.60, .55, .43), .95); mat('cloth', (.72, .72, .68), .9)
mat('tile', (.28, .06, .03), .75); mat('red', (.45, .012, .012), .7); mat('fw', (.75, .75, .73), .7)
mat('navy', (.010, .045, .16), .45, .3); mat('lblue', (.075, .27, .55), .45, .2); mat('turf', (.045, .11, .025), .95); mat('track', (.02, .09, .30), .8)
mat('slate', (.035, .04, .075), .6); mat('seat', (.012, .012, .012), .7); mat('mgreen', (.012, .03, .02), .3, .3)
def alpha_mat(n, path=None, col=None, a=1, rough=.6):
    mat(n, col or (.5, .5, .5), rough, tex=path)
    m = MATS[n]; t = m.node_tree; b = t.nodes['Principled BSDF']
    if path: i = next(x for x in t.nodes if x.type == 'TEX_IMAGE'); t.links.new(i.outputs['Alpha'], b.inputs['Alpha'])
    else: b.inputs['Alpha'].default_value = a
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    else: m.blend_method = 'BLEND'
alpha_mat('tint', col=(.03, .035, .035), a=.22, rough=.04); alpha_mat('streak', T + 'streak.png', rough=.95); alpha_mat('net', T + 'net.png')
mat('asph', tex=T + 'asph.jpg', nrm=PBR + 'asphalt_lima/asphalt_lima_normal.jpg', tile=5, rough=.93, ns=.3)
mat('advert', tex=T + 'advert.jpg', rough=.5)
sc.cycles.transparent_max_bounces = 24

class Rot(Side):
    """proper rotation: origin (x0,y0), u axis at angle a (deg, ccw from +X), d is 90 deg ccw of u."""
    def __init__(s, g, x0, y0, a): s.g, s.x, s.y = g, x0, y0; s.c, s.s = math.cos(math.radians(a)), math.sin(math.radians(a))
    def T(s, p): u, d, z = p; return (s.x + u * s.c - d * s.s, s.y + u * s.s + d * s.c, z)

def streak(s, a, b, z, h, d=-.012):
    w = max(1, (b - a) / 2.4); o = random.random()
    s.q('streak', [(a, d, z - h), (b, d, z - h), (b, d, z), (a, d, z)], [(o, 0), (o + w, 0), (o + w, 1), (o, 1)])

def ribbon(s, a, b, c, e, d=0, grille=False, pale=True):
    """long recessed window: room behind, pleated curtains behind tinted glass, dark bronze frames."""
    D = d + .13; n = max(2, round((b - a) / .78))
    s.face('room', a, b, c, e, d + .55)
    ws = [random.uniform(.8, 1.2) for _ in range(n)]; k = (b - a) / sum(ws); x = a
    opened = random.randrange(n) if random.random() < .55 else -1
    for i, w in enumerate(ws):
        x0, x1 = x, x + w * k; x = x1
        if i != opened:
            s.face('tint', x0, x1, c, e, D + .015)
            if pale and random.random() < .9:
                cm = random.choice(('cur1', 'cur1', 'cur2', 'cur3')); X = x0; j = 0; lo = c + random.choice((0, 0, 0, .12, .3))
                end = x1 if random.random() < .8 else x0 + (x1 - x0) * .6
                while X < end - .005:
                    Y = min(X + random.uniform(.06, .14), end); p, q = (.088, .118) if j % 2 else (.118, .088)
                    s.q(cm, [(X, D + p, lo), (Y, D + q, lo), (Y, D + q, e), (X, D + p, e)]); X = Y; j += 1
        elif random.random() < .45:     # bunched white cloth in the open pane
            tie = c + (e - c) * random.uniform(.25, .5); side = random.random() < .5
            for j in range(7):      # knotted curtain: folds gathered to one side
                t0, t1 = j / 7, (j + 1) / 7; q0, q1 = (.05, .13) if j % 2 else (.13, .05)
                X = lambda t: x0 + (x1 - x0) * (t if side else 1 - t)
                Z = lambda t: x0 + (x1 - x0) * ((.08 + .22 * t) if side else (.92 - .22 * t))
                s.q('cloth', [(Z(t0), D + q0, tie), (Z(t1), D + q1, tie), (X(t1), D + q1, e), (X(t0), D + q0, e)])
        s.box('frame', x0 - .022, x0 + .022, D - .01, D + .045, c, e)
    s.box('frame', b - .045, b, D - .01, D + .045, c, e)
    for z0, z1 in ((c, c + .055), (e - .055, e), (c + (e - c) * .74, c + (e - c) * .74 + .03)): s.box('frame', a, b, D - .012, D + .04, z0, z1)
    s.box('conc', a - .06, b + .06, d - .065, d + .14, c - .07, c)
    streak(s, a - .05, b + .05, c - .07, random.uniform(.4, .8), d - .008)
    if grille:
        x = a
        while x < b + .01: s.box('iron', x - .009, x + .009, d - .08, d - .062, c - .05, e + .05); x += .13
        for z in (c, (c + e) / 2, e): s.box('iron', a - .05, b + .05, d - .085, d - .06, z - .012, z + .012)

def text(name, body, x0, x1, z0, h, y, m):
    """raised lettering facing -Y, stretched to x0..x1, cap height h."""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf', check_existing=True)
    cu.size = h / .716; cu.extrude = .028; cu.resolution_u = 3
    o = bpy.data.objects.new(name + '_tmp', cu); sc.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    xs = [v.co.x for v in me.vertices]; k = (x1 - x0) / (max(xs) - min(xs)); mn = min(xs)
    for off, mm, tag in ((0, m, ''), (.022, 'shadow', '_sh')):
        V = [(x0 + (v.co.x - mn) * k + off, y - v.co.z + (.03 if tag else 0), z0 + v.co.y - off) for v in me.vertices]
        F = [tuple(p.vertices) for p in me.polygons]
        if tag: F = [f for f, p in zip(F, me.polygons) if p.normal.z > .9]
        nm = bpy.data.meshes.new(name + tag); nm.from_pydata(V, [], F); nm.uv_layers.new(name='UVMap'); nm.materials.append(MATS[mm])
        ob = bpy.data.objects.new(name + tag, nm); sc.collection.objects.link(ob)

# ================= comisaria =================
XL, XR, Y0, YB, ZT = -14.7, 3.0, 7.5, 17.5, 12.0
BAYS = [(-14.15, -9.25), (-8.75, -4.6), (-3.9, -1.2), (-.85, 2.65)]
ROWS = [(4.18, 5.55), (7.22, 8.52), (9.98, 11.38)]
XF = -4.3   # flag / paint split
S = Side('BLD_Comisaria_front', Y0)
def holes(rows, a, b): return [(x0, x1, c, e) for c, e in rows for x0, x1 in BAYS if a <= x0 < b]
DOOR = (-8.0, -6.2, 0, 2.45)
GW = [(-5.3, -3.2, 1.25, 2.5), (-2.5, -.2, 1.25, 2.5), (.5, 2.4, 1.25, 2.5)]
S.wall('w_white', XL, XR, 0, 3.0, [DOOR] + GW, rev=.25)
S.wall('w_white', XL, XR, 3.0, 5.8, holes(ROWS[:1], XL, XR), rev=.18)
S.wall('w_green', XL, XF, 5.8, ZT, holes(ROWS[1:], XL, XF), rev=.18)
def clipz(H, z0, z1): return [(a, b, max(c, z0), min(e, z1)) for a, b, c, e in H if e > z0 and c < z1]
HR = holes(ROWS[1:], XF, XR)
S.wall('w_white', XF, XR, 5.8, 8.5, clipz(HR, 5.8, 8.5), rev=.18); S.wall('w_green', XF, XR, 8.5, ZT, clipz(HR, 8.5, ZT), rev=.18)
for r, (c, e) in enumerate(ROWS):
    for a, b in BAYS: ribbon(S, a, b, c, e)
for a, b, c, e in GW: ribbon(S, a, b, c, e, grille=True)
# marble bands and dado
def marble(s, a, b, z0, z1, d=-.05): s.box('marble', a, b, d, .02, z0, z1); s.box('w_white', a, b, d - .02, d + .02, z1, z1 + .035)
marble(S, XL - .05, XR, 5.63, 5.97); marble(S, XL - .05, XR, 2.72, 3.0, -.07)
for a, b in ((XL - .05, DOOR[0]), (DOOR[1], XR)): S.box('marble', a, b, -.06, .02, .12, 1.12); S.box('conc', a, b, -.09, .02, 1.12, 1.17)
# entrance (assumed: hidden by the bus)
S.face('room', DOOR[0], DOOR[1], 0, 2.45, .9); S.box('frame', DOOR[0], DOOR[0] + .07, .1, .2, .15, 2.45); S.box('frame', DOOR[1] - .07, DOOR[1], .1, .2, .15, 2.45)
for x0, x1 in ((DOOR[0] + .07, -7.12), (-7.08, DOOR[1] - .07)):
    S.face('tint', x0, x1, .2, 2.05, .17)
    for z in (.2, 1.0, 2.05): S.box('frame', x0, x1, .15, .2, z, z + .07)
    S.box('frame', x1 - .05, x1, .15, .2, .2, 2.1)
S.box('mgreen', DOOR[0] - .3, DOOR[1] + .3, -.55, .0, 2.5, 2.68)
text('BLD_Comisaria_noplate', 'COMISARIA', -7.75, -6.45, 2.54, .11, Y0 - .57, 'fw')
for i, z in enumerate((.05, .15)): S.box('conc', DOOR[0] - .4 + i * .15, DOOR[1] + .4 - i * .15, -.7 + i * .3, .0, z - .05, z + .05)
# vertical joints, thin pipes, roof edge
S.box('w_white', XF - .05, XF + .05, -.035, 0, 5.97, ZT); S.box('conc', XF + .12, XF + .16, -.05, 0, 3.0, ZT)
S.box('w_green', XL - .02, XL + .3, -.04, 0, 5.97, ZT); S.box('w_white', XR - .3, XR, -.04, 0, 3.0, 5.63)
S.box('slate', XL - .14, XR + .02, -.16, .22, ZT, ZT + .09); S.box('conc', XL - .06, XR, -.06, .2, ZT + .09, ZT + .16)
streak(S, XL, XR, ZT - .01, .55); streak(S, XL, XR, 5.62, .5, -.06); streak(S, XL, DOOR[0], 2.7, .6, -.08); streak(S, DOOR[1], XR, 2.7, .6, -.08)
for a, b in ((XL, -11), (-6, -3), (0, XR)): streak(S, a, b, 9.9, 1.1)
# sign
text('BLD_Comisaria_sign1', 'POLICIA NACIONAL DEL', -11.25, -5.85, 3.55, .38, Y0 - .06, 'gold')
text('BLD_Comisaria_sign1b', 'PERU', -5.62, -4.45, 3.55, .38, Y0 - .06, 'pale')
text('BLD_Comisaria_sign2', 'COMISARIA SAN MIGUEL', -10.45, -4.95, 3.08, .34, Y0 - .09, 'gold')
# Costanera facade (no reference view: assumption) - u runs from the back to the street corner
W = Rot('BLD_Comisaria_costanera', XL, YB, -90); LN = YB - Y0
CB = [(.7, 4.6), (5.4, 9.3)]
CH = lambda rows: [(a, b, c, e) for c, e in rows for a, b in CB]
W.wall('w_white', 0, LN, 0, 5.8, CH(ROWS[:1]) + [(6.6, 8.6, 1.25, 2.5)], rev=.18); W.wall('w_green', 0, LN, 5.8, ZT, CH(ROWS[1:]), rev=.18)
for c, e in ROWS:
    for a, b in CB: ribbon(W, a, b, c, e)
ribbon(W, 6.6, 8.6, 1.25, 2.5, grille=True)
marble(W, 0, LN, 5.63, 5.97); marble(W, 0, LN + .05, 2.72, 3.0, -.07); W.box('marble', 0, LN + .05, -.06, .02, .12, 1.12)
W.box('slate', 0, LN + .14, -.16, .22, ZT, ZT + .09); streak(W, 0, LN, ZT - .01, .8); streak(W, 0, LN, 5.62, .5, -.06)
# back, party wall, roof and clutter
B = Side('BLD_Comisaria_shell', 0)
B.q('w_white', [(XR, Y0, 0), (XR, YB, 0), (XR, YB, ZT), (XR, Y0, ZT)]); B.q('w_green', [(XR, YB, 0), (XL, YB, 0), (XL, YB, ZT), (XR, YB, ZT)])
B.q('conc', [(XL, Y0 + .2, ZT - .35), (XR, Y0 + .2, ZT - .35), (XR, YB, ZT - .35), (XL, YB, ZT - .35)])
B.box('w_green', XR - .15, XR, Y0 + .1, YB, ZT, ZT + .25); B.box('w_green', XL, XR, YB - .15, YB, ZT, ZT + .4)
B.box('w_white', -6.5, -2.5, 11.5, 15.5, ZT - .35, ZT + 1.9); B.box('slate', -6.6, -2.4, 11.4, 15.6, ZT + 1.9, ZT + 2.0)
for x, y, m in ((-11.5, 11.0, 'tank'), (-10.1, 11.2, 'tankb'), (.8, 10.0, 'tank')):
    B.box('iron', x - .5, x + .5, y - .5, y + .5, ZT - .35, ZT + .2); B.cyl(m, x, y, ZT + .2, ZT + 1.35, .55, .55, 18); B.cyl(m, x, y, ZT + 1.35, ZT + 1.62, .55, .15, 18)
for x, y, h in ((-13.6, 8.2, 2.4), (-8.0, 9.0, 1.5), (-1.0, 8.4, 3.0), (2.4, 8.0, 1.8), (-4.6, 12.0, 4.2)):
    B.cyl('iron', x, y, ZT - .35, ZT + h, .018, n=5); [B.box('iron', x - .25 + k * .05, x + .25 - k * .05, y - .008, y + .008, ZT + h - .1 - k * .16, ZT + h - .085 - k * .16) for k in range(3)]
for x in (-13.9, -13.6, -13.3): B.cyl('iron', x, YB - .3, ZT, ZT + .9, .01, n=4)
# flag on its pole
F_ = Side('PROP_Flag', 0)
F_.cyl('alu', -4.3, 7.22, 3.6, 9.0, .024, n=8); F_.cyl('gold', -4.3, 7.22, 9.0, 9.1, .05, .01, 8)
for z in (3.8, 5.8): F_.box('iron', -4.33, -4.27, 7.22, 7.5, z, z + .05)
def fp(i, j):
    t = j / 22; w = .12 + .55 * math.sin(math.pi * min(1, t * 1.25)) * (1 - .35 * t); x = -4.3 + w * (i / 12 - .12) + .1 * math.sin(t * 5) * t
    return (x, 7.16 + .085 * math.sin(i * 1.7 + t * 6) * (.3 + t), 8.75 - 4.0 * t - .5 * (i / 12) ** 1.5 * (1 - t * .5))
for i in range(12):
    for j in range(22): F_.q('fw' if 4 <= i < 7 else 'red', [fp(i, j + 1), fp(i + 1, j + 1), fp(i + 1, j), fp(i, j)])
# guard booth with tile awning, planted strip, posts and chain (partly assumed)
K = Side('BLD_Comisaria_booth', 0)
K.wall('w_white', -12.7, -10.1, .1, 2.35, [(-12.35, -10.55, 1.15, 1.85)], d=6.45, rev=.12); ribbon(K, -12.35, -10.55, 1.15, 1.85, d=6.45, pale=False)
for x in (-12.7, -10.1): K.q('w_white', [(x, 6.45, .1), (x, 7.5, .1), (x, 7.5, 2.35), (x, 6.45, 2.35)])
K.box('marble', -12.76, -10.04, 6.39, 6.47, .1, .95); K.box('w_white', -12.75, -10.05, 6.4, 7.5, 2.3, 2.42)
def awning(a, b, y0, y1, z0, z1):
    K.q('tile', [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)]); x = a
    while x <= b: tube_b = [(x, y0 - .02, z0 + .03), (x, y1, z1 + .03)]; K_tube(tube_b, .032, 'tile'); x += .16
def K_tube(P, r, m, n=6):
    a, b = Vector(P[0]), Vector(P[1]); t = (b - a).normalized(); x = t.cross(Vector((0, 0, 1))).normalized(); y = t.cross(x)
    R = [(math.cos(2 * math.pi * i / n) * x + math.sin(2 * math.pi * i / n) * y) * r for i in range(n)]
    for i in range(n): j = (i + 1) % n; K.q(m, [tuple(a + R[i]), tuple(a + R[j]), tuple(b + R[j]), tuple(b + R[i])])
awning(-13.3, -9.5, 6.0, 7.45, 2.45, 2.82)
P = Side('PROP_Front', 0)
for a, b in ((-13.0, DOOR[0] - .5), (DOOR[1] + .5, 2.9)):
    P.box('painty', a, b, 5.95, 6.1, .1, .36); P.box('turf', a, b, 6.1, 7.45, .1, .27)
    x = a + .4
    while x < b - .3:
        for k in range(random.randrange(3, 9)): ball(P, 'leaf', x + random.uniform(-.3, .3), random.uniform(6.5, 7.2), .3 + random.random() * .18, random.uniform(.08, .2), 7)
        x += .9
    x = a + .05; prev = None
    while x <= b:
        P.cyl('iron', x, 6.02, .3, .98, .035, n=8); ball(P, 'iron', x, 6.02, 1.0, .055, 8)
        if prev is not None: cable((prev, 6.02, .9), (x, 6.02, .9), .14, .013)
        prev = x; x += 1.15

# ================= neighbours =================
H = Side('BLD_Comisaria_casa_amarilla', Y0)
yw = (4.35, 6.65, 7.05, 8.35)
H.wall('w_yellow', XR, 7.9, 0, 9.0, [yw, (3.5, 4.6, 0, 2.3), (5.2, 7.4, 0, 2.4), (4.4, 6.8, 4.0, 5.4)])
ribbon(H, *yw); ribbon(H, 4.4, 6.8, 4.0, 5.4, grille=True)
shutter(H, 3.5, 4.6, 0, 2.3, 'brown'); H.face('brown', 5.2, 7.4, 0, 2.4, .25); gate(H, 5.2, 7.4, 2.4, 'iron', .12)
H.box('w_yellow', XR, 7.9, 0, 4.5, 9.0, 9.12)
def tiles(s, a, b, z):
    s.q('tile', [(a, -.45, z), (b, -.45, z), (b, .05, z + .28), (a, .05, z + .28)]); x = a
    while x <= b: s.cyl('tile', x, z + .04, -.47, -.1, .045, n=6, axis='y'); x += .17
tiles(H, XR + .5, 7.9, 8.72)
H.box('w_yellow', 3.9, 7.6, -.35, 0, 6.75, 7.0); streak(H, 3.9, 7.6, 6.75, .5); streak(H, XR, 7.9, 8.7, .6)
# green sloping party wall seen beside the station
for d in (-.45, -.25): H.q('w_green', [(XR, d, 0), (XR + 1.5, d, 0), (XR + 1.5, d, 6.3), (XR, d, 7.2)])
H.q('w_green', [(XR + 1.5, -.45, 0), (XR + 1.5, -.25, 0), (XR + 1.5, -.25, 6.3), (XR + 1.5, -.45, 6.3)]); H.q('conc', [(XR, -.46, 7.2), (XR + 1.5, -.46, 6.3), (XR + 1.5, -.24, 6.3), (XR, -.24, 7.2)])
H.q('w_yellow', [(7.9, 0, 0), (7.9, 6, 0), (7.9, 6, 9), (7.9, 0, 9)]); H.q('w_yellow', [(XR, 6, 0), (7.9, 6, 0), (7.9, 6, 9), (XR, 6, 9)]); H.q('conc', [(XR, .1, 8.8), (7.9, .1, 8.8), (7.9, 6, 8.8), (XR, 6, 8.8)])
C = Side('BLD_Comisaria_casa_marron', Y0)
cw = [(9.1, 9.95, 6.3, 7.9), (11.45, 12.3, 6.6, 8.1)]
C.wall('w_tan', 7.9, 13.3, 0, 9.9, cw + [(8.6, 10.6, 0, 2.4), (11.2, 12.4, 0, 2.4)])
for h in cw: ribbon(C, *h)
C.face('brown', 8.6, 10.6, 0, 2.4, .25); shutter(C, 8.6, 10.6, 0, 2.4, 'brown'); gate(C, 11.2, 12.4, 2.4, 'iron', .1); C.face('room', 11.2, 12.4, 0, 2.4, .6)
# sloped parapet step, glass railing on top
C.q('w_tan', [(7.9, 0, 9.0), (10.0, 0, 9.9), (10.0, 0, 10.45), (7.9, 0, 9.35)])
C.box('w_beige', 10.0, 13.3, -.12, .1, 9.9, 10.45)
C.face('tint', 10.0, 13.3, 10.45, 11.15, .05); C.box('alu', 10.0, 13.3, .02, .08, 11.13, 11.18)
for k in range(5): C.box('alu', 10.0 + k * .81, 10.03 + k * .81, .03, .07, 10.45, 11.15)
C.q('w_tan', [(13.3, 0, 0), (13.3, 4.5, 0), (13.3, 4.5, 9.9), (13.3, 0, 9.9)]); C.q('w_tan', [(7.9, 4.5, 0), (13.3, 4.5, 0), (13.3, 4.5, 9.9), (7.9, 4.5, 9.9)]); C.q('conc', [(7.9, .1, 9.7), (13.3, .1, 9.7), (13.3, 4.5, 9.7), (7.9, 4.5, 9.7)])
streak(C, 7.9, 13.3, 9.9, .9)
# apartment block: street face X 22..29, curved balconies on its -X face
AX, AX1, AY1, AH = 22.0, 29.0, 13.2, 15.0
A_ = Side('BLD_Comisaria_edificio', Y0)
aw = [(24.3, 25.7, z, z + 1.35) for z in (4.0, 6.8, 9.6, 12.3)]
A_.wall('w_apt', AX, AX1, 0, AH, aw + [(23.0, 24.2, 0, 2.45), (25.0, 27.2, 0, 2.6)])
for h in aw: ribbon(A_, *h)
for a, b, h in ((23.0, 24.2, 2.45), (25.0, 27.2, 2.6)):
    A_.face('brown', a, b, 0, h, .2)
    for k in range(int((b - a) / .2)): A_.box('brown', a + k * .2 + .04, a + k * .2 + .16, .15, .2, .3, h - .15)
for z in (3.2, 14.75): A_.box('w_apt', AX, AX1 + .1, -.3, .05, z, z + .22)
tiles(A_, 24.0, 28.0, 2.95)
AB = Side('BLD_Comisaria_edificio_balcones', 0)
def side_face(m, y0, y1, z0, z1, x): AB.q(m, [(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)])
side_face('w_apt', Y0, AY1, 0, AH, AX)
for z in (3.4, 6.2, 9.0, 11.8):
    pts = [(AX - 1.7 * math.sin(math.pi * i / 16) ** .6 if 0 < i < 16 else AX, Y0 + (AY1 - Y0) * (1 - math.cos(math.pi * i / 16)) / 2) for i in range(17)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for dx, zz0, zz1 in ((0, z - .22, z + .95), (.14, z, z + .95)):
            AB.q('w_apt', [(x1 + dx, y1, zz0), (x0 + dx, y0, zz0), (x0 + dx, y0, zz1), (x1 + dx, y1, zz1)])
        AB.q('conc', [(x0, y0, z + .95), (x0 + .14, y0, z + .95), (x1 + .14, y1, z + .95), (x1, y1, z + .95)])
        AB.q('w_apt', [(x0, y0, z - .22), (AX, y0, z - .22), (AX, y1, z - .22), (x1, y1, z - .22)])
        AB.q('conc', [(x0, y0, z + .02), (x1, y1, z + .02), (AX, y1, z + .02), (AX, y0, z + .02)])
    side_face('room', Y0 + 1.0, Y0 + 2.4, z + .05, z + 2.2, AX - .02); side_face('tint', Y0 + 3.2, AY1 - .8, z + .9, z + 2.0, AX - .03)
    for y in (Y0 + 1.0, Y0 + 1.7, Y0 + 2.4, Y0 + 3.2, Y0 + 4.0, AY1 - .8): AB.box('frame', AX - .08, AX - .02, y - .03, y + .03, z + .05, z + 2.2)
AB.q('w_apt', [(AX1, Y0, 0), (AX1, AY1, 0), (AX1, AY1, AH), (AX1, Y0, AH)]); AB.q('w_apt', [(AX, AY1, 0), (AX1, AY1, 0), (AX1, AY1, AH), (AX, AY1, AH)])
AB.q('conc', [(AX, Y0, AH - .2), (AX1, Y0, AH - .2), (AX1, AY1, AH - .2), (AX, AY1, AH - .2)])
AB.box('w_apt', AX - .5, AX1, Y0, AY1 + .1, AH - .1, AH + .1); AB.box('w_apt', 25.0, 28.6, 8.2, 11.5, AH, AH + 1.6); AB.box('conc', 24.8, 28.8, 8.0, 11.7, AH + 1.6, AH + 1.75)
for x, y in ((23.0, 8.0), (24.0, 12.0), (28.5, 12.5)): AB.cyl('iron', x, y, AH, AH + 1.8, .015, n=4)

# ================= court fence opposite =================
p0, p1 = Vector((-10.5, -5.55)), Vector((19.0, -9.2)); L_ = (p1 - p0).length; ang = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
def fence(F, L, net=True, gate_=None):
    n = max(1, round(L / 3.0)); w = L / n
    F.box('navy', 0, L, -.09, .09, .12, .55)
    for i in range(n):
        a, b = i * w + .07, (i + 1) * w - .07; top = 3.55 + (.12 if i % 3 == 1 else 0)
        for x in (a, b - .09): F.box('navy', x, x + .09, -.05, .05, .5, top)
        F.box('navy', a, b, -.05, .05, top - .11, top); F.box('navy', a, b, -.05, .05, .55, .66)
        x = a + .25
        while x < b - .2: F.box('lblue', x, x + .085, -.022, .022, .66, top - .11); x += .225
        F.box('navy', i * w - .07, i * w + .07, -.08, .08, .1, 3.75)
    if net:
        for i in range(0, n + 1, 2): F.cyl('iron', min(i * w, L), .06, 3.5, 8.6, .045, n=8)
        F.q('net', [(0, .05, 3.6), (L, .05, 3.6), (L, .05, 8.4), (0, .05, 8.4)], [(0, 0), (L / 1.3, 0), (L / 1.3, 3.7), (0, 3.7)])
        for z in (5.9, 8.4): F.box('cable', 0, L, .045, .055, z, z + .012)
fence(Rot('PROP_Fence', p0.x, p0.y, ang), L_)
fence(Rot('PROP_FenceEnd', p0.x, -19.0, 90), 19.0 + p0.y)
fence(Rot('PROP_FenceBack', -10.5, -19.0, 0), 29.5)

# ================= motorbikes =================
def moto(name, x, y, a):
    g = Rot(name, x, y, a)
    def ring_(u, r, tr, m):
        for i in range(16):
            t0, t1 = i / 16 * 6.2832, (i + 1) / 16 * 6.2832
            P_ = lambda t, rr, d: (u + rr * math.cos(t), d, .15 + .31 + rr * math.sin(t))
            for d0 in (-.06, .06): g.q(m, [P_(t0, r - tr, d0), P_(t1, r - tr, d0), P_(t1, r, d0), P_(t0, r, d0)])
            g.q(m, [P_(t0, r, -.06), P_(t1, r, -.06), P_(t1, r, .06), P_(t0, r, .06)])
    for u in (-.66, .66): ring_(u, .31, .09, 'rubber'); ring_(u, .2, .03, 'rim'); g.cyl('rim', u, .46, -.08, .08, .05, n=8, axis='y')
    g.box('iron', -.35, .3, -.11, .11, .38, .72); g.box('mgreen', -.05, .42, -.16, .16, .75, 1.02); g.box('seat', -.62, -.02, -.12, .12, .82, .92)
    g.box('mgreen', -.85, -.55, -.09, .09, .8, .93); g.box('seat', -1.0, -.66, -.19, .19, .95, 1.2); g.box('lampr', -1.01, -1.0, -.1, .1, 1.0, 1.06)
    g.box('mgreen', .42, .62, -.14, .14, .9, 1.14); g.box('lampw', .62, .63, -.08, .08, .96, 1.08)
    for d in (-.09, .09):
        for z0, z1, u0, u1 in ((.46, .98, .66, .48), (.46, .62, -.66, -.2)):
            g.q('alu', [(u0 - .025, d, z0), (u0 + .025, d, z0), (u1 + .025, d, z1), (u1 - .025, d, z1)])
    g.box('iron', .44, .49, -.34, .34, 1.14, 1.18); g.box('alu', -.75, -.15, .12, .18, .42, .5)
moto('PROP_Moto1', -4.7, -4.6, 55); moto('PROP_Moto2', -5.9, -4.55, 65); moto('PROP_Moto3', -13.6, 4.9, 100)

# ================= ground (render context only) =================
R_ = Side('CTX_ground', 0)
def plane(m, x0, x1, y0, y1, z): R_.q(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
plane('sidewalk', -90, 70, -60, 60, -.02)
plane('asph', -12.5, 70, -4.2, 3.4, 0); plane('asph', -27, -16.4, -60, 60, .001); plane('asph', -16.4, -12.5, -6.5, 4.6, .002)
def slab(pts, z=.15):
    R_.q('sidewalk', [(x, y, z) for x, y in pts])
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]): R_.q('curb', [(x0, y0, 0), (x1, y1, 0), (x1, y1, z), (x0, y0, z)])
corner = [(-11.4, 3.4), (-13.3, 3.7), (-14.9, 4.8), (-16.1, 6.4), (-16.4, 8.0)]
slab([(70, 3.4), (70, 40), (-16.4, 40)] + corner[::-1])
for (x0, y0), (x1, y1) in zip([(40, 3.4)] + corner, corner): R_.q('painty', [(x0, y0 - .02, .001), (x1, y1 - .02, .001), (x1, y1 - .02, .155), (x0, y0 - .02, .155)]); R_.q('painty', [(x0, y0, .153), (x1, y1, .153), (x1, y1 + .14, .153), (x0, y0 + .14, .153)])
slab([(-12.4, -4.2), (70, -4.2), (70, -12), (19, -9.3), (-10.5, -5.7), (-10.5, -22), (-12.4, -22)])
plane('turf', -10.4, 19, -19, -10, .03); R_.q('turf', [(-10.4, -10, .031), (-10.4, -5.6, .031), (19, -9.25, .031), (19, -10, .031)])
plane('track', -10.4, 19, -10.8, -10.1, .04)
slab([(-27, -60), (-27, 60), (-34, 60), (-34, -60)])
for x in (-11.5, -10.8, -10.1):
    pass
for k in range(8): y = -3.8 + k * .95; R_.q('paintw', [(-11.6, y, .008), (-9.4, y, .008), (-9.4, y + .48, .008), (-11.6, y + .48, .008)])
stripe(R_, -8.4, 40, -.4, .1, 'paintw'); R_.q('paintw', [(-8.6, -4.1, .007), (-8.4, -4.1, .007), (-8.4, -.4, .007), (-8.6, -.4, .007)])

# ================= poles, wires, street things =================
pole(-12.7, 4.3, -1); pole(-9.9, -4.95, 1); pole(14.0, -8.0, 1); pole(-30.0, 14.0, 0); pole(-2.9, -4.85, 0)
G.box('advert', -12.95, -12.45, 4.05, 4.1, 4.3, 5.6); G.box('blue', -13.2, -12.2, 4.08, 4.12, 3.35, 3.65)
for z, off in ((8.9, 0), (8.6, .35), (8.3, -.4), (7.9, .2), (7.4, -.15), (6.9, .05)):
    cable((-12.7, 4.3 + off * .5, z), (14.0, -8.0 + off, z - .2), random.uniform(.25, .7))
    cable((-9.9, -4.95 + off, z), (-30, 14 + off, z - .6), random.uniform(.2, .6))
for k in range(9):
    z = 6.6 + k * .28; cable((-9.9, -4.95, z), (14.0, -8.0 + random.uniform(-.3, .3), z + random.uniform(-.4, .4)), random.uniform(.15, .8), .008)
    cable((-12.7, 4.3, z), (-30, 14, z - .5), random.uniform(.2, .7), .008)
for k in range(6): cable((-12.7, 4.3, 7.0 + k * .3), (-9.9, -4.95, 7.2 + k * .25), random.uniform(.1, .5), .008)
for k in range(5): cable((-12.7, 4.3, 7.2 + k * .2), (XL + 3 + k * 2.6, Y0 - .02, 9.5 - k * .2), .35, .007)
for k in range(6): cable((XR - .1, Y0 - .1, 9.4 + k * .15), (26, Y0 + .2, 8.0 + k * .5), random.uniform(.3, .8), .008)
for k in range(16):   # tangle on the right end of the station
    x, z = XR + random.uniform(-.35, .15), random.uniform(8.3, 9.4); cable((x, Y0 - .08, z), (x + random.uniform(-.4, .4), Y0 - .1, z - random.uniform(.6, 4.5)), random.uniform(-.1, .15), .007)
for k in range(5): ring(XR - .1 + k * .03, Y0 - .12, 9.0 - k * .1, .28)
G = Side('CTX_malecon', 0)
for k in range(5): tree(-30.5, -22 + k * 9 + random.uniform(-2, 2), random.uniform(3.6, 4.6))
x = -60.0
while x < 60: G.box('wood', -33.5, -33.4, x, x + .12, .15, 1.15); x += .45
G = Side('PROP_Street', 0)
car('VEH_red', 3.0, -3.15, math.radians(0), 'car2'); car('VEH_blue', 8.4, -3.3, math.radians(0), 'car3'); car('VEH_white', 14.2, -3.35, math.radians(0), 'car6')
car('VEH_grey', -19.0, 2.0, math.radians(90), 'car1')

finish('comisaria', -12.0895235, -77.0877559, 28.0, {'front': ((0, 0, 2.5), 128, 90, 6), 'right': ((0, 0, 2.5), 73, 90, 6), 'left': ((0, 0, 2.5), 183, 90, 6), 'across': ((0, 0, 2.5), 308, 90, 6), 'eye': ((-7.6, -4.8, 1.8), 89, 66, 14)})
