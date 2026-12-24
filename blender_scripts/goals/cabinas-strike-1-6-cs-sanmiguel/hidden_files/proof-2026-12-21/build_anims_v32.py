import bpy, os, math, json
from mathutils import Vector, Euler

BASE = r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\characters"
OUT = os.path.join(BASE, "blender-anims-pc6-2026-12-21")
PREV = os.path.join(OUT, "previews")
os.makedirs(PREV, exist_ok=True)
CHARS = [
    ("cholo", "blender-v8-9-2026-12-21"), ("keiko", "blender-v8-9-2026-12-21"),
    ("negro", "blender-v8-9-2026-12-21"), ("alan", "blender-v20-pc6-2026-12-21"),
    ("papa", "blender-v20-pc6-2026-12-21"), ("pnp_female", "blender-v20-pc6-2026-12-21"),
]
ONLY = os.environ.get("ANIM_ONLY", "").strip()

def aim_chain(arm, targets, yaw=0.0, pitch=0.0, zoff=0.0):
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm  # v3: no mode_set op (context poll fail in run_all)
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    pb_p = arm.pose.bones["pelvis"]
    w_rot = Euler((math.radians(pitch), 0, math.radians(yaw)), "XYZ").to_matrix()
    rest_m = (arm.matrix_world.to_3x3() @ pb_p.bone.matrix_local.to_3x3()).normalized()
    pb_p.rotation_quaternion = (rest_m.inverted() @ w_rot @ rest_m).to_quaternion()
    pb_p.location = rest_m.inverted() @ Vector((0, 0, zoff))
    bpy.context.view_layer.update()
    for bname, td in targets:
        if bname not in arm.pose.bones: continue
        pb = arm.pose.bones[bname]
        cur_w = (arm.matrix_world.to_3x3() @ pb.matrix.to_3x3()).normalized()
        cur_dir = (cur_w @ Vector((0, 1, 0))).normalized()
        dq = cur_dir.rotation_difference(Vector(td).normalized())
        m_loc = cur_w.inverted() @ dq.to_matrix() @ cur_w
        pb.rotation_quaternion = (pb.rotation_quaternion.to_matrix() @ m_loc).to_quaternion()
        bpy.context.view_layer.update()
    # v3: stay in OBJECT mode, pose bones keyed directly

def mirror(targets):
    out = []
    for n, d in targets:
        n2 = n[:-1] + ("r" if n.endswith("_l") else "l") if n.endswith(("_l", "_r")) else n
        out.append((n2, (-d[0], d[1], d[2])))
    return out

SPRINT_A = [
    ("spine_01",(0,-0.22,0.98)),("spine_02",(0,-0.24,0.97)),("spine_03",(0,-0.20,0.98)),("head",(0,0.02,1.0)),
    ("clavicle_l",(0.94,-0.28,-0.05)),("upperarm_l",(0.22,-0.68,-0.71)),("lowerarm_l",(-0.18,-0.85,0.50)),
    ("clavicle_r",(-0.94,0.24,-0.05)),("upperarm_r",(-0.22,0.70,-0.68)),("lowerarm_r",(0.05,-0.55,-0.83)),
    ("thigh_r",(-0.06,-0.78,-0.62)),("calf_r",(-0.04,0.30,-0.95)),("foot_r",(0,-0.94,-0.34)),
    ("thigh_l",(0.06,0.58,-0.81)),("calf_l",(0.04,0.92,-0.39)),("foot_l",(0,0.35,-0.94)),
]
DUCK = [
    ("spine_01",(0,-0.38,0.93)),("spine_02",(0,-0.40,0.92)),("spine_03",(0,-0.34,0.94)),("head",(0,-0.05,1.0)),
    ("upperarm_l",(0.30,-0.55,-0.78)),("lowerarm_l",(0.10,-0.90,-0.20)),
    ("upperarm_r",(-0.30,-0.55,-0.78)),("lowerarm_r",(-0.10,-0.90,-0.20)),
    ("thigh_l",(0.20,-0.88,-0.43)),("calf_l",(0.08,0.42,-0.90)),("foot_l",(0.05,-0.98,-0.12)),
    ("thigh_r",(-0.20,-0.88,-0.43)),("calf_r",(-0.08,0.42,-0.90)),("foot_r",(-0.05,-0.98,-0.12)),
]
JUMP_AIR = [
    ("spine_01",(0,-0.15,0.99)),("spine_02",(0,-0.16,0.99)),("head",(0,0.02,1.0)),
    ("upperarm_l",(0.55,-0.55,-0.35)),("lowerarm_l",(0.15,-0.85,0.25)),
    ("upperarm_r",(-0.55,-0.55,-0.35)),("lowerarm_r",(-0.15,-0.85,0.25)),
    ("thigh_r",(-0.10,-0.72,-0.69)),("calf_r",(-0.05,0.75,-0.66)),("foot_r",(0,-0.55,-0.83)),
    ("thigh_l",(0.10,0.30,-0.95)),("calf_l",(0.05,0.85,-0.52)),("foot_l",(0,-0.40,-0.92)),
]
ANIMS = {
    "sprint": [(1, SPRINT_A, 12, 11, -0.07), (7, mirror(SPRINT_A), -12, 11, -0.03),
               (13, SPRINT_A, 12, 11, -0.07), (19, mirror(SPRINT_A), -12, 11, -0.03), (25, SPRINT_A, 12, 11, -0.07)],
    "duck": [(1, [], 0, 0, 0.0), (7, DUCK, 0, 16, -0.37), (13, DUCK, 0, 16, -0.37), (19, [], 0, 0, 0.0)],
    "jump": [(1, [], 0, 0, 0.0), (6, DUCK, 0, 14, -0.30), (12, JUMP_AIR, 0, 6, 0.44),
             (18, DUCK, 0, 14, -0.28), (24, [], 0, 0, 0.0)],
}
PROOF_FRAME = {"sprint": 1, "duck": 10, "jump": 12}

