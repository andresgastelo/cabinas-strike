# Shopping Center San Miguel + Maestro store. blender -b --factory-startup --python build_shopping_maestro.py -- ROOT samples view,view
import bpy, sys, os, math, random, json
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; ROOT, SAMPLES, VIEWS = A[0], int(A[1]), A[2].split(',')
OUT = ROOT + '/anchors/shopping_maestro/'; TX = OUT + 'tex/'; random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
AT = json.load(open(TX + 'atlas.json'))
MATS, TILE = {}, {}
def mat(n, col=(.5,.5,.5), rough=.85, metal=0, tex=None, nrm=None, tile=1.0, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(TX + tex, check_existing=True); t.links.new(i.outputs[0], b.inputs['Base Color'])
        if emit: t.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    if nrm:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(TX + nrm); i.image.colorspace_settings.name = 'Non-Color'
        k = t.nodes.new('ShaderNodeNormalMap'); k.inputs[0].default_value = .35; t.links.new(i.outputs[0], k.inputs[1]); t.links.new(k.outputs[0], b.inputs['Normal'])
    MATS[n] = m; TILE[n] = tile
for n in ('cream','grey','orange','base','red'): mat(n, tex=n + '.jpg', tile=5)
mat('roof', tex='roof.jpg', tile=8); mat('corr', tex='corr.jpg', nrm='corr_n.jpg', tile=2.4, rough=.55, metal=.25)
mat('paving', tex='paving.jpg', tile=2.4); mat('shop', tex='shop.jpg', rough=.6, emit=.28); mat('signs', tex='signs.jpg', rough=.16, emit=.02)
mat('glass', (.03,.042,.05), .06); mat('dark', (.018,.017,.016), .9); mat('alu', (.45,.47,.48), .4, .7); mat('iron', (.04,.035,.03), .55, .35)
mat('yellow', (.62,.40,.03), .6); mat('white', (.60,.59,.55), .7); mat('green', (.03,.19,.10), .8); mat('beige', (.45,.36,.22), .85)
mat('lamp', (.85,.85,.8), .25); mat('leaf', (.035,.10,.025), .9); mat('cable', (.012,.012,.013), .6)

ACC = {}
class Side:
    """P0->P1 is an edge of a counter-clockwise polygon: u along it, d into the building, z up."""
    def __init__(s, g, P0, P1):
        s.g = g; s.p = Vector((P0[0], P0[1])); v = Vector((P1[0], P1[1])) - s.p; s.L = v.length; s.u = v / s.L; s.n = Vector((-s.u.y, s.u.x))
    def T(s, q): u, d, z = q; p = s.p + s.u * u + s.n * d; return (p.x, p.y, z)
    def G(s, g): o = Side.__new__(Side); o.__dict__.update(s.__dict__); o.g = g; return o
    def q(s, m, pts, uv=None, world=False):
        V, F, U = ACC.setdefault((s.g, m), ([], [], []))
        W = list(pts) if world else [s.T(p) for p in pts]
        if uv is None:
            a, b, c = Vector(pts[0]), Vector(pts[1]), Vector(pts[2]); n = (b - a).cross(c - b); k = max(range(3), key=lambda i: abs(n[i])); t = TILE[m]
            uv = [((p[1] if k == 0 else p[0]) / t, (p[1] if k == 2 else p[2]) / t) for p in pts]
        i = len(V); V += W; F.append(tuple(range(i, i + len(W)))); U += uv
    def face(s, m, u0, u1, z0, z1, d, uv=None): s.q(m, [(u0,d,z0),(u1,d,z0),(u1,d,z1),(u0,d,z1)], uv)
    def sign(s, name, u0, u1, z0, z1, d, d1=None):
        x0, y0, x1, y1 = AT[name]; a, b, c, e = x0/2048, 1 - y1/2048, x1/2048, 1 - y0/2048; d1 = d if d1 is None else d1
        s.q('signs', [(u0,d,z0),(u1,d,z0),(u1,d1,z1),(u0,d1,z1)], [(a,b),(c,b),(c,e),(a,e)])
    def box(s, m, u0, u1, d0, d1, z0, z1, skip=''):
        if 'f' not in skip: s.q(m, [(u0,d0,z0),(u1,d0,z0),(u1,d0,z1),(u0,d0,z1)])
        if 'k' not in skip: s.q(m, [(u1,d1,z0),(u0,d1,z0),(u0,d1,z1),(u1,d1,z1)])
        s.q(m, [(u0,d1,z0),(u0,d0,z0),(u0,d0,z1),(u0,d1,z1)]); s.q(m, [(u1,d0,z0),(u1,d1,z0),(u1,d1,z1),(u1,d0,z1)])
        s.q(m, [(u0,d0,z1),(u1,d0,z1),(u1,d1,z1),(u0,d1,z1)]); s.q(m, [(u0,d1,z0),(u1,d1,z0),(u1,d0,z0),(u0,d0,z0)])
    def wall(s, m, u0, u1, z0, z1, holes=(), d=0, rev=.22, rm=None, top=True):
        us = sorted({u0,u1,*[h[0] for h in holes],*[h[1] for h in holes]}); zs = sorted({z0,z1,*[h[2] for h in holes],*[h[3] for h in holes]})
        for a, b in zip(us, us[1:]):
            for c, e in zip(zs, zs[1:]):
                if not any(h[0] <= a+1e-6 and b <= h[1]+1e-6 and h[2] <= c+1e-6 and e <= h[3]+1e-6 for h in holes): s.face(m, a, b, c, e, d)
        r = rm or m
        for a, b, c, e in holes:
            if not (z0 > 0 and c <= z0+1e-6): s.q(r, [(a,d,c),(b,d,c),(b,d+rev,c),(a,d+rev,c)])
            if top or e < z1-1e-6: s.q(r, [(a,d+rev,e),(b,d+rev,e),(b,d,e),(a,d,e)])
            s.q(r, [(a,d,c),(a,d+rev,c),(a,d+rev,e),(a,d,e)]); s.q(r, [(b,d+rev,c),(b,d,c),(b,d,e),(b,d+rev,e)])
    def tube(s, m, P, r, n=6):
        P = [Vector(s.T(p)) for p in P]
        for a, b in zip(P, P[1:]):
            t = (b - a).normalized(); x = t.cross(Vector((0,0,1)) if abs(t.z) < .9 else Vector((1,0,0))).normalized(); y = t.cross(x)
            R = [(math.cos(2*math.pi*i/n)*x + math.sin(2*math.pi*i/n)*y) * r for i in range(n)]
            for i in range(n):
                j = (i+1) % n; s.q(m, [tuple(a+R[i]), tuple(a+R[j]), tuple(b+R[j]), tuple(b+R[i])], [(0,0),(1,0),(1,1),(0,1)], world=True)
    def cyl(s, m, u, d, z0, z1, r0, r1=None, n=14):
        r1 = r0 if r1 is None else r1; P = lambda a, r, h: (u + math.cos(a)*r, d + math.sin(a)*r, h)
        for i in range(n):
            a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n; s.q(m, [P(a,r0,z0),P(b,r0,z0),P(b,r1,z1),P(a,r1,z1)], [(i/n,0),((i+1)/n,0),((i+1)/n,1),(i/n,1)])
        s.q(m, [P(2*math.pi*i/n, r1, z1) for i in range(n)]); s.q(m, [P(-2*math.pi*i/n, r0, z0) for i in range(n)])

def offset(poly, dist):
    lines = []
    for i, p in enumerate(poly):
        a, b = Vector(p), Vector(poly[(i+1) % len(poly)]); u = (b - a).normalized(); n = Vector((-u.y, u.x)); lines.append((a + n * dist[i], u))
    out = []
    for i in range(len(poly)):
        (p, u), (q, v) = lines[i-1], lines[i]; t = ((q.x-p.x)*v.y - (q.y-p.y)*v.x) / (u.x*v.y - u.y*v.x); out.append(tuple(p + u * t))
    return out

def ac(s, u, z, d):   # split-unit condenser on brackets, hanging in front of the wall plane d
    s.box('white', u, u+.8, d-.3, d, z, z+.55); c = [(u+.28 + .2*math.cos(a*math.pi/6), d-.305, z+.27 + .2*math.sin(a*math.pi/6)) for a in range(12)]; s.q('dark', c)
    for k in range(4): s.box('alu', u+.08, u+.48, d-.315, d-.308, z+.13+.09*k, z+.145+.09*k)
    s.box('iron', u+.1, u+.13, d-.3, d, z-.04, z); s.box('iron', u+.66, u+.69, d-.3, d, z-.04, z); s.tube('cable', [(u+.8, d-.1, z+.1), (u+.95, d-.02, z-.25), (u+.95, d-.02, z-.6)], .015, 4)
def louvres(s, a, b, c, e, d, step=.2, m='alu'):
    z = c
    while z < e - .08: s.q(m, [(a,d,z),(b,d,z),(b,d+.14,z+.1),(a,d+.14,z+.1)]); s.q('iron', [(a,d+.14,z+.1),(b,d+.14,z+.1),(b,d,z),(a,d,z)]); z += step
def frame(s, a, b, c, e, d, n=2, m='alu'):
    for i in range(n+1): x = a + (b-a)*i/n; s.box(m, x-.03, x+.03, d-.04, d+.03, c, e)
    s.box(m, a, b, d-.04, d+.03, c, c+.05); s.box(m, a, b, d-.04, d+.03, e-.05, e)
def door(s, a, z1, w, d=.12, m='iron'):
    s.face(m, a, a+w, 0, z1, d); frame(s, a, a+w, 0, z1, d, 1, 'alu'); s.box('alu', a+w-.2, a+w-.15, d-.08, d-.04, 1.0, 1.15)
    for z in (.5, 1.5): s.box(m, a+.12, a+w-.12, d-.02, d, z, z+.5)
def barred(s, a, b, c, e, d=.0):
    s.face('glass', a, b, c, e, d+.16); frame(s, a, b, c, e, d+.14, 2)
    x = a + .08
    while x < b: s.box('iron', x-.009, x+.009, d-.05, d-.032, c-.03, e+.03); x += .16
    for z in (c, (c+e)/2, e): s.box('iron', a-.03, b+.03, d-.055, d-.028, z-.012, z+.012)
    s.box('grey', a-.06, b+.06, d-.08, d+.05, c-.08, c-.02)

# =============== SHOPPING CENTER ===============
SP = [(696.1,954.7),(691.3,893.4),(745.6,889.2),(747.5,949.9)]   # CCW: NW SW SE NE
q = offset(SP, [.06, .1, .1, .1])
W = Side('BLD_shop', q[0], q[1]); S_ = Side('BLD_shop', q[1], q[2]); E = Side('BLD_shop', q[2], q[3]); N = Side('BLD_shop', q[3], q[0])
L = W.L; NB = 12; bw = L / NB; P = W.G('PROP_shop')
W.q('paving', [(0,0,.01),(L,0,.01),(L,1.6,.01),(0,1.6,.01)])
W.face('cream', 0, L, 6.0, 6.85, 1.15); W.box('grey', 0, L, 1.05, 1.45, 6.85, 6.95); W.face('cream', L, 0, 6.15, 6.85, 1.4)
W.box('grey', 0, L, .05, 1.6, 3.1, 3.3); W.box('grey', 0, L, .08, 1.2, 5.82, 6.02)
W.face('cream', 0, L, 3.3, 6.0, 1.2)
names = list(range(12)); random.shuffle(names); names = names + random.sample(range(12), 12)
posters = [f'p{i}' for i in range(12)]; bag = []
for i in range(NB):
    u0 = i*bw; u1 = u0+bw
    # --- upper glazed shop box ---
    a, b = u0+.27, u1-.27; W.box('dark', a, b, .12, 1.2, 3.35, 5.8, skip='f')
    for k in range(3):
        x = a + (b-a)*k/3; y = a + (b-a)*(k+1)/3
        if not bag: bag = random.sample(posters, 12)
        if random.random() < .66: W.sign(bag.pop(), x+.03, y-.03, 3.42, 5.73, .1)
        else: W.face('glass', x, y, 3.35, 5.8, .1)
    W.box('white', a+.1, b-.1, .085, .095, 5.5, 5.56) if i % 4 == 1 else None
    frame(W, a, b, 3.33, 5.82, .08, 3, 'iron' if i % 3 else 'alu'); W.box('alu', a, b, .05, .09, 3.75, 3.78)
    # --- ground floor: two small shops ---
    mid = u0 + bw*random.uniform(.44, .56)
    for a_, b_ in ((u0, u0+.22), (mid-.08, mid+.08), (u1-.22, u1)): W.box('cream', a_, b_, 1.55, 1.75, 0, 3.1)
    for j, (x0, x1) in enumerate(((u0+.22, mid-.08), (mid+.08, u1-.22))):
        k = random.randrange(8); cu, cv = (k % 4)/4, .5 - (k//4)*.5; fr = (x1-x0)/3.0*.25
        def inner(pts, uvw=fr): W.q('shop', pts, [(cu, cv), (cu+uvw, cv), (cu+uvw, cv+.5), (cu, cv+.5)])
        inner([(x0,3.0,.05),(x1,3.0,.05),(x1,3.0,2.65),(x0,3.0,2.65)])
        inner([(x0,1.66,.05),(x0,3.0,.05),(x0,3.0,2.65),(x0,1.66,2.65)], .11); inner([(x1,3.0,.05),(x1,1.66,.05),(x1,1.66,2.65),(x1,3.0,2.65)], .11)
        W.q('paving', [(x0,1.6,.05),(x1,1.6,.05),(x1,3.0,.05),(x0,3.0,.05)]); W.q('white', [(x0,3.0,2.65),(x1,3.0,2.65),(x1,1.6,2.65),(x0,1.6,2.65)])
        W.box('lamp', x0+.3, x1-.3, 2.3, 2.4, 2.6, 2.64)
        cw = (x1-x0)*random.uniform(.4, .55); W.box('white', x0+.08, x0+.08+cw, 1.95, 2.4, .05, .9)
        inner([(x0+.1,1.94,.15),(x0+cw,1.94,.15),(x0+cw,1.94,.85),(x0+.1,1.94,.85)], .1); W.box('glass', x0+.08, x0+.08+cw, 1.95, 2.4, .9, .94)
        frame(W, x0, x1, .02, 2.65, 1.63, 1, 'alu'); W.box('alu', x0+cw+.16, x0+cw+.21, 1.6, 1.66, .02, 2.65); W.box('alu', x0, x1, 1.6, 1.66, 2.15, 2.2)
        for t in range(random.randrange(2, 5)):    # hanging cables / cases by the door
            x = x1 - .15 - t*.17; W.box(random.choice(('yellow','red','green','white','dark')), x, x+.11, 1.55, 1.58, 1.1+random.random()*.3, 1.9)
        name = f's{names[(i*2+j) % 24]}'; kind = random.random()
        W.box('grey', x0-.08, x1+.08, 1.5, 1.62, 2.66, 3.12)
        if kind < .72:     # sagging canvas awning with valance
            m = random.choice(('base','grey','grey','green','beige','beige','white','red')); dp = random.uniform(-.8, -.1); zf = random.uniform(2.3, 2.55); n = 8
            pr = [(x0-.1 + (x1-x0+.2)*t/n, zf - .05*math.sin(math.pi*t/n) + random.uniform(-.015,.015)) for t in range(n+1)]
            for (xa, za), (xb, zb) in zip(pr, pr[1:]):
                W.q(m, [(xa,dp,za),(xb,dp,zb),(xb,1.5,3.04),(xa,1.5,3.04)]); W.q(m, [(xa,1.5,3.03),(xb,1.5,3.03),(xb,dp,zb-.01),(xa,dp,za-.01)])
                W.q(m, [(xa,dp,za-.3),(xb,dp,zb-.3),(xb,dp,zb),(xa,dp,za)]); W.q(m, [(xb,dp+.01,zb-.3),(xa,dp+.01,za-.3),(xa,dp+.01,za),(xb,dp+.01,zb)])
            if random.random() < .7: W.sign(name, x0+.1, x1-.1, zf-.32, zf-.04, dp-.012)
            for x in (x0-.08, x1+.08): W.tube('iron', [(x, 1.55, 2.3), (x, dp+.03, zf-.02)], .012, 4)
        else:             # flat light-box fascia
            W.box('iron', x0-.05, x1+.05, 1.18, 1.5, 2.66, 3.1); W.sign(name, x0, x1, 2.69, 3.07, 1.17)
    if random.random() < .65: ac(W, u0 + random.uniform(.5, bw-1.4), 2.65, 1.05)
for i in range(NB+1):   # orange round piers on flared white bases, as in the photo
    u = min(max(i*bw, .25), L-.25)
    W.cyl('white', u, .75, 0, .25, .34, .32); W.cyl('white', u, .75, .25, 1.15, .32, .16); W.cyl('orange', u, .75, 1.15, 3.1, .15); W.cyl('orange', u, .2, 3.3, 5.85, .11)
    if i % 2 == 0: W.tube('iron', [(u, 1.15, 6.6), (u, .5, 7.05), (u, .0, 7.0)], .03); W.box('iron', u-.18, u+.18, -.14, .1, 6.92, 7.02); W.box('lamp', u-.14, u+.14, -.11, .07, 6.9, 6.92)
for i in range(1, NB, 2):     # ring planters with twin-arm lamp posts and tinsel garland
    u = i*bw + bw*.5
    P.cyl('grey', u, .42, 0, .14, .38); P.cyl('white', u, .42, .14, .5, .1, .06); P.cyl('alu', u, .42, .5, 3.0, .045)
    for k in (-1, 1): P.tube('alu', [(u, .42, 2.85), (u+k*.35, .2, 3.07), (u+k*.75, -.15, 3.05)], .025); P.box('lamp', u+k*.75-.13, u+k*.75+.13, -.25, -.05, 2.98, 3.06)
    P.tube('leaf', [(u, .4, .5+t*.25) for t in range(9)], .08, 5)
    u2 = u + 2*bw
    if u2 < L: P.tube('leaf', [(u + (u2-u)*t/20, .4, 2.55 - 1.1*(t/20)*(1-t/20)) for t in range(21)], .035, 4)
for k in range(7):            # cable bundle above the front
    a = random.uniform(2, L-2); W.tube('cable', [(a + t*1.6, .6 - .5*math.sin(math.pi*t/8), 7.6 - k*.1 - .5*(t/8)*(1-t/8)*2) for t in range(9) if a + t*1.6 < L], .012, 3) if a < L-6 else None
for k in range(9): u = random.uniform(1, L-2); W.tube('cable', [(u, 1.13, 6.8), (u+.05, 1.13, 6.0)], .02, 4)
# --- other three sides ---
for s, name in ((S_, 'S'), (E, 'E'), (N, 'N')):
    ln = s.L; n = int(ln // 6.2); step = ln/n; holes = []
    for i in range(n):
        u = i*step + 1.2
        holes.append((u, u+2.0, 3.9, 5.2))
        if i % 3 == 1: holes.append((u+.4, u+1.5, 0, 2.3))
        else: holes.append((u+.5, u+1.7, 1.4, 2.4))
    s.wall('cream', 0, ln, .7, 6.85, [(a,b,max(c,.7),e) for a,b,c,e in holes]); s.wall('base', 0, ln, 0, .7, [(a,b,0,.7) for a,b,c,e in holes if c == 0], top=False)
    for a, b, c, e in holes:
        if c == 0: door(s, a, e, b-a); s.box('grey', a-.15, b+.15, -.09, .2, e, e+.1)
        else: barred(s, a, b, c, e)
    s.box('grey', 0, ln, -.06, .18, 6.85, 6.95); s.face('cream', ln, 0, 6.15, 6.85, .25); s.box('grey', 0, ln, -.04, .02, 3.05, 3.18)
    for i in range(n):
        u = i*step + .35; s.tube('grey', [(u, -.06, .15), (u, -.06, 6.8)], .045)
        if random.random() < .7: ac(s, u+3.6, random.uniform(2.6, 3.0), 0)
        s.box('iron', u+4.8, u+5.3, -.05, 0, 1.2, 1.9)
        for k in range(3): s.box('dark', u+4.82, u+5.28, -.06, -.05, 1.3+k*.18, 1.36+k*.18)
N.sign('center', N.L*.5-6, N.L*.5+6, 5.45, 6.45, -.07); E.sign('carga', 3, 5, 2.6, 3.0, -.02)
W.q('roof', [(*q[0], 6.15), (*q[1], 6.15), (*q[2], 6.15), (*q[3], 6.15)], [(0,0),(7,0),(7,6),(0,6)], world=True)
for k in range(14):           # roof plant
    u = random.uniform(3, L-4); d = random.uniform(2.5, 9)
    W.box(random.choice(('alu','grey','white')), u, u+random.uniform(.8,2), d, d+random.uniform(.8,1.5), 6.15, 6.15+random.uniform(.4,1.0))
    if k % 3 == 0: W.cyl('grey', u+2.5, d, 6.15, 7.4, .55); W.cyl('grey', u+2.5, d, 7.4, 7.65, .55, .15)
# plain cream block set back on top
u0, u1, d0, d1, top = 22.0, 46.0, 11.0, 34.0, 12.6
for a, b, c, e in ((u0,u1,d0,d0+.3),(u0,u1,d1-.3,d1),(u0,u0+.3,d0,d1),(u1-.3,u1,d0,d1)): W.box('cream', a, b, c, e, 6.15, top); W.box('grey', a-.08, b+.08, c-.08, e+.08, top, top+.12)
W.q('roof', [(u0,d0,top-.4),(u1,d0,top-.4),(u1,d1,top-.4),(u0,d1,top-.4)])
for k in range(1, 4): x = u0 + (u1-u0)*k/4; W.box('grey', x-.02, x+.02, d0-.015, d0, 6.15, top)
W.box('grey', u0, u1, d0-.02, d0, 9.3, 9.36); W.box('iron', u0+1, u0+2.2, d0-.06, d0, 7.3, 8.1); W.tube('grey', [(u1-.6, d0-.08, 6.2), (u1-.6, d0-.08, top)], .07)
for k in range(4): x = random.uniform(u0+1, u1-1); W.tube('iron', [(x, d0+1, top), (x, d0+1, top+random.uniform(.8,2.2))], .025, 4)

# =============== MAESTRO ===============
MP = [(902.3,714.6),(951.5,834.2),(914.9,848.7),(903.4,827.9),(856.6,720.0)]  # CCW: A E D C B
q = offset(MP, [.1, .1, .1, .75, 2.2]); Am, Em, Dm, Cm, Bm = q
E = Side('BLD_maestro', Am, Em); N1 = Side('BLD_maestro', Em, Dm); N2 = Side('BLD_maestro', Dm, Cm); W = Side('BLD_maestro', Cm, Bm); S_ = Side('BLD_maestro', Bm, Am)
H, HR, RED = 10.0, 11.2, 10.0; L = W.L; split = L - RED; P = W.G('PROP_maestro')
def coping(s, a, b, h, m='grey'): s.box(m, a, b, -.05, .3, h, h+.12); s.face('corr', b, a, 9.0, h, .28)
def lamps(s, us, h):
    for u in us: s.tube('iron', [(u, .0, h-.5), (u, -.35, h+.05), (u, -.62, h-.02)], .025); s.box('iron', u-.16, u+.16, -.72, -.5, h-.1, h-.01); s.box('lamp', u-.12, u+.12, -.7, -.52, h-.12, h-.1)
# west long wall: grouped high windows (uneven, as photographed)
G = [(2,2,2.6),(9,3,2.5),(19,2,2.6),(30,3,2.5),(43,2,2.5),(52,3,2.2),(66,2,2.3),(75,3,2.2),(88,2,2.3),(97,2,1.6),(103,2,1.5)]
holes = []
for u, n, w in G:
    for i in range(n): a = u + i*(w+.22); holes.append((a, a+w, 4.5, 8.1))
ex = 22.0
W.wall('corr', 0, split, 2.2, H, [h for h in holes if h[1] < split], rm='iron', rev=.46); W.wall('base', 0, split, 0, 2.2, [(ex, ex+1.5, 0, 2.2)])
W.wall('red', split, L, 0, HR, [h for h in holes if h[0] >= split], rm='iron', rev=.46)
for a, b, c, e in holes:
    W.face('dark', a-.05, b+.05, c, e, .45); louvres(W, a, b, c+1.7, e, .03, .17, 'beige'); W.box('alu', a, b, .25, .3, c+.75, c+.83); W.box('alu', (a+b)/2-.04, (a+b)/2+.04, .25, .3, c, c+1.7); frame(W, a, b, c, e, .06, 2, 'iron'); W.box('iron', a, b, .02, .09, c+1.65, c+1.73)
    W.tube('iron', [(a, .3, c+.1), (b, .3, c+1.05)], .03, 4); W.tube('iron', [(b, .3, c+.1), (a, .3, c+1.05)], .025, 4); W.box('grey', a-.08, b+.08, -.06, .12, c-.09, c)
u = .1
while u < split: W.box('grey' if int(u) % 3 == 0 else 'corr', u, u+.06, -.03, 0, 2.2, H); u += 5.9
W.box('grey', 0, split, -.07, .02, 2.2, 2.29); W.box('grey', 0, split, -.04, .0, 8.45, 8.5)
coping(W, 0, split, H); W.box('red', split, L, -.05, .35, HR, HR+.15); W.face('red', L, split, 9.0, HR, .32); W.box('red', split, split+.35, 0, 3.0, 9.0, HR)
lamps(W, [x for x in (8, 24, 40, 56, 66, 74, 81, 88, 94, 100) if x < split], H-.15)
for u in (9.5, 27, 48.5, 72, 95): W.tube('grey', [(u, -.1, .12), (u, -.1, H)], .06); W.box('iron', u-.1, u+.1, -.17, 0, 1.0, 1.06); W.box('iron', u-.1, u+.1, -.17, 0, 5.5, 5.56)
door(W, ex, 2.2, 1.5, .18); W.box('grey', ex-.2, ex+1.7, -.35, .05, 2.45, 2.55); W.sign('salida', ex+.25, ex+1.25, 2.65, 3.05, -.05)
for x in (ex+2.2, ex+2.9): W.box('yellow', x, x+.45, -.04, 0, 1.45, 2.05)
for a, b in ((ex-5, ex-.4), (ex+1.9, ex+4.5), (ex+5.3, ex+9)):      # yellow ramp railings
    for z in (.55, 1.0): P.tube('yellow', [(a, -.5, z), (b, -.5, z)], .035)
    x = a
    while x <= b+.01: P.tube('yellow', [(x, -.5, 0), (x, -.5, 1.0)], .035); x += (b-a)/3
for u in range(0, 3):          # faded scribbles on the base
    x = 30 + u*23; W.tube('grey', [(x + t*.22, -.012, 1.1 + .28*math.sin(t*2.1) + random.uniform(-.15,.15)) for t in range(14)], .012, 3)
for u in (6, 37, 62, 85): W.box('iron', u, u+.7, -.1, 0, .9, 1.7); W.tube('cable', [(u+.35, -.04, 1.7), (u+.35, -.04, 4.4), (u+9, -.04, 4.6)], .02, 4)
for u in range(46, 100, 4): P.cyl('yellow', u, -.45, 0, .75, .07, n=8)
u = 15.0      # street lamp with curved arm on the sidewalk
P.cyl('grey', u, -.45, 0, 8.5, .13, .09); P.tube('grey', [(u, -.45, 8.4), (u+.6, -.6, 10.6), (u+1.6, -.75, 11.5), (u+2.6, -.85, 11.6)], .06); P.box('iron', u+2.5, u+3.1, -1.0, -.75, 11.5, 11.68)
W.sign('maestro', split+1.2, L-1.0, 6.4, 8.5, -.08); W.box('yellow', split+1.1, L-.9, -.06, 0, 6.3, 8.6)
# south end: entrance and sign (guessed layout)
ln = S_.L; c = ln/2; PS = S_.G('PROP_maestro')
dh = (c-4, c+4, 0, 3.2); win = [(c-15, c-6, .6, 3.0), (c+6, c+15, .6, 3.0)]
S_.wall('red', 0, ln, 0, HR, [dh, *win], rm='alu', rev=.52); S_.box('red', 0, ln, -.05, .35, HR, HR+.15); S_.face('red', ln, 0, 9.0, HR, .32)
S_.face('shop', c-4, c+4, 0, 3.2, 2.6, [(0,.5),(.75,.5),(.75,1),(0,1)])
for x, k in ((c-4, 0), (c+4, 1)): S_.q('dark', [(x,.3,0),(x,2.6,0),(x,2.6,3.2),(x,.3,3.2)] if k == 0 else [(x,2.6,0),(x,.3,0),(x,.3,3.2),(x,2.6,3.2)])
S_.q('paving', [(c-4,0,.01),(c+4,0,.01),(c+4,2.6,.01),(c-4,2.6,.01)]); S_.q('white', [(c-4,2.6,3.2),(c+4,2.6,3.2),(c+4,.3,3.2),(c-4,.3,3.2)])
frame(S_, c-4, c+4, .01, 3.2, .28, 6); S_.box('alu', c-4, c+4, .24, .3, 2.45, 2.52)
for i, (a, b, cc, e) in enumerate(win):
    S_.face('shop', a, b, cc, e, .5, [(.25*i,0),(.25*i+.75,0),(.25*i+.75,.5),(.25*i,.5)]); frame(S_, a, b, cc, e, .12, 6)
    S_.box('base', a-.2, b+.2, -.08, .1, cc-.12, cc)
S_.wall('base', 0, c-15.2, 0, 1.0, d=-.03); S_.wall('base', c+15.2, ln, 0, 1.0, d=-.03)
S_.box('grey', c-7, c+7, -1.6, 0, 3.55, 4.05); S_.box('yellow', c-7, c+7, -1.62, -1.6, 3.55, 3.65); S_.sign('entrada', c-2.2, c+2.2, 3.68, 4.03, -1.63)
for x in (c-6.6, c+6.6): PS.cyl('yellow', x, -1.45, 0, 3.55, .11)
S_.box('yellow', c-9, c+9, -.1, 0, 5.2, 9.6); S_.sign('maestro', c-8.6, c+8.6, 5.3, 9.5, -.11)
S_.sign('dept', c-11, c+11, 4.3, 5.0, -.06)
for k in range(-6, 7): PS.cyl('yellow', c + k*1.15, -1.9, 0, .85, .08, n=10) if abs(k) > 1 else None
for x in (c-19, c+19): PS.box('grey', x-1.2, x+1.2, -1.3, -.4, 0, .5); [PS.cyl('leaf', x-.8+k*.4, -.85, .5, 1.1+random.random()*.4, .28, .05, 7) for k in range(5)]
for z in (.5, .95): PS.tube('alu', [(c+9, -1.2, z), (c+14, -1.2, z)], .035)
for x in (c+9, c+11.5, c+14): PS.tube('alu', [(x, -1.2, 0), (x, -1.2, .95)], .035)
lamps(S_, [3, c-12, c+12, ln-3], 8.4)
for u in (1.0, ln-1.0): S_.tube('grey', [(u, -.1, .1), (u, -.1, HR)], .07)
# east and north walls
for s, ek in ((E, 'E'), (N1, 'N'), (N2, 'N')):
    ln = s.L; hs = []; u = 3.0
    while u + 5.2 < ln: hs += [(u, u+2.3, 4.9, 7.5), (u+2.55, u+4.85, 4.9, 7.5)]; u += 13.0 if ek == 'E' else 9.0
    doors = [(ln*.35, ln*.35+4.5, 0, 4.2), (ln*.62, ln*.62+4.5, 0, 4.2)] if ek == 'E' else [(ln*.6, ln*.6+1.2, 0, 2.2)]
    s.wall('corr', 0, ln, 2.2, H, hs + [(a,b,2.2,e) for a,b,c2,e in doors if e > 2.2], rm='iron', rev=.41); s.wall('base', 0, ln, 0, 2.2, [(a,b,0,min(e,2.2)) for a,b,c2,e in doors], top=(ek != 'E'))
    for a, b, cc, e in hs: s.face('dark', a, b, cc, e, .4); louvres(s, a, b, cc, e, .03, .24); frame(s, a, b, cc, e, .05, 2, 'iron')
    for a, b, cc, e in doors:
        if e > 3:      # roll-up loading shutter
            z = 0
            while z < e - .01: s.q('alu', [(a,.15,z),(b,.15,z),(b,.2,z+.11),(a,.2,z+.11)]); s.q('alu', [(a,.2,z+.11),(b,.2,z+.11),(b,.15,z+.14),(a,.15,z+.14)]); z += .14
            s.box('grey', a-.15, b+.15, -.09, .1, e, e+.3); s.sign('carga', (a+b)/2-1, (a+b)/2+1, e+.45, e+1.05, -.04)
            for x in (a-.25, b+.15): s.box('yellow', x, x+.1, -.09, .02, 0, 1.4)
        else: door(s, a, e, b-a, .18)
    u = .15
    while u < ln: s.box('grey', u, u+.06, -.04, 0, 2.2, H); u += 7.4
    s.box('grey', 0, ln, -.06, .02, 2.2, 2.29); coping(s, 0, ln, H)
    for k in range(int(ln//24)+1): x = 8 + k*24; s.tube('grey', [(x, -.07, .1), (x, -.07, H)], .06) if x < ln else None
    lamps(s, [x for x in range(9, int(ln)-2, 18)], H-.2)
# low-pitch roof behind the parapet
mid = lambda a, b, t=.5: (Vector(a)*(1-t) + Vector(b)*t)
R0 = mid(mid(Am, Bm), mid(Cm, Em), .08); R1 = mid(mid(Am, Bm), mid(Cm, Em), .92); z0, z1 = 9.2, 10.55
def V(p, z): return (p[0], p[1], z)
for tri in ((Bm,Am,R0),(Cm,Bm,R0),(Cm,R0,R1),(Am,Em,R1),(Am,R1,R0),(Em,Dm,R1),(Dm,Cm,R1)):
    P3 = [V(tri[0], z1 if tri[0] in (R0,R1) else z0), V(tri[1], z1 if tri[1] in (R0,R1) else z0), V(tri[2], z1 if tri[2] in (R0,R1) else z0)]
    a, b, cc = map(Vector, P3)
    if (b-a).cross(cc-a).z < 0: P3.reverse()
    E.q('roof', P3, [(p[0]/8, p[1]/8) for p in P3], world=True)
for k in range(8):
    p = mid(R0, R1, .08 + k*.12); E.cyl('alu', 0, 0, 0, 0, 0) if False else None
    o = Side('BLD_maestro', (p.x, p.y), (p.x+1, p.y)); o.cyl('alu', 0, 0, 10.4, 11.0, .35, .35, 10); o.cyl('grey', 0, 0, 11.0, 11.2, .5, .1, 10)

# =============== objects, export, checks, render ===============
for (g, m), (Vs, F, U) in ACC.items():
    me = bpy.data.meshes.new(f'{g}__{m}'); me.from_pydata(Vs, [], F); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c for p in U for c in p]); me.materials.append(MATS[m])
    sc.collection.objects.link(bpy.data.objects.new(me.name, me))
# ---- footprint / road checks ----
def segd(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]; t = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dy) / (dx*dx+dy*dy or 1))); return math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)
def inside(p, P_):
    c = False
    for i in range(len(P_)):
        a, b = P_[i], P_[i-1]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1]) + a[0]: c = not c
    return c
