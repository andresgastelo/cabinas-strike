#!/usr/bin/env python3
"""Street kit: builds a street from a lots JSON, with the owner's rendering rules.

Usage: python street_kit.py LOTS.json OUT_DIR [--samples N] [--res W H] [--blend]
Needs Blender's `bpy` (pip install bpy). Original geometry and procedural
materials only: no Google imagery or third-party textures are loaded.

Every lot in the JSON carries `source` and `confidence`. The builder refuses a
lot without them, so estimated facades can never pass silently as surveyed ones.
"""
import argparse, json, math, os, random
import bpy, bmesh
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- materials
class NT:
    """Small helper for shader graphs."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True
        s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']
        s.pos = s.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    def link(s, a, b): s.t.links.new(a, b)
    def put(s, sock, v):
        if hasattr(v, 'links'): s.link(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and sock.type == 'RGBA': sock.default_value = (*v, 1)
        else: sock.default_value = v
    def map(s, scale):
        n = s.t.nodes.new('ShaderNodeMapping'); s.link(s.pos, n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale if isinstance(scale, tuple) else (scale,)*3
        return n.outputs[0]
    def noise(s, scale, detail=6, rough=.6, vec=None):
        n = s.t.nodes.new('ShaderNodeTexNoise'); s.put(n.inputs['Vector'], vec or s.pos)
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough; return n.outputs[0]
    def cracks(s, scale):
        n = s.t.nodes.new('ShaderNodeTexVoronoi'); n.feature = 'DISTANCE_TO_EDGE'
        w = s.t.nodes.new('ShaderNodeVectorMath'); s.link(s.pos, w.inputs[0])
        c = s.t.nodes.new('ShaderNodeTexNoise'); c.inputs['Scale'].default_value = 1.7; s.link(s.pos, c.inputs['Vector'])
        s.link(c.outputs['Color'], w.inputs[1]); s.link(w.outputs[0], n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale; return n.outputs[0]
    def ramp(s, v, lo, hi, a=0., b=1.):
        n = s.t.nodes.new('ShaderNodeMapRange'); s.put(n.inputs[0], v)
        for i, x in enumerate((lo, hi, a, b), 1): n.inputs[i].default_value = x
        return n.outputs[0]
    def math(s, op, a, b):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op
        s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs[0]
    def mix(s, f, a, b):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'
        s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def z(s):
        n = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.link(s.pos, n.inputs[0]); return n.outputs[2]
    def bump(s, h, strength, dist=.01):
        n = s.t.nodes.new('ShaderNodeBump'); n.inputs['Strength'].default_value = strength
        n.inputs['Distance'].default_value = dist; s.put(n.inputs['Height'], h); s.link(n.outputs[0], s.b.inputs['Normal'])
    def out(s, color=None, rough=None, metal=None):
        for k, v in (('Base Color', color), ('Roughness', rough), ('Metallic', metal)):
            if v is not None: s.put(s.b.inputs[k], v)
        return s.m

MATS = {}
def cached(fn):
    def w(*a):
        k = (fn.__name__, *a)
        if k not in MATS: MATS[k] = fn(*a)
        return MATS[k]
    return w

@cached
def asphalt(wet):
    n = NT('asphalt'); agg = n.noise(140, 3); patch = n.ramp(n.noise(.35, 2), .52, .56)
    crack = n.ramp(n.cracks(.9), 0, .018, 1, 0); crack = n.math('MULTIPLY', crack, n.ramp(n.noise(.5, 2), .45, .6))
    c = n.mix(n.ramp(agg, .3, .7), (.035, .035, .037), (.085, .083, .08))
    c = n.mix(n.math('MULTIPLY', patch, .55), c, (.028, .028, .03)); c = n.mix(n.ramp(n.noise(1.1), .5, .75, 0, .5), c, (.12, .11, .095))
    c = n.mix(crack, c, (.012, .012, .012))
    pud = n.math('MULTIPLY', n.ramp(n.noise(.55, 4, .5), .50, .60), wet)      # damp garua patches
    c = n.mix(n.math('MULTIPLY', pud, .55), c, (.01, .01, .011))
    n.bump(n.math('SUBTRACT', n.math('MULTIPLY', agg, n.ramp(pud, 0, 1, 1, .05)), n.math('MULTIPLY', crack, 2.)), .55, .006)
    return n.out(c, n.ramp(pud, 0, 1, .88, .05))

@cached
def cement(tint):
    n = NT('cement'); br = n.t.nodes.new('ShaderNodeTexBrick'); br.offset = 0; n.link(n.pos, br.inputs['Vector'])
    for k, v in (('Scale', 1.), ('Mortar Size', .008), ('Brick Width', 1.2), ('Row Height', 1.2)): br.inputs[k].default_value = v
    j = br.outputs['Factor']; c = n.mix(n.ramp(n.noise(2.2), .3, .7), tuple(x*.72 for x in tint), tint)
    c = n.mix(n.ramp(n.noise(.8, 8, .7), .55, .72, 0, .6), c, (.13, .12, .105)); c = n.mix(j, c, (.06, .056, .05))
    n.bump(n.math('SUBTRACT', n.noise(60, 4), n.math('MULTIPLY', j, 3.)), .4, .006); return n.out(c, .86)

@cached
def plaster(tint):
    n = NT('plaster'); z = n.z(); streak = n.noise(1., 6, .65, n.map((5., 5., .22)))
    c = n.mix(n.ramp(n.noise(.7, 5), .3, .7), tuple(x*.86 for x in tint), tint)
    c = n.mix(n.ramp(streak, .52, .75, 0, .45), c, (.16, .145, .12))                           # dust runs
    c = n.mix(n.math('MULTIPLY', n.ramp(z, .15, 1.1, 1, 0), n.ramp(n.noise(2.5), .3, .6)), c, (.17, .15, .125)) # splash zone
    chip = n.ramp(n.noise(1.6, 9, .7), .665, .68); c = n.mix(chip, c, (.33, .31, .28))
    n.bump(n.math('SUBTRACT', n.noise(35, 6), n.math('MULTIPLY', chip, 1.5)), .3, .008); return n.out(c, .9)

@cached
def brick():
    n = NT('ladrillo'); br = n.t.nodes.new('ShaderNodeTexBrick')
    s = n.t.nodes.new('ShaderNodeSeparateXYZ'); n.link(n.pos, s.inputs[0]); v = n.t.nodes.new('ShaderNodeCombineXYZ')
    n.link(n.math('ADD', s.outputs[0], s.outputs[1]), v.inputs[0]); n.link(s.outputs[2], v.inputs[1]); n.link(v.outputs[0], br.inputs['Vector'])
    for k, x in (('Scale', 1.), ('Mortar Size', .012), ('Brick Width', .25), ('Row Height', .11)): br.inputs[k].default_value = x
    n.put(br.inputs['Color1'], (.36, .13, .07)); n.put(br.inputs['Color2'], (.24, .085, .05)); n.put(br.inputs['Mortar'], (.3, .28, .25))
    n.bump(n.math('SUBTRACT', n.noise(40), n.math('MULTIPLY', br.outputs['Factor'], 2.)), .6, .01)
    return n.out(n.mix(n.ramp(n.noise(.9), .5, .8, 0, .5), br.outputs['Color'], (.2, .17, .14)), .92)

@cached
def paint(tint, rough, metal):
    n = NT('metal'); r = n.ramp(n.noise(3.5, 9, .72), .62, .68)
    n.bump(n.noise(50), .12, .003); return n.out(n.mix(r, tint, (.13, .05, .02)), n.mix(r, (rough,)*3, (.9,)*3), metal)
@cached
def glass():
    n = NT('vidrio'); n.b.inputs['Specular IOR Level'].default_value = .8
    n.bump(n.noise(1.2, 2), .05, .02); return n.out((.018, .022, .025), n.ramp(n.noise(4), .4, .8, .03, .22))
@cached
def flat(name, tint, rough):
    return NT(name).out(tint, rough)
@cached
def glow(name, tint, power):
    n = NT(name); n.put(n.b.inputs['Emission Color'], tint); n.b.inputs['Emission Strength'].default_value = power; return n.out(tint, .5)
@cached
def leaf():
    n = NT('hoja'); n.b.inputs['Subsurface Weight'].default_value = .15
    return n.out(n.mix(n.ramp(n.noise(1.5), .3, .7), (.025, .06, .014), (.075, .115, .03)), .6)

# ---------------------------------------------------------------- geometry
class Mesh:
    """Accumulates quads by material and emits one object."""
    def __init__(s, name): s.name, s.v, s.f, s.mi, s.mats = name, [], [], [], []
    def quad(s, pts, mat):
        if mat not in s.mats: s.mats.append(mat)
        b = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(b, b+len(pts)))); s.mi.append(s.mats.index(mat))
    def box(s, a, b, mat):
        (x0, y0, z0), (x1, y1, z1) = a, b; p = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): s.quad([p[i] for i in f], mat)
    def tube(s, pts, r, mat, n=6):
        rings = []
        for i, p in enumerate(pts):
            p = Vector(p); d = (Vector(pts[min(i+1, len(pts)-1)]) - Vector(pts[max(i-1, 0)])).normalized()
            u = d.orthogonal().normalized(); w = d.cross(u); rr = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([p + (u*math.cos(2*math.pi*k/n) + w*math.sin(2*math.pi*k/n))*rr for k in range(n)])
        for a, b in zip(rings, rings[1:]):
            for k in range(n): s.quad([a[k], a[(k+1) % n], b[(k+1) % n], b[k]], mat)
    def obj(s, matrix=None, bevel=0, smooth=False):
        me = bpy.data.meshes.new(s.name); me.from_pydata(s.v, [], s.f)
        for m in s.mats: me.materials.append(m)
        for p, i in zip(me.polygons, s.mi): p.material_index = i; p.use_smooth = smooth
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(s.name, me); bpy.context.collection.objects.link(o)
        if matrix: o.matrix_world = matrix
        if bevel:
            b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
        return o

def wall(m, w, h, holes, mat, reveal):
    """Wall in the y=0 plane with real openings and thickness."""
    xs = sorted({0, w, *[a for o in holes for a in (o[0], o[0]+o[2])]}); zs = sorted({0, h, *[a for o in holes for a in (o[1], o[1]+o[3])]})
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            cx, cz = (x0+x1)/2, (z0+z1)/2
            if not any(o[0] < cx < o[0]+o[2] and o[1] < cz < o[1]+o[3] for o in holes):
                m.quad([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], mat)
    for x, z, a, b in (o[:4] for o in holes):
        r = reveal
        m.quad([(x, 0, z), (x, 0, z+b), (x, r, z+b), (x, r, z)], mat); m.quad([(x+a, 0, z), (x+a, r, z), (x+a, r, z+b), (x+a, 0, z+b)], mat)
        m.quad([(x, 0, z+b), (x+a, 0, z+b), (x+a, r, z+b), (x, r, z+b)], mat); m.quad([(x, 0, z), (x, r, z), (x+a, r, z), (x+a, 0, z)], mat)

STEEL = (.09, .095, .1)
def fill(m, o, rng):
    x, z, w, h, kind = o; fr = paint(STEEL, .45, .6); y = .16
    if kind == 'shutter':                                                     # corrugated roll-up door
        c = paint(rng.choice([(.33, .35, .36), (.12, .2, .32), (.35, .1, .07), (.2, .28, .22)]), .5, .5); n = int(h/.09)
        for i in range(n):
            a = z+h*i/n; b = z+h*(i+1)/n; mid = (a+b)/2
            m.quad([(x, y, a), (x+w, y, a), (x+w, y-.03, mid), (x, y-.03, mid)], c); m.quad([(x, y-.03, mid), (x+w, y-.03, mid), (x+w, y, b), (x, y, b)], c)
        return
    if kind in ('door', 'gate'):
        c = paint(rng.choice([(.07, .045, .03), (.05, .06, .065), (.16, .15, .14), (.13, .06, .035)]), .4, .3); leaves = 1 if w < 1.4 else 2 if w < 2.6 else 4
        for i in range(leaves):
            a = x+w*i/leaves+.012; b = x+w*(i+1)/leaves-.012; m.box((a, y, z+.02), (b, y+.05, z+h), c)
            for k in range(3): m.box((a+.1, y-.018, z+.15+k*h/3), (b-.1, y, z+h/3*(k+1)-.08), c)
        return
    m.quad([(x, y, z), (x+w, y, z), (x+w, y, z+h), (x, y, z+h)], glass())
    t = .05; n = max(2, round(w/.8))
    for a, b in (((x, z), (x+w, z+t)), ((x, z+h-t), (x+w, z+h)), *[((x+(w-t)*i/n, z), (x+(w-t)*i/n+t, z+h)) for i in range(n+1)]):
        m.box((a[0], y-.04, a[1]), (b[0], y+.01, b[1]), fr)
    m.box((x-.06, -.07, z-.07), (x+w+.06, .1, z), cement((.42, .4, .37)))     # sill
    if kind == 'barred':                                                      # window security bars, standard in Lima
        for i in range(int(w/.13)+1): m.tube([(x+i*w/int(w/.13), -.05, z-.03), (x+i*w/int(w/.13), -.05, z+h+.03)], .009, fr, 5)
        for k in (.02, .5, .98): m.box((x-.03, -.062, z+h*k-.012), (x+w+.03, -.04, z+h*k+.012), fr)

REQUIRED = ('width', 'floors', 'colour', 'ground', 'source', 'confidence')
def lot(l, mtx, seed):
    miss = [k for k in REQUIRED if k not in l]
    if miss: raise SystemExit(f"lot {l.get('id')} is missing {miss}: refusing to build an undocumented facade")
    rng = random.Random(seed); w, F, fh = l['width'], l['floors'], l.get('floor_h', 2.8); H = F*fh; D = l.get('depth', 14)
    pl = plaster(tuple(l['colour'])); m = Mesh('LOT_'+str(l['id'])); holes = []
    # ground floor: explicit list of [kind, width]; spaced across the facade
    tot = sum(g[1] for g in l['ground']); gap = (w-tot)/(len(l['ground'])+1); x = gap
    for kind, gw in l['ground']:
        z, h = (.9, 1.35) if kind in ('window', 'barred') else (.04, 2.3); holes.append((x, z, gw, h, kind)); x += gw+gap
    cols = l.get('upper', max(1, round(w/3.1)))
    for f in range(1, F):
        cw = w/cols; ww = min(1.9, cw*.62)
        for c in range(cols): holes.append((cw*c+(cw-ww)/2, f*fh+.85, ww, 1.35, l.get('upper_kind', 'window')))
    wall(m, w, H, holes, pl, .2)
    for o in holes: fill(m, o, rng)
    side = brick() if l.get('raw_sides', True) else pl
    m.quad([(0, 0, 0), (0, 0, H), (0, D, H), (0, D, 0)], side); m.quad([(w, 0, 0), (w, D, 0), (w, D, H), (w, 0, H)], side)
    m.quad([(0, D, 0), (0, D, H), (w, D, H), (w, D, 0)], side); m.quad([(0, 0, H), (w, 0, H), (w, D, H), (0, D, H)], cement((.36, .34, .31)))
    m.box((0, -.02, H), (w, .15, H+l.get('parapet', .7)), pl); m.box((-.0, -.05, H+l.get('parapet', .7)), (w, .18, H+l.get('parapet', .7)+.06), cement((.42, .4, .37)))
    for f in range(1, F): m.box((0, -.06, f*fh-.08), (w, 0, f*fh+.05), cement((.42, .4, .37)))
    if l.get('balcony') and F > 1:
        z = fh; m.box((w*.1, -1.0, z-.1), (w*.9, 0, z+.05), pl); r = paint(STEEL, .45, .6)
        for i in range(int(w*.8/.12)+1): m.tube([(w*.1+i*.12, -.97, z), (w*.1+i*.12, -.97, z+.95)], .008, r, 5)
        m.box((w*.1, -1., z+.95), (w*.9, -.94, z+1.), r)
    if l.get('rebar'):                                                        # unfinished-floor column starts
        for cx in (.2, w/2, w-.2):
            m.box((cx-.14, .3, H), (cx+.14, .58, H+.9), cement((.4, .38, .35)))
            for dx in (-.09, .09):
                for dy in (.35, .53): m.tube([(cx+dx, dy, H+.9), (cx+dx+rng.uniform(-.05, .05), dy, H+1.7+rng.uniform(0, .3))], .007, paint((.16, .06, .025), .8, .5), 5)
    if l.get('tank'):
        tx, ty = w*.7, 4.; m.tube([(tx, ty, H), (tx, ty, H+1.25), (tx, ty, H+1.42), (tx, ty, H+1.5)], [.55, .55, .3, .02], flat('tanque', (.02, .02, .022), .5), 20)
    s = l.get('sign')
    if s:
        z = 2.55; m.box((w*.06, -.16, z), (w*.94, -.02, z+.62), glow('caja_'+s['text'], tuple(s['colour']), s.get('power', .25)))
    o = m.obj(mtx, bevel=.008)
    if s:
        t = bpy.data.curves.new('SIGN', 'FONT'); t.body = s['text']; t.size = min(.42, w*.88/max(1, len(s['text']))*1.5); t.align_x = 'CENTER'; t.align_y = 'CENTER'; t.extrude = .008
        t.materials.append(flat('letras', (.85, .84, .8), .5)); to = bpy.data.objects.new('SIGN', t); bpy.context.collection.objects.link(to)
        to.matrix_world = mtx @ Matrix.Translation((w/2, -.175, z+.31)) @ Matrix.Rotation(math.pi/2, 4, 'X')
    for k in ('source', 'confidence'): o[k] = l[k]
    return o

def tree_mesh(seed=3):
    """Ficus-like street tree: recursive branches plus leaf cards. Built once, then instanced."""
    r = random.Random(seed); m = Mesh('TREE'); bark = flat('corteza', (.14, .11, .085), .95); tips = []
    def grow(p, d, L, rad, lvl):
        pts = [p]
        for _ in range(4): d = (d+Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(-.02, .14)))).normalized(); pts.append(pts[-1]+d*L/4)
        m.tube(pts, [rad*(1-.1*i) for i in range(5)], bark, 8 if lvl < 2 else 5)
        if lvl >= 2: tips.extend(pts[2:])
        if lvl < 4:
            for _ in range(3 if lvl else 5): grow(pts[-1], (d*.6+Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, .6)))).normalized(), L*.68, rad*.56, lvl+1)
    grow(Vector((0, 0, -.1)), Vector((.03, 0, 1)), 2.3, .13, 0)
    for t in tips:
        for _ in range(30):
            c = t+Vector([r.gauss(0, .2) for _ in range(3)]); u = Vector([r.gauss(0, 1) for _ in range(3)]).normalized(); v = u.orthogonal().normalized()
            u *= r.uniform(.045, .08); v *= r.uniform(.022, .035); m.quad([c-u, c+v, c+u, c-v], leaf())
    return m.obj()

# ---------------------------------------------------------------- scene
def build(d):
    L, road, walk = d['length'], d['road_w'], d['sidewalk_w']; m = Mesh('ROAD')
    m.quad([(-20, -road/2, 0), (L+20, -road/2, 0), (L+20, road/2, 0), (-20, road/2, 0)], asphalt(d.get('wet', .8))); m.obj()
    m = Mesh('SIDEWALKS'); cw = cement((.4, .385, .36)); kb = cement((.47, .45, .41))
    for s in (-1, 1):
        a, b = sorted((s*(road/2+.15), s*(road/2+walk))); m.box((-20, a, -.1), (L+20, b, .15), cw); a, b = sorted((s*road/2, s*(road/2+.15))); m.box((-20, a, -.1), (L+20, b, .155), kb)
    m.obj(bevel=.015); n = 0
    for side, s in (('north', 1), ('south', -1)):
        x = 0
        for l in d[side]:
            y = s*(road/2+walk); mt = Matrix.Translation((x, y, .15)) if s > 0 else Matrix.Translation((x+l['width'], y, .15)) @ Matrix.Rotation(math.pi, 4, 'Z')
            lot(l, mt, n); x += l['width']; n += 1
    # rule 1: instancing. One tree mesh and one pole mesh shared by every copy.
    t = tree_mesh(); t.location = (0, 0, -100); t.hide_render = True; r = random.Random(9)
    for x, s in d.get('trees', []):
        o = bpy.data.objects.new('TREE_I', t.data); bpy.context.collection.objects.link(o); k = r.uniform(.8, 1.1); o.scale = (k,)*3
        o.location = (x, s*(road/2+.65), .15); o.rotation_euler.z = r.uniform(0, 6.3)
    p = Mesh('POLE'); c = cement((.45, .43, .4)); st = paint(STEEL, .45, .6)
    p.tube([(0, 0, 0), (0, 0, 8.6)], [.17, .1], c, 14); p.box((-.05, -.9, 7.9), (.05, .9, 8.0), st); p.tube([(0, 0, 7.2), (0, -.9, 7.6), (0, -1.7, 7.65)], .03, st, 8)
    p.box((-.12, -2.15, 7.58), (.12, -1.6, 7.7), st); p.box((-.09, -2.1, 7.565), (.09, -1.65, 7.58), glow('sodio', (1., .55, .2), 14)); po = p.obj(smooth=False); xs = d.get('poles', []); y = road/2+.4
    po.location = (0, 0, -100); po.hide_render = True
    for x in xs: o = bpy.data.objects.new('POLE_I', po.data); bpy.context.collection.objects.link(o); o.location = (x, y, .15)
    cab = Mesh('CABLES'); blk = flat('cable', (.012, .012, .013), .6)
    for x0, x1 in zip(xs, xs[1:]):
        for i in range(9):
            yy = y+r.uniform(-.85, .85); zz = 8.0-(i > 4)*r.uniform(.5, 1.3); sag = r.uniform(.25, .8)
            cab.tube([(x0+(x1-x0)*k/14, yy, zz+.15-sag*4*(k/14)*(1-k/14)) for k in range(15)], r.choice([.008, .012, .02]), blk, 5)
    cab.obj()

def look(d, samples, res):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.volume_bounces = 0
    sc.render.resolution_x, sc.render.resolution_y = res; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = d.get('exposure', .75)
    w = bpy.data.worlds.new('panza_de_burro'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']
    # overcast dome: brighter overhead than at the horizon
    g = t.nodes.new('ShaderNodeTexCoord'); s = t.nodes.new('ShaderNodeSeparateXYZ'); mr = t.nodes.new('ShaderNodeMapRange'); mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    t.links.new(g.outputs['Generated'], s.inputs[0]); t.links.new(s.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = (.60, .62, .64, 1); mx.inputs[7].default_value = (.86, .90, .95, 1); t.links.new(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = d.get('sky', .75)
    # rule 2: directional sun, softened as through thin cloud
    l = bpy.data.lights.new('SUN', 'SUN'); l.energy = d.get('sun', 2.2); l.angle = math.radians(d.get('sun_soft', 5)); l.color = (1, .93, .82)
    o = bpy.data.objects.new('SUN', l); bpy.context.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in d.get('sun_rot', (48, 0, 145))]
    # rule 7: volumetric haze
    m = Mesh('HAZE'); m.box((-60, -40, -1), (d['length']+90, 40, 30), flat('tmp', (1, 1, 1), 1)); h = m.obj(); mt = bpy.data.materials.new('garua'); mt.use_nodes = True
    mt.node_tree.nodes.clear(); v = mt.node_tree.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = d.get('haze', .0035); v.inputs['Anisotropy'].default_value = .5
    out = mt.node_tree.nodes.new('ShaderNodeOutputMaterial'); mt.node_tree.links.new(v.outputs[0], out.inputs['Volume']); h.data.materials.clear(); h.data.materials.append(mt)
    # rules 6 and 8: bloom, then a muted grey-green grade
    ng = bpy.data.node_groups.new('GRADE', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); a = [ng.nodes.new(x) for x in ('CompositorNodeRLayers', 'CompositorNodeGlare', 'CompositorNodeColorBalance', 'CompositorNodeHueSat', 'NodeGroupOutput')]
    a[1].inputs['Type'].default_value = 'Bloom'; a[1].inputs['Strength'].default_value = .35; a[1].inputs['Threshold'].default_value = 1.2
    cb = a[2]; col = [i for i in cb.inputs if i.type == 'RGBA']; col[1].default_value = (.985, 1., 1.01, 1); col[2].default_value = (.985, 1., .985, 1); col[3].default_value = (1.02, 1., .965, 1)
    a[3].inputs['Saturation'].default_value = d.get('saturation', .95)
    for p, q in zip(a, a[1:]): ng.links.new(p.outputs[0], q.inputs[0])
    sc.compositing_node_group = ng; sc.render.use_compositing = True

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('lots'); ap.add_argument('out'); ap.add_argument('--samples', type=int, default=96)
    ap.add_argument('--cam', help='render only this camera')
    ap.add_argument('--res', type=int, nargs=2, default=(1600, 900)); ap.add_argument('--blend', action='store_true'); a = ap.parse_args()
    d = json.load(open(a.lots)); os.makedirs(a.out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); build(d); look(d, a.samples, a.res); sc = bpy.context.scene
    for c in d['cameras']:
        if a.cam and c['name'] != a.cam: continue
        cd = bpy.data.cameras.new(c['name']); cd.lens = c.get('lens', 28); o = bpy.data.objects.new(c['name'], cd); sc.collection.objects.link(o); o.location = c['from']
        o.rotation_euler = (Vector(c['to'])-Vector(c['from'])).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o; sc.render.filepath = os.path.join(os.path.abspath(a.out), c['name']+'.png'); bpy.ops.render.render(write_still=True); print('RENDERED', sc.render.filepath, flush=True)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(a.out), 'street.blend'), compress=True)
    print('OBJECTS', len(bpy.data.objects), 'UNIQUE_MESHES', len(bpy.data.meshes))
if __name__ == '__main__': main()
