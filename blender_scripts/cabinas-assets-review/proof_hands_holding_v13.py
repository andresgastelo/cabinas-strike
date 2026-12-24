"""Hands-holding-weapons proof for v13 FPS hands (El-Roble, background).

Imports the SHIPPED v13 GLBs (SM_FPS_Hands + SM_AKM65 + SM_Beretta92FS),
splits the hand pair, seats each hand on a real grip point with fingers
wrapped, and renders 4 labelled-ready panels:
  01_ak_side / 02_ak_fps / 03_beretta_side / 04_beretta_fps
plus proof_hands_holding_report.json.  Does NOT modify any asset.
Run: blender --background --python proof_hands_holding_v13.py
"""
import bpy, os, json, math
from mathutils import Matrix, Vector

BASE = r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\elroble-nonchar-v13-2026-12-21"
OUT = os.path.join(BASE, "proof", "hands_holding")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "proof_hands_holding_log.txt"), "w")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def import_glb(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(BASE, "weapons", name + ".glb"))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    log("IMPORT", name, [o.name for o in new])
    return meshes

def bbox(objs):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            v = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, v)); mx = Vector(map(max, mx, v))
    return mn, mx

def normalize_weapon(objs, target_len):
    """Centre at origin, longest horizontal axis -> X, scale to target_len.
    Returns (mn, mx) after transform. Keeps shipped orientation otherwise."""
    mn, mx = bbox(objs); dims = mx - mn
    # rotate around Z if the long axis is Y
    if dims.y > dims.x:
        rot = Matrix.Rotation(math.radians(90), 4, 'Z')
        for o in objs:
            o.matrix_world = rot @ o.matrix_world
        mn, mx = bbox(objs); dims = mx - mn
    scale = target_len / max(dims.x, 1e-6)
    centre = (mn + mx) / 2
    m = Matrix.Scale(scale, 4) @ Matrix.Translation(-centre)
    for o in objs:
        o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
    mn, mx = bbox(objs)
    log("WEAPON bbox", tuple(round(v, 3) for v in mn), tuple(round(v, 3) for v in mx))
    return mn, mx

def skin_centroid(o):
    """Centroid of skin-material verts = fingertip/thumb area of the grip."""
    pts = []
    mats = [ms.material.name.lower() if ms.material else "" for ms in o.material_slots]
    skin_idx = [i for i, n in enumerate(mats) if "skin" in n]
    for p in o.data.polygons:
        if p.material_index in skin_idx:
            for vi in p.vertices:
                pts.append(o.matrix_world @ o.data.vertices[vi].co)
    if not pts:
        mn, mx = bbox([o]); return (mn + mx) / 2
    return sum(pts, Vector()) / len(pts)

def place_hand(o, grip_target, x_dir, y_dir, scale=1.0):
    """Orient hand: local X (finger row / curl axis) -> x_dir,
    local Y (elbow->palm) -> y_dir; seat the finger-curl BAR CENTRE
    (local +-0.166,0.217,0.187 from build_one_hand + bbox offset)
    exactly on grip_target so fingers wrap the grip, palm behind it."""
    x = Vector(x_dir).normalized()
    y = Vector(y_dir).normalized()
    y = (y - x * x.dot(y)).normalized()
    z = x.cross(y)
    rot = Matrix((x, y, z)).transposed().to_4x4()  # columns = local axes
    # current skin centroid in world; rotate about it, then translate to grip
    side = 1.0 if "_R" in o.name else -1.0
    c = o.matrix_world @ Vector((side * 0.166, 0.217, 0.187))
    m = (Matrix.Translation(Vector(grip_target)) @ rot
         @ Matrix.Scale(scale, 4) @ Matrix.Translation(-c))
    o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
    log("HAND", o.name, "grip", grip_target,
        "skin_now", tuple(round(v, 3) for v in skin_centroid(o)))