def outby(p): return min(0 if inside(p, P_) else min(segd(p, P_[i-1], P_[i]) for i in range(len(P_))) for P_ in (SP, MP))
R = json.load(open(ROOT + '/refs/roads_only.json')); R = R if isinstance(R, list) else R.get('roads', R); R = list(R.values()) if isinstance(R, dict) else R
segs = [(r['pts'][i], r['pts'][i+1], r['w']) for r in R for i in range(len(r['pts'])-1) if min(math.hypot(r['pts'][i][0]-x, r['pts'][i][1]-y) for x, y in ((720,920),(905,780))) < 160]
low = 0; high = 0; clear = 99
for (g, m), (Vs, F, U) in ACC.items():
    for v in set(Vs):
        o = outby(v)
        if v[2] < 2.2: low = max(low, o)
        else: high = max(high, o)
        if g.startswith('PROP') or v[2] < 2.2: clear = min(clear, min(segd(v, a, b) - w/2 for a, b, w in segs))
bad = {}
for (g, m), (Vs, F, U) in ACC.items():
    for v in set(Vs):
        gap = min(segd(v, a, b) - w/2 for a, b, w in segs); o = outby(v)
        if (gap < 1 and (g.startswith('PROP') or v[2] < 2.2)) or (o > .01 and v[2] < 2.2):
            x = bad.setdefault((g, m), [0, 9, 9, 0, 0, 9, 0]); x[0] += 1; x[1] = min(x[1], round(gap, 2)); x[2] = min(x[2], round(v[2], 2)); x[3] = max(x[3], round(o, 2)); x[4] = (round(v[0]), round(v[1]))
