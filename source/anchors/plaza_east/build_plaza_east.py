"""plaza_east: east half of Plaza San Miguel. World coordinates (x east, y north).  -- ROOT [samples views]"""
import bpy, bmesh, sys, math, random
from mathutils import Vector
A_ = sys.argv[sys.argv.index('--') + 1:]; ROOT = A_[0]; SAMPLES = int(A_[1]) if len(A_) > 1 else 24; VIEWS = A_[2].split(',') if len(A_) > 2 else []
OUT = ROOT + '/anchors/plaza_east'; TEX = OUT + '/tex/'
random.seed(7); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
MATS = {}; TILE = {}
def mat(n, col=(.5,.5,.5), rough=.85, metal=0, tex=None, tile=(1,1), emit=0, alpha=1):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col,1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(TEX + tex + '.jpg', check_existing=True); t.links.new(i.outputs[0], b.inputs['Base Color'])
        if emit: t.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    elif emit: b.inputs['Emission Color'].default_value = (*col,1); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    MATS[n] = m; TILE[n] = tile
mat('orange', tex='orange', tile=(6,6)); mat('panel', tex='panel', tile=(6,6), rough=.6); mat('conc', tex='conc', tile=(4,4)); mat('paving', tex='paving', tile=(3.2,3.2))
mat('grass', tex='grass', tile=(3,3), rough=.95); mat('metal', tex='metal', tile=(4,8), rough=.45, metal=.5); mat('dark', tex='dark', tile=(4,4), rough=.6)
mat('ribroof', tex='ribroof', tile=(5,5), rough=.6); mat('shop', tex='shop', tile=(6,3.4), emit=.35)
mat('glass', (.05,.075,.095), .07, .3); mat('wglass', (.45,.6,.66), .05, .1, alpha=.2); mat('alu', (.45,.47,.48), .4, .7); mat('white', (.78,.79,.77), .55)
mat('red', (.55,.02,.02), .45); mat('fence', (.012,.085,.045), .5, .2); mat('room', (.055,.05,.047), .95); mat('floor', (.34,.32,.29), .7)
mat('light', (.95,.92,.82), .5, emit=2.2); mat('blue', (.035,.06,.28), .6); mat('yellow', (.72,.46,.02), .7); mat('leaf', (.05,.13,.025), .9); mat('trunk', (.12,.08,.05), .95)
ACC = {}
def quad(g, m, P, out=None, uv=None):
    P = [Vector(p) for p in P]; n = (P[1]-P[0]).cross(P[2]-P[0])
    if n.length < 1e-9 and len(P) > 3: n = (P[2]-P[0]).cross(P[3]-P[0])
    if out is not None and n.dot(Vector(out)) < 0: P.reverse(); n.negate(); uv = uv[::-1] if uv else None
    if uv is None:
        n.normalize() if n.length else None; tu, tv = TILE[m]
        if abs(n.z) > .7: uv = [(p.x/tu, p.y/tv) for p in P]
        else:
            t = Vector((-n.y, n.x, 0)).normalized(); uv = [(p.dot(t)/tu, p.z/tv) for p in P]
    V, F, U = ACC.setdefault((g, m), ([], [], [])); i = len(V); V += P; F.append(tuple(range(i, i+len(P)))); U += uv
