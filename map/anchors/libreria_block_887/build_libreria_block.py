# Cabinas Strike - Libreria San Miguel block (Jr. Bolognesi 8xx). Original geometry, self-made/CC0 textures.
# Local frame: X = north along Jr. Bolognesi, Y = west, Z = up, metres. Origin = street point -12.0843402,-77.0774185.
# The parent empty places it in the repo frame (origin -12.0835,-77.0885, 1 unit = 1 m, X east, Y north).
# blender --background --python build_libreria_block.py -- ROOT samples view[,view]
import bpy, sys, math, random
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
ROOT, SAMPLES, VIEWS = A[0], int(A[1]), A[2].split(',')
TEX = ROOT + '/blender/tex/'; PBR = ROOT + '/assets/assets_src/textures/pbr/'
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- materials (plain image/principled nodes, so they survive GLB export) ----------
MATS = {}; TILE = {}
def mat(n, col=(.5, .5, .5), rough=.8, metal=0, tex=None, nrm=None, tile=1.0, emit=0, ns=.6):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(tex, check_existing=True); t.links.new(i.outputs[0], b.inputs['Base Color'])
        if emit: t.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    if nrm:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(nrm, check_existing=True); i.image.colorspace_settings.name = 'Non-Color'
        k = t.nodes.new('ShaderNodeNormalMap'); k.inputs[0].default_value = ns; t.links.new(i.outputs[0], k.inputs[1]); t.links.new(k.outputs[0], b.inputs['Normal'])
    MATS[n] = m; TILE[n] = tile
sn = PBR + 'stucco_wall/stucco_wall_normal.jpg'
for n in ('cream', 'white', 'terra', 'greenw', 'conc'): mat(n, tex=TEX + n + '.jpg', nrm=sn, tile=5.5, rough=.92)
mat('asphalt', tex=TEX + 'asphalt.jpg', nrm=PBR + 'asphalt_lima/asphalt_lima_normal.jpg', tile=6, rough=.93)
mat('sidewalk', tex=TEX + 'sidewalk.jpg', nrm=PBR + 'concrete_sidewalk/concrete_sidewalk_normal.jpg', tile=2.4, rough=.9)
mat('corr', tex=PBR + 'corrugated_metal/corrugated_metal_diffuse.jpg', nrm=PBR + 'corrugated_metal/corrugated_metal_normal.jpg', tile=1.5, rough=.55, metal=.4)
mat('glass', (.035, .045, .055), .08); mat('alu', (.52, .53, .54), .4, .8); mat('iron', (.035, .03, .028), .6, .3)
mat('room', (.045, .04, .036), .95); mat('curt', (.62, .59, .53), .95); mat('curt2', (.12, .16, .36), .95); mat('curt3', (.30, .22, .17), .95)
mat('blue', (.035, .20, .46), .5, .2); mat('brown', (.17, .055, .035), .55, .2); mat('orange', (.42, .13, .035), .5, .1); mat('wood', (.28, .17, .09), .8)
mat('paintw', (.55, .54, .50), .85); mat('painty', (.62, .40, .05), .8); mat('curb', (.38, .37, .34), .9); mat('cable', (.012, .012, .013), .6)
mat('tank', (.05, .05, .055), .6); mat('tankb', (.30, .22, .13), .7); mat('rubber', (.018, .018, .018), .85); mat('rim', (.42, .43, .44), .35, .8)
mat('lampw', (.8, .8, .76), .2); mat('lampr', (.42, .015, .012), .25); mat('leaf', (.055, .10, .03), .9); mat('trunk', (.12, .085, .06), .95); mat('lightp', (.9, .88, .8), .5)
GOODS = [(.55, .06, .05), (.75, .50, .05), (.05, .22, .50), (.08, .35, .14), (.72, .70, .64), (.60, .20, .40), (.10, .42, .48), (.65, .28, .05)]
for i, c in enumerate(GOODS): mat(f'g{i}', c, .5)
for i, c in enumerate([(.055, .06, .068), (.42, .43, .43), (.12, .015, .018), (.025, .055, .15), (.02, .02, .022), (.20, .27, .36), (.55, .55, .53)]): mat(f'car{i}', c, .28, .35)
for s in 'libreria chikigu chifa limawash delfin meche inka multi banner'.split(): mat('s_' + s, tex=TEX + f's_{s}.jpg', rough=.5, emit=.06)
for k in ('shelf_lib','shelf_bod','shelf_far','rack','poster'): mat(k, tex=TEX + k + '.jpg', rough=.6, emit=.05)
for i in range(6): mat(f'plate{i}', tex=TEX + f'plate{i}.jpg', rough=.5)

