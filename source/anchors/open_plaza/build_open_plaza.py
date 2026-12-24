"""Open Plaza La Marina (Tottus + Sodimac). Run: blender -b --factory-startup -P build_open_plaza.py -- ROOT samples views"""
import bpy, sys, math, json, random
from mathutils import Vector, geometry
A = sys.argv[sys.argv.index('--') + 1:]; ROOT = A[0]; SAMPLES = int(A[1]); VIEWS = [v for v in A[2].split(',') if v]
HERE = ROOT + '/anchors/open_plaza/'; TEX = HERE + 'tex/'
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

# ---------------- materials ----------------
MATS, TILE = {}, {}
def mat(n, col=(.5,.5,.5), rough=.8, metal=0, tex=None, tile=1.0, emit=0, alpha=1.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col,1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(TEX + tex + '.jpg', check_existing=True); t.links.new(i.outputs[0], b.inputs['Base Color'])
        if emit: t.links.new(i.outputs[0], b.inputs['Emission Color'])
    elif emit: b.inputs['Emission Color'].default_value = (*col,1)
    b.inputs['Emission Strength'].default_value = emit
    m.use_backface_culling = False
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    MATS[n] = m; TILE[n] = tile
for n, ti in (('clad',6),('plaster',8),('soffit',4),('roof',10),('shutter',3),('unit',1.5),('floor',4),('conc',3)):
    mat(n, tex=n, tile=ti, rough=.55 if n in ('clad','shutter','unit') else .9, metal=.25 if n in ('clad','shutter','unit') else 0)
mat('gallery', tex='gallery', rough=.8, emit=.55)
mat('glass', (.09,.13,.16), .06, .3, alpha=.32)
mat('glassd', (.04,.06,.08), .08, .5)
mat('alu', (.50,.52,.54), .4, .8); mat('iron', (.018,.019,.022), .55, .4); mat('white', (.72,.72,.70), .6)
mat('green', (.012,.27,.06), .45, emit=.25); mat('red', (.55,.012,.01), .45, emit=.25); mat('blue', (.012,.07,.38), .45, emit=.25)
mat('yellow', (.75,.45,.02), .6); mat('light', (1,.96,.85), .4, emit=2.2); mat('leaf', (.045,.11,.025), .9); mat('soil', (.09,.055,.035), .95)

# ---------------- geometry accumulator ----------------
ACC = {}
FLIP = [False]     # true while building in the mirrored east-front frames (u runs south->north, o outward)
def quad(g, m, pts, uv=None, keep=False):
    V,F,U = ACC.setdefault((g,m), ([],[],[]))
    if uv is None:
        a,b,c = Vector(pts[0]),Vector(pts[1]),Vector(pts[2]); n = (b-a).cross(c-b)
        if n.length < 1e-9: n = Vector((0,0,1))
        n.normalize(); t = TILE[m]
        if abs(n.z) > .7: uv = [(p[0]/t, p[1]/t) for p in pts]
        else:
            tx = Vector((-n.y, n.x, 0)).normalized(); uv = [((p[0]*tx.x+p[1]*tx.y)/t, p[2]/t) for p in pts]
    if FLIP[0] and not keep: pts, uv = pts[::-1], uv[::-1]
    i = len(V); V += [tuple(p) for p in pts]; F.append(tuple(range(i, i+len(pts)))); U += uv

class Fr:
    """frame on a line a->b: u along, o to the left of a->b (outward for a clockwise outline), z up. Right-handed."""
    def __init__(s, a, b, g='BLD', mirror=False):
        s.a = Vector(a[:2]); d = Vector(b[:2]) - s.a; s.L = d.length; s.d = d.normalized(); s.n = Vector((-s.d.y, s.d.x))*(-1 if mirror else 1); s.g = g
    def p(s, u, o, z): q = s.a + s.d*u + s.n*o; return (q.x, q.y, z)
    def face(s, m, u0, u1, z0, z1, o, uv=None, g=None):   # faces +o
        quad(g or s.g, m, [s.p(u1,o,z0), s.p(u0,o,z0), s.p(u0,o,z1), s.p(u1,o,z1)], uv)
    def box(s, m, u0, u1, o0, o1, z0, z1, g=None, bottom=True):
        g = g or s.g; P = s.p
        quad(g,m,[P(u1,o1,z0),P(u0,o1,z0),P(u0,o1,z1),P(u1,o1,z1)])
        quad(g,m,[P(u0,o0,z0),P(u1,o0,z0),P(u1,o0,z1),P(u0,o0,z1)])
        quad(g,m,[P(u0,o1,z0),P(u0,o0,z0),P(u0,o0,z1),P(u0,o1,z1)])
        quad(g,m,[P(u1,o0,z0),P(u1,o1,z0),P(u1,o1,z1),P(u1,o0,z1)])
        quad(g,m,[P(u0,o0,z1),P(u1,o0,z1),P(u1,o1,z1),P(u0,o1,z1)])
        if bottom: quad(g,m,[P(u0,o1,z0),P(u0,o0,z0),P(u1,o0,z0),P(u1,o1,z0)])

def cyl(g, m, x, y, z0, z1, r, n=10, r1=None, cap=True):
    r1 = r if r1 is None else r1
    ring = lambda rr, z: [(x+rr*math.cos(2*math.pi*i/n), y+rr*math.sin(2*math.pi*i/n), z) for i in range(n)]
    a, b = ring(r, z0), ring(r1, z1)
    for i in range(n): quad(g, m, [a[i], a[(i+1)%n], b[(i+1)%n], b[i]])
    if cap: quad(g, m, b)

def bush(g, x, y, z, r):
    for k in range(3):
        cx, cy, cz = x+random.uniform(-r,r)*.6, y+random.uniform(-r,r)*.6, z+random.uniform(0,r*.5); rr = r*random.uniform(.6,.95)
        T = [(cx+rr,cy,cz),(cx,cy+rr,cz),(cx-rr,cy,cz),(cx,cy-rr,cz)]; top=(cx,cy,cz+rr); bot=(cx,cy,cz-rr*.7)
        for i in range(4):
            quad(g,'leaf',[T[i],T[(i+1)%4],top]); quad(g,'leaf',[T[(i+1)%4],T[i],bot])

FONT = bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf')
def text(g, m, fr, s, ucen, o, z0, width, height, depth=.12):
    """plain lettering centred at ucen on frame fr, facing +o (viewer's left is +u)"""
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = FONT; c.size = 1; c.resolution_u = 3
    ob = bpy.data.objects.new('t', c); sc.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; x0,x1,y0,y1 = min(xs),max(xs),min(ys),max(ys)
    def P(v, d): return fr.p(ucen + (-1 if FLIP[0] else 1)*(width/2 - (v.x-x0)/(x1-x0)*width), o+d, z0 + (v.y-y0)/(y1-y0)*height)
    edges = {}
    for p in me.polygons:
        vs = [me.vertices[i].co for i in p.vertices]
        quad(g, m, [P(v, depth) for v in vs])
        for i,a in enumerate(p.vertices):
            b = p.vertices[(i+1)%len(p.vertices)]; edges.setdefault(frozenset((a,b)), []).append((a,b))
    for e in edges.values():
        if len(e) == 1:
            a,b = e[0]; va,vb = me.vertices[a].co, me.vertices[b].co
            quad(g, m, [P(vb,depth), P(va,depth), P(va,0), P(vb,0)])
    bpy.data.objects.remove(ob); bpy.data.curves.remove(c); bpy.data.meshes.remove(me)

# ---------------- site ----------------
S = [(44.1,480.9),(47.1,486.5),(64.9,477.0),(-10.7,337.7),(-106.4,389.0),(-39.5,512.1),(-18.9,501.1),(-13.2,511.6)]  # clockwise
EAST = Fr(S[3], S[2], mirror=True)        # u: 0 south corner -> 158 north corner; o: toward Av. Brigida
SET = 4.0                      # east wall set back under the roof edge
def cut(a, b, f, o):           # point where segment a-b crosses offset line o of frame f
    a, b = Vector(a), Vector(b); da = (a-f.a).dot(f.n)-o; db = (b-f.a).dot(f.n)-o
    return tuple(a + (b-a)*(da/(da-db)))
def offset_outline(poly, dist):      # move each edge of a clockwise outline inward by dist[i]
    L = []
    for i in range(len(poly)):
        p, q = Vector(poly[i]), Vector(poly[(i+1)%len(poly)]); d = (q-p).normalized(); inn = Vector((d.y, -d.x))
        L.append((p+inn*dist[i], d))
    out = []
    for i in range(len(poly)):
        (p,d), (q,e) = L[i-1], L[i]; k = d.x*e.y-d.y*e.x
        out.append(tuple(q) if abs(k) < 1e-6 else tuple(p + d*(((q-p).x*e.y-(q-p).y*e.x)/k)))
    return out
W = offset_outline(S, [SET if i == 2 else .7 for i in range(len(S))])   # wall outline
P2, P3 = W[2], W[3]
H = 12.0                                           # flat roof height
FRONT = Fr(P3, P2, mirror=True)
u_of = lambda s: s - (Vector(P3)-EAST.a).dot(EAST.d)   # s (metres from south corner of outline) -> u on FRONT

def flat(g, m, poly, z, up=True):
    tris = geometry.tessellate_polygon([[Vector((p[0],p[1],0)) for p in poly]])
    for t in tris:
        pts = [(poly[i][0], poly[i][1], z) for i in t]
        a,b,c = [Vector(p) for p in pts]
        if ((b-a).cross(c-a).z > 0) != up: pts.reverse()
        quad(g, m, pts, keep=True)

# ---------------- east front ----------------
FLIP[0] = True
F = FRONT
TOP_WALL = 11.5
def canz(s): return 14.4 + 2.6*max(0,min(1,s/158.5))     # underside of the big roof, rising to the north
# openings (u0,u1,height)
atr = (u_of(116), u_of(149)); tot = (u_of(52), u_of(68)); sod = (u_of(79), u_of(93))
opens = [(tot[0], tot[1], 4.6), (sod[0], sod[1], 4.6), (atr[0], atr[1], TOP_WALL)]
cur = 0.0
for u0,u1,h in opens:
    F.face('clad', cur, u0, 0, TOP_WALL, 0)
    if h < TOP_WALL: F.face('clad', u0, u1, h, TOP_WALL, 0)
    cur = u1
F.face('clad', cur, F.L, 0, TOP_WALL, 0)
def outside_open(u0,u1,z): return not any(u1 > a-.3 and u0 < b+.3 and z < h+.3 for a,b,h in opens)
u = 0.0
while u < F.L-.1:
    v = min(u+4.0, F.L)
    if outside_open(u,v,0):
        F.box('conc', u, v, 0, .12, 0, .65, bottom=False)
    for z in (3.4, 5.9, 8.4):
        if outside_open(u,v,z) and not (u_of(74) < v and u < u_of(100) and z > 4) and not (u_of(22) < v and u < u_of(48) and z > 4): F.box('alu', u, v, 0, .07, z, z+.09)
    u = v
for a,b in ((0, atr[0]), (atr[1], F.L)): F.box('alu', a, b, -.05, .22, TOP_WALL-.15, TOP_WALL+.15)
# ground level details on the blind stretches: vent louvres, service doors, drain pipes, lamps
for s in range(8, 112, 9):
    u = u_of(s)
    if not outside_open(u-1.2, u+1.2, 0): continue
    k = (s//9) % 3
    if k == 0:
        F.box('iron', u-.75, u+.75, 0, .08, 0, 2.45); F.box('shutter', u-.65, u+.65, .08, .1, .05, 2.35); F.box('alu', u+.35, u+.5, .1, .16, 1.0, 1.08); F.box('light', u-.25, u+.25, 0, .2, 2.7, 2.85)
    elif k == 1:
        F.box('alu', u-.9, u+.9, 0, .1, 1.1, 2.3)
        for j in range(7): F.box('iron', u-.82, u+.82, .1, .13, 1.18+j*.15, 1.24+j*.15)
    else:
        F.box('alu', u-.07, u+.07, 0, .16, 0, TOP_WALL); [F.box('iron', u-.12, u+.12, 0, .19, z, z+.08) for z in (1,4,7,10)]
# clerestory glass band under the big roof, set back 1.5 m
k = 0.0
while k < atr[0]-.01:
    k1 = min(k+2.4, atr[0])
    quad('BLD','glassd',[F.p(k1,-1.5,TOP_WALL),F.p(k,-1.5,TOP_WALL),F.p(k,-1.5,canz(k-u_of(0))),F.p(k1,-1.5,canz(k1-u_of(0)))]); k = k1
flat('BLD','roof', [F.p(0,0,0)[:2], F.p(atr[0],0,0)[:2], F.p(atr[0],-1.5,0)[:2], F.p(0,-1.5,0)[:2]], TOP_WALL)
u = 0.0
while u < atr[0]:
    s = u - u_of(0); F.box('white', u-.05, u+.05, -1.5, -1.38, TOP_WALL, canz(s)); u += 2.4
for z in (TOP_WALL+1.5,): F.box('white', 0, atr[0], -1.5, -1.4, z, z+.08)

def gallery(u0, u1, h, depth, fz=0.0):
    F.face('gallery', u0, u1, fz, h, -depth, [(0,0),(1,0),(1,1),(0,1)])
    quad('BLD','floor',[F.p(u0,0,fz+.02),F.p(u1,0,fz+.02),F.p(u1,-depth,fz+.02),F.p(u0,-depth,fz+.02)])
    quad('BLD','white',[F.p(u0,-depth,h),F.p(u1,-depth,h),F.p(u1,0,h),F.p(u0,0,h)])
    quad('BLD','white',[F.p(u0,0,fz),F.p(u0,-depth,fz),F.p(u0,-depth,h),F.p(u0,0,h)])
    quad('BLD','white',[F.p(u1,-depth,fz),F.p(u1,0,fz),F.p(u1,0,h),F.p(u1,-depth,h)])
    for o in (-1.5,-3.5,-5.5,-7.5):
        if -o < depth: F.box('light', u0+.5, u1-.5, o-.12, o+.12, h-.08, h-.02)
def checkouts(u0, u1, o=-4.5):
    u = u0+1.5
    while u < u1-1.5:
        F.box('green', u-.45, u+.45, o-1.3, o+1.3, 0, .9); F.box('iron', u-.35, u+.35, o-1.2, o+.6, .9, .94)
        F.box('alu', u-.04, u+.04, o+1.0, o+1.08, .9, 2.0); F.box('green', u-.28, u+.28, o+.98, o+1.1, 2.0, 2.4); F.box('iron', u-.25, u+.25, o+.3, o+.4, .94, 1.35)
        u += 2.7
def doors(u0, u1, h, o=0.0, fz=0.0):
    n = max(2, round((u1-u0)/1.8)); w = (u1-u0)/n
    for i in range(n+1): F.box('alu', u0+i*w-.05, u0+i*w+.05, o-.06, o+.06, fz, h)
    for z in (fz, fz+2.6, h-.1): F.box('alu', u0, u1, o-.05, o+.05, z, z+.1)
    for i in range(n):
        F.face('glass', u0+i*w, u0+(i+1)*w, fz, 2.6, o); F.box('alu', u0+i*w+w*.82, u0+i*w+w*.86, o+.05, o+.12, fz+.85, fz+1.45)
    F.face('glass', u0, u1, 2.7, h-.1, o)

for (u0,u1,h) in opens[:2]:
    gallery(u0, u1, h, 8.5); doors(u0, u1, h); checkouts(u0, u1)
    for e in (u0-.25, u1+.25): F.box('alu', e-.25, e+.25, -.1, .3, 0, h+.2)
    # flat entrance canopy, glass top on steel ribs, hung on tie rods
    u = u0-.5
    while u <= u1+.51:
        F.box('iron', u-.06, u+.06, 0, 2.6, h+.25, h+.45)
        a, b = Vector(F.p(u,2.4,h+.45)), Vector(F.p(u,.05,h+2.0)); t = F.d.to_3d()*.03
        quad('BLD','alu',[a-t,a+t,b+t,b-t]); u += (u1-u0+1)/5
    F.box('glassd', u0-.5, u1+.5, 0, 2.7, h+.45, h+.52); F.box('alu', u0-.5, u1+.5, 2.6, 2.75, h+.2, h+.5)

# atrium: full height glazing with the long bright gallery behind and an upper floor
u0,u1 = atr
for k in range(2): gallery(u0+k*(u1-u0)/2, u0+(k+1)*(u1-u0)/2, 5.4, 10)
checkouts(u0+1, u1-9, -6)
F.box('white', u0, u1, -3.2, -.5, 5.4, 5.75)                 # upper walkway slab edge
F.face('white', u0, u1, 5.75, 11.6, -10)
for k in range(int((u1-u0)/3)): F.box('glassd', u0+k*3+.4, u0+k*3+2.6, -10, -9.9, 6.0, 8.6); F.box('light', u0+k*3+.6, u0+k*3+2.4, -9.9, -9.86, 9.2, 9.35); F.box('alu', u0+k*3+1.45, u0+k*3+1.55, -3.3, -3.2, 5.75, 6.85)
F.box('alu', u0, u1, -3.3, -3.2, 6.85, 6.93)
for e, sgn in ((u0,1),(u1,-1)):
    F.box('white', e-.05, e+.05, -10, 0, 5.4, 11.6)
F.box('white', u0, u1, -10, -.4, 11.55, 11.65)
u = u0
while u < u1-.1:
    v = min(u+2.2, u1); s = u - u_of(0)
    F.box('alu', u-.05, u+.05, -.08, .08, 0, canz(s))
    for z in (3.0, 5.6, 8.4, 11.3, 13.6): F.box('alu', u, v, -.05, .05, z, z+.1)
    F.face('glass', u, v, 0, 3.0, 0)
    F.face('glass', u, v, 3.1, canz(s), 0)
    u = v
F.box('alu', u1-.06, u1+.06, -.08, .08, 0, canz(u1-u_of(0)))
F.face('clad', u1, F.L, TOP_WALL, 17.0, 0)
F.box('iron', u0+13, u0+18, -.1, .25, 3.0, 3.25)
# exterior stair up to the first floor door, 20 risers of 0.18
sx = u0 + 1.0
for i in range(20): F.box('conc', sx+i*.32, sx+(i+1)*.32, .5, 2.3, 0 if i < 6 else (i-2)*.18-.3, (i+1)*.18, bottom=True)
F.box('conc', sx+6.4, sx+9.4, .1, 2.3, 3.3, 3.6); F.box('iron', sx+6.9, sx+8.5, -.02, .12, 3.6, 5.9); F.face('glass', sx+7.0, sx+8.4, 3.7, 5.8, .13)
for i in range(0, 21, 2):
    z = i*.18; uu = sx+i*.32
    F.box('alu', uu-.02, uu+.02, 2.24, 2.3, z, z+1.05)
quad('BLD','alu',[F.p(sx,2.27,1.0),F.p(sx+6.4,2.27,4.6),F.p(sx+6.4,2.27,4.68),F.p(sx,2.27,1.08)])
F.box('alu', sx+6.4, sx+9.4, 2.24, 2.32, 4.6, 4.68)
for uu in (sx+7.4, sx+9.3): F.box('alu', uu-.03, uu+.03, 2.22, 2.3, 3.6, 4.6)
F.box('iron', sx+9.1, sx+9.3, .2, .4, 0, 3.3)

# big dark roof wing over the east front, tapered thin edge, outer edge = OSM outline
N_ = 16
def wp(s, o, z): return EAST.p(s, o, z)
tip = EAST.L
for i in range(N_):
    a, b = tip*i/N_, tip*(i+1)/N_; za, zb = canz(a), canz(b)
    quad('BLD','soffit',[wp(a,0,za),wp(a,-16,za),wp(b,-16,zb),wp(b,0,zb)])                      # underside
    quad('BLD','roof',[wp(a,0,za+.35),wp(b,0,zb+.35),wp(b,-16,zb+.9),wp(a,-16,za+.9)])          # top
    quad('BLD','iron',[wp(b,0,zb),wp(b,0,zb+.35),wp(a,0,za+.35),wp(a,0,za)])                    # outer fascia
    quad('BLD','iron',[wp(a,-16,za),wp(a,-16,za+.9),wp(b,-16,zb+.9),wp(b,-16,zb)])
for s, o in ((0,1),(tip,-1)):
    z = canz(s); pts=[wp(s,0,z),wp(s,-16,z),wp(s,-16,z+.9),wp(s,0,z+.35)]
    quad('BLD','iron', pts if o>0 else pts[::-1])
s = 3.0
while s < 156:
    if s < 116:                 # above the grey wall only, standing on the clerestory ledge
        x,y,_ = wp(s,-4.7,0); cyl('BLD','white', x, y, TOP_WALL, canz(s), .24, 8, cap=False)
    elif abs(s-117) > 3:        # full height at the glazed bay, not in the stair foot
        x,y,_ = wp(s,-3.3,0); cyl('BLD','white', x, y, 0, canz(s), .24, 10, cap=False); cyl('BLD','conc', x, y, 0, .5, .36, 10)
    x2,y2,_ = wp(s,-1.2,0); cyl('BLD','light', x2, y2, canz(s)-.07, canz(s)-.02, .22, 8)
    s += 9.5
# side fill above the flat roof under the wing
for s in (0.2, atr[0]+u_of(0)*-1 + 0 if False else 0.2,):
    quad('BLD','clad',[wp(s,-4,H),wp(s,-16,H),wp(s,-16,canz(s)+.5),wp(s,-4,canz(s))])
s = tip-.3; quad('BLD','clad',[wp(s,-16,H),wp(s,-4,H),wp(s,-4,canz(s)),wp(s,-16,canz(s)+.5)])
for i in range(N_):
    a, b = 1+(tip-2)*i/N_, 1+(tip-2)*(i+1)/N_
    quad('BLD','clad',[wp(a,-15.8,H),wp(b,-15.8,H),wp(b,-15.8,canz(b)+.8),wp(a,-15.8,canz(a)+.8)])

# signs on the east front
def sodimac(fr, uc, o, z, w, g='BLD'):
    text(g,'red', fr, 'SODIMAC', uc, o, z+w*.14, w, w*.17)
    text(g,'blue', fr, 'HOMECENTER', uc, o, z, w, w*.105)
def tottus(fr, uc, o, z, w, g='BLD'):
    text(g,'green', fr, 'Tottus', uc, o, z, w, w*.27, .18)
sodimac(F, u_of(87), .09, 5.3, 19)
tottus(F, u_of(35), .09, 5.2, 19)
tottus(F, u_of(60), .09, 7.2, 8); sodimac(F, u_of(132), .1, 11.8, 9) if False else None

# ---------------- other walls ----------------
FLIP[0] = False
def shutter_door(fr, u, w, h, z=0):
    fr.box('iron', u-w/2-.15, u+w/2+.15, 0, .1, z, z+h+.15); fr.box('shutter', u-w/2, u+w/2, .1, .14, z, z+h); fr.box('unit', u-w/2-.1, u+w/2+.1, 0, .45, z+h, z+h+.45)
    for e in (u-w/2-.5, u+w/2+.5): cyl('BLD','yellow', *fr.p(e,.55,0)[:2], 0, 1.0, .11, 8)
def vent(fr, u, z, w=1.8, h=1.1):
    fr.box('alu', u-w/2, u+w/2, 0, .1, z, z+h)
    for j in range(int(h/.18)): fr.box('iron', u-w/2+.08, u+w/2-.08, .1, .13, z+.07+j*.18, z+.14+j*.18)
def wall(fr, style):
    L = fr.L
    fr.face('plaster', 0, L, 0, H, 0); fr.face('clad', 0, L, .7, 3.2, .03); fr.face('clad', 0, L, 9.9, 11.0, .03); fr.box('conc', 0, L, 0, .1, 0, .7, bottom=False)
    fr.box('alu', 0, L, -.3, .12, H+.5, H+.62); fr.face('plaster', 0, L, H, H+.55, 0); fr.face('plaster', 0, L, H, H+.55, -.25) if False else None
    quad('BLD','plaster',[fr.p(0,-.25,H),fr.p(L,-.25,H),fr.p(L,-.25,H+.55),fr.p(0,-.25,H+.55)])
    n = max(1, int(L/9.0)); step = L/n
    for i in range(n+1):
        u = min(max(i*step,.3), L-.3); fr.box('plaster', u-.3, u+.3, 0, .28, .7, H+.3)
    if L < 25: n_ = n
    for i in range(n):
        u = (i+.5)*step
        if step < 5: continue
        if style == 'service':
            k = i % 5
            if k in (1,2): shutter_door(fr, u, 3.6, 4.0)
            elif k == 3: shutter_door(fr, u, 1.3, 2.4); vent(fr, u, 4.2)
            else: vent(fr, u, 2.0, 2.4, 1.3); vent(fr, u, 8.6)
        else:
            k = i % 4
            if k == 0: shutter_door(fr, u, 1.4, 2.4)
            elif k == 1: vent(fr, u, 7.8, 2.6, 1.2)
            elif k == 2: fr.box('light', u-.3, u+.3, 0, .25, 4.6, 4.8); vent(fr, u, 1.2, 1.2, .9)
        if i % 3 == 0:
            e = i*step+.6; fr.box('alu', e, e+.14, 0, .18, 0, H+.4)
        fr.box('alu', u-step/2+.3, u+step/2-.3, 0, .05, 6.4, 6.52)
E_ = [(i, (i+1) % len(W)) for i in range(len(W))]
for i,j in E_:
    if i == 2: continue    # east front handled above
    fr = Fr(W[i], W[j])
    if i == 7:             # longest north face: handled below
        continue
    wall(fr, 'service' if i in (3,4) else 'side')
# north face toward La Marina: second entrance (guessed)
NF = Fr(W[7], W[0]); L = NF.L
nu0, nu1 = L*.40, L*.62
for a,b,h0 in ((0,nu0,0),(nu0,nu1,4.6),(nu1,L,0)):
    NF.face('plaster', a, b, h0, H, 0)
    if h0 == 0: NF.box('conc', a, b, 0, .1, 0, .7, bottom=False)
NF.face('plaster', 0, L, H, H+.55, 0); NF.box('alu', 0, L, -.3, .12, H+.5, H+.62)
quad('BLD','plaster',[NF.p(0,-.25,H),NF.p(L,-.25,H),NF.p(L,-.25,H+.55),NF.p(0,-.25,H+.55)])
NF.face('clad', 1, L-1, 5.8, 11.0, .06)
for u in [1+i*(L-2)/8 for i in range(9)]: NF.box('plaster', u-.3, u+.3, 0, .3, 0 if not nu0 < u < nu1 else 5.2, H+.3)
tmp = F; F = NF
gallery(nu0, nu1, 4.6, 7); doors(nu0, nu1, 4.6); checkouts(nu0, nu1, -4)
F = tmp
NF.box('glassd', nu0-.5, nu1+.5, 0, 2.6, 5.0, 5.1); NF.box('alu', nu0-.5, nu1+.5, 2.45, 2.65, 4.75, 5.05)
for u in (nu0-.3, (nu0+nu1)/2, nu1+.3): NF.box('iron', u-.06, u+.06, 0, 2.5, 4.8, 5.0)
tottus(NF, L*.80, .33, 7.0, 11); sodimac(NF, L*.20, .33, 6.4, 13)
for u in (6, 15, L-15, L-6): shutter_door(NF, u, 1.4, 2.4) if u < 8 or u > L-8 else vent(NF, u, 1.3, 2.2, 1.2)

# ---------------- roof ----------------
flat('BLD','roof', W, H)
def inpoly(p, poly):
    c = False
    for i in range(len(poly)):
        a,b = poly[i], poly[(i+1)%len(poly)]
        if (a[1]>p[1]) != (b[1]>p[1]) and p[0] < a[0]+(p[1]-a[1])/(b[1]-a[1])*(b[0]-a[0]): c = not c
    return c
def segd(p,a,b):
    ax,ay = b[0]-a[0], b[1]-a[1]; t = max(0,min(1,((p[0]-a[0])*ax+(p[1]-a[1])*ay)/(ax*ax+ay*ay+1e-9)))
    return math.dist(p[:2], (a[0]+ax*t, a[1]+ay*t))
def polyd(p, poly): return min(segd(p, poly[i], poly[(i+1)%len(poly)]) for i in range(len(poly)))
def rbox(m, s, o, ls, lo, z0, z1): EAST.box(m, s-ls/2, s+ls/2, o-lo/2, o+lo/2, z0, z1, bottom=False)
FLIP[0] = True
s = 10.0
while s < 155:
    o = -23.0
    while o > -112:
        x,y,_ = EAST.p(s,o,0)
        if inpoly((x,y), W) and polyd((x,y), W) > 4:
            rbox('iron', s, o, 3.4, 2.4, H, H+.25); rbox('unit', s, o, 3.0, 2.0, H+.25, H+1.55)
            for ds in (-.75,.75):
                cx,cy,_ = EAST.p(s+ds,o,0); cyl('BLD','iron', cx,cy, H+1.55, H+1.72, .55, 10)
            rbox('alu', s+2.4, o, 1.8, .5, H+.35, H+.75)
        o -= 13.0
    s += 10.5
for o in (-29.5,-55.5,-81.5):
    s = 14.0
    while s < 145:
        x,y,_ = EAST.p(s,o,0); x2,y2,_ = EAST.p(s+9,o,0)
        if inpoly((x,y),W) and inpoly((x2,y2),W) and polyd((x,y),W)>3 and polyd((x2,y2),W)>3:
            rbox('alu', s+4.5, o, 9, .7, H+.3, H+.9); rbox('glassd', s+4.5, o-4, 7, 1.8, H, H+.4)
        s += 21.0

# ---------------- props: every one checked against streets, neighbours and the 25 m band ----------------
osm = json.load(open(ROOT+'/data/osm_sanmiguel.json', encoding='utf-8'))['elements']
def xy(q): return ((q['lon']+77.0885)*111320*math.cos(math.radians(12.0835)), (q['lat']+12.0835)*110574)
NODES = {e['id']: e for e in osm if e['type']=='node'}
ROADS, HOUSES = [], []
for e in osm:
    if e['type'] != 'way': continue
    t = e.get('tags', {}); g = [xy(q) for q in e['geometry']] if 'geometry' in e else [xy(NODES[n]) for n in e.get('nodes',[]) if n in NODES]
    if len(g) < 2 or min(math.dist(g[k], (-20,425)) for k in range(len(g))) > 600: continue
    if 'highway' in t:
        hw = {'footway':1.0,'pedestrian':1.5,'service':3.0,'residential':4.5,'tertiary':6,'secondary':7,'primary':9,'trunk':11}.get(t['highway'], 3.0)
        ROADS += [(a,b,hw) for a,b in zip(g,g[1:])]
    elif 'building' in t and e.get('id') != 201624518: HOUSES.append(g[:-1])
REJ = {}
def clear(x, y, r, tag='?'):
    p = (x,y)
    ok = not inpoly(p, S) and polyd(p,S) + r <= 25 and polyd(p,S) >= r*.3 and all(segd(p,a,b) >= hw + r for a,b,hw in ROADS) and all(not inpoly(p,h) and polyd(p,h) > r for h in HOUSES)
    if not ok: REJ[tag] = REJ.get(tag,0)+1
    return ok
def local_clear(fr, u, o, lu, lo, tag):   # footprint lu x lo, sampled
    pts = [fr.p(u+a*lu/2, o+b*lo/2, 0) for a in (-1,-.5,0,.5,1) for b in (-1,0,1)]
    return all(clear(p[0], p[1], .1, tag) for p in pts)

PE = Fr(S[3], S[2], 'PROP', mirror=True)
def planter(fr, u, o, l=2.6, d=.7):
    fr.box('conc', u-l/2, u+l/2, o-d/2, o+d/2, 0, .55, bottom=False); fr.box('soil', u-l/2+.08, u+l/2-.08, o-d/2+.08, o+d/2-.08, .55, .57, bottom=False)
    for k in range(3): x,y,_ = fr.p(u-l/3+k*l/3, o, 0); bush(fr.g, x, y, .82, .34)
def bollard(fr, u, o):
    x,y,_ = fr.p(u,o,0); cyl(fr.g,'yellow',x,y,0,.95,.09,8); cyl(fr.g,'iron',x,y,.62,.74,.095,8,cap=False)
def lamp(fr, u, o):
    x,y,_ = fr.p(u,o,0)
    if not clear(x,y,.6,'lamp'): return
    cyl('PROP','conc',x,y,0,.5,.3,8); cyl('PROP','alu',x,y,.5,9,.11,8,.07)
    fr.box('iron', u-.9, u+.9, o-.08, o+.08, 8.9, 9.02, g='PROP')
    for s in (-1,1): fr.box('iron', u+s*.9-.3, u+s*.9+.3, o-.22, o+.22, 8.8, 9.05, g='PROP'); fr.box('light', u+s*.9-.24, u+s*.9+.24, o-.17, o+.17, 8.76, 8.8, g='PROP')
def trolley(fr, u, o):
    g = fr.g
    for du in (-.27,.27):
        for o0,o1,z in ((-.45,.45,.95),(-.38,.42,.55),(-.45,.4,.22)): fr.box('alu', u+du-.012, u+du+.012, o+o0, o+o1, z, z+.025, bottom=False)
        for oo in (-.4,.38): fr.box('alu', u+du-.012, u+du+.012, o+oo-.012, o+oo+.012, .1, .97, bottom=False); fr.box('iron', u+du-.03, u+du+.03, o+oo-.05, o+oo+.05, 0, .1, bottom=False)
    for oo in (-.42,.0,.4): fr.box('alu', u-.27, u+.27, o+oo-.01, o+oo+.01, .57, .59, bottom=False)
    fr.box('green', u-.3, u+.3, o+.44, o+.5, 1.0, 1.05)
def shelter(fr, u, o, l=6.0, d=2.6):
    if not local_clear(fr, u, o, l, d, 'shelter'): return
    for du in (-l/2+.1, l/2-.1):
        for do in (-d/2+.1, d/2-.1): fr.box('alu', u+du-.05, u+du+.05, o+do-.05, o+do+.05, 0, 2.35)
    fr.box('alu', u-l/2, u+l/2, o-d/2, o+d/2, 2.35, 2.45); fr.box('glassd', u-l/2+.05, u+l/2-.05, o-d/2+.05, o+d/2-.05, 2.45, 2.5); fr.box('green', u-l/2, u+l/2, o+d/2-.04, o+d/2+.04, 2.2, 2.45)
    for du in (-l/2+.1, 0, l/2-.1): fr.box('alu', u+du-.03, u+du+.03, o-d/2+.1, o+d/2-.1, .95, 1.01)
    for k in range(6): trolley(fr, u-l/2+.9+k*.55, o) if False else trolley(fr, u-l/2+.7+k*.75, o)

# planters and bollards hugging the east front (the drive lane starts about 1 m outside the roof edge)
s = 6.0
while s < 154:
    u = s
    if not (50 < s < 71 or 77 < s < 95 or 115 < s < 135) and local_clear(PE, u, .35, 2.6, .5, 'planter'): planter(PE, u, .35, 2.6, .55)
    s += 9.5
for a,b in ((51,69),(78,94)):
    s = a
    while s <= b:
        if clear(*PE.p(s,.5,0)[:2], .1, 'bollard'): bollard(PE, s, .5)
        s += 1.6
# parking strip between the lane and the aisle
for s in (30, 72, 104): shelter(PE, s, 9.0)
for s in range(12, 160, 22): lamp(PE, s, 9.0)
for s in range(18, 160, 8):
    x,y,_ = PE.p(s, 9.0, 0)
    if not (25 < s < 36 or 66 < s < 78 or 98 < s < 110 or (s-12) % 22 < 3) and clear(x,y,1.3,'wheelstop'):
        PE.box('conc', s-.9, s+.9, 8.6, 8.85, 0, .13, g='PROP'); PE.box('yellow', s-.9, s+.9, 8.58, 8.6, .02, .11, g='PROP')
# street fence on a low wall toward Av. Brigida, grass and shrubs behind
FO = 21.0; s = 0.0
while s < 158:
    if local_clear(PE, s+1.25, FO-.8, 2.5, 2.2, 'fence'):
        PE.box('conc', s, s+2.5, FO-.12, FO+.12, 0, .5, g='PROP', bottom=False)
        PE.box('iron', s, s+.09, FO-.05, FO+.05, .5, 2.65, g='PROP', bottom=False)
        for z in (.72, 2.25): PE.box('iron', s, s+2.5, FO-.025, FO+.025, z, z+.06, g='PROP')
        PE.box('green', s, s+2.5, FO+.12, FO+.14, .34, .46, g='PROP')
        for k in range(1,11):
            uu = s+k*2.5/11; PE.box('iron', uu-.016, uu+.016, FO-.016, FO+.016, .5, 2.55, g='PROP', bottom=False)
        quad('PROP','leaf',[PE.p(s,FO-.12,.03),PE.p(s+2.5,FO-.12,.03),PE.p(s+2.5,FO-1.8,.03),PE.p(s,FO-1.8,.03)][::-1])
        if int(s/2.5) % 3 == 0: x,y,_ = PE.p(s+1.2, FO-1.0, 0); bush('PROP', x, y, .5, .65)
    s += 2.5
# north and west lamps
FLIP[0] = False
for fr_, n in ((Fr(W[7], W[0], 'PROP'), 4), (Fr(S[4], S[5], 'PROP'), 5), (Fr(S[3], S[4], 'PROP'), 4)):
    for k in range(n):
        for o in (9.0, 6.0, 14.0, 18.0):
            x,y,_ = fr_.p((k+.5)*fr_.L/n, o, 0)
            if clear(x,y,.6,'lamp-alt'): lamp(fr_, (k+.5)*fr_.L/n, o); break
# roadside totem near the north-east corner
def totem():
    FLIP[0] = True
    for s, o in ((150,19),(140,19),(128,19),(100,19),(155,17),(62,19),(20,19)):
        if local_clear(PE, s, o, 1.2, 4.2, 'totem'):
            tx, ty, _ = PE.p(s,o,0); d = PE.d; nn = PE.n
            for sgn, a, b in ((1, (s, o-2.0), (s, o+2.0)),):
                pass
            PE.box('conc', s-.55, s+.55, o-2.05, o+2.05, 0, .6, g='PROP', bottom=False)
            for oo in (o-1.5, o+1.5): PE.box('alu', s-.2, s+.2, oo-.2, oo+.2, .6, 4.0, g='PROP')
            PE.box('white', s-.3, s+.3, o-1.9, o+1.9, 4.0, 8.0, g='PROP'); PE.box('white', s-.3, s+.3, o-1.9, o+1.9, 8.2, 11.6, g='PROP'); PE.box('green', s-.34, s+.34, o-1.95, o+1.95, 11.6, 12.0, g='PROP')
            # two faces, read from north and from south along the avenue
            north = Fr(PE.p(s,o-1.9,0), PE.p(s,o+1.9,0)); south = Fr(PE.p(s,o+1.9,0), PE.p(s,o-1.9,0))
            FLIP[0] = False
            for f in (north, south):
                f.g = 'PROP'; off = .31
                tottus(f, 1.9, off, 9.2, 3.2, 'PROP'); sodimac(f, 1.9, off, 5.0, 3.3, 'PROP')
            return (s,o)
    return None
TOT = totem(); print('TOTEM', TOT, 'REJECTED', REJ)

# ---------------- objects, export, renders ----------------
for (g,m),(V,Fc,U) in ACC.items():
    me = bpy.data.meshes.new(f'{g}_{m}'); me.from_pydata(V, [], Fc); me.update()
    uvl = me.uv_layers.new(name='UVMap'); flatuv = [c for uv in U for c in uv]; uvl.data.foreach_set('uv', flatuv)
    me.materials.append(MATS[m]); ob = bpy.data.objects.new(f'{g}_open_plaza_{m}', me); sc.collection.objects.link(ob)
out = HERE.rstrip('/'); sizes = {}
for tag, lab in (('BLD_','buildings'),('PROP_','props')):
    bpy.ops.object.select_all(action='DESELECT'); obs = [o for o in sc.objects if o.name.startswith(tag)]; [o.select_set(True) for o in obs]
    bpy.ops.export_scene.gltf(filepath=f'{out}/open_plaza_{lab}.glb', use_selection=True, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=85, export_cameras=False, export_lights=False, export_yup=True)
    sizes[lab] = sum(len(p.vertices)-2 for o in obs for p in o.data.polygons)
bad = sum(1 for (g,m),(V,_,_) in ACC.items() if g=='BLD' for v in V if v[2] < 3 and not inpoly(v,S) and polyd(v,S) > .15)
print('EXPORTED', sizes, 'materials', len({m for _,m in ACC}), 'BLD ground verts outside site', bad)
# render-only ground
mat('road', (.06,.06,.063), .9); mat('pave', (.23,.22,.2), .9)
def plane(m, pts, z): me = bpy.data.meshes.new('g'); me.from_pydata([(p[0],p[1],z) for p in pts], [], [list(range(len(pts)))]); me.materials.append(MATS[m]); sc.collection.objects.link(bpy.data.objects.new('GROUND', me))
plane('pave', [(-600,0),(500,0),(500,900),(-600,900)], -.03)
for i,(a,b,hw) in enumerate(ROADS):
    f = Fr(a,b)
    if f.L > .5 and hw > 1.2: plane('road', [f.p(0,-hw*.85,0)[:2], f.p(f.L,-hw*.85,0)[:2], f.p(f.L,hw*.85,0)[:2], f.p(0,hw*.85,0)[:2]], -.02 + (i%7)*.001)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.66,.71,.78,1); bg.inputs[1].default_value = .95
sl = bpy.data.lights.new('sun','SUN'); sl.energy = 2.4; sl.angle = .15; sl.color = (1,.95,.87); so = bpy.data.objects.new('sun', sl); sc.collection.objects.link(so); so.rotation_euler = (math.radians(42), math.radians(30), 0)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 8
pr = bpy.context.preferences.addons['cycles'].preferences
for dt in ('OPTIX','CUDA'):
    try: pr.compute_device_type = dt; pr.get_devices(); [setattr(d,'use',d.type==dt) for d in pr.devices]; sc.cycles.device = 'GPU'; break
    except Exception as e: print(dt, e)
sc.render.resolution_x, sc.render.resolution_y = 960, 600
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = .25
def cam(name, pos, heading, pitch, vfov):     # heading compass degrees
    c = bpy.data.cameras.new(name); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(vfov); c.clip_end = 2000
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); o.location = pos; o.rotation_euler = (math.radians(90+pitch), 0, math.radians(-heading)); return o
def at(s, o, z): return EAST.p(s,o,z)
def head(a, b): return math.degrees(math.atan2(b[0]-a[0], b[1]-a[1])) % 360
C = {'photo': ((85.1,434.0,2.5), 293, 4, 90)}
p = at(48, 14, 1.7); C['eye'] = (p, head(p, at(62,-6,1.7)), 10, 70)
p = at(152, 15, 1.7); C['atrium'] = (p, head(p, at(122,-4,1.7)), 12, 75)
C['aerial'] = ((150, 300, 130), head((150,300), (-25,425)), -34, 55)
C['north'] = ((15, 578, 18), head((15,578), (-25,495)), -5, 70)
C['back'] = ((-150, 400, 14), head((-150,400), (-60,440)), -3, 70)
for n in VIEWS:
    sc.camera = cam(n, *C[n]); sc.render.filepath = f'{out}/log/R_{n}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', n)
