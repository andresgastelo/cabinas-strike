import bpy, json, math
R = 'E:/Cabinas Strike - San Miguel'; D = R + '/anchors/shopping_maestro/shopping_maestro_'
L = {e['id']: e for e in (lambda d: d if isinstance(d, list) else d.get('landmarks', list(d.values())))(json.load(open(R + '/data/landmarks2.json', encoding='utf-8')))} if False else None
P = [[(696.1,954.7),(747.5,949.9),(745.6,889.2),(691.3,893.4)], [(902.3,714.6),(856.6,720.0),(903.4,827.9),(914.9,848.7),(951.5,834.2)]]
rd = json.load(open(R + '/refs/roads_only.json')); rd = rd if isinstance(rd, list) else rd.get('roads', rd); rd = list(rd.values()) if isinstance(rd, dict) else rd
S = [(r['pts'][i], r['pts'][i+1], r['w']) for r in rd for i in range(len(r['pts'])-1) if min(math.hypot(r['pts'][i][0]-x, r['pts'][i][1]-y) for x, y in ((720,920),(905,780))) < 160]
def seg(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]; t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy or 1))); return math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)
def out(p, Q):
    c = False
    for i in range(len(Q)):
        a, b = Q[i], Q[i-1]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]: c = not c
    return 0 if c else min(seg(p, Q[i-1], Q[i]) for i in range(len(Q)))
mats = set()
for tag in ('buildings', 'props'):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D + tag + '.glb'); bpy.context.view_layer.update()
    low = high = 0; gap = 99
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        mats |= {m.name for m in o.data.materials}
        for v in o.data.vertices:
            p = o.matrix_world @ v.co; k = min(out(p, P[0]), out(p, P[1]))
            if p.z < 1.9: low = max(low, k)
            else: high = max(high, k)
            if tag == 'props': gap = min(gap, min(seg(p, a, b) - w/2 for a, b, w in S))
    print('VERIFY', tag, 'outside_below_1.9m %.2f outside_above %.2f prop_gap_to_road_edge %.2f' % (low, high, gap))
print('VERIFY materials', len(mats))
