import bpy, os, math
from mathutils import Vector
BASE=r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\weapons"
SRC=os.path.join(BASE,"src_glb")
# source, output, real length metres
JOBS=[("pistol.glb","SM_Beretta92FS",0.217),("revolver.glb","SM_Revolver357",0.24),("smg.glb","SM_MP5",0.68),("carbine.glb","SM_AKM65",0.88),("battle.glb","SM_M16A2",1.00),("shotgun.glb","SM_Shotgun12G",1.04),("sniper.glb","SM_Sniper",1.18),("lmg.glb","SM_M60",1.10),("launcher.glb","SM_Launcher40mm",0.79),("he.glb","SM_GrenadeHE",0.11),("flash.glb","SM_GrenadeFlash",0.13)]
for src,name,length in JOBS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC,src))
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    # world bbox
    pts=[]
    for o in objs:
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn=Vector((min(p[i] for p in pts) for i in range(3))); mx=Vector((max(p[i] for p in pts) for i in range(3)))
    dims=mx-mn; axis=max(range(3),key=lambda i:dims[i])
    # parent empty, rotate longest axis to +X, scale to real length, grip pivot ~30% from rear, base at grip height centre
    root=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent=root
    if axis==1: root.rotation_euler=(0,0,math.radians(-90))
    elif axis==2: root.rotation_euler=(0,math.radians(90),0)
    s=length/dims[axis]; root.scale=(s,s,s)
    bpy.context.view_layer.update()
    pts=[]
    for o in objs: pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn=Vector((min(p[i] for p in pts) for i in range(3))); mx=Vector((max(p[i] for p in pts) for i in range(3)))
    # if barrel points -X (muzzle should be +X; assume source muzzle at max axis end after rotation, flip if centre of mass rear-heavy is unreliable) keep as-is
    root.location.x -= mn.x + length*0.30
    root.location.y -= (mn.y+mx.y)/2
    root.location.z -= mn.z + (mx.z-mn.z)*0.35
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects: o.select_set(True)
    bpy.context.view_layer.objects.active=root
    with bpy.context.temp_override(selected_objects=list(bpy.context.scene.objects),active_object=root,object=root):
        bpy.ops.export_scene.fbx(filepath=os.path.join(BASE,name+".fbx"),use_selection=True,axis_forward='X',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,embed_textures=True,path_mode='COPY',mesh_smooth_type='FACE')
    print("EXPORTED",name)
print("DONE",len(JOBS))
