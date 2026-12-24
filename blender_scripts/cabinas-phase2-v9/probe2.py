import bpy, os, traceback
out=[]
# decimate replication
col=bpy.data.collections.get("chola_LOD1")
o=next(x for x in col.objects if x.name=="SK_chola.body_LOD1")
out.append("before polys %d tris %d hide %s mods %s"%(len(o.data.polygons),
    sum(len(p.vertices)-2 for p in o.data.polygons),o.hide_viewport,
    [(m.name,m.type,m.show_viewport) for m in o.modifiers]))
mod=o.modifiers.new("V9Decimate","DECIMATE"); mod.ratio=0.80
disabled=[]
for m in o.modifiers:
    if m is not mod and m.show_viewport:
        m.show_viewport=False; disabled.append(m)
o.hide_viewport=False
dg=bpy.context.evaluated_depsgraph_get(); dg.update()
ev=o.evaluated_get(dg)
me=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
out.append("evaluated polys %d tris %d"%(len(me.polygons),sum(len(p.vertices)-2 for p in me.polygons)))
bpy.data.meshes.remove(me); o.modifiers.remove(mod)
for m in disabled: m.show_viewport=True
o.hide_viewport=True
# direct FBX export no override
try:
    for x in bpy.data.objects: x.select_set(False)
    arm=next(x for x in bpy.data.objects if x.type=="ARMATURE")
    arm.select_set(True)
    lod0=[x for x in bpy.data.collections["chola_LOD0"].objects if x.type=="MESH"]
    for x in lod0: x.hide_viewport=False; x.select_set(True)
    bpy.context.view_layer.objects.active=arm
    p=r"C:\Users\andre\Downloads\cabinas-phase2\probe_export.fbx"
    bpy.ops.export_scene.fbx(filepath=p,use_selection=True,object_types={"ARMATURE","MESH"},add_leaf_bones=False,bake_anim=False)
    out.append("FBX direct OK %d"%os.path.getsize(p))
except Exception:
    out.append("FBX direct ERR\n"+traceback.format_exc())
open(r"C:\Users\andre\Downloads\cabinas-phase2\probe2.txt","w").write("\n".join(out))
print("PROBE2_DONE")
