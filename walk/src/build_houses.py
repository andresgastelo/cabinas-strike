"""Filler houses, pole and tree for the walkable district. Placeholders until each lot gets its real building.
blender --background --factory-startup --python build_houses.py -- ROOT 1 x     Facade looks to -Y, 8 m wide, 12 m deep, origin at front centre."""
import sys; exec(open(sys.argv[sys.argv.index('--') + 1] + '/tools/kit.py', encoding='utf-8').read())
OUT = ROOT + '/repo_glb/walk/houses.glb'; E = ROOT + '/anchors/estacio_117/tex/'; H = ROOT + '/anchors/hostal_dorado/tex/'
im = bpy.data.images.load(E + 'brick.jpg'); import numpy as np; a = np.empty(len(im.pixels), 'f4'); im.pixels.foreach_get(a); a = a.reshape(-1, 4)   # dustier, less orange brick
a[:, :3] = (a[:, :3] * .55 + a[:, :3].mean(1, keepdims=True) * .45) * (.92, .88, .84); im.pixels.foreach_set(a.ravel()); BRICK = ROOT + '/repo_glb/walk/tex/brick_dusty.jpg'; im.filepath_raw = BRICK; im.file_format = 'JPEG'; im.save()
for n, p in dict(pink=E+'pink', blue_w=E+'blue', beige=E+'beige', ecream=E+'cream', ewhite=E+'white', ochre=H+'ochre', sage=H+'sage', tan=H+'tan').items(): mat('w_' + n, tex=p + '.jpg', tile=5, rough=.93)
mat('brick', tex=BRICK, nrm=E + 'brick_n.jpg', tile=1.8, rough=.95); mat('tile', tex=E + 'tile.jpg', tile=1.6, rough=.9); mat('concr', tex=E + 'conc.jpg', tile=4, rough=.95)
for n in ('woodbr', 'woodor', 'woodred', 'wooddoor', 'garage'): mat(n, tex=E + n + '.jpg', nrm=E + n + '_n.jpg', tile=2.4, rough=.7)
W, D = 8.0, 12.0; import json
def win(s, a, b, c, e, g):
    s.face('room', a, b, c, e, .55); n = max(2, round((b - a) / .8)); w = (b - a) / n; cm = random.choice(('curt', 'curt', 'curt3', 'curt2')); half = random.choice((1, .5, .7))
    x, i = a, 0
    while x < a + (b - a) * half - .01:
        y = min(x + .16, b); p, q = (.24, .32) if i % 2 else (.32, .24); s.q(cm, [(x, p, c), (y, q, c), (y, q, e), (x, p, e)]); x = y; i += 1
    s.face('glass', a + (w if random.random() < .4 else 0), b, c, e, .19)
    for i in range(n + 1): s.face('alu', max(a, a + i * w - .025), min(b, a + i * w + .025), c, e, .17)
    s.face('alu', a, b, c, c + .05, .168); s.face('alu', a, b, e - .05, e, .168); s.box('concr', a - .06, b + .06, -.06, .1, c - .07, c)
    if g:
        x = a
        while x < b + .01: s.face('iron', x - .01, x + .01, c - .04, e + .04, -.05); x += .13
        for z in (c, (c + e) / 2, e): s.box('iron', a - .05, b + .05, -.06, -.04, z - .012, z + .012)
