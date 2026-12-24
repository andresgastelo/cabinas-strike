# Plaza San Miguel, west half. blender --background --factory-startup --python build_plaza_west.py -- ROOT samples view,view
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector
A = sys.argv[sys.argv.index('--')+1:]; ROOT, SAMPLES, VIEWS = A[0], int(A[1]), A[2].split(',')
OUT = ROOT+'/anchors/plaza_west'; TEX = OUT+'/tex/'; random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
SIGN = json.load(open(TEX+'sign.json'))
MATS, TILE = {}, {}
def mat(n, col=(.5, .5, .5), rough=.85, metal=0, tex=None, tile=1.0, emit=0, alpha=1):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(TEX+tex+'.jpg', check_existing=True); t.links.new(i.outputs[0], b.inputs['Base Color'])
        if emit: t.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED' if hasattr(m, 'surface_render_method') else m.surface_render_method
    MATS[n] = m; TILE[n] = tile
for n, t in (('terra', 12), ('cream', 12), ('brown', 12), ('stone', 2.4), ('blue', 12), ('paving', 4), ('grass', 4)): mat(n, tex=n, tile=t)
mat('int', tex='int', tile=8, emit=.55)
gm = bpy.data.materials.new('grime'); gm.use_nodes = True; gn = gm.node_tree; gb = gn.nodes['Principled BSDF']; gb.inputs['Roughness'].default_value = .95
gi = gn.nodes.new('ShaderNodeTexImage'); gi.image = bpy.data.images.load(TEX+'grime.png'); gi.extension = 'REPEAT'
gn.links.new(gi.outputs['Color'], gb.inputs['Base Color']); gn.links.new(gi.outputs['Alpha'], gb.inputs['Alpha'])
gm.surface_render_method = 'BLENDED'; MATS['grime'] = gm; TILE['grime'] = 3; mat('sign', tex='sign', rough=.6, emit=.08)
mat('glass', (.10, .14, .17), .06, .2, alpha=.38); mat('gtower', (.30, .37, .38), .12, .65); mat('red', (.48, .012, .018), .45)
mat('alu', (.45, .46, .47), .4, .8); mat('iron', (.012, .055, .025), .55, .3); mat('conc', (.25, .23, .20), .92); mat('white', (.68, .67, .63), .7)
mat('leaf', (.085, .17, .04), .9); mat('trunk', (.10, .07, .05), .95); mat('dark', (.018, .018, .02), .9); mat('yellow', (.72, .47, .02), .7); mat('roof', (.23, .21, .19), .95)

ACC = {}
def quad(g, m, P, uv=None):
    V, F, U = ACC.setdefault((g, m), ([], [], []))
    if uv is None:
        a, b, c = Vector(P[0]), Vector(P[1]), Vector(P[2]); n = (b-a).cross(c-b); t = TILE[m]
        if abs(n.z) > max(abs(n.x), abs(n.y)): uv = [(p[0]/t, p[1]/t) for p in P]
        elif abs(n.x) > abs(n.y): uv = [(p[1]/t, p[2]/t) for p in P]
        else: uv = [(p[0]/t, p[2]/t) for p in P]
    i = len(V); V.extend((min(p[0], 640.0), p[1], p[2]) for p in P); F.append(tuple(range(i, i+len(P)))); U.extend(uv)
def box(g, m, x0, x1, y0, y1, z0, z1, bottom=False):
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        (a, b), (e, f) = c[i], c[(i+1) % 4]; quad(g, m, [(a, b, z0), (e, f, z0), (e, f, z1), (a, b, z1)])
    quad(g, m, [(x, y, z1) for x, y in c])
    if bottom: quad(g, m, [(x, y, z0) for x, y in c[::-1]])
def cyl(g, m, x, y, z0, z1, r, r1=None, n=8):
    r1 = r if r1 is None else r1
    P = lambda i, rr, z: (x+rr*math.cos(2*math.pi*i/n), y+rr*math.sin(2*math.pi*i/n), z)
    for i in range(n): quad(g, m, [P(i, r, z0), P(i+1, r, z0), P(i+1, r1, z1), P(i, r1, z1)])
    quad(g, m, [P(i, r1, z1) for i in range(n)])

