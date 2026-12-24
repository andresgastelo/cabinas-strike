import sys; exec(open(sys.argv[sys.argv.index('--')+1]+'/tools/kit.py',encoding='utf-8').read())
# Anchor estacio_117 - Calle Manuel Estacio, San Miguel. Origin = Street View camera ground point, +Y to the facade, facade heading 206.5.
# Depth planes: street wall Y=8.3, upper floors Y=9.0/9.3, opposite side Y=-6.0.
random.seed(117)
H = ROOT + '/anchors/estacio_117/tex/'
def M(n, t=None, tile=4.0, col=(.5, .5, .5), rough=.85, metal=0, nrm=None, ns=.6):
    mat(n, col, rough, metal, tex=H + t + '.jpg' if t else None, nrm=nrm, tile=tile, ns=ns)
sn = PBR + 'stucco_wall/stucco_wall_normal.jpg'
for n in ('pink', 'pinkl', 'blue', 'beige', 'band', 'white', 'cream', 'orange', 'conc', 'grime'): M('e_' + n, n, 4.5, nrm=sn, rough=.92, ns=.35)
M('brick', 'brick', 2.0, nrm=H + 'brick_n.jpg', ns=1.0, rough=.9); M('brick2', 'brick2', 2.0, nrm=H + 'brick2_n.jpg', ns=.8, rough=.9)
for n in ('garage', 'woodor', 'wooddoor', 'woodred', 'woodbr'): M('p_' + n, n, 1.0, nrm=H + n + '_n.jpg', rough=.55, ns=.8)
M('stone', 'stone', 2.0, nrm=H + 'stone_n.jpg', ns=1.0); M('marble', 'marble', 1.0, rough=.35); M('tile', 'tile', 1.2, rough=.82)
M('walk', 'sidewalk', 3.0, rough=.92); M('road', 'road', 4.0, rough=.93)
M('plate117', 'plate117'); M('nopark', 'noparking')
M('frame', col=(.045, .028, .02), rough=.45, metal=.3); M('rust', col=(.17, .075, .05), rough=.6, metal=.3, nrm=PBR + 'corrugated_metal/corrugated_metal_normal.jpg', tile=.8)
M('dark', col=(.012, .011, .01), rough=.95); M('pvc', col=(.33, .34, .34), rough=.6); M('dry', col=(.10, .075, .05), rough=.95); M('leaf2', col=(.07, .115, .035), rough=.9)
M('yucca', col=(.13, .16, .07), rough=.8); M('brickred', col=(.33, .12, .09), rough=.9)

def side(name, D, west=True): return Side('BLD_Estacio117_' + name, D, west)

def win(s, a, b, z0, z1, grille=False, frame='frame', d=0, n=None, lattice=False, curt=None):
    """recessed window: the wall hole (rev .2) must exist at the same rectangle."""
    g = d + .14; n = n or max(1, round((b - a) / .55)); w = (b - a) / n
    s.face('room', a, b, z0, z1, d + .55)
    for x, y in ((a, a), (b, b)): s.q('room', [(x, d + .2, z0), (x, d + .55, z0), (x, d + .55, z1), (x, d + .2, z1)])
    cm = curt or random.choice(('curt', 'curt', 'curt3', 'glass'))
    if cm != 'glass':
        x, i, end = a, 0, a + (b - a) * random.choice((1, .5, .7))
        while x < end - .01:
            y = min(x + .09, end); p, q = (.24, .30) if i % 2 else (.30, .24); s.q(cm, [(x, d + p, z0), (y, d + q, z0), (y, d + q, z1), (x, d + p, z1)]); x = y; i += 1
    opened = random.randrange(n) if n > 1 else -1
    for i in range(n):
        if i != opened and (cm == 'glass' or random.random() < .5): s.face('glass', a + i * w, a + (i + 1) * w, z0, z1, g + .02)
    for i in range(n + 1): x = a + i * w; s.box(frame, max(a, x - .025), min(b, x + .025), g - .02, g + .04, z0, z1)
    for z in (z0, z1 - .05, z0 + (z1 - z0) * .72): s.box(frame, a, b, g - .02, g + .04, z, z + .05)
    s.box('e_conc', a - .06, b + .06, d - .07, d + .2, z0 - .07, z0)
    if lattice:
        x = a + .14
        while x < b: s.box('e_conc', x - .007, x + .007, g - .035, g - .025, z0, z1); x += .14
        z = z0 + .14
        while z < z1: s.box('e_conc', a, b, g - .035, g - .025, z - .007, z + .007); z += .14
    if grille:
        x = a + .02
        while x < b: s.box('iron', x - .009, x + .009, d - .07, d - .052, z0 - .03, z1 + .03); x += .115
        for z in (z0, z0 + (z1 - z0) * .33, z0 + (z1 - z0) * .66, z1): s.box('iron', a - .05, b + .05, d - .08, d - .05, z - .012, z + .012)

def holes(s, m, u0, u1, z0, z1, H_, d=0, rev=.2): s.wall(m, u0, u1, z0, z1, H_, d=d, rev=rev)

def tiles(s, u0, u1, d0, z0, d1, z1, step=.2, rows=3):
    """barrel clay tiles from eave (d0,z0) up to wall (d1,z1)."""
    s.q('e_conc', [(u0, d0, z0 - .08), (u1, d0, z0 - .08), (u1, d1, z1 - .08), (u0, d1, z1 - .08)])
    n = int((u1 - u0) / step); w = (u1 - u0) / n
    for i in range(n):
        uc = u0 + (i + .5) * w
        for r in range(rows):
            t0, t1 = r / rows, min(1, (r + 1.12) / rows); ja = random.uniform(-.012, .012)
            def P(t, a, lift, rr): return (uc + ja + math.cos(a) * rr, d0 + (d1 - d0) * t, z0 + (z1 - z0) * t + math.sin(a) * rr + lift)
            R0, R1 = w * .40, w * .32
            for k in range(5):
                a, b = math.pi * k / 5, math.pi * (k + 1) / 5
                s.q('tile', [P(t0, a, .025, R0), P(t0, b, .025, R0), P(t1, b, -.01, R1), P(t1, a, -.01, R1)])
            s.q('dark', [P(t0, math.pi * k / 5, .025, R0) for k in range(6)])
    s.box('tile', u0, u1, d1 - .12, d1 + .02, z1 - .02, z1 + .1)
    s.box('pvc', u0, u1, d0 - .05, d0 + .03, z0 - .15, z0 - .07)

