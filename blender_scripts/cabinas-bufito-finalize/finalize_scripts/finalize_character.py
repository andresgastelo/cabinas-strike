# Bufito finalize: Hunyuan GLB -> decimate LODs -> 53-bone rig -> 2048 PBR bake -> FBX/GLB
# Run manually in Blender Text Editor after El-Roble GLBs land in incoming_glb/.
# Text-only preparation; not executed by this lane setup.
import bpy, os, glob, json, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if '__file__' in globals() else r"C:\Users\andre\Downloads\cabinas-bufito-finalize"
IN_DIR = os.path.join(ROOT, "incoming_glb")
OUT_FBX = os.path.join(ROOT, "exports", "fbx")
OUT_GLB = os.path.join(ROOT, "exports", "glb")
OUT_PBR = os.path.join(ROOT, "exports", "pbr")
RENDERS = os.path.join(ROOT, "renders")
for d in (OUT_FBX, OUT_GLB, OUT_PBR, RENDERS):
    os.makedirs(d, exist_ok=True)

LOD_TARGETS = {"LOD0": 12500, "LOD1": 4500, "LOD2": 1900}  # tris, chars 10k-15k LOD0
PBR_SIZE = 2048
ANIMS = ["idle", "run", "sprint", "duck", "jump", "hit_react", "death_collapse"]

def clean_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

def decimate_to(obj, target_tris):
    bpy.context.view_layer.objects.active = obj
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if tris <= target_tris:
        return tris
    mod = obj.modifiers.new("decimate", 'DECIMATE')
    mod.ratio = max(0.01, target_tris / tris)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    wn = obj.modifiers.new("weighted_normal", 'WEIGHTED_NORMAL')
    wn.keep_sharp = True
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)

def normalize(obj, target_height=1.75):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    h = obj.dimensions.z or 1.0
    s = target_height / h
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.location.z -= min((obj.matrix_world @ v.co).z for v in obj.data.vertices)

def setup_render():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0.35
    # World: panza-de-burro sky texture if present, else neutral grey
    # 3-point area lights: Key 400W, Fill 180W, Rim 250W (positions set per shot)

def process(path):
    name = os.path.splitext(os.path.basename(path))[0]
    clean_scene()
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    stats = {"name": name, "lods": {}}
    for lod, target in LOD_TARGETS.items():
        for m in meshes:
            dup = m.copy(); dup.data = m.data.copy(); dup.name = f"{name}_{lod}"
            bpy.context.collection.objects.link(dup)
            normalize(dup)
            stats["lods"][lod] = decimate_to(dup, target)
    # TODO on GLB arrival: bind shared 53-bone skeleton + ANIMS, bake 2048 PBR
    # (BaseColor/Roughness/Metallic/Normal) to OUT_PBR, export FBX/GLB per LOD.
    setup_render()
    print(json.dumps(stats))
    return stats

if __name__ == "__main__":
    glbs = sorted(glob.glob(os.path.join(IN_DIR, "*.glb")))
    print(f"WAITING_ELROBLE_GLBS" if not glbs else f"FOUND {len(glbs)} GLBs")
    for g in glbs:
        process(g)