def hexa(g, m, c):   # 8 corners: bottom 0-3 loop, top 4-7
    mid = sum((Vector(p) for p in c), Vector())/8
    for f in ((0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        P = [c[i] for i in f]; quad(g, m, P, out=sum((Vector(p) for p in P), Vector())/4 - mid)
def abox(g, m, x0, x1, y0, y1, z0, z1): hexa(g, m, [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
def beam(g, m, a, b, r, n=6, r1=None, caps=False):
    a, b = Vector(a), Vector(b); t = (b-a).normalized(); x = t.orthogonal().normalized(); y = t.cross(x); r1 = r if r1 is None else r1
    R = [math.cos(2*math.pi*i/n)*x + math.sin(2*math.pi*i/n)*y for i in range(n)]
    for i in range(n): j = (i+1) % n; quad(g, m, [a+R[i]*r, a+R[j]*r, b+R[j]*r1, b+R[i]*r1], out=R[i]+R[j])
    if caps: quad(g, m, [b+R[i]*r1 for i in range(n)], out=t); quad(g, m, [a+R[i]*r for i in range(n)], out=-t)
class Face:
    """vertical facade from a to b (outline CCW): u along, d outward, z up."""
    def __init__(s, a, b, g='BLD_Mall'):
        s.a = Vector((*a,0)); v = Vector((*b,0)) - s.a; s.L = v.length; s.e = v/s.L; s.n = Vector((s.e.y, -s.e.x, 0)); s.g = g
    def P(s, u, d, z): return s.a + s.e*u + s.n*d + Vector((0,0,z))
    def plane(s, m, u0, u1, z0, z1, d=0, uv=None, g=None): quad(g or s.g, m, [s.P(u0,d,z0), s.P(u1,d,z0), s.P(u1,d,z1), s.P(u0,d,z1)], out=s.n, uv=uv)
    def box(s, m, u0, u1, d0, d1, z0, z1, g=None): hexa(g or s.g, m, [s.P(u0,d0,z0), s.P(u1,d0,z0), s.P(u1,d1,z0), s.P(u0,d1,z0), s.P(u0,d0,z1), s.P(u1,d0,z1), s.P(u1,d1,z1), s.P(u0,d1,z1)])
    def wall(s, m, u0, u1, z0, z1, holes=(), d=0):
        us = sorted({u0,u1,*[min(max(h[i],u0),u1) for h in holes for i in (0,1)]}); zs = sorted({z0,z1,*[min(max(h[i],z0),z1) for h in holes for i in (2,3)]})
        for a, b in zip(us, us[1:]):
            for c, e in zip(zs, zs[1:]):
                if not any(h[0] <= a+1e-4 and b <= h[1]+1e-4 and h[2] <= c+1e-4 and e <= h[3]+1e-4 for h in holes): s.plane(m, a, b, c, e, d)
    def reveal(s, m, a, b, c, e, depth):
        for P, o in (([s.P(a,0,c), s.P(b,0,c), s.P(b,-depth,c), s.P(a,-depth,c)], (0,0,1)), ([s.P(a,0,e), s.P(b,0,e), s.P(b,-depth,e), s.P(a,-depth,e)], (0,0,-1)),
                     ([s.P(a,0,c), s.P(a,-depth,c), s.P(a,-depth,e), s.P(a,0,e)], s.e), ([s.P(b,0,c), s.P(b,-depth,c), s.P(b,-depth,e), s.P(b,0,e)], -s.e)): quad(s.g, m, P, out=o)
    def shop(s, a, b, c, e, depth=1.3, door=True):
        s.reveal('room', a, b, c, e, depth); w = b-a; v0 = (c % 3.4)/3.4
        s.plane('shop', a, b, c, e, -depth, uv=[(a/6,0),(b/6,0),(b/6,1),(a/6,1)])
        s.plane('wglass', a, b, c, e, -.14); n = max(2, round(w/1.6))
        for i in range(n+1): x = a + w*i/n; s.box('alu', x-.04, x+.04, -.18, -.08, c, e)
        for z in (c+.06, min(c+2.45, e-.3), e-.05): s.box('alu', a, b, -.18, -.09, z-.05, z+.05)
        s.box('light', a+.4, b-.4, -.85, -.7, e-.08, e-.02)
        if door:
            x = a + w*(n//2)/n
            for k in (-.14, .1): s.box('alu', x+k, x+k+.04, -.09, -.02, c+.9, c+1.7)
            s.box('conc', x-1.7, x+1.7, -.14, .25, c-.02, c+.03)
    def text(s, m, body, u, z, h, d=.12, g='PROP_Signs', bold=True):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = h; cu.align_x = 'CENTER'; cu.resolution_u = 2; cu.extrude = .04; cu.offset = h*.018 if bold else 0
        o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        for p in me.polygons:
            P = [s.P(u + me.vertices[i].co.x, d + me.vertices[i].co.z, z + me.vertices[i].co.y) for i in p.vertices]
            nn = s.e*p.normal.x + Vector((0,0,p.normal.y)) + s.n*p.normal.z; quad(g, m, P, out=nn)
        bpy.data.objects.remove(o)
def poly(g, m, pts, z, up=True):
    bm = bmesh.new(); vs = [bm.verts.new((x,y,z)) for x,y in pts]; es = [bm.edges.new((vs[i], vs[(i+1)%len(vs)])) for i in range(len(vs))]
    for f in bmesh.ops.triangle_fill(bm, edges=es, use_beauty=True)['geom']:
        if isinstance(f, bmesh.types.BMFace): quad(g, m, [v.co.copy() for v in f.verts], out=(0,0,1 if up else -1))
    bm.free()
def ccw(P): return P if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P, P[1:]+P[:1])) > 0 else P[::-1]
def parapet(f, H, m='panel', back=True):
    f.box(m, -.05, f.L+.05, -.3, .14, H, H+.75); f.box('alu', -.1, f.L+.1, -.36, .2, H+.75, H+.85)
def dress(f, H, plinth=True):
    """joints, vents, downpipes, wall lamps, service doors - for plain walls"""
    if plinth: f.box('conc', 0, f.L, -.02, .07, 0, .55)
    u = 3.5
    while u < f.L-2:
        k = random.random()
        if k < .3: f.box('alu', u, u+.14, .0, .14, .5, H, 'BLD_Mall')
        elif k < .5:
            f.box('alu', u, u+1.5, -.02, .06, 2.9, 3.7)
            for j in range(6): f.box('room', u+.08, u+1.42, .06, .075, 2.96+j*.12, 3.02+j*.12)
        elif k < .68:
            f.box('alu', u-.08, u+1.88, -.02, .05, .0, 2.5); f.box('room', u, u+1.8, .05, .06, .02, 2.4); f.box('metal', u+.02, u+.88, .06, .09, .03, 2.38); f.box('metal', u+.92, u+1.78, .06, .09, .03, 2.38)
            f.box('light', u+.7, u+1.1, .0, .2, 2.65, 2.75)
        elif k < .8: f.box('alu', u, u+.3, 0, .3, 4.3, 4.45); f.box('light', u+.03, u+.27, .05, .27, 4.24, 4.3)
        u += random.uniform(4.5, 8)
def block(pts, H, m, g='BLD_Mall', skip=(), roof='conc', plain=True, par='panel'):
    pts = ccw(pts); faces = []
    for i, (a, b) in enumerate(zip(pts, pts[1:]+pts[:1])):
        f = Face(a, b, g); faces.append(f)
        if i not in skip:
            f.wall(m, 0, f.L, 0, H); parapet(f, H, par)
            if plain: dress(f, H)
    poly(g, roof, pts, H); return faces
def roofunit(x, y, z):
    w, d = random.uniform(1.6,3.2), random.uniform(1.2,2.2); abox('BLD_Roof', 'alu', x, x+w, y, y+d, z+.25, z+1.35); abox('BLD_Roof', 'room', x+.1, x+w-.1, y+.1, y+d-.1, z, z+.25)
    for k in range(int(w//1.1)): beam('BLD_Roof', 'room', (x+.7+k*1.1, y+d/2, z+1.35), (x+.7+k*1.1, y+d/2, z+1.45), .45, 8, caps=True)
def along(a, b, k): return (a[0]+(b[0]-a[0])*k, a[1]+(b[1]-a[1])*k)

# ================= main mall, 16 m =================
H = 16.0
P0, P1, T1 = (718,680), (750,699.6), (762,707)
A, B = (771,702), (798.5,744)
fw = Face(A, B, 'BLD_Wong'); DEPTH = 8.0
A2 = (fw.P(0,-DEPTH,0).x, fw.P(0,-DEPTH,0).y); B2 = (fw.P(fw.L,-DEPTH,0).x, fw.P(fw.L,-DEPTH,0).y)
S1, S2 = Face(P0,P1).P(0,-2.6,0), Face(P0,P1).P(0,0,0)
T0i = (Face(P1,T1).P(0,-2.6,0).x, Face(P1,T1).P(0,-2.6,0).y); T1i = (Face(P1,T1).P(Face(P1,T1).L,-2.6,0).x, Face(P1,T1).P(Face(P1,T1).L,-2.6,0).y)
C, D, E = (792,782), (776,800), (758,808)
mall = [(640.15,684),(684,684),(708,678),P0,P1,T0i,T1i,A2,B2,C,D,E,(640.15,808)]
# edges: 0 (W of KFC, shops) 1 2 3 (hidden behind orange) 4 5 (terraces) 6 (return) 7 (behind Wong) 8 9 10 11 12 north 13 west
F = block(mall, H, 'panel', skip={0,3,4,5,6,7,8,11,12}, plain=True)
def shopwall(f, names, H=H, m='panel'):
    n = max(1, round(f.L/7.5)); w = f.L/n; holes = []
    for i in range(n): holes.append((i*w+.55, (i+1)*w-.55, .05, 3.9))
    up = [(i*w+.9, (i+1)*w-.9, 7.0, 8.9) for i in range(n)]
    f.wall(m, 0, f.L, 0, H, holes+up); parapet(f, H); f.box('conc', 0, f.L, -.02, .08, 0, .05)
    for i, h in enumerate(holes):
        f.shop(*h); nm = names[i % len(names)]
        f.box('dark' if i % 2 else 'red', h[0], h[1], -.02, .16, 4.15, 5.15); f.text('white', nm, (h[0]+h[1])/2, 4.42, min(.62, (h[1]-h[0])/len(nm)*1.3), .18)
        f.box('alu', h[0]-.2, h[1]+.2, 0, 1.2, 3.95, 4.08)
        for x in (i*w+.15, i*w+.3): f.box('conc', x-.05, x+.05, 0, .1, .0, 3.95)
    for h in up: f.reveal('room', *h, .35); f.plane('glass', *h, -.3); [f.box('alu', x-.03, x+.03, -.3, -.24, h[2], h[3]) for x in (h[0]+(h[1]-h[0])*k/4 for k in range(5))]
shopwall(F[0], ['CAFE', 'OPTICA', 'CALZADO', 'FARMACIA', 'MODA'])
shopwall(F[11], ['COMIDAS', 'JOYERIA', 'LIBRERIA'])
F[12].wall('panel', 0, F[12].L, 0, H); parapet(F[12], H)   # west wall, plain: meets plaza_west at x=640, y 684-808
F[6].wall('panel', 0, F[6].L, 0, H); parapet(F[6], H)      # return wall between terraces and Wong
wing = block([B, (826,783), (818,796), (776,800), (792,782), B2], H, 'panel', skip={0,1,2,3,4,5})   # white wing on Universitaria
shopwall(wing[0], ['SMART', 'BANCO', 'TELEFONIA', 'PERFUMERIA', 'OPTICA', 'CAFE'])
shopwall(wing[1], ['JOYERIA']); shopwall(wing[2], ['COMIDAS', 'JOYERIA', 'LIBRERIA'])
# ---- roofs and roof clutter ----
def raised(pts, z, h, m='panel'):
    pts = ccw(pts)
    for a, b in zip(pts, pts[1:]+pts[:1]):
        f = Face(a, b, 'BLD_Roof'); f.wall(m, 0, f.L, z, z+h); f.box('alu', 0, f.L, -.2, .08, z+h, z+h+.12)
    poly('BLD_Roof', 'conc', pts, z+h)
raised([(718,716),(752,718),(748,796),(716,795)], H, 3.0)
raised([(655,760),(690,760),(690,795),(655,795)], H, 2.0)
raised([(668,700),(700,700),(700,730),(668,730)], H, 1.2, 'conc')
for x in range(646, 712, 9):
    for y in (694, 742, 800):
        if random.random() < .7: roofunit(x+random.uniform(0,3), y+random.uniform(-3,3), H)
for x in range(721, 744, 8):
    for y in range(722, 790, 14): roofunit(x, y+random.uniform(0,3), H+3)
for y in (712, 758): beam('BLD_Roof', 'metal', (708,y,H+.8), (708,y+32,H+.8), .5, 8, caps=True)
for y in range(722, 780, 7):   # skylights
    abox('BLD_Roof', 'alu', 758, 770, y, y+4, H, H+.5); abox('BLD_Roof', 'glass', 758.3, 769.7, y+.3, y+3.7, H+.5, H+.62)

# ================= orange ZARA volume =================
fo = Face(P0, P1, 'BLD_Orange'); OH = 21.0
o = [P0, P1] + [(fo.P(u,-20,0).x, fo.P(u,-20,0).y) for u in (fo.L, 0)]
o = ccw(o); poly('BLD_Orange', 'conc', o, OH)
for i, (a, b) in enumerate(zip(o, o[1:]+o[:1])):
    f = Face(a, b, 'BLD_Orange'); front = (Vector((*a,0))-Vector((*P0,0))).length < .1
    f.wall('orange', 0, f.L, 0 if front else 0, OH, [(3, 8.4, .05, 3.3), (25, 34, .05, 3.6)] if front else [])
    f.box('orange', -.05, f.L+.05, -.3, .12, OH, OH+.7); f.box('alu', -.1, f.L+.1, -.34, .18, OH+.7, OH+.8)
    z = 4.6
    while z < OH-.4: f.box('white', 0, f.L, 0, .045, z, z+.09); z += 2.55
    f.box('conc', 0, 3 if front else f.L, -.02, .08, 0, .8)
    if front:
        f.box('conc', 8.4, 25, -.02, .08, 0, .8); f.box('conc', 34, f.L, -.02, .08, 0, .8)
        for h in ((3,8.4,.05,3.3), (25,34,.05,3.6)): f.shop(*h); f.box('alu', h[0]-.3, h[1]+.3, 0, 1.3, h[3]+.12, h[3]+.3)
        for u in (10.5, 12.6): f.box('alu', u-.08, u+1.78, -.02, .05, 0, 2.5); f.box('metal', u, u+.83, .05, .09, .03, 2.4); f.box('metal', u+.87, u+1.7, .05, .09, .03, 2.4)
        for u in (17, 21.5, 37): f.box('alu', u, u+1.6, -.02, .06, 2.5, 3.4); [f.box('room', u+.08, u+1.52, .06, .08, 2.58+j*.13, 2.64+j*.13) for j in range(6)]
        f.text('white', 'ZARA', 22, 13.2, 4.0, .14, bold=False)
for k in range(5): roofunit(fo.P(5+k*7,-10,0).x, fo.P(5+k*7,-10,0).y, OH)
bb = [(fo.P(u,d,0).x, fo.P(u,d,0).y) for u,d in ((-1,-21),(14,-21),(14,-30),(-1,-30))]
block(bb, 22.5, 'blue', 'BLD_Orange', plain=False, par='blue')

# ================= white terrace volume (balconies) =================
ft = Face(P1, T1, 'BLD_Terrace'); L = ft.L; bk = -2.6
ft.wall('panel', 0, L, 0, H, [(.4, L-.4, .05, 3.9), (.4, L-.4, 5.3, 8.6), (.4, L-.4, 10.0, 13.3)], d=bk)
ft.shop(.4, L-.4, .05, 3.9) if False else None
def recshop(f, a, b, c, e, d, door):
    g = Face((f.P(0,d,0).x, f.P(0,d,0).y), (f.P(f.L,d,0).x, f.P(f.L,d,0).y), f.g); g.shop(a, b, c, e, .9, door)
for k, (c, e) in enumerate(((.05,3.9), (5.3,8.6), (10.0,13.3))): recshop(ft, .4, L-.4, c, e, bk, k == 0)
for z in (4.3, 9.0, 13.7):
    ft.box('panel', -.1, L+.1, bk, .5, z, z+.65); ft.box('dark', 0, L, .5, .52, z+.12, z+.3)
    if z < 13:
        ft.plane('wglass', 0, L, z+.65, z+1.65, .42); ft.box('alu', 0, L, .38, .48, z+1.65, z+1.72)
        for i in range(int(L/1.5)+1): ft.box('alu', i*1.5, i*1.5+.05, .4, .46, z+.65, z+1.7)
        for i in range(3): u = 1.5+i*L/3; ft.box('dark', u, u+1.6, -.3, .2, z+.65, z+1.1); ft.box('leaf', u+.1, u+1.5, -.22, .14, z+1.1, z+1.4)
ft.box('panel', -.3, .3, bk, .5, 0, H); ft.box('panel', L-.3, L+.3, bk, .5, 0, H); ft.box('panel', -.3, L+.3, bk, .5, 14.35, H+.75); ft.box('alu', -.35, L+.35, bk, .55, H+.75, H+.85)
ft.text('blue', 'PLAZA SAN MIGUEL', L/2, 14.85, .85, .55)

# ================= Wong glass box =================
f = fw; L = f.L; WH = 17.0; G0, G1 = 6.0, L-4.0    # glass from G0 to G1
a2, b2 = f.P(0,-DEPTH,0), f.P(L,-DEPTH,0)
for a, b in (((a2.x,a2.y), A), (B, (b2.x,b2.y))):
    s = Face(a, b, 'BLD_Wong'); s.wall('panel', 0, s.L, 0, WH); parapet(s, WH); dress(s, WH)
poly('BLD_Wong', 'conc', [A, B, (b2.x,b2.y), (a2.x,a2.y)], WH)
f.wall('panel', 0, G0, 0, WH); f.wall('panel', G1, L, 0, WH); f.wall('panel', G0, G1, 14.9, WH); parapet(f, WH)
f.box('conc', 0, L, -.02, .1, 0, .45)
f.box('red', .5, G0-.5, 0, .12, 11.6, 14.6); f.text('white', 'Wong', G0/2, 12.4, 1.8, .15)
back = Face((a2.x,a2.y), (b2.x,b2.y), 'BLD_Wong'); back.wall('room', 0, L, 0, WH)
for z in (5.0, 10.0):
    for u0 in (G0, ): hexa('BLD_Wong', 'floor', [f.P(G0,-1.9,z), f.P(G1,-1.9,z), f.P(G1,-DEPTH,z), f.P(G0,-DEPTH,z), f.P(G0,-1.9,z+.4), f.P(G1,-1.9,z+.4), f.P(G1,-DEPTH,z+.4), f.P(G0,-DEPTH,z+.4)])
for z in (4.92, 9.92, 14.8):
    for d in (-3.2, -5.6):
        u = G0+1.5
        while u < G1-2: f.box('light', u, u+1.7, d-.12, d+.12, z, z+.06); u += 3.6
for z0 in (.4, 5.4, 10.4):
    back.plane('shop', G0, G1, z0, z0+3.6, .06, uv=[(0,0),((G1-G0)/6,0),((G1-G0)/6,1),(0,1)])
    u = G0+2.5
    while u < G1-4:                                       # shelving aisles
        f.box('alu', u, u+2.6, -5.4, -4.6, z0, z0+1.5)
        for j in range(3):
            for k in range(7): f.box(random.choice(('red','yellow','blue','white','leaf')), u+.08+k*.36, u+.36+k*.36, -4.6, -4.45, z0+.1+j*.48, z0+.42+j*.48)
        u += 4.4
f.box('metal', G0, G1, -2.0, -1.75, 0, 2.6); f.box('dark', G0, G1, -1.75, -1.7, 2.6, 3.1)
n = 4; bay = (G1-G0)/n
for i in range(n+1): u = G0+i*bay; f.box('white', u-.28, u+.28, -2.4, -1.8, 0, 14.9)
for i in range(n):                                        # big white diagonal braces + horizontal ties
    u0, u1 = G0+i*bay, G0+(i+1)*bay; lo, hi = (u0,u1) if i % 2 == 0 else (u1,u0)
    beam('BLD_Wong', 'white', f.P(lo,-1.3,4.6), f.P(hi,-1.3,14.4), .42, 10)
    beam('BLD_Wong', 'white', f.P(lo,-1.3,.5), f.P((lo+hi)/2,-1.3,4.6), .3, 8)
    for u, z in ((lo,4.6), (hi,14.4)): f.box('white', u-.5, u+.5, -1.8, -.9, z-.45, z+.45)
beam('BLD_Wong', 'white', f.P(G0,-1.3,4.6), f.P(G1,-1.3,4.6), .24, 8)
f.plane('wglass', G0, G1, .45, 14.9, -.15)
u = G0
while u <= G1+.01: f.box('alu', u-.04, u+.04, -.2, -.02, .45, 14.9); u += (G1-G0)/18
for z in (.45, 3.0, 4.9, 7.4, 9.9, 12.4, 14.9): f.box('alu', G0, G1, -.2, -.05, z-.045, z+.045)
for i in range(18):
    for z in (3.0, 7.4, 12.4): f.box('alu', G0+(i+.5)*(G1-G0)/18-.06, G0+(i+.5)*(G1-G0)/18+.06, -.14, -.07, z-.06, z+.06)
for i in range(6): f.text('white', 'W', G0+4+i*(G1-G0-8)/5, 10.5, .9, -.12)
dc = G0 + 1.5*bay                                          # entrance
f.box('room', dc-2.4, dc+2.4, -.149, -.12, .05, 3.0)
for k in (-2.4, -1.2, 0, 1.2, 2.4): f.box('alu', dc+k-.06, dc+k+.06, -.12, .0, 0, 3.0)
f.box('red', dc-3.4, dc+3.4, -.1, 1.5, 3.05, 3.6); f.text('white', 'Wong', dc, 3.14, .55, 1.52)
f.box('conc', dc-3.4, dc+3.4, -.1, 1.6, 0, .03)
for k in range(-4, 5): beam('PROP_Bollards', 'alu', f.P(dc+k*.9, 2.6, 0), f.P(dc+k*.9, 2.6, .9), .09, 8, caps=True) if abs(k) > 0 else None

# ================= KFC pavilion =================
kfc = ccw([(724.6,662.2),(701.6,663.4),(702.5,681.2),(684.6,682.1),(684,669.9),(680.8,670),(679.7,647.6),(681.1,647.9),(704.2,652.9)])
poly('BLD_KFC', 'conc', kfc, 5.6)
for a, b in zip(kfc, kfc[1:]+kfc[:1]):
    k = Face(a, b, 'BLD_KFC')
    if k.L > 6:
        holes = [(.6, k.L-.6, .55, 3.5)]; k.wall('white', 0, k.L, 0, 6.2, holes); k.shop(.6, k.L-.6, .55, 3.5, 1.1, False); k.box('dark', 0, k.L, -.02, .08, 0, .55)
    else: k.wall('white', 0, k.L, 0, 6.2)
    k.box('red', -.1, k.L+.1, -.2, .35, 4.0, 5.3); k.box('white', 0, k.L, .35, .37, 4.2, 4.3); k.box('alu', -.15, k.L+.15, -.3, .2, 6.2, 6.32)
    if k.L > 12: k.box('red', k.L/2-1.3, k.L/2+1.3, -.05, .1, 5.3, 6.9); k.text('white', 'KFC', k.L/2, 5.55, 1.1, .13)
for x, y in ((688,660),(696,668),(710,656)): roofunit(x, y, 5.6)

# ================= dark restaurant boxes =================
def darkbox(x0, y0, x1, y1, h, name, a=(1,0)):
    pts = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]; poly('BLD_Food', 'conc', pts, h-.3)
    for i, (p, q) in enumerate(zip(pts, pts[1:]+pts[:1])):
        f = Face(p, q, 'BLD_Food'); front = i in (0, 1)
        f.wall('dark', 0, f.L, 0, h, [(.8, f.L-.8, .1, 3.3)] if front else []); f.box('dark', -.1, f.L+.1, -.25, .25, h, h+.35); f.box('red', 0, f.L, 0, .06, h-.5, h-.32)
        if front:
            f.shop(.8, f.L-.8, .1, 3.3, 1.2, i == 0); f.box('red', .4, f.L-.4, 0, 1.1, 3.45, 3.62)
            if i == 0: f.text('white', name, f.L/2, 4.4, 1.0, .1)
        else: dress(f, h-1)
darkbox(650, 670, 676, 683.9, 6.5, 'PARRILLAS')
q = [(fo.P(u,d,0).x, fo.P(u,d,0).y) for u,d in ((-7,4),(4,4),(4,-.0),(-7,0))]
fd = Face(q[0], q[1], 'BLD_Food')
fd.wall('dark', 0, 11, 0, 6, [(.7, 10.3, .1, 3.2)]); fd.shop(.7, 10.3, .1, 3.2, 1.2); fd.box('red', .3, 10.7, 0, 1.0, 3.35, 3.5); fd.text('white', 'Pizza Hut', 5.5, 4.1, .9, .1); fd.box('dark', -.1, 11.1, -.3, .2, 6, 6.3)
for a, b in ((q[1], (fo.P(4,0,0).x, fo.P(4,0,0).y)), ((fo.P(-7,0,0).x, fo.P(-7,0,0).y), q[0])):
    s = Face(a, b, 'BLD_Food'); s.wall('dark', 0, s.L, 0, 6)
poly('BLD_Food', 'conc', ccw([q[0], q[1], (fo.P(4,0,0).x, fo.P(4,0,0).y), (fo.P(-7,0,0).x, fo.P(-7,0,0).y)]), 5.9)

# ================= metal tanks, lawns, forecourt, fence, planting =================
def tank(x, y, r, h):
    beam('BLD_Tanks', 'metal', (x,y,0), (x,y,h), r, 20)
    for z in (.25, h*.5, h-.05): beam('BLD_Tanks', 'alu', (x,y,z), (x,y,z+.14), r+.06, 20)
    beam('BLD_Tanks', 'room', (x,y,h+.09), (x,y,h+.1), r-.15, 20, caps=True)
    beam('BLD_Tanks', 'conc', (x,y,0), (x,y,.3), r+.3, 20, caps=True)
for u, d, r, h in ((9,11,2.2,4.6), (14.5,9,2.4,6.2), (20.5,11,2.3,5.2), (26,8.5,2.2,5.8)):
    p = fo.P(u,d,0); tank(p.x, p.y, r, h)
def ground(pts, m, z): poly('PROP_Ground', m, ccw(pts), z)
ground([(726,664),(742,665),(763,681),(781,695),(792,709),(775,708.5),(752,694)], 'grass', .02)
ground([(771,702),(798.5,744),(801,748),(806,737),(778,697)], 'paving', .015)
fence = [(640.3,645.7),(680,646.5),(714,648.6),(763,677),(783,694),(795,709),(807,729),(823,761),(836,788)]
ground(fence + [(839,802),(848,826),(849,848),(640.3,870)], 'paving', .005)
gaps = [(721,652.9), (750,669.5), (803,722)]
for a, b in zip(fence, fence[1:]):
    g = Face(a, b, 'PROP_Fence'); u = 0; run = []; prev = None
    skip = lambda u: any((Vector((g.P(u,0,0).x, g.P(u,0,0).y)) - Vector(c)).length < 3.6 for c in gaps)
    while u < g.L:
        if not skip(u): g.box('fence', u, u+.035, -.02, .015, 0, 1.75 if int(u/.2) % 2 else 1.9)
        u += .2
    u = 0
    while u < g.L:
        u1 = min(u+2.4, g.L)
        if not skip(u) and not skip(u1) and not skip((u+u1)/2):
            for z in (.18, 1.5): g.box('fence', u, u1, -.05, -.02, z, z+.06)
            g.box('fence', u, u+.09, -.07, .02, 0, 2.0)
        u = u1
def planter(x, y, palm=False):
    beam('PROP_Planters', 'conc', (x,y,0), (x,y,.55), .9, 10, 1.05); beam('PROP_Planters', 'trunk', (x,y,.55), (x,y,.57), .98, 10, caps=True)
    if palm:
        beam('PROP_Plants', 'trunk', (x,y,.5), (x+.15,y,5.2), .2, 8, .13)
        for i in range(11):
            a = i*.571+random.random(); c, s_ = math.cos(a), math.sin(a); m = Vector((x+.15+c*1.3, y+s_*1.3, 5.9)); t = Vector((x+.15+c*2.8, y+s_*2.8, 4.7)); o_ = Vector((x+.15,y,5.2)); w = Vector((-s_*.42, c*.42, 0))
            quad('PROP_Plants', 'leaf', [o_, m-w, t, m+w], out=(0,0,1))
    else:
        for i in range(60):
            p = Vector((x+random.uniform(-.7,.7), y+random.uniform(-.7,.7), random.uniform(.6,1.25)))
            quad('PROP_Plants', 'leaf', [p+Vector((-.25,0,0)), p+Vector((0,-.2,.1)), p+Vector((.25,0,.15)), p+Vector((0,.2,.1))], out=(0,0,1))
for u in range(3, int(fw.L), 7):
    if abs(u-dc) > 6: p = fw.P(u, 3.2, 0); planter(p.x, p.y, u % 2 == 1)
for x, y in ((741,672),(755,682),(784,702),(810,745),(822,772),(827,792)): planter(x, y, True)
for x, y in ((644,665),(647,682),(678,665),(678,678),(766,697)): planter(x, y)
def lamp(x, y, h=11):
    beam('PROP_Lamps', 'alu', (x,y,0), (x,y,h), .16, 8, .09)
    for k in range(4):
        a = k*math.pi/2+.5; e = (x+math.cos(a)*.9, y+math.sin(a)*.9, h); beam('PROP_Lamps', 'alu', (x,y,h-.3), e, .04, 4); abox('PROP_Lamps', 'light', e[0]-.25, e[0]+.25, e[1]-.25, e[1]+.25, h-.05, h+.14)
for x, y in ((771,690),(787,704),(808,737),(823,770),(712,657),(660,650)): lamp(x, y)
for x0 in (652, 670, 688, 706, 724):     # bollards on north lane
    for k in range(3): beam('PROP_Bollards', 'yellow', (x0+k*1.6,810.5,0), (x0+k*1.6,810.5,.8), .11, 8, caps=True)

# ================= convention centre, Coney Park, boulevard stub =================
def venue(pts, H, m, roof, name, band, namecol='white'):
    pts = ccw(pts); poly('BLD_North', roof, pts, H-.2)
    for a, b in zip(pts, pts[1:]+pts[:1]):
        if a[0] < 641 and b[0] < 641:   # closed wall against plaza_west
            Face(a, b, 'BLD_North').wall(m, 0, Face(a, b).L, 0, H); continue
        f = Face(a, b, 'BLD_North'); n = int(f.L//6); w = f.L/n if n else f.L
        holes = [(i*w+.7, (i+1)*w-.7, .05, 3.4) for i in range(n) if i % 2 == 0]; up = [(i*w+1.6, (i+1)*w-1.6, 5.2, H-3.4) for i in range(n) if i % 3 == 1]
        f.wall(m, 0, f.L, 0, H, holes+up)
        for h in holes: f.shop(*h, 1.0); f.box('alu', h[0]-.2, h[1]+.2, 0, .9, 3.55, 3.68)
        for h in up: f.reveal('room', *h, .3); f.plane('glass', *h, -.25); f.box('alu', (h[0]+h[1])/2-.04, (h[0]+h[1])/2+.04, -.25, -.18, h[2], h[3])
        for i in range(n+1): f.box('conc', i*w-.2, i*w+.2, -.05, .18, 0, H)
        f.box(band, 0, f.L, 0, .2, H-2.6, H-.9); f.box('conc', 0, f.L, -.02, .1, 0, .5)
        f.box('alu', -.1, f.L+.1, -.3, .25, H, H+.25)
        if f.L > 28: f.text(namecol, name, f.L/2, H-2.3, 1.15, .25)
    cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
    x0, x1 = min(p[0] for p in pts)+2, max(p[0] for p in pts)-5
    for i in range(min(6, int((x1-x0)//5)+1)): roofunit(x0+i*5, cy+random.uniform(-4,3), H-.2)
venue([(687.7,825.4),(689.9,856.5),(765.9,851.2),(763.7,820.1),(750.1,821)], 12.0, 'panel', 'ribroof', 'CONEY PARK', 'blue', 'yellow')
venue([(770.3,849.7),(810.3,847.6),(848.2,829.7),(848.2,826.1),(840.7,804.1),(835.5,800.4),(811.4,806.5),(805.4,807.8),(768.7,814.9),(766.5,816.6),(768.3,848.5)], 11.0, 'panel', 'conc', 'CENTRO DE CONVENCIONES', 'dark')
venue([(640.25,856),(640.25,829.2),(664.6,827),(667.2,853.4)], 9.0, 'panel', 'ribroof', 'BOULEVARD', 'red')

# ================= assemble, check, export =================
SITE = [(640,644),(715,647),(800,699),(846,774),(850,850),(640,871)]
def inside(x, y): return all((b[0]-a[0])*(y-a[1]) - (b[1]-a[1])*(x-a[0]) >= -.6*math.dist(a,b)*.0 - 1e-6 - .05*math.dist(a,b) for a,b in zip(SITE, SITE[1:]+SITE[:1]))
bad = {}
for (g, m), (V, F, U) in ACC.items():
    n = sum(1 for p in V if p.z < 3 and not inside(p.x, p.y))
    if n: bad[(g,m)] = n
print('OUTSIDE', bad or 'none', 'MINX', round(min(p.x for V, F, U in ACC.values() for p in V), 2))
obs = []
for g_m in list(ACC):
    pass
bym = {}
for (g, m), (V, F, U) in ACC.items():
    kind = 'PROP' if g.startswith('PROP') else 'BLD'; d = bym.setdefault((kind, m), ([], [], [])); off = len(d[0])
    d[0].extend(V); d[1].extend([tuple(i+off for i in f) for f in F]); d[2].extend(U)
for (kind, m), (V, F, U) in bym.items():
    me = bpy.data.meshes.new(f'{kind}_plaza_east_{m}'); me.from_pydata(V, [], F); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c for p in U for c in p]); me.materials.append(MATS[m])
    o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); obs.append(o)
tot = {}
for kind, lab in (('BLD','buildings'), ('PROP','props')):
    bpy.ops.object.select_all(action='DESELECT'); ob = [o for o in obs if o.name.startswith(kind)]; [o.select_set(True) for o in ob]
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/plaza_east_{lab}.glb', use_selection=True, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=85, export_cameras=False, export_lights=False, export_yup=True)
    tot[lab] = sum(len(p.vertices)-2 for o in ob for p in o.data.polygons)
ROAD = [(763,659),(769,671),(775,677),(781,683),(789,690),(796,698),(801,706),(806,713),(810,719),(813,725),(817,734),(822,743),(830,758),(838,774),(841,781),(845,790),(848,796),(862,825),(870,843)]   # OSM Av. Universitaria
def segd(p, a, b):
    a, b, p = Vector(a), Vector(b), Vector((p.x, p.y)); v = b-a; return (p-a-v*max(0,min(1,(p-a).dot(v)/v.length_squared))).length
low = [p for V, F_, U in ACC.values() for p in V if p.z < 3]
print('ROADMIN', round(min(segd(p, a, b) for p in low for a, b in zip(ROAD, ROAD[1:])), 2))
print('EXPORTED', tot, 'materials', len({m for _, m in bym}))
# ---- preview only ----
ground_m = bpy.data.materials.new('ctx'); ground_m.use_nodes = True; ground_m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.09,.09,.09,1)
bpy.ops.mesh.primitive_plane_add(size=600, location=(740,750,-.13)); bpy.context.object.data.materials.append(ground_m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62,.68,.76,1); bg.inputs[1].default_value = .95
s = bpy.data.lights.new('sun','SUN'); s.energy = 2.4; s.angle = .15; so = bpy.data.objects.new('sun', s); sc.collection.objects.link(so); so.rotation_euler = (math.radians(45), math.radians(30), 0)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
pr = bpy.context.preferences.addons['cycles'].preferences
for dt in ('OPTIX','CUDA'):
    try: pr.compute_device_type = dt; pr.get_devices(); [setattr(d,'use',d.type==dt) for d in pr.devices]; sc.cycles.device = 'GPU'; break
    except Exception as e: print(e)
sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.view_settings.view_transform = 'AgX'
CAMS = {'corner': ((762.8,659,2.5), (725,688,9), 90), 'wong': ((801.4,705.7,2.5), (782,719.6,8), 92), 'air': ((900,590,150), (735,750,0), 55),
        'south': ((655,622,3), (700,680,6), 90), 'north': ((730,810.5,2.5), (800,822,5), 90), 'uni45': ((825.8,666.6,2.5), (762.9,744.3,8), 90), 'junction': ((773,693,2.5), (761,709,5), 80), 'near': ((789,711,1.7), (782,722,3.5), 80)}
for v in VIEWS:
    p, t, fov = CAMS[v]; c = bpy.data.cameras.new(v); c.angle = math.radians(fov); c.clip_end = 2000; o = bpy.data.objects.new(v, c); sc.collection.objects.link(o)
    o.location = p; o.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); sc.camera = o; sc.render.filepath = f'{OUT}/RENDER_{v}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', v)
