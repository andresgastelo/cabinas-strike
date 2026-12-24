# Cabinas Strike - Mercado anchor (Mercado La Paz / Mercado Modelo de San Miguel, Av. La Paz 830).
# blender --background --factory-startup --python build_mercado.py -- ROOT samples front,eye,right
import sys; exec(open(sys.argv[sys.argv.index('--')+1]+'/tools/kit.py',encoding='utf-8').read())
MT = ROOT + '/anchors/mercado/tex/'
for n in ('pink','coral','orange','red','mustard','yellow','green','green2','cream','lime','torange','white','grey'):
    mat('m_' + n, tex=MT + f'w_{n}.jpg', nrm=MT + 'n_rough.jpg', tile=10, rough=.9, ns=.9 if n == 'red' else .25)
mat('brick', tex=MT + 'brick.jpg', tile=2.4, rough=.93); mat('paver', tex=MT + 'paver.jpg', tile=2.4, rough=.9); mat('tiles', tex=MT + 'tiles.jpg', tile=1.2, rough=.6)
mat('garage', tex=MT + 'garage.jpg', tile=10, rough=.55, metal=.1)
for n in ('ofertas','mercado','pronto','jugos','botica','ferre','pollo','bazar','kiosk','notice'): add_image_mat('m_s_' + n, MT + f's_{n}.jpg', rough=.55, emit=.03)
mat('g_road', tex=MT + 'g_road.jpg', tile=7, rough=.93); mat('g_side', tex=MT + 'g_side.jpg', tile=5, rough=.9); mat('sack', (.34, .24, .12), .95)
mat('woodred', (.20, .055, .025), .55); mat('gdoor', (.012, .085, .055), .5, .3); mat('black', (.012, .011, .011), .45, .3); mat('tan', (.30, .19, .07), .6, .1)
mat('rust', (.10, .045, .025), .7, .4); mat('dish', (.035, .035, .04), .5, .4); mat('red', (.45, .012, .012), .7); mat('flagw', (.75, .73, .68), .8)
mat('umbr', (.02, .22, .55), .6); mat('yellowp', (.70, .42, .03), .6); mat('dirt', (.075, .066, .055), .95)

def side(g, D): return Side(g, D)
def shell(s, m, u0, u1, z0, z1, dep, roof='conc', left=True, right=True):
    if left: s.q(m, [(u0, dep, z0), (u0, 0, z0), (u0, 0, z1), (u0, dep, z1)])
    if right: s.q(m, [(u1, 0, z0), (u1, dep, z0), (u1, dep, z1), (u1, 0, z1)])
    s.q(m, [(u1, dep, z0), (u0, dep, z0), (u0, dep, z1), (u1, dep, z1)])
    s.q(roof, [(u0, 0, z1 - .15), (u1, 0, z1 - .15), (u1, dep, z1 - .15), (u0, dep, z1 - .15)])
def bar(s, m, a, b, w, d0, d1):
    (x0, z0), (x1, z1) = a, b; L = math.hypot(x1 - x0, z1 - z0)
    if L < 1e-3: return
    nx, nz = -(z1 - z0) / L * w / 2, (x1 - x0) / L * w / 2
    P = [(x0 - nx, z0 - nz), (x1 - nx, z1 - nz), (x1 + nx, z1 + nz), (x0 + nx, z0 + nz)]
    s.q(m, [(x, d0, z) for x, z in P])
    for i in range(4):
        (p, q), (r, t) = P[i], P[(i + 1) % 4]; s.q(m, [(p, d1, q), (r, d1, t), (r, d0, t), (p, d0, q)])
def clip(a, b, x0, x1, z0, z1):
    t0, t1 = 0., 1.; dx, dz = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dz, a[1] - z0), (dz, z1 - a[1])):
        if p == 0:
            if q < 0: return None
        else:
            r = q / p
            if p < 0: t0 = max(t0, r)
            else: t1 = min(t1, r)
    return None if t0 >= t1 else ((a[0] + dx * t0, a[1] + dz * t0), (a[0] + dx * t1, a[1] + dz * t1))
def bars(s, a, b, c, e, d, step=.13, m='iron', r=.016, rails=3):
    x = a + step / 2
    while x < b: s.box(m, x - r / 2, x + r / 2, d, d + r, c, e); x += step
    for k in range(rails): z = c + (e - c) * k / (rails - 1); s.box(m, a, b, d - .006, d + r + .006, z - .018, z + .018)
def pane(s, a, b, c, e, cols, rows, fr, grille=False, d=.13):
    s.face('room', a, b, c, e, d + .55)
    w, h = (b - a) / cols, (e - c) / rows
    for i in range(cols):
        cm = random.choice(('curt', 'curt', 'glass', 'curt3', 'glass'))
        if random.random() < .8:                       # pleated curtain or glass
            if cm == 'glass': s.face('glass', a + i * w, a + (i + 1) * w, c, e, d + .03)
            else:
                x = a + i * w; k = 0
                while x < a + (i + 1) * w - .01:
                    y = min(x + .085, a + (i + 1) * w); p, q = (.02, .07) if k % 2 else (.07, .02); s.q(cm, [(x, d + p, c), (y, d + q, c), (y, d + q, e), (x, d + p, e)]); x = y; k += 1
    for i in range(cols + 1): x = a + i * w; s.box(fr, x - .03, x + .03, d - .05, d + .02, c, e)
    for j in range(rows + 1): z = c + (e - c) * (.0, .70, 1.0)[j] if rows == 2 else c + j * h; s.box(fr, a, b, d - .045, d + .02, z - .028, z + .028)
    s.box('conc', a - .07, b + .07, -.07, .14, c - .08, c - .02); s.box('dirt', a - .05, a + .02, -.006, 0, c - .45, c - .08); s.box('dirt', b - .03, b + .02, -.006, 0, c - .3, c - .08)
    s.box(fr, a - .06, b + .06, -.02, .02, e, e + .06)
    if grille:
        bars(s, a - .03, b + .03, c - .03, e + .03, -.07, .14, 'iron', .016, 3)
