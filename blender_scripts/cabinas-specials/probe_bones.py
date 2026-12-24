import bpy, os
BASE=r"C:\Users\andre\Downloads\cabinas-phase2"
out=[]
for cid in ("pituco","pnp_male","chino","charapa"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,"out-v21",cid+".blend"))
    arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
    out.append("=== "+cid)
    for name in ("Root","pelvis","spine_01","spine_02","spine_03","neck_01","head",
                 "clavicle_l","upperarm_l","lowerarm_l","hand_l","upperarm_r","lowerarm_r","hand_r",
                 "thigh_l","calf_l","foot_l","ball_l","thigh_r","calf_r","foot_r"):
        pb=arm.pose.bones[name]
        h=arm.matrix_world@pb.head; t=arm.matrix_world@pb.tail
        out.append("%s head %.3f %.3f %.3f tail %.3f %.3f %.3f"%(name,h.x,h.y,h.z,t.x,t.y,t.z))
    # torso front surface y at chest heights from body+garment LOD0
    col=bpy.data.collections.get(cid+"_LOD0")
    s=arm.scale.x; lz=arm.location.z
    for z in (1.55,1.45,1.35,1.25,1.10,0.95,0.75,0.50,0.25):
        ys=[v.co.y*s for o in col.objects if o.type=="MESH" for v in o.data.vertices
            if abs((v.co.z*s+lz)-z)<0.04 and abs(v.co.x*s)<0.10]
        if ys: out.append("fronty z=%.2f miny=%.3f maxy=%.3f"%(z,min(ys),max(ys)))
with open(os.path.join(BASE,"probe_bones.txt"),"w") as f: f.write("\n".join(out))
print("BONES PROBE DONE")
