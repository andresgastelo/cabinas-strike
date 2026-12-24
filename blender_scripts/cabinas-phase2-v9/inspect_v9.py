import bpy, os
BASE=r"C:\Users\andre\Downloads\cabinas-phase2"
out=[]
for cid in ["chola","chino","pituco","charapa","pnp_male"]:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,"out-v8",cid+".blend"))
    out.append("=== "+cid)
    for c in bpy.data.collections:
        out.append("COL %s n=%d"%(c.name,len(c.objects)))
    for o in bpy.data.objects:
        bb=""
        if o.type=="MESH":
            xs=[v[0] for v in o.bound_box]; ys=[v[1] for v in o.bound_box]; zs=[v[2] for v in o.bound_box]
            # world bbox approx via matrix
            pts=[o.matrix_world @ __import__("mathutils").Vector(v) for v in o.bound_box]
            bb=" bbox x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f] tris=%d mats=%s vg=%d"%(
                min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts),
                min(p.z for p in pts),max(p.z for p in pts),
                sum(len(p.vertices)-2 for p in o.data.polygons),
                [m.name if m else None for m in o.data.materials],len(o.vertex_groups))
        out.append("OBJ %s %s loc=%s scale=%s parent=%s hide=%s%s"%(o.name,o.type,tuple(round(v,3) for v in o.location),tuple(round(v,3) for v in o.scale),o.parent.name if o.parent else "-",o.hide_viewport,bb))
        if o.type=="ARMATURE":
            out.append(" BONES "+" ".join(b.name for b in o.data.bones))
    out.append("MATS "+" | ".join(m.name for m in bpy.data.materials))
    out.append("IMGS "+" | ".join("%s %dx%d"%(i.name,i.size[0],i.size[1]) for i in bpy.data.images))
    out.append("CAM %s lights %s render %s %dx%d"%(
        bpy.context.scene.camera.name if bpy.context.scene.camera else None,
        [o.name for o in bpy.data.objects if o.type=="LIGHT"],
        bpy.context.scene.render.engine,bpy.context.scene.render.resolution_x,bpy.context.scene.render.resolution_y))
open(os.path.join(BASE,"inspect_v9.txt"),"w",encoding="utf-8").write("\n".join(out))
print("INSPECT_V9_DONE")