def panel_door(s, a, b, z0, z1, m, d, cols, rows):
    s.face(m, a, b, z0, z1, d)
    cw, rh = (b - a) / cols, (z1 - z0) / rows
    for i in range(cols):
        for j in range(rows):
            x, z = a + i * cw, z0 + j * rh
            s.box(m, x + .09, x + cw - .09, d - .035, d, z + .09, z + rh - .09); s.box(m, x + .14, x + cw - .14, d - .05, d - .035, z + .14, z + rh - .14)

def leaves(s, u, d, z, r, n, e=.09, m='leaf2'):
    for _ in range(n):
        x, y, h = u + random.gauss(0, r), d + random.gauss(0, r * .4), z + random.gauss(0, r * .5); b = random.uniform(0, 6.28); c, q = math.cos(b) * e, math.sin(b) * e
        s.q(m, [(x - c, y, h - q * .5), (x + q * .5, y - .03, h - c * .5), (x + c, y, h + q * .5), (x - q * .5, y + .03, h + c * .5)])

def pipe(s, u, d, z0, z1, m='pvc', r=.04): s.cyl(m, u, d, z0, z1, r, n=8)

def shell(s, m, u0, u1, z1, deep=9.0, z0=0.0, d0=0.0):
    s.q(m, [(u0, deep, z0), (u0, d0, z0), (u0, d0, z1), (u0, deep, z1)]); s.q(m, [(u1, d0, z0), (u1, deep, z0), (u1, deep, z1), (u1, d0, z1)])
    s.q(m, [(u1, deep, z0), (u0, deep, z0), (u0, deep, z1), (u1, deep, z1)]); s.q('e_conc', [(u0, d0 + .1, z1 - .15), (u1, d0 + .1, z1 - .15), (u1, deep, z1 - .15), (u0, deep, z1 - .15)])

def clutter(s, u0, u1, d0, d1, z, tanks=2):
    for _ in range(tanks):
        x, y = random.uniform(u0 + .7, u1 - .7), random.uniform(d0, d1); m = random.choice(('tank', 'tankb'))
        s.box('e_conc', x - .65, x + .65, y - .65, y + .65, z, z + .35); s.cyl(m, x, y, z + .35, z + 1.45, .55, .55, 16); s.cyl(m, x, y, z + 1.45, z + 1.68, .55, .18, 16)
    for _ in range(9): x, y = random.uniform(u0, u1), random.uniform(d0 - .5, d1); s.cyl('rust', x, y, z, z + random.uniform(.5, 1.6), .011, n=5)

def tint(name, k, sat=1.0):
    nt = MATS[name].node_tree; b = nt.nodes['Principled BSDF']; src = b.inputs['Base Color'].links[0].from_socket
    path = src.node.image.filepath; im = src.node.image; n = im.size[0] * im.size[1]
    import numpy as np
    a = np.empty(n * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4); lum = a[:, :3] @ np.array((.3, .59, .11), np.float32)
    a[:, :3] = np.clip((lum[:, None] + (a[:, :3] - lum[:, None]) * sat) * k, 0, 1)
    new = bpy.data.images.new(name + '_graded', im.size[0], im.size[1], alpha=True); new.pixels.foreach_set(a.ravel()); new.pack(); src.node.image = new
tint('brick', .95, .80); tint('e_pink', .93, .92); tint('e_pinkl', .93, .9); tint('walk', .80); tint('marble', .9, .85); tint('e_beige', .93)

# =================================================================== PINK HOUSE (plate 117)
s = side('pink_street', 8.3)
for a, b in ((-9.12, -8.75), (-5.2, -4.68), (-1.18, -.84), (.13, .65)): s.box('marble', a, b, -.07, .3, 0, 3.05)
s.box('e_pink', -9.12, .65, 0, .3, 2.8, 3.45)
for a, b in ((-8.75, -5.2), (-4.68, -1.18)):
    s.face('dark', a, b, 2.42, 2.8, .26)
    x = a + .08
    while x < b: s.box('frame', x - .014, x + .014, .12, .16, 2.45, 2.8); x += .11
    s.box('frame', a, b, .08, .18, 2.40, 2.47)
    s.face('p_garage', a, b, 0, 2.42, .16)
    x = a + .05
    while x < b: s.box('p_garage', x, x + .075, .135, .16, .08, 2.34); x += .165
    for x in (a, (a + b) / 2 - .03, b - .07): s.box('frame', x, x + .07, .11, .17, 0, 2.42)
    for z in (0.02, 2.33): s.box('frame', a, b, .11, .17, z, z + .08)
    s.box('alu', (a + b) / 2 - .2, (a + b) / 2 - .12, .09, .14, 1.02, 1.09)
s.face('nopark', -7.15, -6.87, 1.55, 1.97, .1, True); s.face('nopark', -2.55, -2.20, 1.48, 2.0, .1, True)
s.face('dark', -.84, .13, 2.45, 2.8, .25)
x = -.78
while x < .1: s.box('frame', x, x + .025, .1, .14, 2.45, 2.8); x += .12
panel_door(s, -.84, .13, 0, 2.42, 'p_wooddoor', .18, 1, 1); s.box('frame', -.84, .13, .1, .2, 2.4, 2.47); s.box('alu', -.72, -.62, .13, .17, 1.05, 1.11); s.box('alu', -.45, -.25, .12, .15, 1.72, 1.8)
s.face('plate117', -5.09, -4.79, 2.27, 2.45, -.08, True)
s.box('pvc', .25, .5, -.13, -.07, .72, 1.22); s.box('frame', .29, .46, -.14, -.13, 1.02, 1.08); s.box('alu', -5.05, -4.82, -.11, -.07, 1.35, 1.75)
s.box('e_white', -9.05, -8.85, -.09, -.07, 1.45, 1.68)
tiles(s, -9.0, .55, -.62, 3.10, .42, 3.82)