def tank(s, u, d, z, m='tank'):
    for k in range(4): s.box('rust', u - .4 + .25 * k, u - .36 + .25 * k, d - .4, d + .4, z - .2, z)
    s.cyl(m, u, d, z, z + 1.0, .52, .52, 18); s.cyl(m, u, d, z + 1.0, z + 1.22, .52, .18, 18); s.cyl(m, u, d, z + 1.2, z + 1.3, .18, n=10)
    for zz in (z + .2, z + .5, z + .8): s.cyl(m, u, d, zz, zz + .04, .545, n=18)
def rebar(s, a, b, d, z, n=14):
    for i in range(n): x = a + (b - a) * (i + .5) / n + random.uniform(-.06, .06); h = random.uniform(.2, .75); bar(s, 'rust', (x, z), (x + random.uniform(-.1, .1), z + h), .016, d, d + .016)
def dish(u, d, z, r):
    n = 20; c = Vector((u, d, z)); f = Vector((-.25, -.85, .45)).normalized(); x = f.cross(Vector((0, 0, 1))).normalized(); y = x.cross(f)
    P = lambda i, k, off: tuple(c + (x * math.cos(2 * math.pi * i / n) + y * math.sin(2 * math.pi * i / n)) * r * k + f * off)
    for i in range(n):
        for k0, k1 in ((0.02, .55), (.55, 1.0)): G.q('dish', [P(i, k0, .16 * k0 * k0 - .12), P(i + 1, k0, .16 * k0 * k0 - .12), P(i + 1, k1, .16 * k1 * k1 - .12), P(i, k1, .16 * k1 * k1 - .12)])
        tube([P(i, 1, .04), P(i + 1, 1, .04)], .012, 'alu', 4)
    tube([tuple(c + f * -.12), tuple(c + f * r * .75 + Vector((0, 0, -.1)))], .012, 'alu', 4); tube([tuple(c + f * -.12), (u, d + .25, z - .75)], .03, 'iron', 6)
def crate(u, d, z, m='wood', fruit=None):
    G.box('dirt', u - .24, u + .24, d - .17, d + .17, z, z + .03)
    for zz in (z + .05, z + .14): 
        for y in (d - .18, d + .16): G.box(m, u - .25, u + .25, y, y + .02, zz, zz + .06)
        for xx in (u - .25, u + .23): G.box(m, xx, xx + .02, d - .17, d + .17, zz, zz + .06)
    for xx in (u - .25, u + .22):
        for y in (d - .18, d + .15): G.box(m, xx, xx + .03, y, y + .03, z, z + .22)
    if fruit:
        for i in range(5):
            for j in range(3): ball(G, fruit, u - .17 + i * .085 + random.uniform(-.015, .015), d - .09 + j * .09, z + .19 + random.uniform(-.015, .03), .048, 6)

# ---------------- 1. far left: old gate, wall, brick house behind ----------------
s = side('BLD_Mercado_Left', 6.4)
s.wall('m_grey', -20, -11.4, 0, 2.7, [(-15.6, -13.0, 0, 2.3)], rev=.25); bars(s, -15.6, -13.0, 0, 2.3, .15, .13, 'iron', .025); s.face('room', -15.6, -13.0, 0, 2.3, .6)
shell(s, 'm_grey', -20, -11.4, 0, 2.85, 3.5); s.box('conc', -20, -11.4, -.08, .15, 2.7, 2.85); rebar(s, -19.8, -11.6, .05, 2.85, 40)
s = side('BLD_Mercado_Left', 10.5)
H = [(x, x + 1.4, z, z + 1.15) for x in (-18.5, -15.6, -12.9) for z in (1.0, 3.8)]
s.wall('brick', -20, -11.2, 0, 5.8, H); [pane(s, *h, 2, 1, 'alu', h[2] < 2) for h in H]; shell(s, 'brick', -20, -11.2, 0, 5.8, 6)
for z in (2.8, 5.6): s.box('conc', -20, -11.2, -.05, .1, z, z + .2)
rebar(s, -19.8, -11.4, .2, 5.8, 20); tank(s, -16, 2, 5.8, 'tankb')

# ---------------- 2. low house: pink ground wall ----------------
s = side('BLD_Mercado_Pink', 6.4)
s.wall('m_pink', -11.4, -5.6, 0, 2.75, [(-11.15, -9.75, 0, 2.3), (-9.35, -7.3, 1.05, 2.2), (-6.86, -5.82, .06, 2.2)], rev=.2)
s.face('room', -11.15, -9.75, 0, 2.3, .5); bars(s, -11.15, -9.75, .03, 2.3, .1, .12, 'black', .025, 4)
pane(s, -9.35, -7.3, 1.05, 2.2, 3, 1, 'black', False); bars(s, -9.4, -7.25, 1.0, 2.25, -.05, .11, 'black', .018, 3); s.face('m_s_notice', -8.9, -8.55, 1.5, 1.95, -.075, True)
s.face('gdoor', -6.86, -5.82, .06, 2.2, .14)
x = -6.82
while x < -5.84: s.box('gdoor', x, x + .035, .09, .14, .1, 2.18); x += .105
for z in (.12, 1.15, 2.1): s.box('gdoor', -6.86, -5.82, .07, .14, z, z + .08)
s.box('m_coral', -11.4, -5.58, -.14, .05, 2.42, 2.76); s.box('conc', -11.4, -5.58, -.17, .05, 2.76, 2.8)
for a, b in ((-11.4, -11.15), (-9.75, -9.45), (-7.2, -6.9), (-5.8, -5.56)): s.box('m_coral', a, b, -.05, .0, 0, 2.42)
s.box('m_coral', -9.45, -7.2, -.02, 0, 0, .3)
# mustard parapet, brick infill and spiked fence above
s = side('BLD_Mercado_Pink', 7.0)
s.face('m_mustard', -11.4, -7.8, 2.6, 3.65, 0); s.box('m_mustard', -11.4, -7.8, -.04, .16, 3.55, 3.66); s.face('brick', -7.8, -5.25, 2.6, 3.45, 0); s.box('conc', -7.8, -5.25, -.02, .14, 3.45, 3.52)
shell(s, 'm_mustard', -11.4, -5.6, 0, 2.95, 1.6)
bars(s, -11.3, -7.85, 3.0, 3.95, -.1, .15, 'iron', .018, 3); bars(s, -7.7, -5.3, 3.45, 3.9, -.1, .42, 'rust', .016, 2)
x = -11.3
while x < -5.3: bar(s, 'iron', (x, 3.9), (x + random.choice((-.16, .16)), 4.22), .014, -.1, -.086); x += .15