for k, x in bad.items(): print('CHECKBAD', k, 'n %d gap %s zmin %s out %s at %s' % tuple(x[:5]))
print('CHECK outside_below_2.2m %.3f outside_above %.3f min_gap_to_road_edge %.2f materials %d' % (low, high, clear, len({m for g, m in ACC})))
root = bpy.data.objects.new('ANCHOR_shopping_maestro', None); sc.collection.objects.link(root)
for o in list(sc.objects):
    if o.type == 'MESH': o.parent = root
for tag, lab in (('BLD_','buildings'),('PROP_','props')):
    bpy.ops.object.select_all(action='DESELECT'); root.select_set(True); ob = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith(tag)]; [o.select_set(True) for o in ob]
    bpy.ops.export_scene.gltf(filepath=f'{OUT}shopping_maestro_{lab}.glb', use_selection=True, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=85, export_cameras=False, export_lights=False)
    print('EXPORTED', lab, sum(len(p.vertices)-2 for o in ob for p in o.data.polygons))
# render-only ground (not exported)
def flat(n, col, pts, z):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col,1); b.inputs['Roughness'].default_value = .95
    me = bpy.data.meshes.new(n); me.from_pydata([(x, y, z) for x, y in pts], [], [tuple(range(len(pts)))]); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new(n, me))
