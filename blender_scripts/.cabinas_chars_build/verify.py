import bpy,os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.join(os.getcwd(),"out/characters/SK_pnp_female.fbx"))
print("VERIFY objects",[(o.name,o.type) for o in bpy.data.objects])
print("VERIFY actions",[a.name for a in bpy.data.actions])
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
print("VERIFY bones",len(arm.data.bones),[b.name for b in arm.data.bones][:12])
print("VERIFY polys",sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
