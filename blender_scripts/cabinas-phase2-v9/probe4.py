import bpy, traceback
out=[]
col=bpy.data.collections.get("chola_LOD1")
o=next(x for x in col.objects if x.name=="SK_chola.body_LOD1")
out.append("before polys %d vg %d sample_weights %s"%(len(o.data.polygons),len(o.vertex_groups),
    [(g.group,round(g.weight,3)) for g in o.data.vertices[0].groups][:4]))
mod=o.modifiers.new("ProbeDec","DECIMATE"); mod.ratio=0.8
o.hide_viewport=False
for x in bpy.data.objects: x.select_set(False)
o.select_set(True); bpy.context.view_layer.objects.active=o
try:
    bpy.ops.object.modifier_apply(modifier=mod.name)
    out.append("apply direct OK polys %d tris %d vg %d sample_weights %s"%(len(o.data.polygons),
        sum(len(p.vertices)-2 for p in o.data.polygons),len(o.vertex_groups),
        [(g.group,round(g.weight,3)) for g in o.data.vertices[0].groups][:4]))
except Exception:
    out.append("apply direct ERR\n"+traceback.format_exc())
    if mod.name in o.modifiers: o.modifiers.remove(mod)
o.hide_viewport=True
open(r"C:\Users\andre\Downloads\cabinas-phase2\probe4.txt","w").write("\n".join(out))
print("PROBE4_DONE")
