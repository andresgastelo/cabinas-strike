import bpy, os, traceback
out=[]
win=bpy.context.window
out.append("win %r scene %r vl %r"%(win,win.scene if win else None,win.view_layer if win else None))
out.append("ctx selected %r"%getattr(bpy.context,"selected_objects","MISSING"))
area=None
for a in win.screen.areas:
    out.append("area %s regions %s"%(a.type,[r.type for r in a.regions]))
    if a.type=="VIEW_3D": area=a
region=next((r for r in area.regions if r.type=="WINDOW"),None)
sel=list(bpy.context.selected_objects) if hasattr(bpy.context,"selected_objects") else []
try:
    with bpy.context.temp_override(window=win,screen=win.screen,area=area,region=region,
            scene=win.scene,view_layer=win.view_layer,selected_objects=sel,
            active_object=bpy.context.view_layer.objects.active):
        out.append("override1 selected %r"%getattr(bpy.context,"selected_objects","MISSING"))
except Exception:
    out.append("override1 ERR\n"+traceback.format_exc())
try:
    with bpy.context.temp_override(window=win,screen=win.screen,area=area,region=region):
        out.append("override2 selected %r vl %r"%(getattr(bpy.context,"selected_objects","MISSING"),getattr(bpy.context,"view_layer","MISSING")))
except Exception:
    out.append("override2 ERR\n"+traceback.format_exc())
# decimate hidden vs visible test on first LOD1 mesh
col=bpy.data.collections.get("chola_LOD1")
if col:
    o=next(x for x in col.objects if x.type=="MESH" and len(x.data.polygons)>200)
    out.append("test mesh %s polys %d hide %s"%(o.name,len(o.data.polygons),o.hide_viewport))
    mod=o.modifiers.new("ProbeDec","DECIMATE"); mod.ratio=0.5
    o.hide_viewport=False
    dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    ev=o.evaluated_get(dg)
    me=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
    out.append("evaluated polys %d"%len(me.polygons))
    bpy.data.meshes.remove(me); o.modifiers.remove(mod); o.hide_viewport=True
open(r"C:\Users\andre\Downloads\cabinas-phase2\probe_ctx.txt","w").write("\n".join(out))
print("PROBE_DONE")