# ---------- mesh accumulator: one object per group+material ----------
ACC = {}
class Side:
    """west: d grows away from the street at Y=D; east is the same thing rotated 180 degrees."""
    def __init__(s, g, D, west=True, off=0): s.g, s.D, s.w, s.o = g, D, west, off
    def T(s, p): u, d, z = p; return (u + s.o, s.D + d, z) if s.w else (s.o - u, -(s.D + d), z)
    def q(s, m, pts, uv=None):
        V, F, U = ACC.setdefault((s.g, m), ([], [], []))
        if uv is None:
            a, b, c = Vector(pts[0]), Vector(pts[1]), Vector(pts[2]); n = (b - a).cross(c - b); k = max(range(3), key=lambda i: abs(n[i])); t = TILE[m]
            uv = [((p[1] if k == 0 else p[0]) / t, (p[1] if k == 2 else p[2]) / t) for p in pts]
        i = len(V); V += [s.T(p) for p in pts]; F.append(tuple(range(i, i + len(pts)))); U += uv
    def face(s, m, u0, u1, z0, z1, d, sign=False):
        s.q(m, [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)] if sign else None)
    def box(s, m, u0, u1, d0, d1, z0, z1):
        s.q(m, [(u0, d0, z0), (u1, d0, z0), (u1, d0, z1), (u0, d0, z1)]); s.q(m, [(u1, d1, z0), (u0, d1, z0), (u0, d1, z1), (u1, d1, z1)])
        s.q(m, [(u0, d1, z0), (u0, d0, z0), (u0, d0, z1), (u0, d1, z1)]); s.q(m, [(u1, d0, z0), (u1, d1, z0), (u1, d1, z1), (u1, d0, z1)])
        s.q(m, [(u0, d0, z1), (u1, d0, z1), (u1, d1, z1), (u0, d1, z1)]); s.q(m, [(u0, d1, z0), (u1, d1, z0), (u1, d0, z0), (u0, d0, z0)])
    def cyl(s, m, u, d, z0, z1, r0, r1=None, n=14, axis='z'):
        r1 = r0 if r1 is None else r1
        def P(a, r, h):
            c, k = math.cos(a) * r, math.sin(a) * r
            return (u + c, d + k, h) if axis == 'z' else (u + c, h, d + k)
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            s.q(m, [P(a, r0, z0), P(b, r0, z0), P(b, r1, z1), P(a, r1, z1)], [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)])
        s.q(m, [P(2 * math.pi * i / n, r1, z1) for i in range(n)]); s.q(m, [P(-2 * math.pi * i / n, r0, z0) for i in range(n)])
    def wall(s, m, u0, u1, z0, z1, holes, d=0, rev=.22):
        us = sorted({u0, u1, *[h[0] for h in holes], *[h[1] for h in holes]}); zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
        for a, b in zip(us, us[1:]):
            for c, e in zip(zs, zs[1:]):
                if not any(h[0] <= a and b <= h[1] and h[2] <= c and e <= h[3] for h in holes): s.face(m, a, b, c, e, d)
        for a, b, c, e in holes:
            s.q(m, [(a, d, c), (b, d, c), (b, d + rev, c), (a, d + rev, c)]); s.q(m, [(a, d + rev, e), (b, d + rev, e), (b, d, e), (a, d, e)])
            s.q(m, [(a, d, c), (a, d + rev, c), (a, d + rev, e), (a, d, e)]); s.q(m, [(b, d + rev, c), (b, d, c), (b, d, e), (b, d + rev, e)])

def window(s, a, b, c, e, grille):
    d = .14; n = 1 if b - a < 1 and e - c < .6 else (2 if b - a < 1.5 else 4)
    s.face('room', a, b, c, e, d + .5)
    k = random.random(); cm = 'curt' if k < .62 else ('curt3' if k < .8 else 'curt2')
    if n > 1 and random.random() < .85:   # pleated curtain, sometimes half drawn
        x, x1 = a, a + (b - a) * random.choice((1, 1, .55, .7)); i = 0
        while x < x1 - .01:
            y = min(x + .09, x1); p, q = (.10, .16) if i % 2 else (.16, .10)
            s.q(cm, [(x, d + p, c), (y, d + q, c), (y, d + q, e), (x, d + p, e)]); x = y; i += 1
    opened = random.randrange(n) if n > 1 and random.random() < .4 else -1
    w = (b - a) / n
    for i in range(n):
        if i != opened: s.face('glass' if random.random() < .5 or cm != 'curt' else 'curt', a + i * w, a + (i + 1) * w, c, e, d + .05)
        s.box('alu', a + i * w - .018, a + i * w + .018, d, d + .05, c, e)
    s.box('alu', b - .036, b, d, d + .05, c, e); s.box('alu', a, b, d, d + .05, c, c + .04); s.box('alu', a, b, d, d + .05, e - .04, e)
    s.box('conc', a - .05, b + .05, -.05, .1, c - .06, c)
    if grille:
        x = a - .04
        while x < b + .05: s.box('iron', x - .009, x + .009, -.07, -.052, c - .04, e + .04); x += .125
        for z in (c, (c + e) / 2, e): s.box('iron', a - .05, b + .05, -.075, -.05, z - .01, z + .01)

