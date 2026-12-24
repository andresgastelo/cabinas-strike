import bpy, os, json
BASE=r"C:\Users\andre\Downloads\cabinas-phase2"
out={}
for base in ("pituco","pnp_male","chino"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,"out-v21",base+".blend"))
    arm=next(o for o in bpy.data.objects if o.type=="ARMATURE")
    s=arm.scale.x; lz=arm.location.z
    rows=[]
    for ob in bpy.data.objects:
        if ob.type!="MESH": continue
        pts=[(v.co.x*s,v.co.y*s,v.co.z*s+lz) for v in ob.data.vertices]
        if not pts: continue
        mn=[min(p[i] for p in pts) for i in range(3)]; mx=[max(p[i] for p in pts) for i in range(3)]
        if mx[2]>1.35:  # head/upper only
            rows.append({"name":ob.name,"verts":len(pts),"min":[round(x,3) for x in mn],"max":[round(x,3) for x in mx],
                         "cols":[c.name for c in ob.users_collection],
                         "mats":[slot.material.name if slot.material else None for slot in ob.material_slots]})
    bones={}
    for bn in ("head","neck_01","spine_03","hand_l","hand_r"):
        if bn in arm.data.bones:
            b=arm.data.bones[bn]; bones[bn]={"head":[round(x,3) for x in (arm.matrix_world@b.head_local)],
                                             "tail":[round(x,3) for x in (arm.matrix_world@b.tail_local)]}
    out[base]={"arm_scale":s,"arm_loc":[round(x,3) for x in arm.location],"bones":bones,"upper_objects":rows}
with open(os.path.join(BASE,"probe-v20-heads.json"),"w") as f: json.dump(out,f,indent=1)
print("PROBE_V20_DONE")
