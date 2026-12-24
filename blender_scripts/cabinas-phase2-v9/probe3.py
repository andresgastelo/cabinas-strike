import bpy
out=[]
col=bpy.data.collections.get("chola_LOD1")
o=next(x for x in col.objects if x.name=="SK_chola.body_LOD1")
# reset pose
arm=next(x for x in bpy.data.objects if x.type=="ARMATURE")
for pb in arm.pose.bones:
    pb.rotation_mode="QUATERNION"; pb.rotation_quaternion=(1,0,0,0)
    pb.location=(0,0,0); pb.scale=(1,1,1)
bpy.context.view_layer.update()
o.hide_viewport=False
dg=bpy.context.evaluated_depsgraph_get(); dg.update()
ev=o.evaluated_get(dg)
me=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
out.append("orig verts %d eval verts %d polys %d/%d"%(len(o.data.vertices),len(me.vertices),len(o.data.polygons),len(me.polygons)))
if len(me.vertices)==len(o.data.vertices):
    md=max((a.co-b.co).length for a,b in zip(o.data.vertices,me.vertices))
    out.append("max vert diff %.6f"%md)
bpy.data.meshes.remove(me)
mod=o.modifiers.new("ProbeDec","DECIMATE"); mod.ratio=0.8
dg=bpy.context.evaluated_depsgraph_get(); dg.update()
ev=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
out.append("decimate0.8 polys %d tris %d vg_attr %s"%(len(me.polygons),
    sum(len(p.vertices)-2 for p in me.polygons),
    [a.name for a in me.attributes][:12]))
bpy.data.meshes.remove(me); o.modifiers.remove(mod); o.hide_viewport=True
open(r"C:\Users\andre\Downloads\cabinas-phase2\probe3.txt","w").write("\n".join(out))
print("PROBE3_DONE")
