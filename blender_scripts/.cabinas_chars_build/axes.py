import bpy,importlib
bpy.ops.wm.read_factory_settings(use_empty=True)
mod="bl_ext.user_default.mpfb"; bpy.ops.preferences.addon_enable(module=mod)
HS=importlib.import_module(mod+".services.humanservice").HumanService
body=HS.create_human(); rig=HS.add_builtin_rig(body,"game_engine")
for n in ["pelvis","spine_01","upperarm_l","lowerarm_l","upperarm_r","thigh_l","calf_l","head"]:
    b=rig.data.bones[n]
    print(n,"head",tuple(round(v,3) for v in b.head_local),"tail",tuple(round(v,3) for v in b.tail_local))
    m=b.matrix_local
    for i,ax in enumerate("XYZ"):
        print(" ",ax,tuple(round(m[j][i],3) for j in range(3)))
