"""Re-imports street_props.glb, prints per-object stats and renders contact_sheet.png.
blender --background --factory-startup --python-exit-code 1 --python check_sheet.py -- [solo_name ...]"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); solo = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=HERE + '/street_props.glb'); sc = bpy.context.scene
objs = {o.name: o for o in sc.objects}
print('OBJECTS', len(objs), 'NONPROP', [n for n in objs if not n.startswith('PROP_') or '.' in n])
for n, o in sorted(objs.items()):
    bpy.context.view_layer.update(); o.data.calc_loop_triangles(); P = [o.matrix_world @ v.co for v in o.data.vertices]
    lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
    print(f'STAT {n:20s} tris {len(o.data.loop_triangles):5d} size {hi[0]-lo[0]:.2f} x {hi[1]-lo[1]:.2f} x {hi[2]-lo[2]:.2f} zmin {lo[2]:.3f} c {(lo[0]+hi[0])/2:.2f},{(lo[1]+hi[1])/2:.2f} loc {tuple(round(v,3) for v in o.location)} mats {len(o.data.materials)}')
ROWS = [(3.9, ['SECURITY_BOOTH', 'BUS_STOP', 'KIOSK', 'STOP_SIGN', 'STREET_SIGN']), (1.3, ['HELADERO_CART', 'EMOLIENTE_CART', 'BENCH', 'PLANTER', 'TRASH_BIN']),
        (-.7, ['TRASH_BAGS', 'PLASTIC_CHAIR', 'CRATES', 'CONES', 'MANHOLE']), (-2.0, ['SPEED_BUMP'])]
if solo:
    ROWS = [(0, solo)]
for y, names in ROWS:
    W = [objs['PROP_' + n].dimensions.x for n in names]; gap = .5; x = -(sum(W) + gap * (len(W) - 1)) / 2
    for n, w in zip(names, W):
        o = objs['PROP_' + n]; P = [v.co.x for v in o.data.vertices]; o.location = (x - min((o.matrix_world @ v.co).x for v in o.data.vertices), y, 0); x += w + gap
for o in sc.objects: o.hide_render = bool(solo) and o.name[5:] not in solo
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.002)); g = bpy.data.materials.new('gr'); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.16, .155, .145, 1); b.inputs['Roughness'].default_value = .95; bpy.context.object.data.materials.append(g)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .68, .75, 1); bg.inputs[1].default_value = .85
s = bpy.data.lights.new('sun', 'SUN'); s.energy = 2.6; s.angle = math.radians(12); so = bpy.data.objects.new('sun', s); sc.collection.objects.link(so); so.rotation_euler = (math.radians(42), math.radians(24), 0)
c = bpy.data.cameras.new('c'); c.lens = 60; cam = bpy.data.objects.new('c', c); sc.collection.objects.link(cam); sc.camera = cam
if solo:
    vis = [objs['PROP_' + n] for n in solo]; bpy.context.view_layer.update()
    P = [o.matrix_world @ Vector(k) for o in vis for k in o.bound_box]; lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
    tgt = (lo + hi) / 2; dist = max(hi.x - lo.x, (hi.z - lo.z) * 1.6, 1.0) * 2.1; d = Vector((.45, -1, .42)).normalized()
else: tgt = Vector((0, .6, .5)); dist = 20.5; d = Vector((.16, -1, .55)).normalized()
cam.location = tgt + d * dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
pr = bpy.context.preferences.addons['cycles'].preferences
for dt in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = dt; pr.get_devices(); [setattr(v, 'use', v.type == dt) for v in pr.devices]; sc.cycles.device = 'GPU'; break
    except Exception as e: print(e)
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .2
sc.render.filepath = HERE + ('/solo.png' if solo else '/contact_sheet.png'); bpy.ops.render.render(write_still=True); print('RENDERED', sc.render.filepath)