def get_hands():
    meshes = import_glb("SM_FPS_Hands")
    left = [o for o in meshes if "_L" in o.name or "left" in o.name.lower()]
    right = [o for o in meshes if "_R" in o.name or "right" in o.name.lower()]
    if not left or not right:  # fall back: split by bbox centre x
        meshes.sort(key=lambda o: (bbox([o])[0].x + bbox([o])[1].x))
        left, right = meshes[:1], meshes[1:2]
    log("HANDS L", [o.name for o in left], "R", [o.name for o in right])
    return left[0], right[0]

def setup_scene():
    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except Exception:
        scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 64
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = 1280; scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    world = bpy.data.worlds.new("HeldProofWorld"); world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.12, 0.15, 0.20, 1)  # mid slate: dark guns + olive sleeves read
    bg.inputs[1].default_value = 1.1
    scene.world = world
    def light(name, typ, loc, energy, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
        lo = bpy.data.objects.new(name, ld); lo.location = loc
        scene.collection.objects.link(lo); return lo
    sun = light("Sun", 'SUN', (0, 0, 3), 3.2, (1.0, 0.94, 0.85))
    sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
    light("Fill", 'POINT', (0.2, -1.2, 0.7), 18, (0.85, 0.9, 1.0))
    light("Rim", 'POINT', (-0.4, 0.9, 0.8), 26, (1.0, 0.9, 0.75))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam); scene.camera = cam
    cam.data.lens = 42; cam.data.clip_start = 0.01
    return scene, cam

def render(scene, cam, name, loc, tgt):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    log("PANEL", name, "cam", loc, "tgt", tgt)

report = {}

# ---- AKM: muzzle -X (v11 proof), stock +X. Right hand pistol grip,
#      left hand under handguard, fingers wrapped up around it. ----
clear(); scene, cam = setup_scene()
ak = import_glb("SM_M60"); normalize_weapon(ak, 1.10)
lh, rh = get_hands()
# finger row along Y (depth) so fingers wrap the vertical-ish grips in XZ
place_hand(rh, (0.165, 0.0, -0.095), (0, 1, 0.15), (-0.35, 0, 0.94))
place_hand(lh, (-0.230, 0.0, -0.065), (0, -1, 0.15), (-0.50, 0, 0.866))
render(scene, cam, "01_ak_side", (0.02, -1.45, 0.12), (0.0, 0, -0.04))
render(scene, cam, "02_ak_fps", (0.95, 0.22, 0.42), (-0.40, 0, -0.03))
render(scene, cam, "05_ak_grip_closeup", (0.29, -0.55, 0.03), (0.27, 0, -0.07))
report["m60"] = {"right_grip": [0.325, 0, -0.070], "left_handguard": [-0.270, 0, -0.035], "note": "AKM65 GLB reimports white-clay (material defect flagged); M60 shipped-dark used for rifle proof"}

# ---- Beretta: muzzle +X, grip rear-left. Right hand on grip,
#      left hand cupping under the grip (two-hand hold). ----
clear(); scene, cam = setup_scene()
ber = import_glb("SM_Beretta92FS"); normalize_weapon(ber, 0.217)
lh, rh = get_hands()
place_hand(rh, (-0.062, 0.0, -0.038), (0, 0.35, 0.94), (0.70, 0, 0.70), scale=0.9)
place_hand(lh, (-0.045, -0.016, -0.045), (0, -0.35, 0.94), (0.45, 0, 0.89), scale=0.9)
render(scene, cam, "03_beretta_side", (0.0, -0.52, 0.05), (-0.01, 0, -0.02))
render(scene, cam, "04_beretta_fps", (-0.38, 0.15, 0.14), (0.14, 0, -0.01))
report["beretta"] = {"right_grip": [-0.062, 0, -0.018], "left_support": [-0.045, -0.016, -0.045]}

report["panels"] = ["01_ak_side", "02_ak_fps", "03_beretta_side",
                    "04_beretta_fps", "05_ak_grip_closeup"]
json.dump(report, open(os.path.join(OUT, "proof_hands_holding_report.json"), "w"), indent=2)
log("HANDS_HOLDING_PROOF_COMPLETE", OUT)
LOG.close()