class F:
    """facade from a to b (seen from outside: left to right). u along, d inward, z up."""
    def __init__(s, g, a, b):
        s.g = g; s.a = Vector((a[0], a[1])); v = Vector((b[0], b[1]))-s.a; s.L = v.length; s.t = v/s.L; s.n = Vector((s.t.y, -s.t.x))
    def P(s, u, d, z): p = s.a+s.t*u-s.n*d; return (p.x, p.y, z)
    def q(s, m, pts, uv=None):
        if uv is None:
            (u0, d0, z0), (u1, d1, z1), (u2, d2, z2) = pts[:3]; t = TILE[m]
            if z0 == z1 == z2: uv = [(p[0]/t, p[1]/t) for p in pts]
            elif u0 == u1 == u2: uv = [(p[1]/t, p[2]/t) for p in pts]
            else: uv = [(p[0]/t, p[2]/t) for p in pts]
        quad(s.g, m, [s.P(*p) for p in pts], uv)
    def face(s, m, u0, u1, z0, z1, d=0): s.q(m, [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)])
    def box(s, m, u0, u1, d0, d1, z0, z1):
        s.face(m, u0, u1, z0, z1, d0); s.q(m, [(u1, d1, z0), (u0, d1, z0), (u0, d1, z1), (u1, d1, z1)])
        s.q(m, [(u0, d1, z0), (u0, d0, z0), (u0, d0, z1), (u0, d1, z1)]); s.q(m, [(u1, d0, z0), (u1, d1, z0), (u1, d1, z1), (u1, d0, z1)])
        s.q(m, [(u0, d0, z1), (u1, d0, z1), (u1, d1, z1), (u0, d1, z1)]); s.q(m, [(u0, d1, z0), (u1, d1, z0), (u1, d0, z0), (u0, d0, z0)])
    def wall(s, m, u0, u1, z0, z1, holes=(), d=0, rev=.25):
        holes = [h for h in holes if h[0] >= u0-1e-4 and h[1] <= u1+1e-4 and h[2] >= z0-1e-4 and h[3] <= z1+1e-4]
        us = sorted({u0, u1, *[h[0] for h in holes], *[h[1] for h in holes]}); zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
        for a, b in zip(us, us[1:]):
            for c, e in zip(zs, zs[1:]):
                if not any(h[0] <= a+1e-4 and b <= h[1]+1e-4 and h[2] <= c+1e-4 and e <= h[3]+1e-4 for h in holes): s.face(m, a, b, c, e, d)
        if z0 < .05:                                              # dust and splash band
            for a, b in zip(us, us[1:]):
                if not any(h[0] <= a+1e-4 and b <= h[1]+1e-4 and h[2] < .6 for h in holes):
                    s.q('grime', [(a, d-.012, 0), (b, d-.012, 0), (b, d-.012, .6), (a, d-.012, .6)], [(a/3, 0), (b/3, 0), (b/3, 1), (a/3, 1)])
        for a, b, c, e in holes:
            s.q(m, [(a, d, c), (b, d, c), (b, d+rev, c), (a, d+rev, c)]); s.q(m, [(a, d+rev, e), (b, d+rev, e), (b, d, e), (a, d, e)])
            s.q(m, [(a, d, c), (a, d+rev, c), (a, d+rev, e), (a, d, e)]); s.q(m, [(b, d+rev, c), (b, d, c), (b, d, e), (b, d+rev, e)])
    def sign(s, k, u0, u1, z0, z1, d=-.06):
        a, b, c, e = SIGN[k]; s.q('sign', [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)], [(a, b), (c, b), (c, e), (a, e)])
    def glazing(s, u0, u1, z0, z1, d=.22, mw=1.6, room=2.2, door=False, card='shop'):
        v0 = 1-(('cine', 'rest', 'shop', 'office').index(card)+1)/4; off = random.random(); k = random.choice((1, -1))/8
        s.q('int', [(u0, d+room, z0), (u1, d+room, z0), (u1, d+room, z1), (u0, d+room, z1)], [(off+u0*k, v0+.004), (off+u1*k, v0+.004), (off+u1*k, v0+.246), (off+u0*k, v0+.246)])
        for x in (u0, u1): s.q('dark', [(x, d, z0), (x, d+room, z0), (x, d+room, z1), (x, d, z1)])
        s.q('dark', [(u0, d, z1), (u0, d+room, z1), (u1, d+room, z1), (u1, d, z1)]); s.q('stone', [(u0, d, z0+.01), (u1, d, z0+.01), (u1, d+room, z0+.01), (u0, d+room, z0+.01)])
        s.face('glass', u0, u1, z0, z1, d)
        n = max(1, round((u1-u0)/mw))
        for i in range(n+1): x = u0+(u1-u0)*i/n; s.box('alu', x-.035, x+.035, d-.07, d+.02, z0, z1)
        for z in [z0, z1-.08] + ([z0+2.35] if z1-z0 > 2.9 else []): s.box('alu', u0, u1, d-.06, d+.02, z, z+.08)
        if door:
            c = (u0+u1)/2
            for x in (c-.12, c+.08): s.box('alu', x, x+.04, d-.14, d-.1, z0+.9, z0+1.6)
    def coping(s, z, m='conc', u0=0, u1=None, o=.18):
        u1 = s.L if u1 is None else u1; s.box(m, u0, u1, -o, .4, z-.25, z+.05)
    def vent(s, u, z, w=1.6, h=1.0):
        s.box('alu', u, u+w, -.06, .02, z, z+h); s.face('dark', u+.08, u+w-.08, z+.08, z+h-.08, -.064)
        k = z+.14
        while k < z+h-.1: s.box('alu', u+.08, u+w-.08, -.09, -.065, k, k+.05); k += .16
    def pipe(s, u, z1): 
        s.box('alu', u, u+.14, -.16, -.02, .25, z1-.3)
        for z in (1.0, z1/2, z1-1): s.box('dark', u-.03, u+.17, -.17, -.02, z, z+.08)
    def plinth(s, u0, u1, holes=()):
        x = u0
        for h in sorted([h for h in holes if h[2] < .2]) + [(u1, u1, 0, 0)]:
            if h[0] > x: s.box('conc', x, min(h[0], u1), -.08, .02, 0, .28)
            x = max(x, h[1])

