import bpy, os
BASE=r"C:\Users\andre\Downloads\cabinas-phase2"
out=[]
for cid in ("pituco","pnp_male","chino","charapa"):
    p=os.path.join(BASE,"out-v21",cid+".blend")
    bpy.ops.wm.open_mainfile(filepath=p)
    arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
    out.append("=== %s arm=%s scale=%s loc=%s bones=%d"%(cid,arm.name,tuple(arm.scale),tuple(arm.location),len(arm.data.bones)))
    out.append("BONES "+",".join(b.name for b in arm.data.bones))
    for col in bpy.data.collections:
        objs=[o for o in col.objects]
        if objs:
            out.append("COL %s: %s"%(col.name,", ".join("%s[%s tris=%d mats=%s]"%(o.name,o.type,sum(len(pg.vertices)-2 for pg in o.data.polygons) if o.type=="MESH" else 0,"/".join(s.material.name if s.material else "-" for s in o.material_slots)) for o in objs)))
    # world bbox of LOD0
    col=bpy.data.collections.get(cid+"_LOD0")
    if col:
        xs=[];ys=[];zs=[]
        s=arm.scale.x; lz=arm.location.z
        for o in col.objects:
            if o.type!="MESH": continue
            for v in o.data.vertices:
                xs.append(v.co.x*s); ys.append(v.co.y*s); zs.append(v.co.z*s+lz)
        out.append("BBOX x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f"%(min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)))
    for m in bpy.data.materials:
        imgs=[]
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type=="TEX_IMAGE" and n.image: imgs.append("%s %dx%d"%(n.image.name,n.image.size[0],n.image.size[1]))
        if imgs: out.append("MAT %s imgs=%s"%(m.name,";".join(imgs)))
with open(os.path.join(BASE,"probe_specials.txt"),"w",encoding="utf-8") as f:
    f.write("\n".join(out))
print("PROBE DONE")