p = side('pink_upper', 9.0)
# left bay
fw1, fw2 = (-6.7, -4.7, 4.5, 5.75), (-6.75, -4.68, 7.15, 8.27)
holes(p, 'e_pink', -9.1, -3.5, 3.2, 8.8, [fw1, fw2])
win(p, *fw1, grille=True, curt='curt3', n=4); win(p, *fw2, curt='glass', n=3)
p.box('e_pinkl', -9.12, -3.9, -.5, 0, 3.75, 4.38); p.box('e_band', -9.14, -3.88, -.53, .02, 4.38, 4.44)
for z in (6.32, 8.78): p.box('e_white', -9.14, -3.5, -.06, .02, z, z + .14)
shell(p, 'e_pinkl', -9.1, .55, 8.85)
# middle recessed balconies
dr, w1, w2 = (-3.33, -2.45, 4.0, 5.95), (-2.3, -1.9, 4.8, 5.8), (-3.2, -2.25, 6.25, 7.4)
holes(p, 'e_pink', -3.5, -1.75, 3.2, 8.8, [dr, w1, w2, (-2.1, -1.82, 6.6, 7.4)], d=.95)
panel_door(p, -3.33, -2.45, 4.0, 5.95, 'p_woodbr', 1.1, 2, 3); win(p, *w1, grille=True, d=.95); win(p, *w2, curt='glass', d=.95); win(p, -2.1, -1.82, 6.6, 7.4, True, d=.95, n=1)
for x in (-3.5, -1.75): p.q('e_pinkl', [(x, 0, 3.2), (x, .95, 3.2), (x, .95, 8.8), (x, 0, 8.8)])
p.box('e_pink', -3.5, -1.75, -.04, .1, 3.2, 4.02); p.box('e_pink', -3.5, -1.75, -.12, .06, 5.25, 6.18); p.box('e_pinkl', -3.52, -1.73, -.15, .08, 6.18, 6.24)
p.box('e_pinkl', -3.5, -1.75, 0, .95, 5.25, 5.4); p.box('e_pink', -3.5, -1.75, -.04, .95, 7.55, 8.8)
p.box('e_white', -3.5, -1.75, -.07, .02, 7.55, 7.66)
for x in (-3.1, -2.75, -2.2): p.cyl('brickred', x, .02, 4.02, 4.2, .08, .11, 8); leaves(p, x, .02, 4.33, .07, 30, .045)
# stair tower (projects 0.45)
p.box('e_pinkl', -1.75, .55, -.45, 0, 3.55, 5.2)
for a, b in ((-1.75, -1.42), (-.86, -.5), (.3, .55)): p.box('e_pinkl', a, b, -.45, -.2, 5.2, 7.02)
p.box('e_pinkl', -1.75, .55, -.45, 0, 7.02, 8.12); p.box('e_band', -1.78, .58, -.49, .02, 8.12, 8.18)
p.box('e_pinkl', .35, .55, -.2, .1, 5.2, 7.02); p.box('e_pinkl', -1.75, .55, -.45, .95, 5.1, 5.22)
holes(p, 'e_pink', -1.75, .55, 3.2, 8.8, [(-1.35, -.95, 5.55, 6.75), (-.4, .2, 5.3, 6.9)], d=.95)
win(p, -1.35, -.95, 5.55, 6.75, True, d=.95, n=1); win(p, -.4, .2, 5.3, 6.9, True, d=.95, n=2)
# shed slab over the canopy, right
p.q('e_pinkl', [(-1.7, -.85, 3.88), (.55, -.85, 3.88), (.55, -.45, 4.42), (-1.7, -.45, 4.42)]); p.box('pvc', -1.72, .57, -.88, -.82, 3.82, 3.9)
p.box('e_conc', -1.75, -3.5 + 1.75, -.45, 0, 3.55, 3.6)
# terrace: pierced-block parapet
p.box('e_pinkl', -7.35, -3.3, -.12, .1, 8.8, 9.05)
cw, ch = .27, .27
for i in range(15):
    for j in range(6):
        x, z = -7.35 + i * cw, 9.05 + j * ch
        cx, cz = x + cw / 2, z + ch / 2; r, t = cw / 2, .052
        for (ax, az), (bx, bz) in (((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1)), ((0, -1), (1, 0))):
            o1, o2, i1, i2 = (cx + ax * r, cz + az * r), (cx + bx * r, cz + bz * r), (cx + ax * (r - t), cz + az * (r - t)), (cx + bx * (r - t), cz + bz * (r - t))
            p.q('e_pink', [(o1[0], -.08, o1[1]), (o2[0], -.08, o2[1]), (i2[0], -.08, i2[1]), (i1[0], -.08, i1[1])])
            p.q('e_band', [(i1[0], -.08, i1[1]), (i2[0], -.08, i2[1]), (i2[0], .06, i2[1]), (i1[0], .06, i1[1])])
        for ax, az in ((x, z), (x + cw, z)): p.box('e_pink', ax - .022, ax + .022, -.075, .055, az - .022, az + .022)