flat('gnd', (.16,.155,.145), [(500,600),(1150,600),(1150,1100),(500,1100)], -.14)
for k, (a, b, w) in enumerate(segs):
    u = (Vector(b[:2])-Vector(a[:2])).normalized(); n = Vector((-u.y, u.x))*w/2; a2, b2 = Vector(a[:2]), Vector(b[:2])
    flat(f'rd{k}', (.07,.07,.075), [tuple(a2-n), tuple(b2-n), tuple(b2+n), tuple(a2+n)], -.12 + (k % 7)*.001)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (.66,.70,.76,1); bg.inputs[1].default_value = 1.0
su = bpy.data.lights.new('sun','SUN'); su.energy = 2.0; su.angle = .2; so = bpy.data.objects.new('sun', su); sc.collection.objects.link(so); so.rotation_euler = (math.radians(25), math.radians(-40), 0)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
pr = bpy.context.preferences.addons['cycles'].preferences
for dt in ('OPTIX','CUDA'):
    try: pr.compute_device_type = dt; pr.get_devices(); [setattr(d,'use', d.type == dt) for d in pr.devices]; sc.cycles.device = 'GPU'; break
    except Exception as e: print(e)
sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
# view: position, compass heading, horizontal fov, pitch
CAMS = {'shop': ((680,933,2.5), 94, 90, 1), 'maestro': ((882,829,2.5), 168, 90, 3), 'south': ((872,676,3.0), 17, 80, 6), 'slot': ((692,900,1.7), 20, 70, 0), 'door': ((722,880,1.7), 340, 65, 2), 'shopback': ((775,975,6), 232, 75, -4),
        'mback': ((985,880,12), 222, 80, -6), 'close': ((686,926,1.7), 112, 75, 4)}
for n in VIEWS:
    if n not in CAMS: continue
    p, h, fov, pitch = CAMS[n]; c = bpy.data.cameras.new(n); c.sensor_fit = 'HORIZONTAL'; c.angle = math.radians(fov); o = bpy.data.objects.new(n, c); sc.collection.objects.link(o)
    o.location = p; o.rotation_euler = (math.radians(90+pitch), 0, math.radians(-h)); sc.camera = o; sc.render.filepath = f'{OUT}log/{n}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', n)