def shops(f, u0, u1, names, h=3.6, bay=8.0, wallm='stone', top=4.8):
    """ground-floor shopfronts between u0,u1 in a 0..top band."""
    n = max(1, int((u1-u0)/bay)); w = (u1-u0)/n
    holes = [(u0+i*w+.5, u0+(i+1)*w-.5, 0.02, h) for i in range(n)]
    f.wall(wallm, u0, u1, 0, top, holes); f.plinth(u0, u1, holes)
    for i, (a, b, c, e) in enumerate(holes):
        f.glazing(a, b, c, e, door=True)
        k = names[i % len(names)]
        if k:
            sw = min(3.4, b-a-.4); m = (a+b)/2
            f.box('dark', m-sw/2-.08, m+sw/2+.08, -.1, .02, e+.12, e+1.08); f.sign(k, m-sw/2, m+sw/2, e+.2, e+1.0, -.11)
        f.box('alu', a-.2, b+.2, -.75, .02, e, e+.1)
        for x in (a+.3, b-.3): f.box('dark', x-.08, x+.08, -.4, -.25, e-.03, e)

def roofpoly(g, pts, z, m='roof'): quad(g, m, [(x, y, z) for x, y in pts])
def ac(g, x, y, z, w=2.2, d=1.4, h=1.1):
    box(g, 'conc', x-w/2-.1, x+w/2+.1, y-d/2-.1, y+d/2+.1, z, z+.15); box(g, 'white', x-w/2, x+w/2, y-d/2, y+d/2, z+.15, z+h)
    for i in range(2): cyl(g, 'dark', x-w/4+i*w/2, y, z+h, z+h+.08, min(w/5, d/2.6), n=10)
    for k in range(4): box(g, 'alu', x-w/2+.1, x+w/2-.1, y-d/2-.03, y-d/2, z+.3+k*.17, z+.36+k*.17)

def xw(y): return 448+(y-649)*26/177          # Riva Aguero face
G = 'BLD_PSM'
# ---------------- roofs (parapet 0.7 m above) ----------------
RH = 24.0                                                     # Ripley parapet height
roofpoly(G, [(590, 652), (637, 652), (637, 700), (590, 700)], RH-.7)
roofpoly(G, [(637, 652), (640, 652), (640, 700), (637, 700)], 15.3)
roofpoly(G, [(xw(649), 649), (526, 649), (526, 720), (xw(720), 720)], 17.3)
roofpoly(G, [(xw(720), 720), (510, 720), (510, 826), (xw(826), 826)], 18.3)
roofpoly(G, [(510, 720), (526, 720), (526, 826), (510, 826)], 15.3)
roofpoly(G, [(526, 680), (590, 680), (590, 826), (526, 826)], 15.3)
roofpoly(G, [(590, 700), (640, 700), (640, 826), (590, 826)], 15.3)
# raised central roof, north plant block, skylights
box(G, 'white', 528, 576, 718, 786, 15.3, 17.0); box(G, 'cream', 517, 578, 797, 824, 15.3, 19.0); box(G, 'roof', 519, 576, 799, 822, 19.0, 19.15)
for y in (787, 747): cyl(G, 'white', 487, y, 18.3, 18.8, 3.2, n=16); cyl(G, 'gtower', 487, y, 18.8, 19.4, 2.7, .6, n=16)
for x, y, z in [(465, 660, 17.3), (480, 657, 17.3), (500, 659, 17.3), (516, 668, 17.3), (470, 700, 17.3), (500, 690, 17.3), (478, 735, 18.3), (482, 770, 18.3), (494, 812, 18.3), (600, 662, RH-.7), (610, 680, RH-.7), (630, 690, RH-.7),
                (540, 690, 15.3), (565, 688, 15.3), (545, 705, 15.3), (600, 710, 15.3), (625, 730, 15.3), (610, 770, 15.3), (630, 800, 15.3), (585, 818, 15.3), (535, 807, 19.15), (560, 810, 19.15)]:
    ac(G, x, y, z, random.uniform(2, 3.6), random.uniform(1.4, 2.2), random.uniform(.9, 1.7))
for x0, x1, y, z in ((462, 505, 664, 17.3), (535, 585, 700, 15.3), (595, 632, 745, 15.3)):
    box(G, 'alu', x0, x1, y, y+.7, z+.3, z+1.0)
    for x in range(int(x0)+2, int(x1), 5): box(G, 'dark', x, x+.2, y+.2, y+.5, z, z+.3)

# ---------------- Ripley (south-east) ----------------
f = F(G, (590, 652), (637, 652)); L = f.L
pu0, pu1 = 621-590, 634-590                                   # red portal
doors = (pu0+3, pu1-3, .02, 3.3)
side = [(5, 6.2, .02, 2.4), (16, 18.4, .02, 2.4)]
f.wall('stone', 0, pu0, 0, 3.4, side); f.wall('stone', pu1, L, 0, 3.4); f.plinth(0, pu0, side); f.plinth(pu1, L)
for a, b, c, e in side:
    f.face('alu', a, b, c, e, .2); f.box('dark', (a+b)/2-.02, (a+b)/2+.02, .17, .2, c, e); f.box('alu', a-.1, b+.1, -.1, .02, e, e+.1)