dish(-4.2, 6.45, 3.4, .44); dish(-3.62, 6.35, 3.05, .3)

# ---------------- 3. orange garage door ----------------
s = side('BLD_Mercado_Garage', 6.4)
s.wall('m_coral', -5.6, -3.9, 0, 2.6, [(-5.55, -3.95, .05, 2.45)], rev=.14); s.face('garage', -5.55, -3.95, .05, 2.45, .1)
for x in (-5.55, -4.76, -3.99): s.box('garage', x, x + .04, .06, .1, .05, 2.45)
s.box('rust', -5.55, -3.95, .07, .1, 1.12, 1.17); s.box('black', -4.79, -4.66, .05, .1, 1.05, 1.22)
s.face('m_s_notice', -5.25, -5.0, 1.8, 2.15, .065, True); s.face('m_s_notice', -4.3, -4.05, 1.75, 2.12, .065, True)
s.box('m_coral', -5.6, -3.9, -.08, .1, 2.6, 2.72); bars(s, -5.55, -3.95, 2.72, 3.5, .05, .14, 'rust', .016, 2)

# ---------------- 4. orange upper house + tower ----------------
s = side('BLD_Mercado_Orange', 8.6)
H = [(-9.37, -7.1, 4.28, 5.53), (-6.11, -4.02, 4.34, 5.58)]
s.wall('m_orange', -10.8, -2.75, 2.6, 6.45, H, rev=.2)
for h in H: pane(s, *h, 4, 1, 'black'); bars(s, h[0], h[1], h[2], h[3], .02, .16, 'iron', .012, 2)
shell(s, 'm_orange', -10.8, -2.75, 0, 6.45, 6)
s.box('m_orange', -10.85, -2.75, -.12, .12, 6.12, 6.45); s.box('conc', -10.85, -2.75, -.15, .14, 6.45, 6.5)
s.box('cable', -10.55, -10.5, -.05, 0, 2.8, 6.2); s.box('alu', -3.45, -3.38, -.1, -.03, 2.6, 6.3)
s = side('BLD_Mercado_Orange', 9.0)
s.wall('m_orange', -4.95, -2.75, 6.3, 8.05, [(-4.5, -3.3, 6.55, 7.75)], rev=.18); pane(s, -4.5, -3.3, 6.55, 7.75, 2, 1, 'alu'); shell(s, 'm_orange', -4.95, -2.75, 6.3, 8.05, 3); s.box('conc', -5.0, -2.75, -.1, .1, 8.02, 8.1)
tank(s, -8.6, 3, 6.45); rebar(s, -10.6, -5.2, 2.2, 6.3, 16)
for x in (-9.9, -7.0, -5.6): s.cyl('iron', x, .8, 6.3, 7.8 + random.random() * .5, .014, n=5)
for z in (7.3, 7.6): s.box('alu', -7.3, -6.7, .8, .815, z, z + .02)
cable((-10.6, 9.6, 7.3), (-5.0, 9.6, 7.2), .12, .006)
for x, m in ((-9.9, 'curt2'), (-9.2, 'flagw'), (-7.8, 'red'), (-6.4, 'curt3')): s.q(m, [(x, 1.0, 6.55), (x + .45, 1.0, 6.55), (x + .45, 1.03, 7.15), (x, 1.03, 7.15)])

# ---------------- 5. red rough perimeter wall with black door ----------------
s = side('BLD_Mercado_RedWall', 6.4)
s.wall('m_red', -3.64, 2.86, 0, 2.5, [(1.02, 1.93, .05, 2.43)], rev=.24)
s.face('black', 1.02, 1.93, .05, 2.43, .2)
for x in (1.02, 1.89): s.box('black', x, x + .045, .14, .2, .05, 2.43)
for z in (.35, 1.45): s.box('black', 1.1, 1.85, .175, .2, z, z + .72)
s.box('alu', 1.72, 1.76, .12, .18, 1.1, 1.2); s.box('alu', 1.36, 1.56, .165, .175, 1.62, 1.72); s.box('conc', .98, 1.97, -.08, .24, 0, .06)
s.box('m_mustard', -3.9, -3.64, -.07, .2, 0, 2.55); s.box('tiles', -3.82, -3.7, -.08, -.07, 1.95, 2.1)
s.box('m_cream', -3.92, 1.0, -.13, .3, 2.5, 2.72); s.box('m_cream', 1.0, 2.9, -.13, .3, 2.5, 2.72); s.box('m_coral', -3.9, 2.9, -.15, .3, 2.72, 2.76)
s.box('m_red', -3.64, 1.02, -.025, 0, 0, .14); s.box('m_red', 1.93, 2.86, -.025, 0, 0, .14)
shell(s, 'm_red', -3.9, 2.86, 0, 2.55, .22)

