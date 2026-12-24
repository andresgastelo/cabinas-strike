import bpy,json
from mathutils import Vector
SRC=r'C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\weapons\SM_AKM65.fbx'
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
def bbox():
    mn=Vector((1e18,)*3); mx=Vector((-1e18,)*3)
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        for c in o.bound_box:
            w=o.matrix_world@Vector(c)
            for i in range(3): mn[i]=min(mn[i],w[i]); mx[i]=max(mx[i],w[i])
    return [round(v,1) for v in (mx-mn)]
variants=[
 ("anim",dict(use_anim=True)),
 ("prepost",dict(use_anim=False,use_prepost_rot=False)),
 ("leaf",dict(use_anim=False,ignore_leaf_bones=False,automatic_bone_orientation=False)),
 ("axisY",dict(use_anim=False,axis_forward='Y',axis_up='Z')),
 ("axis-Z",dict(use_anim=False,axis_forward='-Z',axis_up='Y')),
 ("manual",dict(use_anim=False,use_manual_orientation=True,axis_forward='-Z',axis_up='Y')),
 ("offset",dict(use_anim=False,use_anim_offset=True)),
]
out=[]
for name,kw in variants:
    clear()
    try:
        bpy.ops.import_scene.fbx(filepath=SRC,**kw)
        bpy.context.view_layer.update()
        out.append([name,bbox(),len([o for o in bpy.data.objects if o.type=='MESH'])])
    except Exception as e: out.append([name,str(e)[:120]])
open(r'C:\Users\andre\Downloads\debug_variants.json','w').write(json.dumps(out,indent=1))
print(out)