FL = [(3.16, 5.76), (5.76, 8.43), (8.43, 10.96)]; TOP = 12.0; L = 18.4
WIN = [(.80, 1.85), (3.70, 4.80), (5.90, 7.80), (11.8, 13.6), (15.8, 16.9)]; ST = (8.4, 11.3)
def module(s, u, body='cream', shops=None, white_bay=False):
    for f, (z0, z1) in enumerate(FL):
        H = [(u + a, u + b, z0 + 1.12, z0 + 2.38) for a, b in WIN]; small = (u + 14.5, u + 15.4, z0 + 1.98, z0 + 2.34)
        m0 = 'white' if white_bay and f == 0 else body
        s.wall(m0, u, u + ST[0], z0, z1, [h for h in H if h[0] < u + ST[0]]); s.wall(body, u + ST[1], u + L, z0, z1, [h for h in H if h[0] > u + ST[1]] + [small])
        for h in H: window(s, *h, grille=random.random() < (.75, .55, .15)[f])
        window(s, *small, grille=f == 0)
        s.box('terra', u, u + ST[0], -.07, .0, z1 - .11, z1 + .11); s.box('terra', u + ST[1], u + L, -.07, 0, z1 - .11, z1 + .11)
        a, b = u + ST[0], u + ST[1]; o = (a + .42, b - .42, z0 + 1.0, z1 - .22)      # recessed stair landing
        s.wall('terra', a, b, z0, z1, [o], d=-.28, rev=.2)
        s.face('conc', o[0] - .3, o[1] + .3, z0, z1, 1.9); s.q('conc', [(o[0], -.1, z1 - .2), (o[0], 1.9, z1 - .2), (o[1], 1.9, z1 - .2), (o[1], -.1, z1 - .2)])
        s.q('conc', [(o[0], 1.9, z0), (o[0], -.1, z0), (o[0], -.1, z1), (o[0], 1.9, z1)]); s.q('conc', [(o[1], -.1, z0), (o[1], 1.9, z0), (o[1], 1.9, z1), (o[1], -.1, z1)])
        s.box('brown', a + 1.0, a + 1.85, 1.84, 1.9, z0 + .1, z0 + 2.1); s.box('iron', o[0], o[1], -.2, -.17, o[2] + .10, o[2] + .13)
        for k in range(random.randrange(3)): x = random.uniform(o[0] + .2, o[1] - .2); s.cyl('tankb', x, -.02, o[2], o[2] + .16, .08, .1); s.cyl('leaf', x, -.02, o[2] + .16, o[2] + .5, .16, .04, 7)
    a, b = u + ST[0], u + ST[1]
    for x in (a, b): s.q('terra', [(x, 0, 0), (x, -.28, 0), (x, -.28, 11.1), (x, 0, 11.1)] if x == a else [(x, -.28, 0), (x, 0, 0), (x, 0, 11.1), (x, -.28, 11.1)])
    s.q('terra', [(a, -.28, 11.1), (b, -.28, 11.1), (b, 0, 11.1), (a, 0, 11.1)])
    s.wall('terra', a, b, 0, FL[0][0], [(a + .35, b - .35, 0, 2.5)], d=-.28, rev=.3); gate(s, a + .35, b - .35, 2.5, 'iron', .0); s.face('room', a, b, 0, 2.6, 1.2)
    s.face(body, u, u + L, FL[2][1], TOP, 0); s.box('conc', u - .02, u + L + .02, -.05, .18, TOP, TOP + .07)
    s.q('conc', [(u, .1, TOP - .7), (u + L, .1, TOP - .7), (u + L, 10.5, TOP - .7), (u, 10.5, TOP - .7)])
    s.q(body, [(u, 10.5, 0), (u, 0, 0), (u, 0, TOP), (u, 10.5, TOP)]); s.q(body, [(u + L, 0, 0), (u + L, 10.5, 0), (u + L, 10.5, TOP), (u + L, 0, TOP)]); s.q(body, [(u + L, 10.5, 0), (u, 10.5, 0), (u, 10.5, TOP), (u + L, 10.5, TOP)])
    s.box(body, a + .4, b - .3, 1.2, 4.6, TOP - .7, TOP + 1.35); s.box('conc', a + .3, b - .2, 1.1, 4.7, TOP + 1.35, TOP + 1.45)
    for k in range(2):                                                              # roof tanks, rebar, aerials
        x = u + random.uniform(2, 16.5); d = random.uniform(1.4, 3.5); m = random.choice(('tank', 'tankb')); s.cyl(m, x, d, TOP - .7, TOP + .65, .55, .55, 18); s.cyl(m, x, d, TOP + .65, TOP + .92, .55, .2, 18)
    for k in range(5): x = u + random.uniform(.5, 18); s.cyl('iron', x, random.uniform(.3, 2), TOP, TOP + random.uniform(.6, 2.3), .012, n=5)
    for k in range(4):                                                              # loose wires and pipes on the wall
        x = u + random.choice((.12, 2.8, 5.35, 14.0, 17.6, 18.25)) + random.uniform(-.1, .1); s.box('cable', x, x + .02, -.03, 0, random.uniform(2.9, 6), TOP)
    s.box('conc', u + 14.2, u + 14.27, -.08, 0, 3, TOP)
    shops_row(s, u, body, shops or random.choice((GEN1, GEN2)))