# ---------------- 6. green house (behind the wall): balcony, bay, 3rd floor ----------------
s = side('BLD_Mercado_Green', 8.0)
s.wall('m_green', -2.75, 1.98, 0, 6.0, [(-2.2, .62, 4.0, 5.45), (1.05, 1.82, 3.05, 5.22)], rev=.2)
pane(s, -2.2, .62, 4.0, 5.45, 4, 2, 'woodred'); bars(s, -2.15, .57, 4.0, 5.0, .02, .2, 'woodred', .02, 2)
s.face('woodred', 1.05, 1.82, 3.05, 5.22, .16)
for z0, z1 in ((3.2, 3.95), (4.1, 5.05)): s.box('woodred', 1.17, 1.70, .13, .16, z0, z1)
s.box('alu', 1.68, 1.73, .09, .16, 4.0, 4.1)
shell(s, 'm_green', -2.75, 4.9, 0, 8.3, 6, left=True)
s = side('BLD_Mercado_Green', 7.2)
s.wall('m_green2', 1.98, 4.9, 2.9, 5.75, [(2.33, 4.35, 3.95, 5.5)], rev=.2); pane(s, 2.33, 4.35, 3.95, 5.5, 4, 2, 'woodred')
for a in (1.98, 4.9): s.q('m_green2', [(a, 0, 2.9), (a, .8, 2.9), (a, .8, 5.75), (a, 0, 5.75)])
z = 3.0
while z < 3.85: s.box('m_green', 1.98, 4.9, -.018, 0, z, z + .025); z += .13
s.box('m_green', 1.96, 4.92, -.06, 0, 3.84, 3.9)
s.box('conc', 1.98, 4.9, -.03, .8, 2.74, 2.9); s.face('room', 2.9, 4.9, 0, 2.75, .7)
s = side('BLD_Mercado_Green', 6.9)
s.box('m_green', -2.75, 2.0, 0, 1.1, 2.72, 2.95)                  # balcony slab
s.face('m_green', -2.75, 2.9, 0, 2.75, .9)                         # ground floor seen over the wall
bars(s, -2.6, 2.0, 2.95, 3.98, .02, .165, 'rust', .022, 3); s.box('rust', -2.62, 2.02, 0, .05, 3.96, 4.01)
x = -2.55
while x < 2.0: bar(s, 'rust', (x, 4.0), (x, 4.13), .012, .02, .032); x += .165
for x in (2.0, 2.45):
    s.box('rust', x, x + .02, -.2, .02, 2.95, 3.98)
for z in (2.97, 3.95): s.box('rust', 2.0, 2.48, -.2, -.18, z, z + .03)
bars(s, 1.98, 2.5, 2.75, 3.95, -.2, .11, 'rust', .014, 2)
for z0, z1, x0 in ((2.95, 3.0, -2.75),):
    s.box('m_green2', -2.78, -2.2, .25, 1.1, 2.95, 5.75)           # left clapboard pier
zz = 3.05
while zz < 5.7: s.box('m_green', -2.79, -2.19, .23, .25, zz, zz + .025); zz += .13
for k, m in enumerate(('red', 'flagw', 'red')):                    # limp Peruvian flag on the railing
    x = -.1 + k * .055; s.q(m, [(x, -.03 - .03 * (k % 2), 3.05 + .08 * k), (x + .06, -.03 - .03 * ((k + 1) % 2), 3.0 + .08 * k), (x + .13, -.02, 4.02), (x + .08, -.02, 4.02)])
s = side('BLD_Mercado_Green', 7.1)
s.box('m_green2', -2.78, 4.92, 0, .9, 5.72, 6.05); s.box('conc', -2.8, 4.94, -.04, .9, 6.05, 6.1)
for x in (-1.4, .4, 2.6): s.box('lightp', x, x + .12, .3, .42, 5.69, 5.72)
s = side('BLD_Mercado_Green', 7.9)
H = [(-1.58, -.55, 6.75, 7.68), (2.11, 3.13, 6.83, 7.76)]
s.wall('m_green2', -2.75, 4.9, 6.05, 8.3, H, rev=.18)
for h in H: pane(s, *h, 2, 1, 'woodred')
x = -2.75
while x < 4.9: s.box('m_green', x, x + .03, -.025, 0, 6.08, 6.55); x += .24
s.box('m_green', -2.76, 4.91, -.04, 0, 6.55, 6.61)
for x in (-2.75, 4.84): s.box('m_green', x, x + .07, -.05, 0, 6.6, 8.25)
x = -2.85                                                          # corrugated eave
while x < 5.0:
    s.q('corr', [(x, -.38, 8.24), (x + .06, -.38, 8.30), (x + .06, 1.0, 8.55), (x, 1.0, 8.49)]); s.q('corr', [(x + .06, -.38, 8.30), (x + .12, -.38, 8.24), (x + .12, 1.0, 8.49), (x + .06, 1.0, 8.55)]); x += .12
s.box('rust', -2.85, 5.0, -.4, -.34, 8.17, 8.25); s.box('m_green', 4.78, 4.92, -.1, .2, 8.25, 8.75)
rebar(s, -2.6, 4.6, 2.5, 8.3, 14); tank(s, 1.2, 3.2, 8.3)
for x in (-2.0, .2, 3.9): s.cyl('iron', x, 1.4, 8.3, 9.3 + random.random() * .5, .015, n=5); s.box('alu', x - .3, x + .3, 1.39, 1.41, 9.15, 9.17)
s.box('alu', -2.68, -2.62, -.08, -.02, 2.8, 8.2); s.box('cable', 4.6, 4.63, -.04, -.01, 2.9, 8.2)

# ---------------- 7. diamond-pattern metal gate and yellow pillar ----------------
s = side('BLD_Mercado_Gate', 6.4)
a, b, top = 2.92, 5.41, 2.68
s.face('tan', a, b, 0, top, .12); s.face('room', a, b, 0, top, .14)
cx, cz = (a + b) / 2, 1.3
for i in range(2, 14):
    k = i * .19
    pts = [(cx - k, cz), (cx, cz + k), (cx + k, cz), (cx, cz - k)]
    for j in range(4):
        c_ = clip(pts[j], pts[(j + 1) % 4], a + .07, b - .07, .2, top - .07)
        if c_: bar(s, 'black', *c_, .075, .08, .12)
for k in (.09,):
    pts = [(cx - .42, cz), (cx, cz + .42), (cx + .42, cz), (cx, cz - .42)]
    s.q('black', [(x, .025, z) for x, z in (pts[3], pts[2], pts[1], pts[0])])