p.box('e_band', -7.38, -3.27, -.16, .14, 10.67, 10.79)
for x in (-7.3, -5.3, -3.35): p.box('e_pink', x - .08, x + .08, -.12, .1, 8.8, 10.75)
p.q('dark', [(-7.3, 1.7, 8.8), (-3.35, 1.7, 8.8), (-3.35, 1.7, 10.3), (-7.3, 1.7, 10.3)])
for x in (-7.35, -5.9, -4.6, -3.4): p.box('frame', x, x + .06, -.05, .01, 10.75, 11.32)
for d in (-.1, 1.0, 2.1): p.box('frame', -7.45, -3.3, d, d + .07, 11.28, 11.36)
p.q('rust', [(-7.5, -.2, 11.37), (-3.25, -.2, 11.37), (-3.25, 2.4, 11.55), (-7.5, 2.4, 11.55)])
# upper right: wooden/dark room, rail, corrugated roof
p.box('frame', -3.3, .55, 1.0, 1.1, 8.8, 9.9); p.box('p_woodbr', -3.2, -2.1, .95, 1.0, 8.82, 9.75)
for x in (-3.3, -2.6, -1.9, -1.0, -.1, .48): p.box('frame', x, x + .06, -.02, .04, 8.8, 10.1 if x < -2 else 10.75)
for z in (9.35, 9.75): p.box('frame', -3.3, .55, -.02, .02, z, z + .035)
def corr_panel(u0, u1, d0, d1, za, zb):
    x = u0
    while x < u1 - .01:
        y = min(x + .09, u1); p.q('rust', [(x, d0, za), (y, d0 - .035, za), (y, d1 - .035, zb), (x, d1, zb)]); p.q('rust', [(y, d0 - .035, za), (min(y + .09, u1), d0, za), (min(y + .09, u1), d1, zb), (y, d1 - .035, zb)]); x += .18
corr_panel(-1.95, .3, .1, .15, 9.95, 10.75); corr_panel(-2.05, .4, -.3, 1.6, 10.78, 11.1)
p.q('rust', [(-3.4, -.1, 9.95), (-1.9, -.1, 9.95), (-1.9, 1.5, 10.35), (-3.4, 1.5, 10.35)])
clutter(p, -8.9, -1, 3.2, 6.5, 8.75, 2)
for u_, z0_, z1_ in ((-9.0, 3.4, 9.3), (.45, 3.2, 8.1), (-3.56, 3.3, 8.7)): pipe(p, u_, -.07, z0_, z1_)

# =================================================================== BEIGE HOUSE + brick perimeter wall
b_ = side('beige_house', 9.3)
bw = [(1.05, 2.38, 7.05, 8.28), (3.22, 4.76, 7.05, 8.28), (1.05, 2.4, 4.66, 5.72), (3.22, 4.78, 4.66, 5.72)]
holes(b_, 'e_beige', .68, 8.5, 0, 8.45, bw)
for i, w in enumerate(bw): win(b_, *w, grille=i == 3, lattice=i < 2, curt=('curt', 'curt', 'curt3', 'glass')[i], n=3)
win_extra = None
for z0_, z1_ in ((3.3, 3.55), (5.98, 6.24)): b_.box('e_band', .66, 8.52, -.025, .0, z0_, z1_)
for tri, m in (([(.68, 0, 8.45), (8.5, 0, 8.45), (4.3, 0, 9.0)], 'e_beige'),): b_.q(m, tri)
for (ua, za), (ub, zb) in (((.62, 8.5), (4.3, 9.04)), ((4.3, 9.04), (8.6, 8.45))):
    b_.q('rust', [(ua, -.35, za), (ub, -.35, zb), (ub, 3.0, zb + .25), (ua, 3.0, za + .25)]); b_.q('frame', [(ua, -.35, za - .1), (ub, -.35, zb - .1), (ub, -.35, zb + .02), (ua, -.35, za + .02)])
shell(b_, 'e_beige', .68, 8.5, 8.45)
for u_, m in ((.78, 'pvc'), (.9, 'cable'), (2.85, 'cable')): pipe(b_, u_, -.06, 3.0, 8.4, m, .035 if m == 'pvc' else .012)
clutter(b_, 1.0, 8.0, 3.5, 6.5, 8.6, 1)

s = side('brickwall', 8.3)
s.face('brick', .72, 6.72, .32, 2.82, 0); s.box('e_grime', .7, 6.75, -.035, .12, 0, .32); s.q('e_conc', [(.72, .2, 2.82), (.72, 0, 2.82), (6.72, 0, 2.82), (6.72, .2, 2.82)])
for a, b in ((.62, .84), (6.72, 7.02), (12.2, 12.6)): s.box('e_conc', a, b, -.06, .25, 0, 2.85)
s.box('e_conc', .62, 12.65, -.2, .35, 2.82, 3.02); s.box('e_grime', .62, 12.65, -.21, -.2, 2.82, 2.9)
s.box('pvc', 1.05, 1.5, -.05, 0, .62, 1.02); s.box('frame', 1.12, 1.43, -.056, -.05, .74, .92); s.box('e_conc', 1.2, 1.46, -.04, 0, 1.32, 1.68); s.box('alu', 1.24, 1.42, -.05, -.04, 1.38, 1.62)
s.face('dark', 7.02, 12.2, 0, 2.82, .24)
s.face('p_woodor', 7.02, 12.2, 0, 2.5, .12)
for x in (7.02, 8.7, 9.55, 10.4, 12.12): s.box('p_woodor', x, x + .08, .08, .12, 0, 2.5)
for z in (0, 2.42): s.box('frame', 7.02, 12.2, .07, .13, z, z + .08)
x = 7.1
while x < 12.15: s.box('frame', x, x + .025, .1, .13, 2.52, 2.82); x += .13
s.box('alu', 9.4, 9.5, .05, .1, 1.05, 1.12)
shell(s, 'e_conc', .7, 12.6, 2.85, 1.0)
for k in range(46):
    x = random.uniform(2.3, 12.3); zt = random.uniform(3.1, 3.55) + (.5 if 7 < x < 11 else 0)
    leaves(s, x, random.uniform(.05, .55), zt, random.uniform(.1, .22), 130, .042, random.choice(('leaf2', 'leaf2', 'leaf')))
    s.cyl('dry', x, .25, 2.95, zt, .012, n=4)
    if k % 4 == 0: leaves(s, x, -.21, 2.86, .09, 60, .036)