def gate(s, a, b, h, m, d=.1):
    x = a
    while x <= b: s.box(m, x - .012, x + .012, d, d + .03, 0, h); x += .13
    for z in (.05, h * .33, h * .66, h - .04): s.box(m, a, b, d - .01, d + .035, z - .025, z + .025)
def shutter(s, a, b, z0, z1, m, d=.12):
    z = z0
    while z < z1: s.q(m, [(a, d, z), (b, d, z), (b, d + .035, z + .05), (a, d + .035, z + .05)]); s.q(m, [(a, d + .035, z + .05), (b, d + .035, z + .05), (b, d, z + .1), (a, d, z + .1)]); z += .1
def goods(s, a, b, dens):
    for lev in range(5):
        z = .35 + lev * .46; s.box('wood', a + .1, b - .1, 1.15, 1.6, z - .03, z); x = a + .12
        while x < b - .25:
            w = random.uniform(.07, .24); h = random.uniform(.12, .38)
            if random.random() < dens: s.box(f'g{random.randrange(8)}', x, x + w, 1.12, 1.45, z, z + h)
            x += w + .015
def shops_row(s, u, body, R):
    H = []
    for a, b, kind, m, sg, sh in R: H.append((u + a, u + b, 0, 2.55))
    for lo, hi in ((0, ST[0]), (ST[1], L)): s.wall(body, u + lo, u + hi, 0, FL[0][0], [h for h in H if u + lo <= h[0] < u + hi], rev=.3)
    for a, b, kind, m, sg, sh in R:
        a += u; b += u
        if kind == 'gate': s.face(m, a, b, 0, 2.55, .24); gate(s, a, b, 2.55, 'iron' if m != 'iron' else 'brown', .1)
        elif kind == 'shut': shutter(s, a, b, 0, 2.55, m)
        else:
            s.face('white', a, b, 0, 2.6, 1.65); s.q('sidewalk', [(a, 0, .16), (b, 0, .16), (b, 1.7, .16), (a, 1.7, .16)]); s.q('white', [(a, 1.7, 2.55), (b, 1.7, 2.55), (b, .2, 2.55), (a, .2, 2.55)])
            s.q('white', [(a, 1.7, 0), (a, .2, 0), (a, .2, 2.6), (a, 1.7, 2.6)]); s.q('white', [(b, .2, 0), (b, 1.7, 0), (b, 1.7, 2.6), (b, .2, 2.6)])
            pharm = sg == 's_inka'; lib = sg == 's_libreria'; tx = 'shelf_far' if pharm else 'shelf_lib' if lib else 'shelf_bod'
            def panel(d, u0, u1, z0, z1, m=tx, v=(0, 1)):
                w = (u1 - u0) / 2.3; s.q(m, [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)], [(0, v[0]), (w, v[0]), (w, v[1]), (0, v[1])])
            panel(1.30, a + .05, b - .05, .2, 2.4)
            for x, k in ((a + .03, 1), (b - .03, -1)): P = [(x, 1.3, .2), (x, .3, .2), (x, .3, 2.4), (x, 1.3, 2.4)]; s.q(tx, P if k == 1 else [P[1], P[0], P[3], P[2]], [(0, 0), (.45, 0), (.45, 1), (0, 1)])
            s.box('lightp', a + .4, b - .4, .7, .8, 2.47, 2.52); shutter(s, a, b, 2.3, 2.55, m if m != 'white' else 'alu')
            if pharm:                                                             # glazed front, posters, no street stock
                n = 5
                for k in range(n + 1): x = a + (b - a) * k / n; s.box('alu', x - .03, x + .03, .02, .08, 0, 2.3)
                s.box('alu', a, b, .02, .08, 0, .10); s.box('alu', a, b, .02, .08, 2.24, 2.32)
                for k in (0, 1, 3): x = a + (b - a) * (k + .5) / n; s.face('poster', x - .36, x + .36, .7, 1.75, .03, True)
            else:
                cw = (b - a) * .62; s.box('wood' if lib else 'white', a + .12, a + .12 + cw, .22, .62, .16, .98); panel(.215, a + .12, a + .12 + cw, .22, .95, 'rack', (0, .667))
                panel(-.03, b - .62, b - .02, .35, 2.1, 'rack'); panel(.05, a, b, 1.98, 2.36, 'rack', (0, .333))
                for k in range(7 if lib else 0):                                    # net of balls, small and muted
                    x = b - .85 + random.uniform(-.13, .13); ball(s, f'g{(0, 1, 2, 4)[k % 4]}', x, -.18 + random.uniform(-.06, .06), 1.35 + k * .13, .085, 12)
                for k in range(3): x = a + .3 + k * .42; s.box('wood', x, x + .34, -.38, -.06, .15, .42); s.q('rack', [(x + .02, -.36, .43), (x + .32, -.36, .43), (x + .32, -.08, .47), (x + .02, -.08, .47)], [(0, 0), (.33, 0), (.33, .33), (0, .33)])
        if sg:
            z0, z1 = 2.62, 2.62 + sh; tilt = .75 if sg == 's_libreria' else .10
            s.q(sg, [(a - .1, -tilt - .08, z0), (b + .1, -tilt - .08, z0), (b + .1, -.1, z1), (a - .1, -.1, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
            s.q('iron', [(a - .1, -.02, z0), (a - .1, -tilt - .08, z0), (a - .1, -.1, z1)]); s.q('iron', [(b + .1, -tilt - .08, z0), (b + .1, -.02, z0), (b + .1, -.1, z1)]); s.q('iron', [(a - .1, -.02, z0), (b + .1, -.02, z0), (b + .1, -tilt - .08, z0), (a - .1, -tilt - .08, z0)])
def ball(s, m, u, d, z, r, n=8):
    for j in range(4):
        t0, t1 = math.pi * (j / 4 - .5), math.pi * ((j + 1) / 4 - .5)
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; P = lambda a, t: (u + r * math.cos(t) * math.cos(a), d + r * math.cos(t) * math.sin(a), z + r * math.sin(t))
            s.q(m, [P(a, t0), P(b, t0), P(b, t1), P(a, t1)], [(0, 0), (1, 0), (1, 1), (0, 1)])

# order read from the street, south -> north (reference: Street View Aug 2025)
S1 = [(.3, 2.5, 'open', 'blue', 's_delfin', .85), (2.8, 4.9, 'shut', 'blue', None, 0), (5.3, 8.0, 'gate', 'brown', None, 0), (11.6, 13.9, 'open', 'blue', 's_multi', .5), (14.2, 18.2, 'open', 'orange', 's_libreria', .85)]
S2 = [(.2, 2.9, 'open', 'white', 's_chikigu', .72), (3.2, 8.1, 'gate', 'orange', 's_chifa', .66), (11.5, 14.6, 'open', 'blue', 's_limawash', .85), (15.0, 18.1, 'open', 'orange', 's_meche', .5)]
E1 = [(.9, 8.1, 'open', 'white', 's_inka', 1.0), (11.7, 14.6, 'gate', 'orange', None, 0), (15.0, 18.0, 'shut', 'blue', None, 0)]
GEN1 = [(.4, 3.4, 'shut', 'blue', None, 0), (4.0, 8.0, 'gate', 'brown', None, 0), (11.7, 14.6, 'open', 'orange', 's_multi', .6), (15.0, 18.0, 'gate', 'iron', None, 0)]
GEN2 = [(.4, 4.2, 'open', 'blue', 's_multi', .6), (4.8, 8.0, 'gate', 'iron', None, 0), (11.7, 14.6, 'shut', 'brown', None, 0), (15.0, 18.0, 'shut', 'blue', None, 0)]
W = Side('BLD_Libreria_West', 11.5); u0 = 6.9 - 2 * L
module(W, u0, shops=S1, white_bay=True); module(W, u0 + L, shops=S2)
W2 = Side('BLD_Bolognesi_West_S', 11.5); [module(W2, u0 - 6 - L * (k + 1)) for k in range(2)]
E = Side('BLD_Inkafarma_East', 13.0, False, 0); module(E, 14.2, 'white', E1); module(E, 14.2 - L, 'cream', GEN2);
E2 = Side('BLD_Bolognesi_East_S', 13.0, False, 0); [module(E2, 14.2 + L + 6 + L * k, random.choice(('cream', 'white'))) for k in range(2)]
FN = Side('BLD_North_Far', 14, True, 0); module(FN, 34, 'greenw'); module(FN, 34 + L, 'cream'); FE = Side('BLD_North_Far', 15, False, 0); module(FE, -34 - L, 'white'); module(FE, -34 - 2 * L, 'cream')

# ---------- street ----------
G = Side('ST_Bolognesi', 0)
G.q('asphalt', [(-95, -10, 0), (90, -10, 0), (90, 8.6, 0), (-95, 8.6, 0)]); G.q('asphalt', [(11, -90, -.005), (24, -90, -.005), (24, 90, -.005), (11, 90, -.005)])
for a, b in ((-95, 10), (25, 90)):
    for d0, d1, c in ((8.6, 14.5, 8.6), (-16, -10, -10.14)):
        G.box('sidewalk', a, b, d0, d1, -.1, .15); x = a
        while x < b: G.box('painty' if b < 20 and x > 4 else 'curb', x, min(x + 1.96, b), c - .01, c + .15, -.05, .165); x += 2
def stripe(a, b, d, w, m, z=.006):   # worn paint: broken into chips
    x = a
    while x < b:
        l = random.uniform(.08, .45)
        if random.random() < .62: G.q(m, [(x, d - w / 2 * random.uniform(.8, 1), z), (min(x + l, b), d - w / 2, z), (min(x + l, b), d + w / 2 * random.uniform(.8, 1), z), (x, d + w / 2, z)])
        x += l + random.uniform(0, .05)
for k in range(-9, 2): stripe(k * 8.0, k * 8.0 + 3.2, -1.0, .12, 'painty')
stripe(-95, 9, 3.4, .10, 'paintw'); stripe(-95, 9, -5.0, .10, 'paintw')
for k in range(-36, 4):
    for d0, d1, sk in ((3.4, 8.5, 1.1), (-10, -5, -1.1)):
        x = k * 2.6; G.q('paintw', [(x, d0, .006), (x + .09, d0, .006), (x + .09 + sk, d1, .006), (x + sk, d1, .006)])
for k in range(9): G.q('paintw', [(9.2, -9 + k * 2, .007), (12.4, -9 + k * 2, .007), (12.4, -8 + k * 2, .007), (9.2, -8 + k * 2, .007)])

# ---------- cars: lofted smooth bodies ----------
def lin(x, P):
    for (a, p), (b, q) in zip(P, P[1:]):
        if x <= b: t = (x - a) / (b - a); t = t * t * (3 - 2 * t); return p + (q - p) * t
    return P[-1][1]
def car(name, u, d, ang, paint, suv=False):
    LN = 4.35; H = 1.68 if suv else 1.46; belt = .98 if suv else .90
    hood = [(0, .66), (.06, .73), (.30, .80), (1.15, belt), (3.35, belt), (4.05, belt + .03), (4.27, belt + .01), (4.35, belt - .07)]
    wid = [(0, .64), (.08, .74), (.30, .82), (.8, .87), (3.6, .87), (4.10, .835), (4.28, .79), (4.35, .73)]
    N, M_ = 60, 16; V, F, MI, UVs = [], [], [], []; mats = [paint, 'glass', 'rubber', 'lampr', 'lampw']
    for i in range(N + 1):
        x = LN * i / N; w = lin(x, wid); t = lin(x, hood)
        for j in range(2 * M_ + 1):
            a = math.pi * j / (2 * M_); c, k = math.cos(a), math.sin(a); V.append((x, w * math.copysign(abs(c) ** .32, c), .24 + (t - .24) * abs(k) ** .45))
    R = 2 * M_ + 1
    for i in range(N):
        for j in range(R - 1): F.append((i * R + j, i * R + j + 1, (i + 1) * R + j + 1, (i + 1) * R + j)); c = [sum(V[v][q] for v in F[-1]) / 4 for q in range(3)]; MI.append(3 if c[0] > 4.05 and abs(c[1]) > .50 and .64 < c[2] < belt - .06 else 4 if c[0] < .42 and abs(c[1]) > .46 and .56 < c[2] < .76 else 2 if c[2] < .31 else 0)
    F.append(tuple(range(R))); MI.append(0); F.append(tuple(reversed(range(N * R, N * R + R)))); MI.append(0)
    roof = [(.95, belt - .03), (1.80, H - .07), (2.3, H), (2.9, H - .01), (3.30 if not suv else 3.85, H - .09), (3.95 if not suv else 4.22, belt - .02)]
    b0 = len(V); K = 26
    for i in range(K + 1):
        x = roof[0][0] + (roof[-1][0] - roof[0][0]) * i / K; t = lin(x, roof); w = .80
        for j in range(R):
            a = math.pi * j / (2 * M_); c, k = math.cos(a), math.sin(a); h = abs(k) ** .42; V.append((x, (w - .19 * h * (t - belt) / .55) * math.copysign(abs(c) ** .30, c), belt - .05 + (t - belt + .05) * h))
    for i in range(K):
        x = roof[0][0] + (roof[-1][0] - roof[0][0]) * (i + .5) / K; rz = lin(x, roof)
        for j in range(R - 1):
            side = j < 9 or j >= R - 10; sl = rz < H - .10; pillar = side and any(abs(x - p) < .05 for p in (2.55, 1.55, 3.55))
            F.append((b0 + i * R + j, b0 + i * R + j + 1, b0 + (i + 1) * R + j + 1, b0 + (i + 1) * R + j)); MI.append(0 if pillar or (not side and not sl) or (j in (0, R - 2, 8, R - 10) and not sl) or (sl and j in (7, 8, R - 9, R - 10)) else 1)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); [me.materials.append(MATS[m]) for m in mats]
    for p, m in zip(me.polygons, MI): p.material_index = m; p.use_smooth = len(p.vertices) == 4
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    g = Side(name + '_parts', 0)
    for x in (.80, 3.50):
        for sgn in (1, -1):
            y0, y1 = sorted((sgn * .66, sgn * .885)); g.cyl('rubber', x, .305, y0, y1, .305, n=24, axis='y'); e0, e1 = sorted((sgn * .80, sgn * .895)); g.cyl('rim', x, .305, e0, e1, .195, n=14, axis='y')
            a0, a1 = sorted((sgn * .5, sgn * .872)); g.cyl('rubber', x, .33, a0, a1, .355, n=24, axis='y')
    for sgn in (1, -1):
        g.box('lampr', 4.33, 4.356, *sorted((sgn * .46, sgn * .69)), .66, .79); g.box('lampw', -.008, .02, *sorted((sgn * .44, sgn * .61)), .56, .65); [g.box('rubber', xx, xx + .012, *sorted((sgn * .80, sgn * .874)), .34, belt - .08) for xx in (1.42, 2.50, 3.40)]; [g.box(paint, xx, xx + .16, *sorted((sgn * .86, sgn * .892)), .76, .79) for xx in (2.24, 3.14)]; g.box(paint, 1.42, 1.58, *sorted((sgn * .86, sgn * 1.02)), belt, belt + .13)
        for z in (.50,): g.box('rubber', .95, 3.4, *sorted((sgn * .862, sgn * .878)), z - .03, z + .02)
    g.box('rubber', -.02, .12, -.62, .62, .30, .44); g.box('rubber', 4.30, 4.375, -.60, .60, .27, .36); g.box('rubber', -.012, .03, -.40, .40, .50, .58)
    pl = f'plate{random.randrange(6)}'; g.q(pl, [(4.362, -.17, .55), (4.362, .17, .55), (4.362, .17, .66), (4.362, -.17, .66)], [(0, 0), (1, 0), (1, 1), (0, 1)]); g.q(pl, [(-.03, .2, .46), (-.03, -.2, .46), (-.03, -.2, .59), (-.03, .2, .59)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    ob = [o] + flush(only=name + '_parts')
    r = bpy.data.objects.new(name + '_ROOT', None); sc.collection.objects.link(r); r.location = (u, d, 0); r.rotation_euler[2] = ang
    for x in ob: x.parent = r
    return r
def flush(only=None):
    out = []
    for (g, m) in list(ACC):
        if only and g != only: continue
        V, F, U = ACC.pop((g, m)); me = bpy.data.meshes.new(f'{g}__{m}'); me.from_pydata(V, [], F); uv = me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', [c for p in U for c in p]); me.materials.append(MATS[m]); o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); out.append(o)
    return out
CARS = []
for i, k in enumerate(range(-30, 3)):
    if random.random() < .80 and k * 2.6 > -78: CARS.append(car(f'VEH_W{i:02d}', k * 2.6 + 2.35, 8.0, math.radians(-90 - 12) , f'car{random.randrange(7)}', random.random() < .35))
    if random.random() < .80 and k * 2.6 > -78: CARS.append(car(f'VEH_E{i:02d}', k * 2.6 + .2, -9.4, math.radians(90 + 12), f'car{random.randrange(7)}', random.random() < .35))
CARS.append(car('VEH_lane', 30, -3.0, math.pi, 'car2'))

# ---------- poles, cables, banner, kiosk, trees ----------
G = Side('PROP_Bolognesi', 0)
def pole(u, d, lamp=0):
    G.cyl('conc', u, d, 0, 9.2, .17, .11, 12); G.box('wood', u - .06, u + .06, d - .9, d + .9, 8.3, 8.42); G.box('tank', u - .22, u + .22, d - .3, d + .1, 6.4, 7.0)
    for k in range(3): ring(u + .02 * k, d - .2, 6.0 - .3 * k, .30)
    if lamp: tube([(u, d, 8.9), (u, d + lamp * .8, 9.8), (u, d + lamp * 2.0, 10.1)], .035, 'alu'); G.box('alu', u - .14, u + .14, *sorted((d + lamp * 1.9, d + lamp * 2.6)), 10.03, 10.14)
def tube(P, r, m, n=5):
    for a, b in zip(P, P[1:]):
        a, b = Vector(a), Vector(b); t = (b - a).normalized(); x = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized(); y = t.cross(x)
        R = [(math.cos(2 * math.pi * i / n) * x + math.sin(2 * math.pi * i / n) * y) * r for i in range(n)]
        for i in range(n): j = (i + 1) % n; G.q(m, [tuple(a + R[i]), tuple(a + R[j]), tuple(b + R[j]), tuple(b + R[i])], [(0, 0), (1, 0), (1, 1), (0, 1)])
def ring(u, d, z, r): tube([(u + random.uniform(-.02, .02), d + r * math.cos(t * math.pi / 8), z + r * math.sin(t * math.pi / 8)) for t in range(17)], .014, 'cable', 4)
def cable(a, b, sag, r=.011): tube([(a[0] + (b[0] - a[0]) * t / 14, a[1] + (b[1] - a[1]) * t / 14, a[2] + (b[2] - a[2]) * t / 14 - sag * 4 * (t / 14) * (1 - t / 14)) for t in range(15)], r, 'cable', 4)
PW = [(-83, 9.2), (-57, 9.2), (-30.5, 9.2), (3.4, 9.2), (30, 10)]
for i, (u, d) in enumerate(PW): pole(u, d, -1)
for u in (-70, -44, -16, 9): pole(u, -10.8, 1)
for (a, b) in zip(PW, PW[1:]):
    for k in range(16): z = random.uniform(5.5, 8.4); cable((a[0], a[1] + random.uniform(-.5, .3), z), (b[0], b[1] + random.uniform(-.5, .3), z + random.uniform(-.25, .25)), random.uniform(.3, 1.1), random.choice((.008, .011, .018)))
for u, d in PW[:4]:
    for k in range(5): cable((u, d, random.uniform(6, 7.4)), (u + random.uniform(-14, 14), 11.45, random.uniform(4, 9)), random.uniform(.2, .6), .008)
    for k in range(3): cable((u, d, 7.8), (u + random.uniform(8, 16), -10.8, 7.8), random.uniform(.4, .9))
for u, d in (PW[2], PW[3]): G.box('alu', u - .55, u + .55, d - .24, d - .2, 5.05, 5.08); G.face('s_banner', u - .5, u + .5, 2.55, 5.05, d - .22, True)
G.box('blue', 8.0, 10.0, 12.2, 13.6, .15, 2.3); G.q('corr', [(7.8, 12.0, 2.3), (10.2, 12.0, 2.3), (10.2, 13.8, 2.55), (7.8, 13.8, 2.55)])
def tree(u, d, h):
    tube([(u, d, 0), (u + .1, d, h * .35), (u - .05, d + .1, h * .6)], .11, 'trunk', 8)
    for k in range(420):
        a = random.uniform(0, 6.28); r = random.random() ** .5 * h * .30; z = h * .72 + random.gauss(0, h * .12); x, y = u + r * math.cos(a), d + r * math.sin(a); e = random.uniform(.14, .3); b = random.uniform(0, 6.28); c, q = math.cos(b) * e, math.sin(b) * e
        G.q('leaf', [(x - c, y - q, z), (x + c, y + q, z + e * .4), (x + c - q * .7, y + q + c * .7, z + e), (x - c - q * .7, y - q + c * .7, z + e * .6)], [(0, 0), (1, 0), (1, 1), (0, 1)])
tree(27, 13, 6.5); tree(-33.5, 13, 5.5); tree(26.5, -13, 6)
flush()

# ---------- place in repo frame ----------
root = bpy.data.objects.new('ANCHOR_Libreria_Block_887', None); sc.collection.objects.link(root)
for o in list(sc.objects):
    if o is not root and o.parent is None: o.parent = root
k = math.cos(math.radians(-12.0835)) * 111320
root.location = ((-77.0774185 + 77.0885) * k, (-12.0843402 + 12.0835) * 110540, 0); root.rotation_euler[2] = math.atan2(.8893, .4575)
tris = sum(len(p.vertices) - 2 for o in sc.objects if o.type == 'MESH' for p in o.data.polygons)
print('TRIS', tris, 'OBJECTS', sum(o.type == 'MESH' for o in sc.objects), 'ROOT', tuple(round(x, 2) for x in root.location))

# ---------- light: bright hazy Lima overcast ----------
w = bpy.data.worlds.new('panza'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']
tc = t.nodes.new('ShaderNodeTexCoord'); no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 5; no.inputs['Detail'].default_value = 7
mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 3.2); cr = t.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .36; cr.color_ramp.elements[1].position = .62
cr.color_ramp.elements[0].color = (.42, .52, .66, 1); cr.color_ramp.elements[1].color = (.90, .91, .92, 1)
t.links.new(tc.outputs['Generated'], mp.inputs[0]); t.links.new(mp.outputs[0], no.inputs[0]); t.links.new(no.outputs[0], cr.inputs[0]); t.links.new(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.25
s = bpy.data.lights.new('sun', 'SUN'); s.energy = 2.6; s.angle = math.radians(9); s.color = (1, .95, .86); so = bpy.data.objects.new('sun', s); sc.collection.objects.link(so); so.parent = root; so.rotation_euler = (math.radians(38), math.radians(20), 0)

# ---------- cameras matched to the Street View positions ----------
CAM = {'w3': ((-21.0, 0, 2.5), 90), 'w2': ((0, 0, 2.5), 90), 'n1': ((-30.8, 0, 2.5), 0), 'eye': ((-20.5, 9.3, 1.65), 26)}
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5
pr = bpy.context.preferences.addons['cycles'].preferences
for dt in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = dt; pr.get_devices(); [setattr(d, 'use', d.type == dt) for d in pr.devices]; sc.cycles.device = 'GPU'; print('device', dt); break
    except Exception as e: print(dt, e)
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .35
for n, (p, h) in CAM.items():
    c = bpy.data.cameras.new('CAM_' + n); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(90 if n != 'eye' else 62); o = bpy.data.objects.new('CAM_' + n, c); sc.collection.objects.link(o); o.parent = root
    o.location = p; o.rotation_euler = (math.radians(94), 0, math.radians(h - 90))
bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/blender/libreria_block_v003.blend')
if 'glb' in VIEWS:
    VIEWS.remove('glb')
    for tag in ('BLD_', 'PROP_'):
        bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
        for o in sc.objects:
            if o.type == 'MESH' and o.name.startswith(tag): o.select_set(True)
        f = f"{ROOT}/blender/cs_{'libreria_block_buildings' if tag == 'BLD_' else 'libreria_block_props'}_v003.glb"
        bpy.ops.export_scene.gltf(filepath=f, use_selection=True, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=85, export_cameras=False, export_lights=False)
        print('GLB', f, sum(len(p.vertices) - 2 for o in bpy.context.selected_objects if o.type == 'MESH' for p in o.data.polygons), 'tris')
for n in VIEWS:
    if n: sc.camera = bpy.data.objects['CAM_' + n]; sc.render.filepath = f'{ROOT}/renders/libreria_v003_{n}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', n)
