"""Re-imports cabina.glb and checks it; optional renders. blender -b --factory-startup --python-exit-code 1 --python check_cabina.py -- <cabina folder> [street,inside,...]"""
import bpy, sys, math, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0] + '/'; VIEWS = A[1].split(',') if len(A) > 1 else []
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=OUT + 'cabina.glb'); sc = bpy.context.scene; bpy.context.view_layer.update()
M = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]; tris = 0; lo, hi = Vector((9e9,) * 3), Vector((-9e9,) * 3); V, P = [], []; surf = 0
for o in M:
    if not o.name.startswith(('BLD_CABINA_', 'PROP_CABINA_', 'DECO_CABINA_')): print('BAD NAME', o.name)
    W = [o.matrix_world @ v.co for v in o.data.vertices]; tris += sum(len(p.vertices) - 2 for p in o.data.polygons); surf += len(o.data.materials); l = Vector(map(min, zip(*W))); h = Vector(map(max, zip(*W))); lo = Vector(map(min, zip(lo, l))); hi = Vector(map(max, zip(hi, h)))
    if o.name.startswith(('BLD_', 'PROP_')): b = len(V); V += W; P += [[b + i for i in p.vertices] for p in o.data.polygons]; print('  solid', o.name, 'X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f' % (l.x, h.x, l.y, h.y, l.z, h.z))
ms = {m.name for o in M for m in o.data.materials}; print('TRIANGLES', tris, 'MATERIALS', len(ms), 'MESHES', len(M), 'SURFACES', surf); print('BOUNDS', [round(x, 2) for x in lo], [round(x, 2) for x in hi])
E = {o.name: o for o in sc.objects if o.type == 'EMPTY'}; print('EMPTIES', sorted(E)); T = BVHTree.FromPolygons(V, P); ok = True
def say(n, c, x=''): global ok; ok &= bool(c); print('PASS' if c else 'FAIL', n, x)
say('budget', tris <= 40000 and len(ms) <= 25)
# ---- occupancy + flood fill
S = .05; X = np.arange(-4.4, 4.41, S); Y = np.arange(-1.5, 13.01, S)
def grid(r):
    zs = np.arange(r + .02, 1.76 - r + .001, .1); zs = np.append(zs, 1.76 - r); return np.array([[all(T.find_nearest(Vector((x, y, z)), r)[0] is None for z in zs) for y in Y] for x in X])
def flood(g, x, y):
    s = (round((x - X[0]) / S), round((y - Y[0]) / S)); seen = np.zeros_like(g); st = [s] if g[s] else []; seen[s] = g[s]
    while st:
        i, j = st.pop()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < g.shape[0] and 0 <= b < g.shape[1] and g[a, b] and not seen[a, b]: seen[a, b] = 1; st.append((a, b))
    return seen
at = lambda s, x, y: bool(s[round((x - X[0]) / S), round((y - Y[0]) / S)])
PTS = {'counter front': (-.1, 1.5), 'left row': (-2.0, 5.5), 'left row far seat': (-2.0, 7.0), 'island west': (-1.7, 5.4), 'island east': (1.7, 5.4), 'right row': (2.0, 5.5), 'right row far seat': (2.0, 7.0), 'behind the island': (0, 7.7), 'corridor / bathroom door': (1.6, 9.4), 'outside the back exit': (1.6, 12.7)}
for r in (.32, .54):
    g = grid(r); 
    if r < .4: g0 = g
    in_ = g.copy(); in_[:, Y < 0] &= True; s = flood(in_, 1.6, -1.2)
    # the way round the outside is not allowed: cut the world outside the two doorways
    c = in_.copy(); c[np.abs(X) > 3.99] = False; s = flood(c, 1.6, -1.2)
    for n, p in PTS.items(): say(f'r={r} street -> {n}', at(s, *p))
    if r < .4:
        s32 = s
        for n, o in E.items():
            if n.startswith('SPAWN'): q = o.matrix_world.translation; say(f'{n} free and reachable', at(s, q.x, q.y), [round(v, 2) for v in q])
        free = c & (Y > .3) & (Y < 11.7); lost = free & ~s; XX, YY = np.meshgrid(X, Y, indexing='ij'); lost &= ~((XX < -2.85) & (YY < 3.7)) & ~((YY > 8.7) & ((XX < .9) | (XX > 2.35)))   # closed hollows behind walls, no way in
        say('no sealed standing pocket inside', lost[np.abs(X) < 3.7].sum() == 0, f'{int(lost.sum())} cells')