# =================================================================== BLUE HOUSE (left of pink)
bl = side('blue_upper', 9.0)
bh = [(-13.45, -11.2, 4.85, 6.3), (-10.85, -10.0, 3.75, 5.85), (-13.4, -11.75, 7.4, 8.5), (-10.7, -9.4, 7.55, 8.65)]
holes(bl, 'e_blue', -15.6, -9.12, 2.9, 9.35, bh)
for i, w in enumerate(bh):
    if i != 1: win(bl, *w, grille=i == 0, curt=('curt3', None, 'curt3', 'curt3')[i])
panel_door(bl, *bh[1], 'p_woodbr', .15, 2, 3)
bl.box('e_white', -15.6, -9.12, -.45, 0, 6.35, 6.55); bl.box('e_blue', -15.62, -9.12, -.12, .1, 9.35, 9.6); bl.box('e_white', -15.65, -9.12, -.16, .12, 9.6, 9.68)
bl.box('e_white', -11.45, -9.12, -.75, 0, 3.55, 3.72)
x = -11.4
while x < -9.15: bl.box('blue', x, x + .025, -.72, -.69, 3.72, 4.62); x += .13
for z in (3.82, 4.6): bl.box('blue', -11.45, -9.15, -.74, -.68, z, z + .05)
shell(bl, 'e_blue', -15.6, -9.12, 9.35); clutter(bl, -15, -10, 2.5, 6, 9.2, 1); pipe(bl, -9.3, -.07, 2.9, 9.4); pipe(bl, -15.4, -.07, 0, 9.4)
s = side('blue_street', 8.3)
s.wall('brick', -14.4, -9.12, 0, 2.95, [(-11.55, -10.45, 0, 2.4)], rev=.7)
panel_door(s, -11.55, -10.45, 0, 2.4, 'p_woodbr', .65, 1, 3); s.box('walk', -11.6, -10.4, -.3, .7, 0, .18)
s.face('e_grime', -14.4, -11.55, 0, .28, -.005); s.face('e_grime', -10.45, -9.12, 0, .28, -.005); s.box('e_conc', -14.4, -14.2, -.05, .2, 0, 2.95)
tiles(s, -14.6, -9.15, -.45, 2.88, .5, 3.4)
s.face('dark', -19.4, -14.4, 0, 2.95, .5)
panel_door(s, -18.9, -14.9, 0, 2.5, 'p_garage', .15, 5, 2); s.box('e_cream', -19.4, -18.9, 0, .4, 0, 2.95); s.box('e_cream', -14.9, -14.4, 0, .4, 0, 2.95); s.box('e_cream', -18.9, -14.9, 0, .4, 2.5, 2.95)

# farther left neighbour (simplified)
n_ = side('left_neighbour', 9.1)
nh = [(u, u + 2.2, z, z + 1.35) for u in (-24.4, -20.4) for z in (3.9, 6.7, 9.5)]
holes(n_, 'e_white', -25.5, -15.6, 2.95, 11.6, nh)
for w in nh: win(n_, *w, grille=random.random() < .5)
for z in (3.25, 6.05, 8.85, 11.6): n_.box('e_white', -25.6, -15.6, -.55, 0, z, z + .35); n_.box('brickred', -25.6, -15.6, -.57, -.55, z + .1, z + .18)
shell(n_, 'e_white', -25.5, -15.6, 11.6); n_.face('e_cream', -25.5, -19.4, 0, 2.95, -.02); clutter(n_, -25, -17, 2, 6, 11.45, 2)

# =================================================================== OPPOSITE SIDE (u = -X)
a_ = side('across_stonehouse', 6.0, False)
a_.wall('e_cream', -14.2, -3.5, 0, 2.95, [(-12.3, -11.3, 0, 2.45), (-6.55, -3.95, 0, 2.55)], rev=.3)
panel_door(a_, -12.3, -11.3, 0, 2.45, 'p_woodred', .25, 2, 4); panel_door(a_, -6.55, -3.95, 0, 2.55, 'p_woodred', .2, 6, 5)
for x0, x1 in ((-11.3, -6.6), (-3.92, -3.5)): a_.box('stone', x0, x1, -.06, 0, 0, 2.75)
for x0 in (-5.55, -4.6): a_.face('nopark', x0, x0 + .25, 1.55, 1.9, .14, True)
a_.box('alu', -3.83, -3.6, -.1, -.06, 1.05, 1.6)
tiles(a_, -14.0, -3.3, -.55, 2.72, .4, 3.3)
aw = [(-10.0, -7.95, 3.65, 5.35), (-7.35, -5.85, 4.0, 5.45)]
a_.wall('e_cream', -12.4, -3.6, 2.9, 5.95, aw, d=.9, rev=.2)
for w in aw: win(a_, *w, grille=True, d=.9)
a_.q('e_cream', [(-10.6, .9, 5.95), (-5.4, .9, 5.95), (-8.0, .9, 6.85)])
for (ua, za), (ub, zb) in (((-10.75, 5.9), (-8.0, 6.88)), ((-8.0, 6.88), (-5.25, 5.9))):
    a_.q('e_white', [(ua, .72, za), (ub, .72, zb), (ub, .72, zb + .14), (ua, .72, za + .14)]); a_.q('tile', [(ua, .65, za + .14), (ub, .65, zb + .14), (ub, 2.4, zb + .14), (ua, 2.4, za + .14)])
