import bpy, sys, math
src = open('E:/Cabinas Strike - San Miguel/anchors/open_plaza/build_open_plaza.py', encoding='utf-8').read()
ROOT = 'E:/Cabinas Strike - San Miguel'
import json; from mathutils import Vector
S = eval(src.split('S = [',1)[1].join(['',''])) if False else eval('[' + src.split('\nS = [',1)[1].split('\n')[0].split(']  #')[0] + ']')
ns = {'json':json,'math':math,'ROOT':ROOT,'S':S}
exec('def inpoly' + src.split('\ndef inpoly',1)[1].split('def rbox')[0], ns)
exec(src.split('# ---------------- props: every one checked',1)[1].split('\n',1)[1].split('REJ = {}')[0], ns)
for lab in ('buildings','props'):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{ROOT}/anchors/open_plaza/open_plaza_{lab}.glb'); bpy.context.view_layer.update()
    P = [o.matrix_world @ v.co for o in bpy.context.scene.objects if o.type=='MESH' for v in o.data.vertices]
    G = [(p.x,p.y) for p in P if p.z < 2.0]
    outside = [p for p in G if not ns['inpoly'](p,S) and ns['polyd'](p,S) > .15]
    road = [p for p in G if any(ns['segd'](p,a,b) < hw-.3 for a,b,hw in ns['ROADS'])]
    print('SITECHECK', lab, 'lowverts', len(G), 'outside_outline', len(outside), 'max_out_m %.1f' % max([ns['polyd'](p,S) for p in outside] or [0]), 'in_lanes', len(road))