def house(i, wall, floors, ground, upper, side='brick', ledge='concr'):
    h0 = random.choice((2.7, 2.85, 2.9, 3.05)); fh = random.choice((2.5, 2.6, 2.65, 2.75)); top = h0 + fh * (floors - 1); back = setback[i % len(setback)] if ground != 'shop' else 0
    s = Side(f'HOUSE_{i:02d}', back, off=-W / 2); D = 12.0 - back; j = lambda a: a + random.uniform(-.12, .12); flip = random.random() < .5
    hol = dict(garage=[(.5, 3.7, 0, 2.35), (4.2, 5.15, 0, 2.2), (5.75, 7.4, 1.0, 2.2)], double=[(.4, 3.3, 0, 2.4), (3.7, 6.5, 0, 2.4), (6.8, 7.7, 0, 2.2)],
               shop=[(.4, 3.4, 0, 2.5), (3.8, 6.4, 0, 2.5), (6.8, 7.65, 0, 2.2)], plain=[(.7, 2.9, .9, 2.2), (3.5, 4.5, 0, 2.25), (5.1, 7.3, .9, 2.2)])[ground]
    if flip and ground != 'shop': hol = sorted((W - b, W - a, c, e) for a, b, c, e in hol)
    META.append(dict(top=round(top + .95, 2), shop=ground == 'shop', back=back, floors=floors))
    if back:                                                          # front yard: low wall, railing and gate on the lot line
        f = Side(s.g, 0, off=-W / 2); gx = 0 if flip else 4.6; wm = random.choice((wall, 'brick', 'concr')); u0, u1 = (3.4, W) if flip else (0, 4.6); hw = random.choice((.75, 1.1, 2.1))
        f.box(wm, u0, u1, 0, .15, 0, hw); f.box('concr', u0 - .02, u1 + .02, -.03, .18, hw, hw + .06)
        if hw < 1.5: x = u0 + .05
        while hw < 1.5 and x < u1: f.box('iron', x - .011, x + .011, .06, .082, hw, 2.15); x += .14
        if hw < 1.5: f.box('iron', u0, u1, .055, .087, 2.1, 2.14)
        gate(f, gx + .06, gx + 3.34, 2.15, random.choice(('iron', 'brown', 'iron')), .05)
        for x in (gx, gx + 3.4): f.box('concr', x - .12, x + .12, -.02, .2, 0, 2.3)
        f.q('concr', [(0, 0, .015), (W, 0, .015), (W, back, .015), (0, back, .015)])
        for x in (0, W): f.q('brick', [(x, 0, 0), (x, back, 0), (x, back, 2.3), (x, 0, 2.3)])
        for k in range(random.randrange(2, 5)): x = random.uniform(u0 + .4, u1 - .4); f.cyl('tankb', x, .5, 0, .3, .13, .18, 8); f.cyl('leaf', x, .5, .3, random.uniform(.7, 1.2), .24, .05, 7)
    s.wall(wall if ground != 'double' else 'brick', 0, W, 0, h0, hol)
    door = random.choice(('woodor', 'woodred', 'wooddoor')); gm = random.choice(('garage', 'woodbr', 'garage'))
    for a, b, c, e in hol:
        if c > .5: win(s, a, b, c, e, True)
        elif b - a < 1.2: s.face(door, a, b, c, e, .16); s.box('alu', b - .16, b - .1, .1, .16, .95, 1.1)
        elif ground == 'shop':
            if random.random() < .5: shutter(s, a, b, 0, e, random.choice(('blue', 'alu', 'brown')), .12)
            else:
                s.face(random.choice(('shelf_bod', 'shelf_far', 'shelf_lib')), a, b, 0, e, 1.6, True); s.q('concr', [(a, .2, .01), (b, .2, .01), (b, 1.6, .01), (a, 1.6, .01)])
                for x in (a, b): s.q('concr', [(x, .2, 0), (x, 1.6, 0), (x, 1.6, e), (x, .2, e)])
                s.q('concr', [(a, .2, e), (b, .2, e), (b, 1.6, e), (a, 1.6, e)]); s.box('wood', a + .1, b - .9, .5, .9, 0, 1.0)
        else:
            s.face(gm, a, b, c, e, .14)
            for x in (a + (b - a) / 3, a + 2 * (b - a) / 3): s.face('iron', x - .012, x + .012, c, e, .135)
    if ground == 'shop': s.box(random.choice(('g0', 'g2', 'g3', 'g7')), .3, 6.5, -.12, 0, 2.55, 3.05); s.q('blue', [(.3, -.05, 2.55), (6.5, -.05, 2.55), (6.5, -1.0, 2.25), (.3, -1.0, 2.25)])
    if ground == 'double':
        s.q('tile', [(0, 0, h0 + .1), (W, 0, h0 + .1), (W, -.7, h0 - .22), (0, -.7, h0 - .22)]); s.box('wood', 0, W, -.68, -.62, h0 - .32, h0 - .22)
    d = -.55 if upper == 'overhang' else 0; t = Side(s.g, d, off=-W / 2)
    for f in range(1, floors):
        z = h0 + (f - 1) * fh; bal = upper == 'balcony' and f % 2 == 1
        ho = [(.8 if bal else j(.8), 3.2 if bal else j(3.1), z + (.1 if bal else .95), z + 2.2), (j(4.7), j(6.9), z + .95, z + 2.2)] if upper != 'wide' else [(.6, 7.4, z + .95, z + 2.2)]
        t.wall(wall, 0, W, z, z + fh, ho)
        for a in ho: win(t, *a, f == 1 and not bal and random.random() < .7)
        if d:
            s.q('concr', [(0, d, z), (W, d, z), (W, 0, z), (0, 0, z)])
            for x in (0, W): s.q(wall, [(x, d, z), (x, 0, z), (x, 0, z + fh), (x, d, z + fh)])
        if bal:
            s.box('concr', .4, 3.6, -1.0, 0, z - .12, z + .02); x = .42
            while x < 3.6: s.face('iron', x - .012, x + .012, z, z + .95, -.98); x += .13
            s.box('iron', .4, 3.6, -1.0, -.95, z + .93, z + .98)
            for x in (.4, 3.56): s.box('iron', x, x + .04, -1, 0, z + .93, z + .98)
        t.box(ledge, 0, W, -.07, 0, z - .08, z + .08)
    t.face(wall, 0, W, top, top + .95, 0); t.box('concr', -.02, W + .02, -.05, .15, top + .95, top + 1.03)
    for x in (0, W): s.q(side, [(x, 0, 0), (x, D, 0), (x, D, top + .95), (x, 0, top + .95)])
    if d:
        for x in (0, W): s.q(wall, [(x, d, top), (x, 0, top), (x, 0, top + .95), (x, d, top + .95)])
    s.q(side, [(W, D, 0), (0, D, 0), (0, D, top + .95), (W, D, top + .95)]); s.q('concr', [(0, d, top + .05), (W, d, top + .05), (W, D, top + .05), (0, D, top + .05)])
    for x, o in ((0, -.03), (W, .03)):       # confined masonry: concrete columns and slab lines on the bare side walls
        for y in (.0, 3.9, 7.8, D - .28): s.q('concr', [(x + o, y, 0), (x + o, y + .28, 0), (x + o, y + .28, top + .3), (x + o, y, top + .3)])
        for f in range(floors): z = h0 + f * fh; s.q('concr', [(x + o, 0, z - .24), (x + o, D, z - .24), (x + o, D, z), (x + o, 0, z)])
        for f in range(1, floors):
            if random.random() < .5: z = h0 + (f - 1) * fh + 1.3; y = random.choice((1.6, 5.4, 9.2)); s.q('room', [(x + o, y, z), (x + o, y + .8, z), (x + o, y + .8, z + .55), (x + o, y, z + .55)]); s.q('alu', [(x + o * 1.3, y + .37, z), (x + o * 1.3, y + .43, z), (x + o * 1.3, y + .43, z + .55), (x + o * 1.3, y + .37, z + .55)])
    # azotea: water tank, room, rebar, laundry
    x = random.uniform(1.2, 6.6); s.cyl(random.choice(('tank', 'tankb')), x, 3.2, top + .7, top + 1.9, .5, .5, 12); s.cyl('tank', x, 3.2, top + 1.9, top + 2.1, .5, .15, 12); s.box('brick', x - .55, x + .55, 2.7, 3.7, top, top + .7)
    s.box(random.choice(('brick', wall)), 3.6, 7.6, 6, 11, top, top + 2.4); s.box('corr', 3.4, 7.8, 5.8, 11.2, top + 2.4, top + 2.46)
    for x in (.15, W - .3):
        for k in (0, .12): s.box('iron', x + k - .008, x + k + .008, .1, .116, top + .9, top + 1.7 + k)
    s.box('cable', .3, 3.4, 5.0, 5.01, top + 1.9, top + 1.91)
    for k in range(4): s.face(random.choice(('g0', 'g2', 'g4', 'paintw')), .5 + k * .7, 1.0 + k * .7, top + 1.2, top + 1.9, 5.0)
    # lived-in clutter: AC units, drain pipes, electricity meters, vents, dishes, lamp, loose cables
    for f in range(1, floors):
        z = h0 + (f - 1) * fh
        if random.random() < .45: x = random.uniform(3.5, 4.0); t.box('alu', x, x + .78, -.34, -.02, z + .5, z + 1.05); t.box('room', x + .1, x + .55, -.345, -.34, z + .56, z + .99); t.box('iron', x + .05, x + .73, -.34, 0, z + .45, z + .5)
    x = random.choice((.06, W - .16)); t.cyl('concr', x, -.07, h0 if d else .1, top + .6, .05, n=7)
    for k in range(random.choice((1, 2, 2, 3))): s.box('alu', 3.86 + k * .3, 4.08 + k * .3, -.12, 0, 1.35, 1.72) if ground in ('garage', 'plain') and not flip else None
    if random.random() < .5: x = random.uniform(1, 7); t.cyl('alu', x, .5, top + 1.0, top + 1.55, .025, n=5); t.cyl('paintw', x, .35, top + 1.55, top + 1.62, .33, .1, 12)
    s.box('alu', 4.0, 4.16, -.16, 0, 2.42, 2.52)
    for k in range(4):
        x0, x1 = sorted((random.uniform(.2, 7.8), random.uniform(.2, 7.8))); z = random.uniform(2.5, 2.8); t.box('cable', x0, x1, -.02, 0, z + (.0 if not d else .5), z + .015 + (.0 if not d else .5))
    for x in (.12, W - .2): s.box('cable', x, x + .025, -.03, 0, 2.6, top + .5)
    if ground == 'x': s.box('alu', 5.3, 5.62, -.04, 0, 1.25, 1.65)