shell(a_, 'e_cream', -12.4, -3.6, 5.95, 8.0, 0, .9); shell(a_, 'e_cream', -14.2, -12.4, 2.95, 6.0)
a_ = side('across_brickhouse', 6.0, False)
a_.wall('brick2', -3.5, 5.0, 0, 3.1, [(-2.9, .5, 0, 2.45), (2.55, 3.45, 0, 2.45)], rev=.25)
panel_door(a_, -2.9, .5, 0, 2.45, 'p_woodbr', .18, 6, 3); a_.box('frame', -.62, -.58, .1, .18, 0, 2.45); a_.box('e_conc', -2.95, .55, -.03, .2, 2.45, 2.55)
panel_door(a_, 2.55, 3.45, 0, 2.05, 'p_woodbr', .2, 2, 3); a_.face('p_woodbr', 2.55, 3.45, 2.05, 2.45, .2)
for k in range(10):                                                                 # arch spandrels
    for sgn in (1, -1):
        t0, t1 = math.pi / 2 * k / 10, math.pi / 2 * (k + 1) / 10; P = lambda t: (3.0 + sgn * .45 * math.cos(t), -.004, 2.02 + .43 * math.sin(t))
        a_.q('brick2', [P(t0), (3.0 + sgn * .45, -.004, 2.45), P(t1)]); a_.q('brickred', [P(t0), P(t1), (P(t1)[0], -.03, P(t1)[2] + .1), (P(t0)[0], -.03, P(t0)[2] + .1)])
a_.q('brick2', [(2.55, -.004, 2.45), (3.0, -.004, 2.45), (2.55, -.004, 2.02)])
tiles(a_, 2.15, 5.0, -.55, 2.78, .1, 3.25)
a_.box('pvc', 1.0, 1.5, -.04, 0, .65, 1.1); a_.box('e_conc', -3.5, 5.0, -.02, 0, 0, .12); a_.box('brick2', -3.5, 2.15, -.05, .2, 3.1, 3.2)
x = -3.4
while x < 2.1: a_.box('iron', x, x + .018, 0, .02, 3.2, 3.9); x += .13
a_.box('iron', -3.5, 2.15, 0, .03, 3.7, 3.74)
ow = [(-3.1, .5, 4.05, 5.6), (1.2, 4.2, 4.0, 5.6)]
a_.wall('e_orange', -3.5, 5.0, 3.1, 6.45, ow, d=1.5, rev=.2)
for w in ow: win(a_, *w, d=1.5, curt='glass', frame='p_woodbr', n=5)
a_.box('e_orange', -3.6, 5.1, 1.05, 1.5, 6.2, 6.5); tiles(a_, -3.5, -.8, 1.0, 5.85, 1.5, 6.2, rows=1); a_.box('e_orange', .8, 3.2, 1.7, 3.0, 6.45, 7.3)
shell(a_, 'e_orange', -3.5, 5.0, 6.45, 9.0, 0, 1.5); clutter(a_, -3, 4.5, 3, 6, 6.3, 1)
a_ = side('across_far', 6.1, False)
for u0, u1, m, ht in ((-24, -14.4, 'e_conc', 11.5), (5.1, 14, 'e_white', 9.0)):
    hs = [(u, u + 1.8, z, z + 1.3) for u in (u0 + 1, u0 + 5) for z in (1.0, 3.8, 6.6) ]
    a_.wall(m, u0, u1, 0, ht, hs)
    for w in hs: win(a_, *w, grille=w[2] < 2)
    shell(a_, m, u0, u1, ht); clutter(a_, u0, u1, 2, 6, ht - .15, 1)
def yucca(s, u, d, h):
    s.cyl('dry', u, d, 0, h, .24, .15, 9)
    heads = [(u, d, h)] + [(u + dx, d - .1, h - dz) for dx, dz in ((-.7, .7), (.6, 1.1))]
    for hu, hd, hz in heads:
        s.cyl('dry', hu, hd, hz - 1.0, hz, .1, .08, 8)
        for i in range(700):
            a = random.uniform(0, 6.28); z0_ = hz - random.uniform(.2, min(3.2, hz - 2.8)); q_ = random.uniform(.25, .6); cx, cy = math.cos(a), math.sin(a) * .7
            s.q('dry', [(hu - cy * .03, hd + cx * .03, z0_), (hu + cy * .03, hd - cx * .03, z0_), (hu + cx * q_, hd + cy * q_, z0_ - random.uniform(.4, .8))])
        for i in range(480):
            a = random.uniform(0, 6.28); el = random.uniform(-.9, 1.4); L_ = random.uniform(.5, 1.0); cx, cy, cz = math.cos(a) * math.cos(el), math.sin(a) * math.cos(el) * .7, math.sin(el)
            dead = el < -.35; z = hz - (.5 if dead else 0)
            s.q('dry' if dead else 'yucca', [(hu - cy * .03, hd + cx * .03, z), (hu + cy * .03, hd - cx * .03, z), (hu + cx * L_, hd + cy * L_, z + cz * L_ - (.5 if dead else .08))])
pr_ = Side('PROP_Estacio117_across_green', 6.0, False)
yucca(pr_, -.2, .7, 5.6); yucca(pr_, 1.5, .75, 6.6)
leaves(pr_, 4.6, .2, 3.8, .45, 700, .09)

# =================================================================== CONTEXT: road, sidewalks, curbs
c = Side('CTX_ground', 0)
c.q('road', [(-70, -4.0, 0), (70, -4.0, 0), (70, 4.5, 0), (-70, 4.5, 0)])
def walk(u0, u1, y0, y1): c.box('walk', u0, u1, y0, y1, -.1, .06)
walk(-60, 12.8, 4.5, 8.3); walk(-60, 40, -6.1, -4.0)
c.box('curb', -60, 12.8, 4.38, 4.52, -.1, .075); c.box('curb', -60, 40, -4.02, -3.9, -.1, .075)
c.box('walk', -60, 12.8, 8.3, 16, -.15, .0); c.box('walk', -60, 40, -16, -6.1, -.15, .0)
c.q('road', [(12.8, 4.5, .002), (22, 4.5, .002), (22, 30, .002), (12.8, 30, .002)]); c.box('painty', 12.8, 12.95, 4.5, 14, -.1, .08)
for x0, x1 in ((-8.75, -5.2), (-4.68, -1.18), (7.0, 12.2)):                          # driveway ramps and oil stains
    c.q('e_conc', [(x0 - .2, 4.55, .064), (x1 + .2, 4.55, .064), (x1, 6.3, .064), (x0, 6.3, .064)])