for u in (8.5, 12, 24.5, 28): f.vent(u, 1.0, 1.8, 1.1)
f.wall('terra', 0, pu0, 3.4, RH); f.wall('terra', pu1, L, 3.4, RH); f.wall('terra', pu0, pu1, 8.4, RH)
z = 3.4
while z < RH-1:
    for a, b in ((0, pu0), (pu1, L)): f.box('brown', a, b, -.03, .0, z, z+.07)
    z += 2.4
f.coping(RH, 'brown'); f.coping(3.45, 'conc', 0, pu0, .12); f.coping(3.45, 'conc', pu1, L, .12)
# portal
f.wall('red', pu0, pu1, 0, 8.4, [doors, (pu0+2.2, pu1-2.2, 3.9, 6.6)], d=-1.3, rev=.45)
for u in (pu0, pu1): f.q('red', [(u, -1.3, 0), (u, 0, 0), (u, 0, 8.4), (u, -1.3, 8.4)] if u == pu0 else [(u, 0, 0), (u, -1.3, 0), (u, -1.3, 8.4), (u, 0, 8.4)])
f.q('red', [(pu0, -1.3, 8.4), (pu1, -1.3, 8.4), (pu1, 0, 8.4), (pu0, 0, 8.4)])
f.face('white', pu0+2.2, pu1-2.2, 3.9, 6.6, -.9); f.sign('ripley', pu0+2.5, pu1-2.5, 4.35, 6.05, -.93)
f.glazing(doors[0], doors[1], .02, 3.3, d=-.75, mw=1.4, room=2.6, door=True)
f.box('alu', doors[0]-.3, doors[1]+.3, -2.1, -1.25, 3.4, 3.62)
# glass tower
tu0, tu1 = 623-590, 631-590
f.face('gtower', tu0, tu1, 8.4, RH+5, -1.8)
for u, ww in ((tu0, 1), (tu1, -1)):
    f.q('gtower', [(u, -1.8, 8.4), (u, 0, 8.4), (u, 0, RH+5), (u, -1.8, RH+5)] if ww > 0 else [(u, 0, 8.4), (u, -1.8, 8.4), (u, -1.8, RH+5), (u, 0, RH+5)])
f.q('gtower', [(tu1, 0, RH), (tu0, 0, RH), (tu0, 0, RH+5), (tu1, 0, RH+5)])
for i in range(5): u = tu0+i*2; f.box('alu', u-.05, u+.05, -1.9, -1.78, 8.4, RH+5)
z = 8.4
while z < RH+5.1:
    f.box('alu', tu0-.08, tu1+.08, -1.88, -1.77, z-.05, z+.05)
    for u in (tu0, tu1): f.box('alu', u-.07, u+.07, -1.8, 0, z-.05, z+.05)
    z += 1.66
f.box('conc', tu0-.3, tu1+.3, -2.1, .5, RH+5, RH+5.5)
# Ripley flanks
w = F(G, (590, 680), (590, 652)); w.wall('stone', 0, 28, 0, 3.4); w.wall('terra', 0, 28, 3.4, RH); w.plinth(0, 28); w.coping(RH, 'brown'); w.pipe(20, RH-1); w.vent(6, 1.2); w.vent(14, 1.2)
w = F(G, (590, 700), (590, 680)); w.wall('terra', 0, 20, 15.3, RH); w.coping(RH, 'brown')
e = F(G, (637, 652), (637, 700)); e.wall('terra', 0, 48, 15.3, RH); e.coping(RH, 'brown')
n = F(G, (637, 700), (590, 700)); n.wall('terra', 0, 47, 15.3, RH); n.coping(RH, 'brown')
# 16 m closing strip and plain seam wall at x=640
s = F(G, (637, 652), (640, 652)); s.wall('stone', 0, 3, 0, 3.4); s.wall('cream', 0, 3, 3.4, 16); s.plinth(0, 3); s.box('conc', 0, 3, -.18, .4, 15.75, 16.05); s.pipe(1.2, 16)
s = F(G, (640, 652), (640, 826)); s.wall('cream', 0, s.L, 0, 16); s.box('conc', 0, s.L, 0, .4, 15.75, 16.05)
for u in range(6, 170, 12): s.box('brown', u, u+.1, 0, .03, 0, 15.7)