for x0, x1 in ((a, a + .09), (cx - .06, cx + .06), (b - .09, b)): s.box('black', x0, x1, .04, .12, 0, top)
for z0, z1 in ((0, .22), (top - .09, top)): s.box('black', a, b, .05, .12, z0, z1)
s.box('alu', cx - .13, cx - .09, .02, .05, 1.0, 1.25); s.box('alu', cx + .09, cx + .13, .02, .05, 1.0, 1.25)
s.face('m_yellow', a, 5.45, top, 2.9, .06)
s.wall('m_yellow', 5.41, 6.35, 0, 3.75, [], d=-.03)
s.q('m_yellow', [(4.85, .02, 2.9), (5.41, -.03, 2.9), (5.41, -.03, 4.25), (4.85, .02, 4.25)])
s.q('m_yellow', [(5.41, -.031, 3.75), (6.35, -.031, 3.75), (6.35, -.031, 4.0), (5.41, -.031, 4.3)])
s.q('m_yellow', [(6.35, -.03, 0), (6.35, 3.8, 0), (6.35, 3.8, 3.3), (6.35, -.03, 3.75)]); s.q('m_yellow', [(4.85, .25, 2.9), (4.85, .02, 2.9), (4.85, .02, 4.25), (4.85, .25, 4.25)])
s.face('m_yellow', 4.85, 6.35, 2.9, 4.0, .25)
s.box('tiles', 5.45, 6.33, -.05, -.03, 0, .42); s.box('black', 5.7, 5.98, -.07, -.03, 2.45, 2.7); s.box('conc', 4.85, 6.37, -.06, .27, 4.25, 4.31)
s.box('cable', 6.22, 6.25, -.06, -.03, 1.6, 4.3); s.box('alu', 6.1, 6.3, -.09, -.03, 1.5, 1.85)

# ---------------- 8. market entrance: forecourt, iron gate, passage with stalls, big sign ----------------
s = side('BLD_Mercado_Entrance', 10.2)
s.wall('m_lime', 6.35, 11.8, 0, 5.6, [(7.9, 11.1, 0, 3.05)], rev=.3); shell(s, 'brick', 6.35, 11.8, 3.5, 5.6, .3, left=False, right=False)
s.box('m_torange', 11.2, 11.8, -.12, 0, 0, 3.05); s.box('m_yellow', 7.55, 7.9, -.05, 0, 0, 3.05)
for a, b, inner in ((7.9, 9.0, False), (10.4, 11.1, False)):        # sliding leaves left open in the middle
    bars(s, a, b, .03, 3.0, .08, .12, 'black', .026, 4)
bars(s, 7.9, 11.1, 2.55, 3.05, .06, .16, 'black', .02, 2)
s.q('paver', [(7.45, 0, .012), (11.55, 0, .012), (11.55, 8, .012), (7.45, 8, .012)])
for x, m in ((7.45, 'm_cream'), (11.55, 'm_white')): s.q(m, [(x, .3, 0), (x, 8, 0), (x, 8, 3.5), (x, .3, 3.5)])
s.face('m_cream', 7.45, 11.55, 0, 3.5, 8); s.q('corr', [(7.45, .3, 3.5), (11.55, .3, 3.5), (11.55, 8, 3.5), (7.45, 8, 3.5)])
for d in (1.2, 3.4, 5.6): s.box('rust', 7.45, 11.55, d, d + .08, 3.34, 3.44); s.box('lightp', 9.1, 9.9, d + .5, d + .58, 3.24, 3.3); cable((9.1, 10.2 + d + .54, 3.5), (9.9, 10.2 + d + .54, 3.5), .2)
for k, d in enumerate((.7, 2.3, 3.9, 5.5)):
    for x0, x1, sgn in ((7.5, 8.35, 1), (10.65, 11.5, -1)):
        s.box('wood', x0, x1, d, d + 1.25, .72, .8); s.box(f'g{(k * 2 + (sgn > 0)) % 8}', x0, x1, d - .012, d, .35, .72)
        for xx in (x0 + .03, x1 - .07):
            for dd in (d + .03, d + 1.18): s.box('rust', xx, xx + .04, dd, dd + .04, 0, .72)
        for j in range(3): crate(x0 + .43, 10.2 + d + .2 + j * .4, .8, 'wood', f'g{random.choice((0, 1, 3, 7))}')
        xs = x0 + .05 if sgn > 0 else x1 - .3
        for lev in (1.55, 2.05, 2.55):
            s.box('wood', xs, xs + .25, d, d + 1.25, lev, lev + .03); y = d + .03
            while y < d + 1.15: w = random.uniform(.08, .2); s.box(f'g{random.randrange(8)}', xs + .03, xs + .22, y, y + w, lev + .03, lev + .03 + random.uniform(.12, .36)); y += w + .02
    s.box(f'g{k % 8}', 8.3, 9.2, d - .25, d, 2.75, 3.15) if k % 2 == 0 else s.box(f'g{(k + 3) % 8}', 9.9, 10.7, d - .25, d, 2.7, 3.1)
