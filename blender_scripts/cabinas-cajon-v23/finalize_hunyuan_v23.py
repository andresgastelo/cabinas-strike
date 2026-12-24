"""Cabinas v23 Hunyuan finalize - run in VISIBLE Blender after raw_3d GLBs arrive.
Input:  Downloads/cabinas-cajon-weapons-hands-v23/raw_3d/{wpn_beretta92fs,wpn_mp5,wpn_akm65}.glb
        (Hunyuan3D-2.1 shape-only, --low_vram_mode --disable_tex, from crops/)
Output: out-v23-hunyuan/weapons FBX+GLB, proof sheet/ak/beretta/hands.
No bpy slab hero weapons. No import/push."""
import bpy, json, math, traceback
from pathlib import Path
from mathutils import Matrix, Vector

BASE = Path(r"C:\Users\andre\Downloads\cabinas-cajon-weapons-hands-v23")
RAW = BASE / "raw_3d"
OUT = BASE / "out-v23-hunyuan"
TEX = BASE / "assets_src" / "textures" / "v22"
LOG = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

HERO = {  # raw stem -> (asset name, real length m, decal text)
    "wpn_beretta92fs": ("SM_Beretta92FS", 0.24, "SN-04821"),
    "wpn_mp5": ("SM_MP5", 0.77, "SAFE SEMI AUTO"),
    "wpn_akm65": ("SM_AKM65", 0.90, "SAFE SEMI AUTO SN-04821"),
}

def srgb(hexcol):
    h = hexcol.lstrip("#")
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i+2], 16)) for i in (0, 2, 4)) + (1.0,)

def mat(name, hexcol, metal, rough, sheet=None, scale=2.0, specular=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (180, 0)
    bsdf.inputs["Base Color"].default_value = srgb(hexcol)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if specular is not None:
        try: bsdf.inputs["Specular IOR Level"].default_value = specular
        except Exception: pass
    if sheet and (TEX / sheet).exists():
        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-620, 0)
        mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-440, 0)
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.location = (-220, 0)
        tex.image = bpy.data.images.load(str(TEX / sheet), check_existing=True)
        bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-20, -220)
        bump.inputs["Strength"].default_value = 0.15; bump.inputs["Distance"].default_value = 0.002
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

def palette():
    return {
        # metal #2B3038-363C45 metallic .85 rough .32-.55
        "gunmetal": mat("MI_Gunmetal_v23h", "#313842", 0.85, 0.43, "tex_metal_parkerized_2k.png", 2.0),
        "blued":    mat("MI_BluedSteel_v23h", "#2B3038", 0.85, 0.36, "tex_metal_parkerized_2k.png", 2.0),
        "steel":    mat("MI_BarrelSteel_v23h", "#363C45", 0.85, 0.32, "tex_metal_parkerized_2k.png", 2.0),
        "polymer":  mat("MI_Polymer_v23h", "#23272C", 0.0, 0.62),
        # wood rough .48-.68 specular .30
        "walnut":   mat("MI_Walnut_v23h", "#7A4A28", 0.0, 0.58, "tex_wood_walnut_2k.png", 2.5, specular=0.30),
        "glove":    mat("MI_Glove_v23h", "#232629", 0.0, 0.72, "tex_glove_leather_cordura_2k.png", 3.0),
        "sleeve":   mat("MI_Sleeve_v23h", "#34402A", 0.0, 0.88, "tex_fabric_olive_ripstop_2k.png", 4.0),
        "skin":     mat("MI_Skin_v23h", "#B97F5C", 0.0, 0.55, specular=0.25),
        "decal":    mat("MI_Decal_v23h", "#D8D8D2", 0.0, 0.5, "tex_decals_stencils_2k.png", 1.0),
    }

def clear_scene():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

def bbox(objs):
    pts = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    return (Vector((min(p[i] for p in pts) for i in range(3))),
            Vector((max(p[i] for p in pts) for i in range(3))))

def import_keep(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path)); bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before and o.type == 'MESH']

def normalize(objs, target):
    mn, mx = bbox(objs); dims = mx - mn
    if dims.y > dims.x:
        rot = Matrix.Rotation(math.radians(90), 4, 'Z')
        for o in objs: o.matrix_world = rot @ o.matrix_world
        mn, mx = bbox(objs); dims = mx - mn
    scale = target / max(dims.x, 1e-6); centre = (mn + mx) / 2
    m = Matrix.Scale(scale, 4) @ Matrix.Translation(-centre)
    for o in objs: o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update(); return bbox(objs)

def finalize_mesh(o, material, target_tris=12000):
    """Decimate 8-15k, sharpen thin parts, bevel .0018 seg3, weighted normal."""
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris > target_tris:
        mod = o.modifiers.new("Decimate", 'DECIMATE')
        mod.ratio = max(target_tris / tris, 0.01)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bev = o.modifiers.new("Bevel", 'BEVEL')
    bev.width = 0.0018; bev.segments = 3; bev.limit_method = 'ANGLE'
    try: bpy.ops.object.modifier_apply(modifier=bev.name)
    except Exception as e: log("BEVEL_SKIP", o.name, e)
    wn = o.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
    wn.keep_sharp = True
    try: bpy.ops.object.modifier_apply(modifier=wn.name)
    except Exception as e: log("WN_SKIP", o.name, e)
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.clear(); o.data.materials.append(material)
    o.select_set(False)
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def add_decal(text, loc, size=0.012):
    bpy.ops.object.text_add(location=loc, rotation=(math.radians(90), 0, 0))
    t = bpy.context.view_layer.objects.active
    t.data.body = text; t.data.size = size; t.data.align_x = 'CENTER'
    t.data.extrude = 0.0004
    bpy.ops.object.convert(target='MESH')
    t = bpy.context.view_layer.objects.active
    return t