# ---------------- middle south (recessed, behind the garden) ----------------
m = F(G, (526, 680), (590, 680)); L = m.L
shops(m, 0, L, ['skechers', 'tous', 'ilaria'], bay=8.0)
win = [(u, u+5.5, 6.6, 9.6) for u in range(4, 60, 9)]
m.wall('cream', 0, L, 4.8, 13, win)
for h in win: m.glazing(*h, mw=1.4, room=1.2, card='office'); m.box('conc', h[0]-.1, h[1]+.1, -.12, .05, h[2]-.14, h[2])
m.wall('brown', 0, L, 13, 16); m.coping(16); m.box('white', 0, L, -.25, .02, 4.75, 5.05); m.box('white', 0, L, -.12, .02, 12.9, 13.1)
for u in (2, 21, 39, 57): m.pipe(u, 16)
# ---------------- south-west block ----------------
s = F(G, (xw(649), 649), (526, 649)); L = s.L
shops(s, 0, L, ['ilaria', None, 'skechers', None, 'tous'], bay=9.0, top=5.0)
s.wall('cream', 0, L, 5.0, 14)
for u in range(6, int(L)-6, 13): s.box('cream', u, u+1.0, -.3, .02, 5.0, 14)
s.wall('brown', 0, L, 14, 19); s.coping(19, 'white'); s.box('white', 0, L, -.3, .02, 4.95, 5.25); s.box('white', 0, L, -.15, .02, 13.9, 14.15)
s.box('dark', L/2-14.2, L/2+14.2, -.34, -.02, 14.5, 17.5); s.sign('mall', L/2-14, L/2+14, 14.6, 17.4, -.36)
q = F(G, (526, 649), (526, 680)); shops(q, 0, q.L, ['tous', None], bay=9.0, top=5.0); q.wall('cream', 0, q.L, 5, 19); q.coping(19); q.vent(8, 8, 3, 1.6); q.vent(18, 8, 3, 1.6)
q = F(G, (526, 680), (526, 720)); q.wall('cream', 0, 40, 15.3, 19); q.coping(19)
q = F(G, (526, 720), (510, 720)); q.wall('cream', 0, 16, 15.3, 19); q.coping(19)
q = F(G, (510, 720), (xw(720), 720)); q.wall('cream', 0, q.L, 17.3, 19); q.coping(19)
q = F(G, (510, 720), (510, 826)); q.wall('cream', 0, q.L, 15.3, 19); q.coping(19)

# ---------------- west face (Riva Aguero), left = north ----------------
wf = F(G, (xw(826), 826), (xw(649), 649)); L = wf.L          # u=0 at north
# ground floor: entrance, restaurant, garage opening, shops
shops(wf, 0, 18, [None, None], h=3.8, bay=9)
rest = [(u, u+4.6, .02, 3.2) for u in (20, 26, 32)]
wf.wall('white', 18, 40, 0, 4.8, rest); wf.plinth(18, 40, rest)
for h in rest:
    wf.glazing(*h, door=True, card='rest')
    for k in range(10): wf.q('red' if k % 2 == 0 else 'white', [(h[0]-.2+k*.5, -1.0, 3.0), (h[0]+.3+k*.5, -1.0, 3.0), (h[0]+.3+k*.5, -.02, 3.55), (h[0]-.2+k*.5, -.02, 3.55)])
gar = (48, 62, .02, 3.9)
wf.wall('stone', 40, 70, 0, 4.8, [gar], rev=.5); wf.plinth(40, 70, [gar])
wf.face('dark', 48, 62, 0, 3.9, 4.0)
for u in (48, 62): wf.q('dark', [(u, .5, 0), (u, 4, 0), (u, 4, 3.9), (u, .5, 3.9)])
wf.q('dark', [(48, .5, 3.9), (48, 4, 3.9), (62, 4, 3.9), (62, .5, 3.9)])
for u in (48.2, 55, 61.8): wf.box('yellow', u-.12, u+.12, -.1, .3, 0, 3.6)
for k in range(28): wf.box('yellow' if k % 2 else 'dark', 48+k*.5, 48.5+k*.5, -.08, .05, 3.9, 4.2)
shops(wf, 70, L, [None, 'skechers', None, 'ilaria', None, 'tous'], h=3.6, bay=9.0)
# upper wall
strip = [(u, u+4.4, 6.4, 9.6) for u in (2, 7, 12, 17, 22)]
panel = (78, 138, 7.0, 15.2)
wf.wall('cream', 0, L, 4.8, 15.4, strip+[panel], rev=.3)
for h in strip: wf.glazing(*h, d=.3, mw=1.1, room=1.0, card='office')
wf.face('brown', 78, 138, 7.0, 15.2, .3)
for u in range(88, 138, 10): wf.box('brown', u, u+.25, .18, .3, 7.0, 15.2)
wf.box('brown', 0, L, -.14, .02, 15.4, 19.0 - .25); wf.box('white', 0, L, -.24, .02, 15.25, 15.5); wf.box('white', 0, L, -.22, .02, 4.7, 4.95)
wf.coping(19, 'brown', o=.3)
wf.box('alu', 104, 110.4, -.3, .3, 6.6, 15.6); wf.sign('banner', 104.2, 110.2, 6.8, 15.4, -.32)
wf.sign('fridays', 20.5, 36.5, 4.98, 6.3, -.26)
for u in (1, 40, 74, 142, L-1): wf.pipe(u, 15.2)
# relief on the long upper wall: control joints, service doors with balconies, downlights, roof-edge units
for u in (18, 33, 48, 63, 141, 156, 171): wf.box('white', u, u+.35, -.1, .02, 4.95, 15.25)
for z in (8.4, 11.8):
    wf.box('brown', 40, 77.5, -.05, .02, z, z+.12); wf.box('brown', 139, L, -.05, .02, z, z+.12)
for u in (52, 67, 146, 162):
    wf.box('dark', u, u+1.4, -.04, .02, 8.55, 10.9); wf.box('conc', u-.3, u+1.7, -.7, .02, 8.4, 8.55)
    for z in (9.0, 9.55): wf.box('alu', u-.3, u+1.7, -.7, -.66, z, z+.05)