s.face('shelf_bod', 7.9, 11.1, .3, 2.6, 7.95)
for i in range(16): x = 7.95 + i * .2; tube([(x, 10.5, 3.05), (x, 10.5, 2.7 - .2 * random.random())], .004, 'cable', 3); ball(G, f'g{random.choice((0, 1, 3, 7, 4))}', x, 10.5, 2.55 - .12 * random.random(), .075, 7)
# forecourt (brick paving) and passage walls in front of the gate
s = side('BLD_Mercado_Entrance', 6.4)
s.q('paver', [(6.35, 0, .02), (11.8, 0, .02), (11.8, 3.8, .02), (6.35, 3.8, .02)])
s.q('m_torange', [(11.8, 3.8, 0), (11.8, 2.6, 0), (11.8, 2.6, 3.2), (11.8, 3.8, 3.2)])
# big painted sign on an iron frame
s = side('BLD_Mercado_Sign', 8.85)
s.face('m_s_mercado', 7.0, 13.25, 3.28, 5.9, 0, True); s.face('rust', 7.0, 13.25, 3.28, 5.9, .04)
for a, b, c, e in ((6.96, 7.02, 3.25, 5.93), (13.23, 13.29, 3.25, 5.93), (6.96, 13.29, 3.23, 3.29), (6.96, 13.29, 5.89, 5.95)): s.box('rust', a, b, -.03, .06, c, e)
for x in (7.1, 10.1, 13.1): tube([(x, 8.9, 5.9), (x, 10.2, 5.6)], .025, 'rust'); tube([(x, 8.9, 3.3), (x, 10.2, 3.3)], .025, 'rust')
for x in (7.9, 9.5, 11.2, 12.4): tube([(x, 8.87, 5.93), (x, 8.55, 6.12)], .016, 'iron'); G.box('alu', x - .1, x + .1, 8.45, 8.58, 6.05, 6.13)