for _ in range(26):
    x, y = random.uniform(-16, 10), random.uniform(.5, 7.8); r = random.uniform(.05, .28)
    c.q('e_grime', [(x + r * math.cos(t * .7) * random.uniform(.5, 1.3), y + r * .6 * math.sin(t * .7) * random.uniform(.5, 1.3), .066 if y > 4.5 else .004) for t in range(9)])
for _ in range(60):
    x, y = random.uniform(-14, 9), random.choice((random.uniform(8.05, 8.25), random.uniform(4.2, 4.36))); z = .07 if y > 5 else .01
    c.q(random.choice(('paintw', 'dry', 'leaf', 'e_conc')), [(x, y, z), (x + .07, y + .01, z), (x + .05, y + .07, z), (x, y + .05, z)])
for _ in range(34):
    x, y = random.uniform(-18, 11), random.uniform(4.6, 7.6); w = random.uniform(.5, 1.5)
    c.q(random.choice(('e_conc', 'e_conc', 'walk', 'e_grime')), [(x, y, .0615), (x + w, y + random.uniform(-.05, .05), .0615), (x + w, y + .65, .0615), (x, y + .62, .0615)]) if _ % 3 else None
stripe(c, -40, 25, .3, .11, 'painty'); stripe(c, 8, 9.5, 2.0, 1.6, 'paintw', .004)
x_ = Side('CTX_corner', 0)
x_.box('e_white', 24, 24.3, -4, 14, 0, 2.6)
for y0, y1, ht, m in ((-3, 3, 5.6, 'e_cream'), (3.5, 9, 7.8, 'e_beige'), (9.5, 17, 6.0, 'e_orange')):
    x_.box(m, 26, 33, y0, y1, 0, ht)
    for z in (3.2, ht - 1.9):
        for k in range(int((y1 - y0) / 2)): x_.box('glass', 25.96, 26, y0 + .5 + k * 2, y0 + 1.8 + k * 2, z, z + 1.2)
    x_.box('e_conc', 25.9, 33.1, y0 - .1, y1 + .1, ht, ht + .15)
# distant towers (backdrop only, not exported)
t_ = Side('CTX_towers', 0)
for u0, u1, y, ht, m in ((-52, -41, 14, 34, 'e_beige'), (-33, -25, 20, 24, 'e_white'), (-62, -53, -14, 30, 'e_conc')):
    t_.box(m, u0, u1, y, y + 9, 0, ht)
    for z in range(3, ht - 1, 3):
        for x in range(u0 + 1, u1 - 1, 3): t_.box('glass', x, x + 1.6, y - .04 if y > 0 else y + 9, y if y > 0 else y + 9.04, z, z + 1.3)

# =================================================================== PROPS
def limb(a, d_, L_, r, depth):
    b = [a[i] + d_[i] * L_ for i in range(3)]; mid = [(a[i] + b[i]) / 2 + random.uniform(-.08, .08) * L_ for i in range(3)]
    tube([tuple(a), tuple(mid), tuple(b)], r, 'trunk' if r > .03 else 'dry', 7 if r > .05 else 4)
    if depth <= 0: return
    for _ in range(3):
        v = Vector((d_[0] + random.uniform(-.8, .8), d_[1] + random.uniform(-.6, .5), d_[2] * .6 + random.uniform(-.2, .8))).normalized()
        limb(b, v, L_ * random.uniform(.62, .82), r * .55, depth - 1)
tx, ty = -8.3, 4.95
tube([(tx, ty, 0), (tx + .1, ty, 1.5), (tx - .05, ty + .05, 2.8)], .12, 'trunk', 9)
for v in ((-.6, 0, .8), (.55, .1, .85), (.05, -.2, 1), (-.2, .3, .9)): limb((tx - .05, ty + .05, 2.7), Vector(v).normalized(), 1.3, .065, 4)
for k in range(34): leaves(G, tx + random.uniform(-1.2, 1.1), ty + random.uniform(-.4, .3), random.uniform(2.2, 3.4), .17, 75, .048)
G.box('brickred', tx - .8, tx + .8, ty - .45, ty + .45, .06, .28); G.box('dry', tx - .7, tx + .7, ty - .36, ty + .36, .28, .29)
for x in (-.78, -.52, -.26, 0, .26, .52, .72):
    for y in (-.43, .38): G.box('brickred', tx + x, tx + x + .055, ty + y, ty + y + .05, .28, 1.0)
for y in (-.2, .05):
    for x in (-.78, .72): G.box('brickred', tx + x, tx + x + .055, ty + y, ty + y + .05, .28, 1.0)
for z in (.62, .98): G.box('brickred', tx - .8, tx + .8, ty - .45, ty - .39, z, z + .06); G.box('brickred', tx - .8, tx + .8, ty + .37, ty + .43, z, z + .06); G.box('brickred', tx - .8, tx - .73, ty - .45, ty + .43, z, z + .06); G.box('brickred', tx + .73, tx + .8, ty - .45, ty + .43, z, z + .06)
def bush(u, y, h, rad):
    tube([(u, y, 0), (u + .08, y, h * .6)], .1, 'trunk', 7)
    for k in range(60): leaves(G, u + random.gauss(0, rad * .45), y + random.gauss(0, rad * .3), h + random.gauss(0, rad * .25), .14, 60, .06)
bush(-21.0, 4.95, 3.4, 1.4); bush(-37, 4.95, 3.2, 1.5)
# traffic post, utility pole, cables
G.cyl('brickred', 3.3, 5.1, .06, .16, .2, .17); G.cyl('brickred', 3.3, 5.1, .16, 1.05, .045, .035); G.cyl('paintw', 3.3, 5.1, .7, .8, .048, .046)
pole(6.3, 5.6, -1)
cable((3.3, 5.1, .1), (6.2, 5.6, .8), .25, .012)
for k in range(14):                       # long runs along the street, sagging in front of the facades
    z = random.uniform(5.9, 8.9); cable((6.3, 5.6 + random.uniform(-.4, .4), z), (-30, 5.4 + random.uniform(-.8, .8), z + random.uniform(-.9, .9)), random.uniform(.25, .9), random.choice((.006, .009, .016)))