for u in range(9, int(L), 14): wf.box('dark', u, u+.5, -.2, .02, 4.3, 4.55)
for y in (668, 704, 748, 800):
    z = 19 if y > 720 else 18; ac(G, xw(y)+3.0, y, z-.7, 2.6, 2.0, 2.2)
for u in (44, 56, 68, 150, 162): wf.vent(u, 12.5, 2.4, 1.2)
for u in range(3, int(L), 7): wf.box('alu', u, u+.3, -.45, -.14, 18.0, 18.2)
# ---------------- north face (service passage) and east return ----------------
nf = F(G, (640, 826), (xw(826), 826)); L = nf.L
dr = [(u, u+2.2, .02, 2.6) for u in range(12, int(L)-8, 21)]
nf.wall('stone', 0, L, 0, 4.0, dr); nf.plinth(0, L, dr)
for h in dr:
    nf.face('alu', h[0], h[1], h[2], h[3], .2); nf.box('dark', h[0]+1.07, h[0]+1.13, .17, .2, 0, 2.6); nf.box('conc', h[0]-.2, h[1]+.2, -.5, 0, 2.7, 2.85)
shop_w = [(u, u+6, 5.6, 8.4) for u in range(20, int(L)-10, 24)]
nf.wall('cream', 0, L-44, 4.0, 16, shop_w); nf.wall('cream', L-44, L, 4.0, 19, shop_w)
for h in shop_w: nf.glazing(*h, mw=1.5, room=1.0, card='office')
nf.coping(16, 'conc', 0, L-44); nf.coping(19, 'brown', L-44, L); nf.box('white', 0, L, -.15, .02, 3.95, 4.15)
for u in range(7, int(L), 17): nf.pipe(u, 15.5); nf.vent(u+2, 10.5, 2.0, 1.4)
# ---------------- boulevard block (clipped at x=640) ----------------
bv = [(603.5, 832.0), (640, 829.1), (640, 855.6), (605.3, 857.8)]
roofpoly('BLD_Boulevard', bv, 8.4)
for i in range(4):
    a, b = bv[i], bv[(i+1) % 4]; f = F('BLD_Boulevard', a, b)
    if i == 1: f.wall('cream', 0, f.L, 0, 9); f.box('conc', 0, f.L, 0, .4, 8.75, 9.05)
    else:
        shops(f, 0, f.L, ['tous', 'ilaria', None, 'skechers'], h=3.2, bay=7.0, wallm='white', top=4.3); f.wall('cream', 0, f.L, 4.3, 9); f.coping(9, 'brown')
        for u in range(3, int(f.L)-4, 7): f.vent(u, 5.6, 2.2, 1.2)
ac('BLD_Boulevard', 615, 842, 8.4); ac('BLD_Boulevard', 628, 848, 8.4)
# ---------------- Cineplanet (OSM, 12 m) ----------------
cp = [(482.1, 869.8), (579.5, 862.3), (579.7, 832.6), (526.3, 836.1), (493.1, 838.2), (475.4, 839.8), (478.2, 857.1)][::-1]
g = 'BLD_Cineplanet'; roofpoly(g, cp, 11.4)
for i in range(len(cp)):
    a, b = cp[i], cp[(i+1) % len(cp)]; f = F(g, a, b); L = f.L
    front = a[0] < 480 or b[0] < 480                               # the two edges facing Riva Aguero
    north = a[1] > 860 and b[1] > 860
    if front or north:
        u0, u1 = (1.5, L-1.5) if front else (L-34, L-4)
        hole = (u0, u1, .02, 4.2)
        for a0, a1 in ((0, u0), (u1, L)): f.wall('stone', a0, a1, 0, 1.0); f.wall('blue', a0, a1, 1.0, 12)
        f.wall('blue', u0, u1, 4.2, 12); f.plinth(0, L, [hole])
        f.glazing(u0, u1, .02, 4.2, d=.3, mw=2.0, room=2.5, door=True, card='cine'); f.box('white', u0-.5, u1+.5, -1.2, .02, 4.3, 4.65)
        sw = min(13, L-2); c = (u0+u1)/2; c = max(sw/2+.5, min(L-sw/2-.5, c))
        f.sign('cineplanet', c-sw/2, c+sw/2, 7.2, 7.2+sw*260/1400, -.12)
        if north: f.box('dark', u0+2, u0+8.2, -.12, .02, 4.75, 6.0); f.sign('boleteria', u0+2.1, u0+8.1, 4.82, 5.92, -.13)
    else:
        f.wall('stone', 0, L, 0, 1.0); f.wall('blue', 0, L, 1.0, 12); f.plinth(0, L)
        u = 4.0
        while u < L-4: f.vent(u, 2.0, 1.8, 1.1); f.pipe(u+3, 11.5); u += 12
    f.coping(12, 'white')
    u = 0.6
    while u < L-.6: f.box('blue', u, u+.18, -.12, .0, 4.7 if (front or north) else 1.0, 6.8 if (front or north) else 11.7); u += 3.0
for x, y in ((492, 848), (505, 856), (520, 846), (540, 852), (555, 844), (568, 855)): ac(g, x, y, 11.4, 3, 2, 1.5)
box(g, 'blue', 530, 552, 848, 860, 11.4, 13.4)

