import json,struct,sys
from mathutils import Vector
import bpy
R="E:/Cabinas Strike - San Miguel/anchors/media_luna/"
O=Vector((917.15,-998.05));E=Vector((.882,-.4715)).normalized();N=Vector((-E.y,E.x))
quad=[((Vector(p)-O).dot(E),(Vector(p)-O).dot(N)) for p in ((923.1,-948.3),(954.7,-965.2),(910.9,-1047.5),(879.9,-1031.2))]
def outside(s,t):   # metres beyond the worst edge of the site polygon
    worst=-1e9
    c=Vector((sum(q[0] for q in quad)/4,sum(q[1] for q in quad)/4))
    for i in range(4):
        a,b=Vector(quad[i]),Vector(quad[(i+1)%4]); d=(b-a).normalized(); n=Vector((d.y,-d.x))
        if (c-a).dot(n)>0: n=-n
        worst=max(worst,(Vector((s,t))-a).dot(n))
    return worst
for tag in ("buildings","props"):
    f=R+f"media_luna_{tag}.glb"; b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n])
    print('MATS',tag,len(j['materials']),'masked',[m['name'] for m in j['materials'] if m.get('alphaMode')=='MASK'],'MB',round(len(b)/1e6,1))
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update()
    mx=-1e9; zmax=-9; zmin=9
    for o in bpy.context.scene.objects:
        if o.type!='MESH': continue
        for v in o.data.vertices:
            p=o.matrix_world@v.co; zmin=min(zmin,p.z); zmax=max(zmax,p.z)
            if p.z<2.0: d=Vector((p.x,p.y))-O; mx=max(mx,outside(d.dot(E),d.dot(N)))
    print('SITE',tag,'max beyond polygon below 2 m:',round(mx,2),'z',round(zmin,2),round(zmax,2))