for k in range(8):
    z = random.uniform(6.2, 9.0); cable((6.3, 5.6, z), (32, 5.0 + random.uniform(-1, 1), z + random.uniform(-.7, .9)), random.uniform(.2, .8), random.choice((.008, .014)))
for k in range(11):                       # overhead, across the street
    cable((6.3, 5.6, random.uniform(6.5, 9.0)), (random.uniform(-22, 12), -5.9, random.uniform(5.5, 10)), random.uniform(.2, .8), random.choice((.006, .009, .015)))
for u_, y_, z_ in ((-9.0, 8.9, 6.4), (-9.0, 8.9, 5.2), (.55, 8.45, 4.6), (.55, 8.9, 7.8), (.8, 9.2, 8.3), (-15.5, 8.9, 7.0), (5.0, 9.2, 8.5), (-3.4, 8.9, 8.6)):
    cable((6.3, 5.6, random.uniform(6.4, 8.2)), (u_, y_, z_), random.uniform(.2, .55), .007)
for k in range(7): ring(6.3, 5.4, 7.6 - k * .09, random.uniform(.22, .38))
pole(-27, 4.9, -1); pole(-17, -4.3, 1)
for k in range(7): z = random.uniform(5.5, 8.4); cable((-17, -4.3, z), (30, -4.4, z + random.uniform(-.5, .5)), random.uniform(.4, 1.1), .009)
def araucaria(u, d, h):
    G.cyl('trunk', u, d, 0, h, .18, .03, 9)
    z = 3.0
    while z < h - .2:
        R = (h - z) * .28 + .3
        for i in range(7):
            a = i * .9 + z * 2; e = (u + math.cos(a) * R, d + math.sin(a) * R, z + .15); tube([(u, d, z), e], .02, 'dry', 4)
            for k in range(22):
                t = random.uniform(.15, 1); leaves(G, u + (e[0] - u) * t, d + (e[1] - d) * t, z + .15 * t, .07, 3, .09, 'leaf')
        z += .55
araucaria(10.8, 11.5, 11.0)

# =================================================================== VEHICLES (context, not exported)
car('VEH_van', -11.2, 3.3, math.pi, 'car6', True)
car('VEH_far', -34, -2.8, 0, 'car1')
def moto(u, y):
    g = Side('VEH_moto', 0)
    global G
    keep, G = G, g
    for yy in (y - .62, y + .66):
        for k in range(20):
            a, b = 2 * math.pi * k / 20, 2 * math.pi * (k + 1) / 20
            for x0, x1, r0, r1 in ((-.06, .06, .31, .31), (-.06, -.06, .31, .21), (.06, .06, .21, .31)):
                g.q('rubber', [(u + x0, yy + math.cos(a) * r0, .37 + math.sin(a) * r0), (u + x0, yy + math.cos(b) * r0, .37 + math.sin(b) * r0), (u + x1, yy + math.cos(b) * r1, .37 + math.sin(b) * r1), (u + x1, yy + math.cos(a) * r1, .37 + math.sin(a) * r1)])
        g.cyl('rim', yy, .37, u - .04, u + .04, .06, n=8, axis='y') if False else g.box('rim', u - .05, u + .05, yy - .05, yy + .05, .32, .42)
    def blob(m, x, yy, z, rx, ry, rz, n=12):
        for j in range(6):
            t0, t1 = math.pi * (j / 6 - .5), math.pi * ((j + 1) / 6 - .5)
            for i in range(n):
                a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                g.q(m, [(x + rx * math.cos(t) * math.cos(q), yy + ry * math.cos(t) * math.sin(q), z + rz * math.sin(t)) for q, t in ((a, t0), (b, t0), (b, t1), (a, t1))])
    blob('frame', u, y - .02, .46, .13, .28, .17); blob('car0', u, y + .18, .82, .16, .27, .15); blob('rubber', u, y - .3, .78, .11, .33, .075)
    blob('car0', u, y - .66, .80, .10, .22, .09); blob('lampr', u, y - .87, .78, .05, .03, .045); g.box('plate0', u - .08, u + .08, y - .9, y - .88, .55, .68)
    g.cyl('alu', u + .17, .36, y - .9, y - .1, .045, n=10, axis='y')
    for x in (-.09, .09):
        tube([(u + x, y + .66, .37), (u + x, y + .46, 1.0)], .024, 'alu'); tube([(u + x, y - .62, .37), (u + x * .8, y - .2, .5)], .03, 'frame'); tube([(u + x, y - .6, .37), (u + x, y - .42, .76)], .02, 'alu')
        blob('rubber', u + x * 3.9, y + .34, 1.19, .065, .025, .045, 8); tube([(u + x * 1.5, y + .42, 1.07), (u + x * 3.8, y + .35, 1.17)], .009, 'frame')
    for yy in (y - .62, y + .66): tube([(u, yy + math.cos(t * math.pi / 8) * .34, .37 + math.sin(t * math.pi / 8) * .34) for t in range(1, 8)], .035, 'car0')
    tube([(u - .36, y + .36, 1.1), (u - .12, y + .44, 1.04), (u + .12, y + .44, 1.04), (u + .36, y + .36, 1.1)], .02, 'rubber')
    blob('car0', u, y + .5, .98, .12, .1, .11); blob('lampw', u, y + .59, .98, .07, .025, .065, 10)
moto(.15, 5.0); G = Side('PROP_Street', 0)

finish('estacio_117', -12.0871166, -77.0847163, 296.5, {
    'front': ((0, 0, 2.5), 113.5, 90, 6),
    'eye': ((2.3, 6.5, 1.71), 156, 68, 14),
    'across': ((0, 0, 2.5), 293.5, 90, 6),
    'right': ((0, 0, 2.5), 58.5, 90, 6),
})