def key_all(arm, frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("location", frame=frame)

results = {"_criteria": {"sprint_frames": 25, "sprint_lean_pitch_deg": 11, "duck_pelvis_zoff": -0.37, "jump_apex_zoff": 0.44, "jump_arm_tuck": "upper 40deg fwd/out, elbow ~85deg (Gemini v31 fix)", "proof_frames": PROOF_FRAME if False else {"sprint": 1, "duck": 10, "jump": 12}}}
for cid, folder in CHARS:
    if ONLY and cid != ONLY: continue
    src = os.path.join(BASE, folder, cid + ".blend")
    bpy.ops.wm.open_mainfile(filepath=src)
    # ensure everything is in the active view layer (rig may sit in excluded collection)
    def _unexclude(lc):
        lc.exclude=False; lc.hide_viewport=False
        for c in lc.children: _unexclude(c)
    _unexclude(bpy.context.view_layer.layer_collection)
    for o in bpy.data.objects:
        o.hide_viewport=False; o.hide_set(False)
        if o.name not in bpy.context.scene.collection.objects:
            try: bpy.context.scene.collection.objects.link(o)
            except Exception: pass
    bpy.context.view_layer.update()
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    bpy.context.view_layer.objects.active = arm
    if not arm.animation_data: arm.animation_data_create()
    for name, keys in ANIMS.items():
        act = bpy.data.actions.new(name=f"{cid}_{name}")
        arm.animation_data.action = act
        for frame, targets, yaw, pitch, zoff in keys:
            aim_chain(arm, targets, yaw, pitch, zoff)
            key_all(arm, frame)
        track = arm.animation_data.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, int(keys[0][0]), act)
        strip.frame_end = keys[-1][0]
    arm.animation_data.action = None
    # proof renders
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 32
    scene.view_settings.view_transform = "Standard"
    if not scene.world:
        scene.world = bpy.data.worlds.new("AnimStudio"); scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg: bg.inputs["Color"].default_value = (0.12, 0.15, 0.19, 1.0); bg.inputs["Strength"].default_value = 0.6
    if not any(o.type == "LIGHT" for o in bpy.data.objects):
        for lname, loc, rot, energy in [("Key", (-2.2, -1.6, 2.3), (56, 0, -52), 262), ("Fill", (2.0, -1.7, 1.5), (74, 0, 46), 68)]:
            ld = bpy.data.lights.new(lname, type="AREA"); ld.energy = energy; ld.size = 1.0
            lo = bpy.data.objects.new(lname, ld); lo.location = loc
            lo.rotation_euler = [math.radians(a) for a in rot]
            bpy.context.collection.objects.link(lo)
    cam = next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
    if cam is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (2.65, -3.20, 1.30)  # v3.1 wider: jump apex +0.44 was cropping head
    cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x = 512; scene.render.resolution_y = 512
    scene.render.image_settings.file_format = "PNG"
    for name in ANIMS:
        # isolate this NLA track for proof
        for t in arm.animation_data.nla_tracks: t.mute = (t.name != name)
        scene.frame_set(PROOF_FRAME[name])
        scene.render.filepath = os.path.join(PREV, f"{cid}_{name}.png")
        bpy.ops.render.render(write_still=True)
    for t in arm.animation_data.nla_tracks: t.mute = False
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{cid}_anim.blend"))
    for o in bpy.data.objects: o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, f"{cid}_anim.fbx"),
        use_selection=False, bake_anim=True, bake_anim_use_nla_strips=True,
        bake_anim_use_all_actions=False, add_leaf_bones=False)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f"{cid}_anim.glb"),
        export_format="GLB", export_animations=True, export_animation_mode="NLA_TRACKS")
    results[cid] = {"actions": [a.name for a in bpy.data.actions if a.name.startswith(cid)],
                    "bones": len(arm.data.bones)}
    print("ANIM_OK", cid, results[cid], flush=True)

with open(os.path.join(OUT, "anim_stats.json"), "w") as f:
    json.dump(results, f, indent=2)
print("ANIMS_COMPLETE", results, flush=True)
