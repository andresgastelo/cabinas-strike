# Splits the approved Libreria script into a reusable kit (same materials, walls, windows, shops, cars, poles, light).
import sys
R=sys.argv[1]; s=open(R+'/tools/build_libreria_block.py',encoding='utf-8').read()
def cut(a,b): i=s.index(a); return s[i:s.index(b,i)]
core=s[s.index('import bpy'):s.index('# order read from the street')].replace("ROOT, SAMPLES, VIEWS = A[0], int(A[1]), A[2].split(',')","ROOT, SAMPLES, VIEWS = A[0], int(A[1]), [v for v in A[2].split(',') if v]")
stripe=cut('def stripe(','for k in range(-9, 2)').replace('def stripe(a, b, d, w, m, z=.006):','def stripe(G, a, b, d, w, m, z=.006):')
cars=cut('# ---------- cars','CARS = []')
props=cut("G = Side('PROP_Bolognesi', 0)",'PW = [').replace("G = Side('PROP_Bolognesi', 0)","G = Side('PROP_Street', 0)")+cut('def tree(','tree(27')
light=cut('# ---------- light','# ---------- cameras')
rend=cut("sc.render.engine = 'CYCLES'",'for n, (p, h) in CAM.items()')
ind=lambda t:''.join('    '+l if l.strip() else l for l in t.splitlines(True))
fin='''def finish(name, lat, lon, x_bearing_deg, cams):
    """name: file key. lat/lon: real position of the local origin. x_bearing_deg: compass bearing of local +X.
    cams: {view: ((x, y, z), heading_deg_from_local_X_ccw, vertical_fov, pitch_up_deg)}. Exports BLD_* and PROP_* as GLB, renders views."""
    flush()
    root = bpy.data.objects.new('ANCHOR_' + name, None); sc.collection.objects.link(root)
    for o in list(sc.objects):
        if o is not root and o.parent is None: o.parent = root
    k = math.cos(math.radians(-12.0835)) * 111320
    root.location = ((lon + 77.0885) * k, (lat + 12.0835) * 110540, 0); root.rotation_euler[2] = math.radians(90 - x_bearing_deg)
'''+ind(light)+ind(rend)+'''    for n, (p, h, fov, pitch) in cams.items():
        c = bpy.data.cameras.new('CAM_' + n); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); o = bpy.data.objects.new('CAM_' + n, c); sc.collection.objects.link(o); o.parent = root
        o.location = p; o.rotation_euler = (math.radians(90 + pitch), 0, math.radians(h - 90))
    out = f'{ROOT}/anchors/{name}'; os.makedirs(out, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}.blend'); sizes = {}
    for tag, lab in (('BLD_', 'buildings'), ('PROP_', 'props')):
        bpy.ops.object.select_all(action='DESELECT'); root.select_set(True); ob = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith(tag)]
        [o.select_set(True) for o in ob]
        if not ob: continue
        bpy.ops.export_scene.gltf(filepath=f'{out}/{name}_{lab}.glb', use_selection=True, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=85, export_cameras=False, export_lights=False)
        sizes[lab] = sum(len(p.vertices) - 2 for o in ob for p in o.data.polygons)
    print('EXPORTED', name, sizes, 'root', [round(v, 2) for v in root.location], 'rot', round(90 - x_bearing_deg, 2))
    for n in VIEWS:
        if n in cams: sc.camera = bpy.data.objects['CAM_' + n]; sc.render.filepath = f'{out}/RENDER_{n}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', n)
'''
addsign='''def add_image_mat(name, path, rough=.6, emit=.04): mat(name, tex=path, rough=rough, emit=emit)
'''
doc='"""Cabinas Strike shared building kit. Run: blender --background --python anchor.py -- ROOT samples view[,view]\\nIn the anchor script: exec(open(KIT, encoding=\'utf-8\').read()). Local frame: X along street, Y away, Z up, metres."""\n'
k=doc+core.replace('import bpy, sys, math, random','import bpy, os, sys, math, random')+stripe+cars+props+addsign+fin
compile(k,'kit','exec'); open(R+'/tools/kit.py','w',encoding='utf-8').write(k); print('kit ok',len(k.splitlines()),'lines')
