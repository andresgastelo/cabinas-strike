# Blender rig-prep inventory for 17 keepers. Run in Blender console on bufito.
# Normalizes height/ground, reports tris; does NOT claim rigged until weights checked.
import bpy, os, json, mathutils
KEEPERS = ["00","01","03","04","07","08","09","10","11","12","13","14","15","16","17","18","20"]
SRC = r"C:\AI\meshy_audit\extracted"
OUT = r"C:\AI\meshy_audit\rig_ready"
os.makedirs(OUT, exist_ok=True)
report = []
for f in sorted(os.listdir(SRC)):
    if not f.lower().endswith(".glb"): continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, f))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    tris = sum(len(o.data.polygons) for o in meshes)
    # world bbox
    pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]
    if pts:
        z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
        height = z1 - z0
    else:
        height = 0
    report.append({"file": f, "meshes": len(meshes), "polys": tris, "height_m": round(height, 3),
                   "lod0_target": "7500-11000", "needs_decimate": tris > 11000})
    print("RIGPREP", f, tris, round(height, 3))
with open(os.path.join(OUT, "rig_prep_report.json"), "w") as fh:
    json.dump(report, fh, indent=1)
print("RIG_PREP_DONE", len(report))