META = []; setback = (0, 2.6, 0, 1.8, 0, 0, 3.0, 0, 1.5); random.seed(31)
WALLS = ['w_beige', 'w_ecream', 'w_blue_w', 'w_ewhite', 'w_ochre', 'w_sage', 'w_tan', 'w_pink', 'brick', 'w_ecream', 'w_ewhite', 'concr']; GR = ['garage', 'double', 'plain', 'shop', 'garage', 'shop', 'plain', 'garage', 'double']
UP = ['plain', 'balcony', 'overhang', 'wide', 'plain', 'overhang', 'balcony']; FLO = [2, 3, 2, 3, 4, 2, 3, 1, 3, 2, 4]
for i in range(40): house(i, WALLS[i * 5 % 12], FLO[i % 11], GR[i % 9], UP[i % 7])
json.dump(META, open(ROOT + '/repo_glb/walk/houses.json', 'w'))
im = bpy.data.images.load(ROOT + '/repo_glb/walk/tex/leaves.png'); m = bpy.data.materials.new('leafcard'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = im
nt.links.new(n.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.links.new(n.outputs[1], nt.nodes['Principled BSDF'].inputs['Alpha']); MATS['leafcard'] = m; TILE['leafcard'] = 1
mat('bark', (.13, .105, .08), .95)
def street_tree(nm, h, spread, card, cards):
    G.g = nm; tube([(0, 0, 0), (.06, .02, h * .22), (.0, .07, h * .42)], .13, 'bark', 9); tips = []
    for k in range(6):
        a = k * 1.05 + random.uniform(-.3, .3); r = spread * random.uniform(.35, .6); e = (r * math.cos(a), r * math.sin(a), h * random.uniform(.62, .82)); tube([(0, .07, h * .40), (e[0] * .45, e[1] * .45, h * .56), e], .05, 'bark', 6); tips.append(e)
    for k in range(cards):
        a = random.uniform(0, 6.28); q = random.uniform(-1, 1); r = random.uniform(.55, 1) ; x, y, z = spread * r * math.cos(a) * math.sqrt(1 - q * q), spread * r * math.sin(a) * math.sqrt(1 - q * q), h * .74 + h * .27 * r * q
        e = random.uniform(.55, .85); n = Vector((x, y, (z - h * .7) * 1.2 + .4)).normalized(); v = (n + Vector([random.uniform(-.7, .7) for _ in range(3)])).normalized(); a1 = v.orthogonal().normalized(); a2 = v.cross(a1); o = Vector((x, y, z)); c = card
        G.q('leafcard', [tuple(o - a1 * e - a2 * e), tuple(o + a1 * e - a2 * e), tuple(o + a1 * e + a2 * e), tuple(o - a1 * e + a2 * e)], [(c * .5 + .005, .005), (c * .5 + .495, .005), (c * .5 + .495, .995), (c * .5 + .005, .995)])
    for a, b, c, d in ((-.5, .5, -.5, -.42), (-.5, .5, .42, .5), (-.5, -.42, -.42, .42), (.42, .5, -.42, .42)): G.box('concr', a, b, c, d, -.1, .1)
    G.q('trunk', [(-.42, -.42, .04), (.42, -.42, .04), (.42, .42, .04), (-.42, .42, .04)])
street_tree('PROP_TREE', 5.0, 1.55, 0, 120); street_tree('PROP_TREE2', 6.2, 1.9, 1, 150)
G.g = 'PROP_POLE'; pole(0, 0, -1); 
flush(); by = {}
for o in list(sc.objects): by.setdefault(o.name.split('__')[0], []).append(o)
for n, obs in by.items():
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs): bpy.ops.object.join()
    obs[0].name = n; obs[0].data.name = n; print('PART', n, sum(len(p.vertices) - 2 for p in obs[0].data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=82, export_cameras=False, export_lights=False); print('SAVED', os.path.getsize(OUT) // 1024, 'KB')