# ---------------- props ----------------
P = 'PROP_PSM'
def ys(x): return 642+2*(x-439)/201
def slab(m, x0, x1, y0, y1, z): quad(P, m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
def fence(a, b, h, step, g=P):
    f = F(g, a, b); n = int(f.L/step)
    for i in range(n+1):
        u = i*f.L/n; f.face('iron', u-.014, u+.014, .1, h, -.012); f.face('iron', u-.014, u+.014, .1, h, .012) if False else None
        f.q('iron', [(u+.014, .012, .1), (u-.014, .012, .1), (u-.014, .012, h), (u+.014, .012, h)])
    for z in (.18, h-.18): f.box('iron', 0, f.L, -.025, .025, z, z+.05)
    u = 0
    while u <= f.L: f.box('iron', u-.04, u+.04, -.045, .045, 0, h+.1); u += 2.5
def leaves(x, y, z, rx, rz, n, e=(.12, .26)):
    for k in range(n):
        a = random.uniform(0, 6.28); r = random.random()**.5*rx; px, py, pz = x+r*math.cos(a), y+r*math.sin(a), z+random.uniform(-rz, rz)*(1-(r/rx)**2*.5)
        s = random.uniform(*e); b = random.uniform(0, 6.28); c, q = math.cos(b)*s, math.sin(b)*s
        quad(P, 'leaf', [(px-c, py-q, pz), (px+c, py+q, pz+s*.4), (px-q*.5, py+c*.5, pz+s)][:3], [(0, 0), (1, 0), (0, 1)])
def tree(x, y, h):
    cyl(P, 'trunk', x, y, 0, h*.62, .17, .09)
    leaves(x, y, h*.75, h*.3, h*.2, 420, (.2, .42))
def hedge(x0, x1, y0, y1, h=.8):
    box(P, 'leaf', x0+.12, x1-.12, y0+.1, y1-.1, 0, h*.75)
    for i in range(int((x1-x0)*(y1-y0)*55)): leaves(random.uniform(x0+.1, x1-.1), random.uniform(y0+.1, y1-.1), h*.75, .12, .16, 1, (.06, .11))
def lamp(x, y, h=8.5):
    cyl(P, 'conc', x, y, 0, .5, .28, .22); cyl(P, 'dark', x, y, .5, h, .11, .07)
    for z, w in ((h, 1.0), (h-.7, .75)):
        box(P, 'dark', x-w, x+w, y-.04, y+.04, z, z+.07)
        for s in (-1, -.35, .35, 1): box(P, 'alu', x+s*w-.14, x+s*w+.14, y-.2, y+.12, z-.18, z+.08, True)
# gaps in the fences: entrances
def segs(x0, x1, gaps):
    x = x0
    for a, b in gaps:
        yield x, a
        x = b
    yield x, x1
GAPS = [(470, 480), (548, 566), (621, 634)]
for a, b in segs(442, 639.6, GAPS):
    fence((a, ys(a)+.6), (b, ys(b)+.6), 1.05, .2); fence((a, ys(a)+3.3), (b, ys(b)+3.3), 1.75, .2)
    quad(P, 'grass', [(a, ys(a)+.8, .03), (b, ys(b)+.8, .03), (b, ys(b)+3.1, .03), (a, ys(a)+3.1, .03)])
quad(P, 'yellow', [(440, ys(440)+.02, .035), (640, ys(640)+.02, .035), (640, ys(640)+.3, .035), (440, ys(440)+.3, .035)])
for x0, x1, y1 in ((448, 526, 649), (526, 590, 680), (590, 640, 652)):
    quad(P, 'paving', [(x0, ys(x0)+3.4, .02), (x1, ys(x1)+3.4, .02), (x1, y1, .02), (x0, y1, .02)])
for a, b in GAPS: quad(P, 'paving', [(a, ys(a)+.3, .025), (b, ys(b)+.3, .025), (b, ys(b)+3.4, .025), (a, ys(a)+3.4, .025)])
# vent plinth and hedge west of the Ripley entrance (seen in the photo)
box(P, 'conc', 592, 603, 647.6, 649.4, 0, 1.3); box(P, 'white', 594, 601, 647.9, 649.2, 1.3, 3.4); box(P, 'conc', 593.8, 601.2, 647.7, 649.4, 3.4, 3.6)
v = F(P, (594, 647.9), (601, 647.9)); v.vent(.4, 1.8, 2.6, 1.3); v.vent(3.8, 1.8, 2.6, 1.3)
hedge(604, 618, 647.9, 649.2, 1.0)
for x in (606, 618.5, 636.5): lamp(x, 649.6, 8.5)
lamp(505, 646.4, 8.5); lamp(560, 646.6, 8.5)
for x in [619.5+i*1.8 for i in range(10) if not (625 < 619.5+i*1.8 < 629)]: cyl(P, 'alu', x, 648.6, 0, .85, .09); cyl(P, 'dark', x, 648.6, .85, .92, .11)
# garden in the recess
for x0 in (531, 544, 568, 581):
    for y0 in (653, 667):
        box(P, 'stone', x0-2, x0+2, y0-2, y0+2, 0, .45); hedge(x0-1.8, x0+1.8, y0-1.8, y0+1.8, .7); tree(x0, y0, random.uniform(5, 6.5))
for x in (537.5, 574.5):
    for y in (660, 672): box(P, 'conc', x-1, x+1, y-.25, y+.25, .35, .48); box(P, 'dark', x-.8, x-.6, y-.2, y+.2, 0, .35); box(P, 'dark', x+.6, x+.8, y-.2, y+.2, 0, .35)
# west side: bollards, planters, trees, lamps along the sidewalk
y = 652.0
i = 0
while y < 824:
    u = (826-y)
    if not (826-62 < y < 826-48): cyl(P, 'conc', xw(y)-3.2, y, 0, .8, .13, .1)
    if i % 9 == 4 and not (826-70 < y < 826-15):
        x = xw(y)-2.0; box(P, 'stone', x-.8, x+.8, y-2, y+2, 0, .45); hedge(x-.65, x+.65, y-1.8, y+1.8, .75)
    if i % 16 == 8: lamp(xw(y)-4.2, y, 7)
    if i % 16 == 2 and not (826-70 < y < 826-15): tree(xw(y)-3.6, y, random.uniform(5, 6))
    y += 2.5; i += 1
quad(P, 'paving', [(xw(649)-6, 649, .015), (xw(649), 649, .015), (xw(826), 826, .015), (xw(826)-6, 826, .015)])
# passage between mall and Cineplanet
quad(P, 'paving', [(472, 826, .015), (603, 826, .015), (603, 832, .015), (475, 839.5, .015)])
for x in (492, 512, 590): box(P, 'stone', x-1.5, x+1.5, 828.3, 829.8, 0, .5); hedge(x-1.3, x+1.3, 828.4, 829.7, .8)

# ---------------- meshes, export, renders ----------------
bld, prp = [], []
for (g, m), (V, Fc, U) in ACC.items():
    me = bpy.data.meshes.new(f'{g}__{m}'); me.from_pydata(V, [], Fc); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c for p in U for c in p]); me.materials.append(MATS[m])
    o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); (bld if g.startswith('BLD') else prp).append(o)