# ---------------- 9. shops to the right ----------------
def shop(s, a, b, h, sg, stock='shelf_bod', wallm='m_white', mode='open'):
    if mode == 'shut': s.face('room', a, b, 0, h, .4); shutter(s, a, b, 0, h, 'blue' if wallm != 'm_grey' else 'alu', .1)
    else:
        s.face('room', a, b, 0, h, 1.7); s.q('tiles', [(a, 0, .05), (b, 0, .05), (b, 1.7, .05), (a, 1.7, .05)]); s.q('m_white', [(a, 1.7, h), (b, 1.7, h), (b, .2, h), (a, .2, h)])
        for x in (a + .02, b - .02): s.q('m_cream', [(x, 1.7, 0), (x, .2, 0), (x, .2, h), (x, 1.7, h)])
        w = (b - a) / 2.3; s.q(stock, [(a + .05, 1.45, .2), (b - .05, 1.45, .2), (b - .05, 1.45, h - .2), (a + .05, 1.45, h - .2)], [(0, 0), (w, 0), (w, 1), (0, 1)])
        cw = (b - a) * .55; s.box('wood', a + .1, a + .1 + cw, .35, .75, 0, .95); s.box('glass', a + .14, a + .06 + cw, .33, .35, .4, .9)
        y = a + .15
        while y < a + cw: s.box(f'g{random.randrange(8)}', y, y + .13, .42, .62, .95, 1.07 + random.random() * .2); y += .17
        for k in range(int((b - a) / .28)):                           # hanging stock
            x = a + .15 + k * .28; zz = h - .35 - random.random() * .25; s.box(f'g{random.randrange(8)}', x, x + .17, .12, .18, zz - .3, zz); s.box('cable', x + .08, x + .09, .14, .15, zz, h)
        for k in range(2): crate(s.o + b - .35, s.D - .15 - .05 * k, .05 + .24 * k, 'wood', f'g{(1, 3)[k]}')
        shutter(s, a, b, h - .2, h, 'alu', .08)
    for x in (a, b): s.box('black', x - .035, x + .035, .0, .06, 0, h)
    if sg:
        s.q(sg, [(a, -.16, h + .08), (b, -.16, h + .08), (b, -.06, h + .72), (a, -.06, h + .72)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        s.q('iron', [(a, 0, h + .08), (b, 0, h + .08), (b, -.16, h + .08), (a, -.16, h + .08)]); s.q('iron', [(a, 0, h + .72), (a, -.16, h + .08), (a, -.06, h + .72)])
# A: orange ground floor, white upper floors, raw brick flank
s = side('BLD_Mercado_ShopsA', 9.0)
H = [(x, x + 1.5, z, z + 1.25) for x in (13.7, 16.4, 19.2) for z in (4.3, 6.9)]
s.wall('m_torange', 11.8, 21.5, 0, 3.45, [(13.2, 16.6, 0, 2.55), (17.2, 21.0, 0, 2.55)], rev=.25)
s.wall('m_white', 11.8, 21.5, 3.45, 9.0, H, rev=.2)
for h in H: pane(s, *h, 3, 1, 'alu', h[2] < 5)
shell(s, 'brick', 11.8, 21.5, 0, 9.0, 11)
for z in (3.4, 6.1, 8.8): s.box('conc', 11.75, 21.5, -.1, .1, z, z + .16); s.box('conc', 11.74, 11.8, .1, 11, z, z + .16)
for d in (3.6, 7.3, 10.9): s.box('conc', 11.73, 11.8, d - .25, d, 3.4, 9.0)
shop(s, 13.2, 16.6, 2.55, 'm_s_pronto'); shop(s, 17.2, 21.0, 2.55, 'm_s_jugos', 'shelf_far')
s.box('g5', 13.0, 16.8, -.55, -.06, 3.3, 3.38); s.box('g5', 13.0, 16.8, -.56, -.54, 3.1, 3.38)
rebar(s, 11.9, 21.3, .3, 9.0, 30); tank(s, 14.5, 3, 9.0); tank(s, 19.5, 5, 9.0, 'tankb')
# B and C
s = side('BLD_Mercado_ShopsB', 8.85)
H = [(x, x + 1.3, 3.9, 5.2) for x in (22.0, 24.6)]
s.wall('m_grey', 21.5, 26.6, 0, 6.1, [(21.8, 24.0, 0, 2.6), (24.3, 26.3, 0, 2.6)] + H, rev=.22)
for h in H: pane(s, *h, 2, 1, 'alu', True)
shell(s, 'brick', 21.5, 26.6, 0, 6.1, 9); shop(s, 21.8, 24.0, 2.6, 'm_s_botica', 'shelf_far', 'm_grey'); shop(s, 24.3, 26.3, 2.6, 'm_s_ferre', 'shelf_lib', 'm_grey')
s.box('conc', 21.45, 26.65, -.4, .1, 3.2, 3.32); bars(s, 21.5, 26.6, 6.1, 7.0, -.02, .16, 'rust', .02, 2); tank(s, 24, 3, 6.1)
s = side('BLD_Mercado_ShopsC', 9.0)
H = [(x, x + 1.4, z, z + 1.3) for x in (27.3, 29.6, 31.6) for z in (3.9, 6.6, 9.3, 12.0)]
s.wall('brick', 26.6, 33.6, 0, 14, [(27.0, 30.0, 0, 2.6), (30.5, 33.2, 0, 2.6)] + H, rev=.2)
for h in H: pane(s, *h, 2, 1, 'alu', h[2] < 7)
for z in (3.3, 6.0, 8.7, 11.4, 13.85): s.box('conc', 26.55, 33.65, -.07, .1, z, z + .2)
shell(s, 'brick', 26.6, 33.6, 0, 14, 9); shop(s, 27.0, 30.0, 2.6, 'm_s_pollo'); shop(s, 30.5, 33.2, 2.6, 'm_s_bazar', mode='shut'); rebar(s, 26.8, 33.4, .2, 14, 24); tank(s, 30, 3, 14)

# ---------------- props: newsstand, umbrella, crates, clutter ----------------
G.box('yellowp', 11.9, 12.85, 8.45, 8.85, 0, 2.05); G.face('m_s_kiosk', 11.93, 12.82, .55, 1.95, 8.44, True); G.box('umbr', 11.9, 12.85, 8.2, 8.45, .5, .56)
for k in range(6): G.box(f'g{k}', 11.95 + k * .145, 12.05 + k * .145, 8.22, 8.4, .56, .7 + random.random() * .12)
G.cyl('alu', 12.3, 7.9, 0, 2.55, .025, n=8)
for i in range(12):
    a, b = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
    G.q('umbr' if i % 3 else 'flagw', [(12.3 + .95 * math.cos(a), 7.9 + .95 * math.sin(a), 2.28), (12.3 + .95 * math.cos(b), 7.9 + .95 * math.sin(b), 2.28), (12.3, 7.9, 2.66)])
for k, (x, y, f) in enumerate(((6.75, 9.75, 'g1'), (7.3, 9.8, 'g3'), (6.75, 9.3, 'g0'), (11.45, 9.75, 'g7'))): crate(x, y, .02, 'blue' if k % 2 else 'wood', None); crate(x, y, .25, 'wood' if k % 2 else 'blue', f)
for x, y, f in ((6.68, 8.5, 'g7'), (7.1, 8.72, 'g3')):
    G.cyl('sack', x, y, 0, .28, .19, .24, 12); G.cyl('sack', x, y, .28, .52, .24, .2, 12); G.cyl('rust', x, y, .52, .54, .215, n=12)
    for i in range(14): ball(G, f, x + random.uniform(-.13, .13), y + random.uniform(-.13, .13), .54 + random.uniform(0, .05), .045, 6)
# yellow side wall of the passage: price board, posters, conduit
for d0, w, z0, z1, m in ((7.0, .6, .9, 1.75, 'm_s_ofertas'), (7.85, .42, 1.3, 1.9, 'm_s_notice'), (8.4, .3, 1.15, 1.6, 'm_s_notice')):
    G.q(m, [(6.362, d0, z0), (6.362, d0 + w, z0), (6.362, d0 + w, z1), (6.362, d0, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
tube([(6.38, 6.5, 2.55), (6.38, 8.0, 2.5), (6.38, 9.6, 2.7), (6.38, 10.2, 2.7)], .014, 'cable'); G.box('alu', 6.35, 6.42, 8.9, 9.2, 1.7, 2.1)
# fruit cart by the entrance
G.box('blue', 10.35, 11.25, 8.55, 9.15, .55, .68)
for x in (10.45, 11.15):
    for y in (8.56, 9.12): G.cyl('rubber', x, .16, y, y + .06, .16, n=12, axis='y'); G.box('rust', x - .015, x + .015, y, y + .03, .2, .56)
for i in range(9):
    for j in range(6): ball(G, 'g1' if i < 5 else 'g7', 10.42 + i * .095, 8.6 + j * .095, .73 + random.uniform(0, .02) + (.05 if 0 < i < 8 and 0 < j < 5 else 0), .05, 6)
# bags and nets hanging on the gate jambs
def bag(x, y, z, m, r):
    P = [(x + r * math.cos(t * 1.047) * random.uniform(.6, 1.2), y + r * .7 * math.sin(t * 1.047), z - r * random.uniform(.9, 1.5)) for t in range(6)]
    Q = [(x + (p[0] - x) * .8, y + (p[1] - y) * .8, z - r * .2 + random.uniform(-.03, .03)) for p in P]
    for i in range(6):
        j = (i + 1) % 6; G.q(m, [P[i], P[j], Q[j], Q[i]]); G.q(m, [Q[i], Q[j], (x, y, z + r * .7)]); G.q(m, [P[j], P[i], (x, y, z - r * 1.6)])
for x0 in (7.68, 11.27):
    G.box('cable', x0, x0 + .008, 10.03, 10.04, 1.2, 2.95)
    for k in range(5):
        z = 2.7 - k * .33; bag(x0 + random.uniform(-.07, .07), 9.99, z, random.choice(('flagw', 'g1', 'flagw', 'sack', 'g4')), random.uniform(.1, .15))
for x in (8.3, 8.75, 10.6):                                           # banana bunches
    for i in range(14):
        a = i * 2.4; z = 2.72 - i * .025; r = .09 - i * .003; tube([(x, 10.05, z), (x + r * math.cos(a), 10.05 + r * math.sin(a), z - .07), (x + r * .9 * math.cos(a), 10.05 + r * .9 * math.sin(a), z - .18)], .02, 'g1', 5)
    G.box('cable', x, x + .008, 10.05, 10.06, 2.72, 3.05)
for i in range(130):
    x, y, e = random.uniform(6.5, 11.7), random.uniform(6.5, 10.1), random.uniform(.01, .04)
    G.q('dirt', [(x - e, y, .024), (x, y - e * .6, .024), (x + e, y, .025), (x, y + e * .6, .024)])
G.cyl('g2', 10.9, 9.5, 0, .8, .24, n=14); G.cyl('black', 10.9, 9.5, .8, .86, .26, n=14)
for x in (-10.3, -2.6, 3.7): G.cyl('alu', x, 6.33, 0, .02, .09, n=8)
def meter(x, z): G.box('alu', x - .14, x + .14, 6.32, 6.4, z, z + .36); G.box('glass', x - .08, x + .08, 6.31, 6.32, z + .14, z + .28); tube([(x, 6.37, z + .36), (x, 6.37, 2.4)], .012, 'cable')
meter(-3.3, .9); meter(6.0, .7)

for a_, b_, y in ((-11.4, -5.6, 6.355), (-5.6, -3.9, 6.385), (-3.6, 1.0, 6.37), (1.95, 2.86, 6.37), (5.42, 6.33, 6.33)):
    x = a_
    while x < b_:
        w, h = random.uniform(.03, .2), random.uniform(.01, .09) ** 1; G.q(random.choice(('dirt', 'dirt', 'conc')), [(x, y, 0), (min(x + w, b_), y, 0), (min(x + w, b_) - .02, y, h * .4), (x + w * .4, y, h)]); x += w
# utility poles off to both sides and the cable mess
pole(-15.5, 4.75, -1); pole(17.8, 4.75, -1)
for k in range(3):
    z = 8.6 + k * .5 + random.uniform(-.1, .1); cable((-15.5 + .03 * k, 4.75 + random.uniform(-.2, .2), z), (17.8, 4.75 + random.uniform(-.2, .2), z + random.uniform(-.4, .5)), random.uniform(.25, .7), .007 + .003 * random.random())
for a, b in (((-15.5, 4.75, 7.6), (-4.9, 9.0, 7.9)), ((-15.5, 4.75, 6.8), (-8.0, 7.0, 3.6)), ((17.8, 4.75, 8.4), (4.8, 7.8, 8.2)), ((17.8, 4.75, 7.9), (5.9, 6.4, 4.2)), ((17.8, 4.75, 7.2), (4.9, 7.2, 5.9)),
             ((17.8, 4.75, 6.9), (13.2, 8.85, 5.95)), ((-15.5, 4.75, 8.0), (-2.75, 7.9, 6.3)), ((17.8, 4.75, 8.8), (33, 9, 12)), ((17.8, 4.75, 7.3), (5.0, 7.3, 5.9)), ((17.8, 4.75, 7.6), (5.2, 7.4, 5.8)), ((17.8, 4.75, 6.6), (5.3, 7.2, 5.5)), ((-15.5, 4.75, 8.6), (-2.8, 7.9, 6.6)), ((-15.5, 4.75, 8.1), (-2.8, 7.9, 6.2)), ((-15.5, 4.75, 8.6), (-40, 4.75, 8.4))):
    cable(a, b, random.uniform(.15, .45), .008)
for k in range(3): cable((-40, 5 + k * .2, 8 - k * .4), (-15.5, 4.75, 8.3 - k * .4), .4); cable((17.8, 4.75, 8.3 - k * .4), (45, 5, 8 - k * .4), .4)

# ---------------- context: road, sidewalk, kerb, dirt ----------------
C = Side('CTX_Street', 0)
C.q('g_road', [(-60, -14, -.14), (60, -14, -.14), (60, 4.4, -.14), (-60, 4.4, -.14)])
x = -40
while x < 45:
    C.box('g_side', x, x + 1.19, 4.55, 6.45, -.2, 0); C.box('curb', x, x + 1.19, 4.4, 4.54, -.2, .012)
    C.box('dirt', x + 1.18, x + 1.205, 4.4, 6.45, -.2, -.004); x += 1.2
C.box('dirt', -40, 45, 5.47, 5.485, -.02, .002); C.q('g_side', [(-40, 6.45, -.006), (45, 6.45, -.006), (45, 9.2, -.006), (-40, 9.2, -.006)])
stripe(C, -40, 45, 4.47, .12, 'painty', .016); stripe(C, -40, 45, -2.4, .12, 'painty', -.132)
C.box('black', 2.2, 2.65, 5.75, 6.15, -.05, .004)
for i in range(8): C.box('rust', 2.23 + i * .052, 2.25 + i * .052, 5.78, 6.12, 0, .007)
for i in range(520):                                                  # grit and litter, mostly in the gutter and wall foot
    x = random.uniform(-14, 18); r = random.random()
    y, z = (random.uniform(4.2, 4.4), -.135) if r < .5 else (random.uniform(6.2, 6.38), .004) if r < .75 else (random.uniform(4.6, 6.2), .004)
    e = random.uniform(.008, .035); m = random.choice(('dirt', 'dirt', 'dirt', 'conc', 'flagw' if i % 9 == 0 else 'dirt'))
    C.q(m, [(x - e, y, z), (x, y - e * .7, z), (x + e, y, z + .002), (x, y + e * .7, z)])
for (a, b, c, e) in ((-6, -3.4, -1.5, 2.8), (3, 5.2, .2, 3.0)):           # road repair patches
    C.q('g_side', [(a, c, -.136), (b, c + .15, -.136), (b - .1, e, -.136), (a + .2, e - .1, -.136)])
# plain facades across the street (context only)
o = Side('CTX_Across', 0)
x = -40
while x < 45:
    w = random.uniform(5, 9); h = random.choice((3.2, 5.8, 5.8, 8.5)); o.box(random.choice(('m_cream', 'brick', 'm_white', 'm_grey')), x, x + w - .1, -20, -14, -.14, h); x += w
finish('mercado', -12.0866476, -77.0909001, 112, {'front': ((0, 0, 2.5), 90, 90, 6), 'eye': ((7.3, 4.65, 1.65), 76, 68, 11), 'right': ((0, 0, 2.5), 35, 90, 6)})