fl = [T.ray_cast(Vector((x, y, 1.0 if False else .3)), Vector((0, 0, -1)), 2) for i, x in enumerate(X) for j, y in enumerate(Y) if s32[i, j] and .02 < y < 11.98]; z = [h[0].z for h in fl if h[0]]; say('floor under every reachable cell at Z=0', len(z) == len(fl) and max(map(abs, z)) < .002, f'{len(fl)} rays')
def opening(y0, y1, xm):
    w = lambda z: (T.ray_cast(Vector((xm, y0, z)), Vector((-1, 0, 0)), 9), T.ray_cast(Vector((xm, y0, z)), Vector((1, 0, 0)), 9)); W = min(min(b[0].x if b[0] else 9 for _, b in [w(z)]) - max(a[0].x if a[0] else -9 for a, _ in [w(z)]) for z in (.05, .5, 1, 1.5, 2.1)); H = min((h[0].z for h in (T.ray_cast(Vector((xm + d, y, .3)), Vector((0, 0, 1)), 9) for d in (-.6, 0, .6) if abs(d) < W / 2 for y in np.linspace(y0 - y1, y0 + y1, 25)) if h[0]), default=9); return W, H
W, H = opening(.08, .07, 1.6); say('entrance >= 1.4 x 2.2', W >= 1.4 and H >= 2.2, '%.2f x %.2f' % (W, H)); W, H = opening(11.89, .05, 1.6); say('back exit', W >= .9 and H >= 2.0, '%.2f x %.2f' % (W, H))
c = T.ray_cast(Vector((-1.9, 5.4, 1.7)), Vector((0, 0, 1)), 3); say('ceiling 2.7', c[0] and abs(c[0].z - 2.7) < .01)
for x0, y0, n in ((-1.95, 5.5, 'west aisle'), (1.95, 5.5, 'east aisle')):
    m = min((b[0].x - a[0].x) for y in np.arange(4.3, 6.6, .05) for z in (.1, .45, .6, .75, 1.0, 1.3) for a, b in [(T.ray_cast(Vector((x0, y, z)), Vector((-1, 0, 0)), 5), T.ray_cast(Vector((x0, y, z)), Vector((1, 0, 0)), 5))] if a[0] and b[0]); say(n + ' >= 1.1 between chairs', m >= 1.1, '%.2f m' % m)
if 'map' in VIEWS or 1:
    for j in range(len(Y) - 1, -1, -5): print('%5.1f ' % Y[j] + ''.join('.' if s32[i, j] else 'o' if g0[i, j] else '#' for i in range(0, len(X), 2)))
print('RESULT', 'ALL PASS' if ok else 'FAILURES')
# ---- renders of the re-imported file
VIEWS = [v for v in VIEWS if v not in ('map', '')]
if VIEWS:
    def lamp(n, k, e, loc, rot=(0, 0, 0), size=None, col=(1, 1, 1)):
        l = bpy.data.lights.new(n, k); l.energy = e; l.color = col; o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
        if k == 'AREA': l.shape = 'RECTANGLE'; l.size, l.size_y = size
        return o
    for n, o in E.items():
        if n.startswith('LIGHT'): p = o.matrix_world; i = int(n[-2:]); lamp('L' + n, 'AREA' if i < 7 else 'POINT', 38 if i < 7 else 12, p.translation, (0, 0, p.to_euler()[2]), (1.2, .08), (.93, 1, .90) if i < 7 else (1, .85, .62))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.70, .76, .82, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9; s = lamp('sun', 'SUN', 2.2, (0, 0, 9), (math.radians(42), 0, math.radians(-28))); s.data.angle = .2
    def plane(n, x0, x1, y0, y1, z, c):
        me = bpy.data.meshes.new(n); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new(n, me))
    plane('walk', -30, 30, -2.6, 0, -.002, (.30, .29, .27)); plane('road', -30, 30, -30, -2.6, -.15, (.09, .09, .095)); plane('backlot', -30, 30, 12, 30, -.002, (.25, .23, .2))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; pr = bpy.context.preferences.addons['cycles'].preferences
    for dt in ('OPTIX', 'CUDA'):
        try: pr.compute_device_type = dt; pr.get_devices(); [setattr(d, 'use', d.type == dt) for d in pr.devices]; sc.cycles.device = 'GPU'; break
        except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    CAM = dict(side=((-11, -8.5, 1.65), (-1.5, 4, 5.4), 74, .1), rear=((4.6, 19, 1.65), (0, 12, 3.6), 80, .1), owner=((-2.35, 2.9, 1.65), (-.9, .9, 1.0), 74, .9), street=((-3.4, -9.6, 1.65), (.2, 0, 3.5), 62, .1), inside=((2.35, .75, 1.65), (-1.1, 7.6, 1.15), 68, .9), aisle=((-1.95, 3.5, 1.65), (-2.2, 7.5, 1.05), 66, .9), counter=((1.9, 3.5, 1.65), (-2.3, 1.2, 1.1), 66, .9), back=((1.6, 8.9, 1.65), (1.6, 12, 1.4), 70, .9))
    for n in VIEWS:
        p, t, fov, ex = CAM[n]; c = bpy.data.cameras.new(n); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov * .8); o = bpy.data.objects.new(n, c); sc.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o; sc.view_settings.exposure = ex; sc.render.filepath = OUT + f'RENDER_{n}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', n)