allP = [v for k, (V, _, _) in ACC.items() for v in V]
low = [v for v in allP if v[2] < 2]
def west_edge(y): return 439+(y-642)*33/229
print('SITECHECK maxx', round(max(v[0] for v in allP), 2), 'west_margin', round(min(v[0]-west_edge(v[1]) for v in low), 2), 'south_margin', round(min(v[1]-ys(v[0]) for v in low), 2), 'maxy', round(max(v[1] for v in allP), 2))
for lab, obs in (('buildings', bld), ('props', prp)):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/plaza_west_{lab}.glb', use_selection=True, export_format='GLB', export_yup=True, export_image_format='JPEG', export_jpeg_quality=85, export_cameras=False, export_lights=False)
    print('EXPORTED', lab, sum(len(p.vertices)-2 for o in obs for p in o.data.polygons))
print('MATERIALS', len({m for _, m in ACC}))
# preview only: ground and light
quad('CTX', 'roof', [(200, 450, -.14), (850, 450, -.14), (850, 1050, -.14), (200, 1050, -.14)])
for (g, m), (V, Fc, U) in ACC.items():
    if g == 'CTX': me = bpy.data.meshes.new('ctx'); me.from_pydata(V, [], Fc); me.materials.append(MATS[m]); sc.collection.objects.link(bpy.data.objects.new('ctx', me))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .68, .76, 1); bg.inputs[1].default_value = 1.0
s = bpy.data.lights.new('sun', 'SUN'); s.energy = 2.6; s.angle = .12; s.color = (1, .94, .85); so = bpy.data.objects.new('sun', s); sc.collection.objects.link(so); so.rotation_euler = (math.radians(48), math.radians(-28), 0)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5
pr = bpy.context.preferences.addons['cycles'].preferences
for dt in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = dt; pr.get_devices(); [setattr(d, 'use', d.type == dt) for d in pr.devices]; sc.cycles.device = 'GPU'; break
    except Exception as ex: print(dt, ex)
sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .2
CAMS = {'ripley': ((611.4, 629.9, 2.5), 88, 90, 4), 'park': ((385, 735, 2.0), 12, 76, 7), 'eye': ((614, 643.9, 1.65), 55, 90, 14),
        'aerial': ((390, 540, 170), 48, 62, -33), 'north': ((440, 900, 14), -32, 75, -6), 'garden': ((557, 640, 4), 100, 90, 4),
        'west': ((452, 800, 1.65), -35, 90, 8), 'cine': ((461, 838, 1.65), 40, 90, 10)}
for n in VIEWS:
    if n not in CAMS: continue
    p, h, fov, pitch = CAMS[n]; c = bpy.data.cameras.new(n); c.angle = math.radians(fov); c.clip_end = 3000; o = bpy.data.objects.new(n, c); sc.collection.objects.link(o)
    if n == 'ripley': c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov)
    o.location = p; o.rotation_euler = (math.radians(90+pitch), 0, math.radians(h-90)); sc.camera = o; sc.render.filepath = f'{OUT}/RENDER_{n}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', n)
