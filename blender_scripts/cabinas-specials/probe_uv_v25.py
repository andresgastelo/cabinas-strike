import bpy, os, json
BASE = r"C:\Users\andre\Downloads\cabinas-phase2"
out = {}
for base in ("pituco", "pnp_male", "chino"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE, "out-v21", base + ".blend"))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    s, lz = arm.scale.x, arm.location.z
    info = {"bones": len(arm.data.bones), "arm_scale": s, "arm_lz": lz, "objects": []}
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        mats = []
        for slot in ob.material_slots:
            m = slot.material
            imgs = []
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image:
                        imgs.append([n.image.name, list(n.image.size), n.image.filepath])
            mats.append({"mat": m.name if m else None, "imgs": imgs})
        xs = [v.co.x * s for v in me.vertices]
        ys = [v.co.y * s for v in me.vertices]
        zs = [v.co.z * s + lz for v in me.vertices]
        entry = {"name": ob.name, "verts": len(me.vertices),
                 "tris": sum(len(p.vertices) - 2 for p in me.polygons),
                 "uv_layers": [u.name for u in me.uv_layers],
                 "mats": mats,
                 "bounds_x": [round(min(xs), 3), round(max(xs), 3)] if xs else None,
                 "bounds_y": [round(min(ys), 3), round(max(ys), 3)] if ys else None,
                 "bounds_z": [round(min(zs), 3), round(max(zs), 3)] if zs else None,
                 "collections": [c.name for c in ob.users_collection]}
        # face-region UV sample for body meshes
        if ".body" in ob.name and me.uv_layers:
            uv = me.uv_layers.active.data
            samples = []
            for p in me.polygons:
                cx, cy, cz = p.center.x * s, p.center.y * s, p.center.z * s + lz
                if cz > 1.45 and cy < -0.04 and abs(cx) < 0.12:
                    uvs = [uv[li].uv for li in p.loop_indices]
                    samples.append([round(cx, 3), round(cy, 3), round(cz, 3),
                                    round(sum(u.x for u in uvs) / len(uvs), 3),
                                    round(sum(u.y for u in uvs) / len(uvs), 3)])
            entry["face_uv_samples"] = samples[:400]
            entry["face_uv_count"] = len(samples)
        info["objects"].append(entry)
    out[base] = info
with open(os.path.join(BASE, "probe-uv-v25.json"), "w") as f:
    json.dump(out, f, indent=1)
print("PROBE_UV_V25_DONE")