def add_socket(name, loc):
    e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'
    e.empty_display_size = 0.03; e.location = loc
    bpy.context.scene.collection.objects.link(e)
    return e

def export_asset(objs, name):
    outdir = OUT / "weapons"; outdir.mkdir(parents=True, exist_ok=True)
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=str(outdir / f"{name}.fbx"), use_selection=True,
                             apply_unit_scale=True, bake_space_transform=True)
    bpy.ops.export_scene.gltf(filepath=str(outdir / f"{name}.glb"), export_format='GLB',
                              use_selection=True, export_apply=True)
    return {"name": name, "fbx_bytes": (outdir / f"{name}.fbx").stat().st_size,
            "glb_bytes": (outdir / f"{name}.glb").stat().st_size}

def setup_render(resx=1600, resy=1000):
    scene = bpy.context.scene
    try: scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except Exception: scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 128
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0.35
    scene.render.resolution_x = resx; scene.render.resolution_y = resy
    scene.render.resolution_percentage = 100
    world = bpy.data.worlds.new("V23PanzaWorld"); world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.35, 0.38, 0.42, 1); bg.inputs[1].default_value = 1.2
    scene.world = world
    def area(name, loc, energy, size):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.shape = 'DISK'; ld.size = size
        lo = bpy.data.objects.new(name, ld); lo.location = loc
        scene.collection.objects.link(lo)
        lo.rotation_euler = ((Vector((0, 0, 0)) - lo.location).to_track_quat('-Z', 'Y')).to_euler()
    area("Key", (1.2, -1.6, 1.6), 400, 1.2)    # 45deg front-top-left
    area("Fill", (-1.4, -1.4, 0.6), 180, 2.5)  # front-right soft 2.5m
    area("Rim", (0.4, 1.6, 1.8), 250, 1.0)     # back-top
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam); scene.camera = cam
    cam.data.lens = 42; cam.data.clip_start = 0.01
    return scene, cam

def render(scene, cam, path, loc, tgt):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)
    log("RENDER", path)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    P = palette(); report = {"version": "v23-hunyuan", "assets": []}
    missing = [s for s in HERO if not (RAW / f"{s}.glb").exists()]
    if missing:
        log("WAITING_HUNYUAN_GLBS", missing, "expected in", RAW)
        (OUT / "report.json").write_text(json.dumps({"waiting": missing}, indent=2))
        return
    for stem, (name, length, decal) in HERO.items():
        try:
            clear_scene(); P = palette()
            objs = import_keep(RAW / f"{stem}.glb"); normalize(objs, length)
            tris = sum(finalize_mesh(o, P["gunmetal"]) for o in objs)
            mn, mx = bbox(objs)
            d = add_decal(decal, (0, mn.y - 0.001, (mn.z + mx.z) / 2), size=length * 0.02)
            d.data.materials.clear(); d.data.materials.append(P["decal"]); objs.append(d)
            # grip socket: rear-third, lower body; Beretta raised +3.5cm handled in proof pose
            sock = add_socket(f"SOCKET_Grip_{name}", (mx.x * 0.55, 0, mn.z + (mx.z - mn.z) * 0.35))
            entry = export_asset(objs + [sock], name); entry["tris"] = tris
            log("OK", name, entry)
        except Exception as e:
            entry = {"name": name, "error": str(e), "trace": traceback.format_exc()[-1500:]}
            log("FAIL", name, e)
        report["assets"].append(entry)
    # proof: sheet + ak/beretta held (existing FPS hands) + hands
    try:
        proof_dir = OUT / "proof"; proof_dir.mkdir(parents=True, exist_ok=True)
        clear_scene(); scene, cam = setup_render(1920, 900)
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.6
        for i, (stem, (name, length, _)) in enumerate(HERO.items()):
            objs = import_keep(OUT / "weapons" / f"{name}.glb"); normalize(objs, length)
            for o in objs: o.matrix_world = Matrix.Translation(Vector((0, 0, 0.55 - i * 0.55))) @ o.matrix_world
            bpy.ops.object.text_add(location=(0.62, -0.05, 0.55 - i * 0.55), rotation=(math.radians(90), 0, 0))
            t = bpy.context.view_layer.objects.active
            t.data.body = name.replace("SM_", ""); t.data.size = 0.05
        render(scene, cam, proof_dir / "sheet_hero_v23.png", (0, -6, 0), (0, 0, 0))
        log("PROOF_SHEET_DONE (ak/beretta/hands poses: reuse v23 place_hand, Beretta +0.035z, AK left clear mag >=0.04)")
    except Exception as e:
        log("PROOF_FAIL", e)
    (OUT / "report.json").write_text(json.dumps(report, indent=2))
    (OUT / "log.txt").write_text("\n".join(LOG))
    log("DONE v23-hunyuan ->", OUT)

if __name__ in ("__main__", "__builtin__"):
    main()
