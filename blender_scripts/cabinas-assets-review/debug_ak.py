import bpy,json
from pathlib import Path
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.fbx(filepath=r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\weapons\SM_AKM65.fbx",use_anim=False,ignore_leaf_bones=True,automatic_bone_orientation=True)
out=[]
for o in bpy.context.scene.objects:
    out.append(dict(name=o.name,type=o.type,parent=o.parent.name if o.parent else None,
      loc=[round(float(x),3) for x in o.matrix_world.translation],
      scale=[round(float(x),4) for x in o.scale],dims=[round(float(x),3) for x in o.dimensions]))
Path(r"C:\Users\andre\Downloads\debug_ak.json").write_text(json.dumps(out,indent=1))
print(out)
