"""Cabinas Strike PC NON-character surgical fix v13, El-Roble 2026-12-21.

Gemini v12 scores: Vehicles 8.4 PASS, Props 8.3 PASS, Weapons 6.5 FAIL,
FPS Hands 5.6 FAIL, Overall 7.2.  Gemini v13 order: delete the stray
boxes + assign PBR to every white part, then 8.3+ PASS.

ROOT CAUSE of the v12 white clay (fixed here, not just recoloured):
v12 materials fed Principled Base Color from a procedural Noise ->
ColorRamp link.  glTF cannot export that link, so every v12-built part
(Beretta grip, M16/MP5 front blocks + carry handle, M60 rail/belt,
Revolver rib/panels, the ENTIRE FPS hands) exported with the default
white base colour -- exactly the glowing-white parts Gemini flagged.
v13 materials are export-safe flat PBR: Principled BSDF with an
UNLINKED Base Color (hex sRGB -> linear), constant metallic/roughness,
no texture/ramp/bump nodes.  What Blender shows is what GLB/FBX ship.

SECOND root cause: the imported weapons point muzzle -X (plate hanging
off the LEFT/front tip in the v12 proof, v12 bipod landing below the
M60 stock, v12 revolver grip panels landing in front of the trigger
guard).  v12 zone logic assumed muzzle +X, so its plate/scope deletions
aimed at the stock end and missed.  v13 auto-detects the muzzle end per
weapon (centreline cross-section height at both ends, white faces
excluded; stock end is tall, muzzle end is a thin barrel), logs it, and
does all zone work in u coordinates (u=0 muzzle tip, u=1 butt).

v13 rules (strict):
  * Output: assets_src/models/elroble-nonchar-v13-2026-12-21/
  * v12 AND v11 folders are read-only inputs, never overwritten.
  * STRICT FREEZE: all 4 vehicles, all 14 props and the 6 passing
    weapons are copied byte-for-byte (FBX+GLB), from the v12 folder
    first, v11 per-file fallback, sha256-verified in report.json.
    Never re-imported, re-materialled or re-exported.
  * Only the 5 failing weapons + FPS hands are fixed:
      - SM_Beretta92FS  same clean procedural geometry as v12 (silhouette
        PASS, unchanged); export-safe PBR, matte-black polymer grip.
      - SM_M16A2        from v12 GLB: giant flat white plate off the
        front barrel tip deleted completely (object -> island -> face,
        white+flat+hanging+tip bbox test, logged, verified gone);
        v12 A-frame rebuilt at the true muzzle; carry handle kept;
        white stock/mag -> polymer, front-block/receiver -> gunmetal.
      - SM_MP5          same plate deletion; hooded front-sight ring
        rebuilt at the true muzzle; white stock/mag -> polymer,
        front-block/receiver -> gunmetal.
      - SM_M60          boxy scope on receiver deleted; extra rear
        bipod below the stock deleted (front bipod kept/built at the
        muzzle end); receiver/barrel/belt gunmetal, ammo box olive,
        stock polymer.
      - SM_Revolver357  white grip block in front of the trigger guard
        deleted; v12 barrel/rib/strap rebuilt at the true muzzle with
        the top rib lowered flush (embedded) onto the barrel and the
        strap embedded into the cylinder top -- zero floating gap;
        walnut assigned to the real rear grip + seated panels.
      - SM_FPS_Hands    same one-island-per-hand loft as v12 (connected
        forearms PASS, unchanged); exact PBR: matte olive sleeves
        #2B382A rough 0.82, fingerless charcoal gloves #1F2124 rough
        0.62, warm skin fingers #C89678 rough 0.58.
  * EVERY mesh object is material-audited before export: no
    material-less objects, no missing/white/default-clay material on
    any face (asserted; white faces are recoloured by name/zone first,
    any remainder gets a logged fallback).  The proof sheet re-audits
    the exported GLBs, so an export-time white regression is caught.
  * HL2 realism pass (Percy order, on top of the Gemini fixes): darker
    cinematic PBR -- worn gunmetal/blued steel, oil-sheen dark steel,
    bright worn-steel edge strips and scratch lines (geometry, so they
    export; no linked procedural nodes), walnut wood-grain strips,
    ribbed polymer handguards/grips/magazines, stamped markings and
    serials as raised mesh lettering on the camera side, bolt/selector/
    safety/sling mounts, front+rear sights, muzzle brake/flash hiders,
    trigger detail, pins, ejection ports, charging handles.  Proof
    lighting gets a cool rim light + warm key on a dark backdrop so the
    detail reads.  No flat white/clay anywhere (audited, above).
  * Proof: ONLY proof/sheet_weapons_hands_v13.png (5 fixed weapons +
    hands, side profile, per-cell normalised, labelled).
  * Keeps the v11/v12 temp_override FBX/GLB export fix.

Run in Blender 4.5 GUI on El-Roble (Scripting workspace > Open > Run Script)
or:  blender --background --python improve_pc_v13.py
WARNING: the script clears the current Blender scene between assets --
run it in a fresh Blender session, not over unsaved work. Files on disk
outside the v13 output folder are never touched.
"""
import bpy
import bmesh
import hashlib
import json
import math
import shutil
import traceback
from pathlib import Path

from mathutils import Matrix, Vector

BASE = Path(r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models")
V12 = BASE / "elroble-nonchar-v12-2026-12-21"      # fixed-weapon source + frozen 1st choice
V11 = BASE / "improved-2026-12-21-pc-v11"          # frozen-copy fallback (read-only)
OUT = BASE / "elroble-nonchar-v13-2026-12-21"      # only folder written

FROZEN = {
    "vehicles": ["SM_CombiBus", "SM_LimaSedanTaxi", "SM_TuktukMototaxi",
                 "SM_UtilityVan"],
    "environment": ["SM_FicusPalmTree", "SM_LifeguardTower", "SM_MarketCrate",
                    "SM_MarketCratesStall", "SM_ParkBench", "SM_ShoppingCart",
                    "SM_SodimacPallet", "SM_StreetFoodCart", "SM_StreetLamp",
                    "SM_Surfboard", "SM_TrafficCone", "SM_TrashBin",
                    "SM_UtilityPole", "SM_VendorStall"],
    "weapons": ["SM_Sniper", "SM_GrenadeHE", "SM_GrenadeFlash", "SM_AKM65",
                "SM_Launcher40mm", "SM_Shotgun12G"],
}
FIXED = ["SM_Beretta92FS", "SM_M16A2", "SM_MP5", "SM_M60", "SM_Revolver357",
         "SM_FPS_Hands"]
# real longest dimension (m); edited weapons are re-normalised to this after
# the stray part is deleted, so a plate past the muzzle does not shrink the gun
TARGET_LEN = {"SM_Beretta92FS": 0.217, "SM_M16A2": 1.0, "SM_MP5": 0.68,
              "SM_M60": 1.10, "SM_Revolver357": 0.28}


# ---------------------------------------------------------------- materials
def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_linear(hex_color):
    """'#2B382A' -> linear RGB tuple for Principled Base Color.  glTF/FBX
    exporters convert linear back to sRGB, so the shipped colour is the
    hex asked for."""
    h = hex_color.lstrip("#")
    return tuple(_srgb_to_linear(int(h[i:i + 2], 16) / 255.0)
                 for i in (0, 2, 4))


def mat(name, hex_color, metal=0.0, rough=0.55):
    """Export-safe flat PBR.  CRITICAL v13 fix: Base Color is UNLINKED.
    v12 linked it to a Noise->ColorRamp, which glTF cannot export, so
    every v12-built part shipped default-white.  No texture, ramp or
    bump nodes here -- nothing for an exporter to drop."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = (*hex_linear(hex_color), 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = (*hex_linear(hex_color), 1)
    return m


def palette():
    # _v13 suffix: never clobber a material imported from a v12 GLB.
    # Hands colours/roughness are Gemini v13 exact; weapon colours keep
    # the v12 linear values, expressed as the sRGB hex they render as.
    return {
        "gunmetal": mat("MI_Gunmetal_v13", "#262B31", 0.78, 0.44),
        "blued":    mat("MI_BluedSteel_v13", "#20242A", 0.85, 0.38),
        "oil":      mat("MI_OilSheenSteel_v13", "#14161A", 0.65, 0.27),
        "worn":     mat("MI_EdgeWearSteel_v13", "#8A9096", 0.90, 0.34),
        "polymer":  mat("MI_PolymerBlack_v13", "#141619", 0.0, 0.62),
        "polymer_rough": mat("MI_PolymerRough_v13", "#1B1D20", 0.0, 0.80),
        "steel":    mat("MI_BarrelSteel_v13", "#5E646B", 0.90, 0.34),
        "chrome":   mat("MI_SteelChrome_v13", "#9BA1A7", 0.92, 0.30),
        "walnut":   mat("MI_WalnutWood_v13", "#5C331A", 0.0, 0.58),
        "wood_dark": mat("MI_WoodGrainDark_v13", "#3E2110", 0.0, 0.64),
        "wood_light": mat("MI_WoodGrainLight_v13", "#7A4A24", 0.0, 0.54),
        "marking":  mat("MI_StampedMarking_v13", "#C9CDD1", 0.40, 0.50),
        "brass":    mat("MI_Brass_v13", "#8C6A2F", 0.85, 0.36),
        "olive":    mat("MI_OliveDrab_v13", "#454E30", 0.10, 0.54),
        "dark":     mat("MI_BoreDark_v13", "#0A0A0B", 0.2, 0.70),
        "skin":     mat("MI_FPS_Skin_v13", "#C89678", 0.0, 0.58),
        "glove":    mat("MI_FPS_GloveCharcoal_v13", "#1F2124", 0.0, 0.62),
        "sleeve":   mat("MI_FPS_SleeveOlive_v13", "#2B382A", 0.0, 0.82),
    }


# ---------------------------------------------------------------- scene utils
def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                 bpy.data.lights, bpy.data.armatures, bpy.data.curves):
        for x in list(coll):
            try:
                coll.remove(x)
            except Exception:
                pass


def bbox(objs):
    pts = []
    for o in objs:
        if o.type == 'MESH':
            pts += [o.matrix_world @ v.co for v in o.data.vertices]
    if not pts:
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    return mn, mx


def obj_bbox(o):
    return bbox([o])


def rel(v, mn, dims):
    return tuple((v[i] - mn[i]) / dims[i] if dims[i] > 1e-9 else 0.5
                 for i in range(3))


def finish(o, material, bevel=0.0, smooth=True):
    """Bake transform into mesh data (identity object, like v11), assign
    material, smooth shading, angle-limited bevel + weighted normals."""
    bpy.context.view_layer.update()
    o.data = o.data.copy()
    o.data.transform(o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
    if material is not None:
        o.data.materials.clear()
        o.data.materials.append(material)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    if bevel > 0:
        mod = o.modifiers.new("Bevel_v13", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(40)
    wn = o.modifiers.new("WeightedNormal_v13", 'WEIGHTED_NORMAL')
    wn.keep_sharp = True
    return o


def box(name, loc, dims, material, rot=(0, 0, 0), bevel=0.0015):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.scale = dims
    return finish(o, material, bevel=min(bevel, min(dims) * 0.45))


def cyl(name, loc, radius, length, material, axis='X', vertices=28, bevel=0.0008):
    rot = {'X': (0, math.radians(90), 0), 'Y': (math.radians(90), 0, 0),
           'Z': (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length,
                                        location=loc, rotation=rot,
                                        vertices=vertices)
    o = bpy.context.view_layer.objects.active
    o.name = name
    return finish(o, material, bevel=min(bevel, radius * 0.6))


def cyl_between(name, p1, p2, radius, material, vertices=20):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=d.length,
                                        location=(p1 + p2) / 2, vertices=vertices)
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return finish(o, material, bevel=min(0.0008, radius * 0.5))


def box_between_xz(name, p1, p2, width_y, thickness, material):
    """Thin box whose length runs p1->p2 in the XZ plane (sight legs)."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    ang = -math.atan2(d.z, d.x)  # R_y(ang) maps +X to (cos, 0, -sin)
    return box(name, tuple((p1 + p2) / 2), (d.length, width_y, thickness),
               material, rot=(0, ang, 0), bevel=0.001)


def torus(name, loc, major_r, minor_r, material, rot=(0, math.radians(90), 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major_r, minor_radius=minor_r,
                                     major_segments=32, minor_segments=12,
                                     location=loc, rotation=rot)
    o = bpy.context.view_layer.objects.active
    o.name = name
    return finish(o, material, bevel=0.0)


def make_object(name, verts, faces, materials, face_mats=None, bevel=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    for m in materials:
        me.materials.append(m)
    if face_mats:
        for poly, mi in zip(me.polygons, face_mats):
            poly.material_index = mi
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if bevel > 0:
        mod = o.modifiers.new("Bevel_v13", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(45)
    wn = o.modifiers.new("WeightedNormal_v13", 'WEIGHTED_NORMAL')
    wn.keep_sharp = True
    return o


# ---------------------------------------------------------------- lofted tubes
def tube_data(centers, radii, seg_mats, radial=16, ellipses=None,
              cap_start=True, cap_end=True):
    """Loft a tube through centers. Returns (verts, faces, face_mats,
    ring_starts). Ring 0's first vertex index is ring_starts[0], etc.
    seg_mats[i] is the material index for the band centers[i]->centers[i+1]."""
    centers = [Vector(c) for c in centers]
    n = len(centers)
    if ellipses is None:
        ellipses = [(1.0, 1.0)] * n
    verts, faces, face_mats, ring_starts = [], [], [], []
    normal = None
    for i, c in enumerate(centers):
        if i == 0:
            tang = (centers[1] - centers[0]).normalized()
        elif i == n - 1:
            tang = (centers[-1] - centers[-2]).normalized()
        else:
            tang = (centers[i + 1] - centers[i - 1]).normalized()
        if normal is None:
            ref = Vector((1, 0, 0)) if abs(tang.x) < 0.9 else Vector((0, 0, 1))
            normal = (ref - tang * ref.dot(tang)).normalized()
        else:  # parallel-transport-ish: re-orthogonalise previous normal
            normal = normal - tang * normal.dot(tang)
            if normal.length < 1e-6:
                ref = Vector((1, 0, 0)) if abs(tang.x) < 0.9 else Vector((0, 0, 1))
                normal = (ref - tang * ref.dot(tang)).normalized()
            else:
                normal.normalize()
        binorm = tang.cross(normal).normalized()
        ex, ez = ellipses[i]
        ring_starts.append(len(verts))
        for j in range(radial):
            a = 2 * math.pi * j / radial
            verts.append(c + normal * (math.cos(a) * radii[i] * ex)
                         + binorm * (math.sin(a) * radii[i] * ez))
    for i in range(n - 1):
        r0, r1 = ring_starts[i], ring_starts[i + 1]
        for j in range(radial):
            j1 = (j + 1) % radial
            faces.append((r0 + j, r0 + j1, r1 + j1, r1 + j))
            face_mats.append(seg_mats[i])
    if cap_start:
        ci = len(verts)
        verts.append(centers[0])
        r0 = ring_starts[0]
        for j in range(radial):
            faces.append((ci, r0 + (j + 1) % radial, r0 + j))
            face_mats.append(seg_mats[0])
    if cap_end:
        ci = len(verts)
        verts.append(centers[-1])
        rl = ring_starts[-1]
        for j in range(radial):
            faces.append((ci, rl + j, rl + (j + 1) % radial))
            face_mats.append(seg_mats[-1])
    return verts, faces, face_mats, ring_starts


def catmull_sample(points, radii, ellipses, seg_mats, subdiv=4):
    """Sample a Catmull-Rom spine. Control point i lands on ring i*subdiv."""
    pts = [Vector(p) for p in points]
    centers, rads, ells, mats = [], [], [], []
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        for s in range(subdiv):
            t = s / subdiv
            t2, t3 = t * t, t * t * t
            c = 0.5 * ((2 * p1) + (-p0 + p2) * t
                       + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                       + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            centers.append(c)
            rads.append(radii[i] * (1 - t) + radii[i + 1] * t)
            ells.append((ellipses[i][0] * (1 - t) + ellipses[i + 1][0] * t,
                         ellipses[i][1] * (1 - t) + ellipses[i + 1][1] * t))
            mats.append(seg_mats[i])
    centers.append(pts[-1])
    rads.append(radii[-1])
    ells.append(ellipses[-1])
    return centers, rads, ells, mats


def island_count(me):
    """Connected components of a mesh (1 = one continuous island)."""
    parent = list(range(len(me.vertices)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for poly in me.polygons:
        vs = list(poly.vertices)
        for v in vs[1:]:
            ra, rb = find(vs[0]), find(v)
            if ra != rb:
                parent[ra] = rb
    used = {v for p in me.polygons for v in p.vertices}
    return len({find(i) for i in used})



# ---------------------------------------------------------------- export
def export_asset(objs, cat, name):
    audit = audit_materials(objs)
    assert audit["white_faces"] == 0 and audit["materialless_objects"] == 0, \
        f"{name}: refusing to export white/material-less mesh {audit}"
    outdir = OUT / cat
    outdir.mkdir(parents=True, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]
    # v11 temp_override fix: selection/active must be explicit in GUI runs
    with bpy.context.temp_override(
            selected_objects=list(objs),
            selected_editable_objects=list(objs),
            active_object=objs[0] if objs else None):
        bpy.ops.export_scene.fbx(
            filepath=str(outdir / f"{name}.fbx"), use_selection=True,
            apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
            bake_space_transform=False, use_mesh_modifiers=True,
            object_types={'MESH', 'ARMATURE', 'EMPTY'})
        bpy.ops.export_scene.gltf(
            filepath=str(outdir / f"{name}.glb"), use_selection=True,
            export_format='GLB', export_apply=True)
    mn, mx = bbox(objs)
    return {
        "name": name, "cat": cat, "objects": len(objs),
        "dims_m": [round(float(mx[i] - mn[i]), 4) for i in range(3)],
        "fbx_bytes": (outdir / f"{name}.fbx").stat().st_size,
        "glb_bytes": (outdir / f"{name}.glb").stat().st_size,
        "material_audit": audit,
    }


# ---------------------------------------------------------------- frozen copy
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_frozen():
    """Byte-for-byte copy of every PASS asset, v12 folder first, v11
    per-file fallback.  Never re-exported; a missing frozen file is
    reported, never rebuilt (that would break the freeze)."""
    results = []
    for cat, names in FROZEN.items():
        (OUT / cat).mkdir(parents=True, exist_ok=True)
        for name in names:
            entry = {"name": name, "cat": cat, "frozen_copy": True, "files": {}}
            for ext in ("fbx", "glb"):
                dst = OUT / cat / f"{name}.{ext}"
                src = next((d / cat / f"{name}.{ext}" for d in (V12, V11)
                            if (d / cat / f"{name}.{ext}").exists()), None)
                if src is None:
                    entry["files"][ext] = {"error": "missing in v12 and v11"}
                    entry["error"] = "frozen source missing (not rebuilt)"
                    continue
                shutil.copy2(src, dst)
                entry["files"][ext] = {
                    "source": src.parent.parent.name,
                    "bytes": dst.stat().st_size,
                    "sha256_match": sha256(src) == sha256(dst),
                }
            print("FROZEN", name, entry["files"])
            results.append(entry)
    return results


# ---------------------------------------------------------------- material audit
BAD_STATES = {"missing", "white", "linked_nonimage", "unexportable"}


def material_state(m):
    """'coloured'/'textured' ship fine; BAD_STATES render/export as
    white or default clay and must be recoloured before export."""
    if m is None:
        return "missing"
    if not m.use_nodes or m.node_tree is None:
        c = m.diffuse_color
        return "white" if min(c[0], c[1], c[2]) > 0.55 else "coloured"
    bsdf = next((n for n in m.node_tree.nodes
                 if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return "unexportable"
    base = bsdf.inputs["Base Color"]
    if base.links:
        # image texture exports fine; a ramp/noise link is the v12 bug
        if any(link.from_node.type == 'TEX_IMAGE' for link in base.links):
            return "textured"
        return "linked_nonimage"
    c = base.default_value
    # white (1,1,1), default clay (0.8,0.8,0.8) and pale greys: bright
    # and near-neutral.  Chrome/worn steel in the v13 palette sit at
    # linear ~0.35-0.42, safely below this line.
    if min(c[0], c[1], c[2]) > 0.55 and max(c[0], c[1], c[2]) - min(c[0], c[1], c[2]) < 0.08:
        return "white"
    return "coloured"


def slot_state(o, idx):
    if idx < 0 or idx >= len(o.data.materials):
        return "missing"
    return material_state(o.data.materials[idx])


def audit_materials(meshes):
    faces = white = 0
    materialless = 0
    used = set()
    for o in meshes:
        if len(o.data.materials) == 0:
            materialless += 1
        for p in o.data.polygons:
            faces += 1
            if slot_state(o, p.material_index) in BAD_STATES:
                white += 1
            elif p.material_index < len(o.data.materials):
                used.add(o.data.materials[p.material_index].name)
    return {"objects": len(meshes), "faces": faces, "white_faces": white,
            "materialless_objects": materialless,
            "used_materials": sorted(used)}


def _ensure_slot(o, material):
    for i, m in enumerate(o.data.materials):
        if m is material:
            return i
    o.data.materials.append(material)
    return len(o.data.materials) - 1


def enforce_materials(meshes, fallback, log, label):
    """Guarantee EVERY mesh object/face has a real PBR material.
    White/missing faces left after zone recolouring get the fallback
    (logged), unused bad slots are pruned, then it asserts."""
    assigned = 0
    for o in meshes:
        if len(o.data.materials) == 0:
            o.data.materials.append(fallback)
            assigned += len(o.data.polygons)
            log.append({"material_fallback": o.name, "why": "no material slots",
                        "material": fallback.name})
            continue
        bad = [p for p in o.data.polygons
               if slot_state(o, p.material_index) in BAD_STATES]
        if bad:
            idx = _ensure_slot(o, fallback)
            for p in bad:
                p.material_index = idx
            assigned += len(bad)
            log.append({"material_fallback": o.name, "faces": len(bad),
                        "material": fallback.name})
        # prune unused bad slots so no white material ships in the file
        used_idx = {p.material_index for p in o.data.polygons}
        keep = [i for i, m in enumerate(o.data.materials)
                if i in used_idx or material_state(m) not in BAD_STATES]
        if len(keep) != len(o.data.materials):
            remap = {old: new for new, old in enumerate(keep)}
            mats = [o.data.materials[i] for i in keep]
            poly_idx = [remap.get(p.material_index, 0)
                        for p in o.data.polygons]
            o.data.materials.clear()
            for m in mats:
                o.data.materials.append(m)
            for p, idx in zip(o.data.polygons, poly_idx):
                p.material_index = idx
    audit = audit_materials(meshes)
    audit["fallback_faces_assigned"] = assigned
    assert audit["white_faces"] == 0, f"{label}: white faces remain {audit}"
    assert audit["materialless_objects"] == 0, \
        f"{label}: material-less objects remain {audit}"
    assert all(len(o.data.materials) >= 1 for o in meshes), \
        f"{label}: mesh object without a material slot"
    print("MATERIALS OK", label, audit)
    return audit


# ---------------------------------------------------------------- v12 editing
def import_v12_weapon(name):
    """Import the v12 GLB (keeps v12 wins: Beretta-class silhouette work,
    M16 carry handle), bake world transforms, drop non-mesh objects."""
    src = V12 / "weapons" / f"{name}.glb"
    if not src.exists():
        raise RuntimeError(f"v12 source missing, refusing to fall back to "
                           f"v11/originals for a fixed weapon: {src}")
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(src))
    bpy.context.view_layer.update()
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH':
            o.data = o.data.copy()
            o.data.transform(o.matrix_world)
            o.parent = None
            o.matrix_world = Matrix.Identity(4)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError(f"{name}: no meshes in v12 GLB")
    return meshes


def u_of_relx(rel_x, muzzle_sign):
    """u=0 at the muzzle tip, u=1 at the butt, whichever way X points."""
    return rel_x if muzzle_sign < 0 else 1.0 - rel_x


def x_at_u(u, mn, dims, muzzle_sign):
    return mn.x + u * dims.x if muzzle_sign < 0 else mn.x + (1.0 - u) * dims.x


def make_desc(name, omn, omx, mn, dims, muzzle_sign, white_frac, faces,
              materials=None):
    c = (omn + omx) / 2
    rc, rmn, rmx = rel(c, mn, dims), rel(omn, mn, dims), rel(omx, mn, dims)
    us = [u_of_relx(rmn[0], muzzle_sign), u_of_relx(rmx[0], muzzle_sign)]
    return {"object": name,
            "rel_center": [round(v, 3) for v in rc],
            "rel_dims": [round(float((omx[i] - omn[i]) / dims[i]), 3)
                         if dims[i] > 1e-9 else 0 for i in range(3)],
            "dims_m": [round(float(omx[i] - omn[i]), 4) for i in range(3)],
            "rel_bottom_z": round(rmn[2], 3),
            "u_center": round(u_of_relx(rc[0], muzzle_sign), 3),
            "u_min": round(min(us), 3), "u_max": round(max(us), 3),
            "white_frac": round(white_frac, 3), "faces": faces,
            "materials": materials or []}


def object_desc(o, mn, dims, muzzle_sign):
    omn, omx = obj_bbox(o)
    polys = o.data.polygons
    white = sum(1 for p in polys
                if slot_state(o, p.material_index) in BAD_STATES)
    return make_desc(o.name, omn, omx, mn, dims, muzzle_sign,
                     white / len(polys) if polys else 1.0, len(polys),
                     [(m.name if m else None) for m in o.data.materials])


def delete_objects_v13(meshes, predicate, mn, dims, muzzle_sign, log, why,
                       protect_largest=True):
    """Delete whole objects matching predicate(desc).  Log every one."""
    if not meshes:
        return meshes
    largest = max(meshes, key=lambda o: (lambda a, b: (b.x - a.x) * (b.y - a.y)
                                         * (b.z - a.z))(*obj_bbox(o)))
    keep = []
    for o in meshes:
        d = object_desc(o, mn, dims, muzzle_sign)
        if (not protect_largest or o is not largest) and predicate(d):
            log.append({"deleted_object": d, "why": why})
            print("DELETE", why, d)
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            keep.append(o)
    return keep


def island_groups(o):
    """Face-index groups per connected island of one mesh object."""
    parent = list(range(len(o.data.polygons)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    vert_face = {}
    for p in o.data.polygons:
        for v in p.vertices:
            if v in vert_face:
                ra, rb = find(vert_face[v]), find(p.index)
                if ra != rb:
                    parent[ra] = rb
            else:
                vert_face[v] = p.index
    groups = {}
    for p in o.data.polygons:
        groups.setdefault(find(p.index), []).append(p.index)
    return list(groups.values())


def island_descs(o, mn, dims, muzzle_sign):
    out = []
    for idxs in island_groups(o):
        verts = [o.data.vertices[v].co for i in idxs
                 for v in o.data.polygons[i].vertices]
        omn = Vector((min(v[i] for v in verts) for i in range(3)))
        omx = Vector((max(v[i] for v in verts) for i in range(3)))
        white = sum(1 for i in idxs
                    if slot_state(o, o.data.polygons[i].material_index)
                    in BAD_STATES)
        out.append((idxs, make_desc(o.name + "#island", omn, omx, mn, dims,
                                    muzzle_sign,
                                    white / len(idxs) if idxs else 1.0,
                                    len(idxs))))
    return out


def delete_islands(meshes, predicate, mn, dims, muzzle_sign, log, why):
    """Delete matching disconnected islands fused into a larger object
    (the v12 plate/scope may be joined into the main mesh).  The largest
    island of each object is never deleted."""
    for o in list(meshes):
        groups = island_descs(o, mn, dims, muzzle_sign)
        if len(groups) <= 1:
            continue
        largest = max(groups, key=lambda g: len(g[0]))[0]
        kill = []
        for idxs, d in groups:
            if idxs is not largest and predicate(d):
                kill.extend(idxs)
                log.append({"deleted_island": d, "why": why})
                print("DELETE ISLAND", why, d)
        if kill:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill],
                             context='FACES_ONLY')
            loose = [v for v in bm.verts if not v.link_faces]
            if loose:
                bmesh.ops.delete(bm, geom=loose, context='VERTS')
            bm.to_mesh(o.data)
            bm.free()
            o.data.update()
    return [o for o in meshes if len(o.data.polygons) > 0]


def delete_faces_u(meshes, predicate, mn, dims, muzzle_sign, log, why):
    """Last resort, fused single-island defect: delete faces matching
    predicate(name, u, z_rel, y_rel, normal, state)."""
    total = 0
    for o in meshes:
        kill = []
        for p in o.data.polygons:
            r = rel(p.center, mn, dims)
            if predicate(o.name, u_of_relx(r[0], muzzle_sign), r[2], r[1],
                         p.normal, slot_state(o, p.material_index)):
                kill.append(p.index)
        if not kill:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill],
                         context='FACES_ONLY')
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
        total += len(kill)
    if total:
        log.append({"deleted_faces": total, "why": why})
        print("DELETE FACES", why, total)
    return [o for o in meshes if len(o.data.polygons) > 0], total


def find_strays(meshes, predicate, mn, dims, muzzle_sign):
    found = []
    if meshes:
        largest = max(meshes, key=lambda o: (lambda a, b: (b.x - a.x)
                                             * (b.y - a.y) * (b.z - a.z))
                      (*obj_bbox(o)))
        for o in meshes:
            d = object_desc(o, mn, dims, muzzle_sign)
            if o is not largest and predicate(d):
                found.append(d)
            groups = island_descs(o, mn, dims, muzzle_sign)
            if len(groups) > 1:
                biggest = max(groups, key=lambda g: len(g[0]))[0]
                found.extend(d for idxs, d in groups
                             if idxs is not biggest and predicate(d))
    return found


def face_stray_area(meshes, face_predicate, mn, dims, muzzle_sign):
    """Total area of faces matching the stray face test.  Catches a stray
    fused into the main island, which object/island tests cannot see."""
    area = 0.0
    for o in meshes:
        for p in o.data.polygons:
            r = rel(p.center, mn, dims)
            if face_predicate(o.name, u_of_relx(r[0], muzzle_sign), r[2],
                              r[1], p.normal,
                              slot_state(o, p.material_index)):
                area += p.area
    return area


def delete_stray(meshes, predicate, mn, dims, muzzle_sign, log, why,
                 face_predicate=None):
    """Object -> island -> face deletion (triggered by a surviving
    object/island OR by >0.0015 m2 of matching faces, i.e. a stray fused
    into the main mesh), then verify gone.  Raises rather than ship a
    known Gemini FAIL again."""
    meshes = delete_objects_v13(meshes, predicate, mn, dims, muzzle_sign,
                                log, why)
    meshes = delete_islands(meshes, predicate, mn, dims, muzzle_sign, log, why)
    if face_predicate is not None and (
            find_strays(meshes, predicate, mn, dims, muzzle_sign)
            or face_stray_area(meshes, face_predicate, mn, dims,
                               muzzle_sign) > 0.0015):
        meshes, _ = delete_faces_u(meshes, face_predicate, mn, dims,
                                   muzzle_sign, log, why + " (face fallback)")
        meshes = delete_islands(meshes, predicate, mn, dims, muzzle_sign,
                                log, why + " (post-face island sweep)")
    remaining = find_strays(meshes, predicate, mn, dims, muzzle_sign)
    log.append({"stray_check": why, "remaining": len(remaining)})
    if remaining:
        raise RuntimeError(f"stray not deleted ({why}): {remaining}")
    return meshes


def delete_named(meshes, substrings, mn, dims, muzzle_sign, log, why):
    subs = [s.lower() for s in substrings]
    return delete_objects_v13(
        meshes,
        lambda d: any(s in d["object"].lower() for s in subs),
        mn, dims, muzzle_sign, log, why, protect_largest=False)


def normalize(meshes, target_len):
    """Uniform-scale to target length (X), centre XY, ground Z.
    Orientation preserved (muzzle stays at its detected end)."""
    mn, mx = bbox(meshes)
    dims = mx - mn
    scale = target_len / dims.x if dims.x > 1e-9 else 1.0
    for o in meshes:
        o.data.transform(Matrix.Scale(scale, 4))
    mn, mx = bbox(meshes)
    off = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in meshes:
        o.data.transform(off)
    mn, mx = bbox(meshes)
    return mn, mx, mx - mn, scale


def zone_verts_u(meshes, mn, dims, muzzle_sign, u_lo, u_hi, z_lo, z_hi):
    out = []
    for o in meshes:
        for v in o.data.vertices:
            r = rel(v.co, mn, dims)
            if u_lo <= u_of_relx(r[0], muzzle_sign) <= u_hi \
                    and z_lo <= r[2] <= z_hi:
                out.append(v.co)
    return out


def median(vals, default):
    if not vals:
        return default
    vals = sorted(vals)
    return vals[len(vals) // 2]


def barrel_axis_z(meshes, mn, dims, muzzle_sign, u_lo=0.03, u_hi=0.35):
    """Median Z of near-centreline vertices in the barrel (muzzle) zone."""
    cy = mn.y + dims.y / 2
    zs = []
    for o in meshes:
        for v in o.data.vertices:
            r = rel(v.co, mn, dims)
            if u_lo <= u_of_relx(r[0], muzzle_sign) <= u_hi \
                    and abs(v.co.y - cy) < 0.35 * dims.y:
                zs.append(v.co.z)
    z = median(zs, mn.z + 0.65 * dims.z)
    return max(mn.z + 0.40 * dims.z, min(mn.z + 0.85 * dims.z, z))


def top_z(meshes, mn, dims, muzzle_sign, u_lo, u_hi, pct=0.92):
    zs = sorted(v.co.z for o in meshes for v in o.data.vertices
                if u_lo <= u_of_relx(rel(v.co, mn, dims)[0], muzzle_sign) <= u_hi)
    if not zs:
        return mn.z + dims.z
    return zs[min(len(zs) - 1, int(pct * len(zs)))]


def side_y(meshes, mn, dims, muzzle_sign, u_lo, u_hi, z_lo, z_hi):
    """Camera-side (-Y) surface in a zone: 5th-percentile vertex Y, so a
    protruding knob does not float the markings/scratches off the body."""
    ys = sorted(v.y for v in zone_verts_u(meshes, mn, dims, muzzle_sign,
                                              u_lo, u_hi, z_lo, z_hi))
    if not ys:
        return mn.y
    return ys[min(len(ys) - 1, int(0.05 * len(ys)))]


def detect_muzzle_sign(meshes, mn, dims):
    """Stock end has a tall centreline cross-section, muzzle end a thin
    barrel.  White faces (the stray plate) are excluded so the plate
    cannot fake a stock.  Returns (-1 muzzle at -X / +1 at +X, metrics).
    Ambiguous geometry defaults to -1, the end the v12 proof showed."""
    cy = mn.y + dims.y / 2
    extents = {}
    for label, test in (("min_x", lambda rx: rx <= 0.12),
                        ("max_x", lambda rx: rx >= 0.88)):
        for use_white in (False, True):
            zs = []
            for o in meshes:
                for p in o.data.polygons:
                    if not use_white and slot_state(o, p.material_index) \
                            in BAD_STATES:
                        continue
                    r = rel(p.center, mn, dims)
                    if test(r[0]) and abs(p.center.y - cy) < 0.30 * dims.y:
                        zs.append(p.center.z)
            if len(zs) >= 3:
                break
        extents[label] = (max(zs) - min(zs)) if zs else 0.0
        extents[label + "_faces"] = len(zs)
    lo, hi = extents["min_x"], extents["max_x"]
    if max(lo, hi) <= 1e-9 or min(lo, hi) / max(lo, hi) > 0.87:
        sign, note = -1, "ambiguous, defaulted to -X (v12 proof evidence)"
    elif lo < hi:
        sign, note = -1, "thin barrel cross-section at -X"
    else:
        sign, note = 1, "thin barrel cross-section at +X"
    metrics = {k: (round(v, 4) if isinstance(v, float) else v)
               for k, v in extents.items()}
    metrics["note"] = note
    print("MUZZLE SIGN", sign, metrics)
    return sign, metrics


def prep_weapon(name):
    meshes = import_v12_weapon(name)
    P = palette()
    log = []
    mn, mx = bbox(meshes)
    dims = mx - mn
    sign, metrics = detect_muzzle_sign(meshes, mn, dims)
    log.append({"muzzle_sign": sign, "muzzle_detection": metrics,
                "imported_objects": len(meshes),
                "imported_material_audit": audit_materials(meshes)})
    return meshes, P, log, mn, mx, dims, sign


# ---------------------------------------------------------------- stray predicates
def is_front_plate(d):
    """Giant flat white box hanging off the front barrel tip: at the
    muzzle (u~0), white/no-material, flat in Y (or flat in Z), tall/wide,
    bottom hanging well below the barrel line."""
    dx, dy, dz = d["dims_m"]
    flat_y = dy < 0.60 * dz and dz > 0.07
    flat_z = dz < 0.60 * dy and dy > 0.07
    return (d["u_center"] < 0.24 and d["u_min"] < 0.06
            and d["white_frac"] >= 0.5
            and (flat_y or flat_z)
            and d["rel_bottom_z"] < 0.48
            and d["rel_center"][2] < 0.58)


def front_plate_faces(name, u, z, yrel, normal, state):
    return (state in BAD_STATES and u < 0.16 and z < 0.50
            and abs(normal.y) > 0.5)


def is_m60_scope(d):
    """Boxy scope on the receiver: mid-gun, sitting high, boxy height.
    The flat top rail / ridges / low iron sights are spared by name and
    by their thin height."""
    n = d["object"].lower()
    if any(s in n for s in ("rail", "sight", "handle")):
        return False
    return (0.22 < d["u_center"] < 0.78
            and d["rel_bottom_z"] > 0.64
            and d["rel_center"][2] > 0.76
            and d["rel_dims"][2] > 0.07
            and 0.04 < d["rel_dims"][0] < 0.48)


def m60_scope_faces(name, u, z, yrel, normal, state):
    n = name.lower()
    if any(s in n for s in ("rail", "sight", "handle")):
        return False
    return 0.28 < u < 0.72 and z > 0.90


def is_rear_bipod(d):
    """Extra bipod below the stock: named bipod part in the rear half,
    or unnamed splayed (wide-Y) low legs under the butt."""
    n = d["object"].lower()
    named = any(s in n for s in ("bipod", "bipodleg", "bipodfoot"))
    return ((named and d["u_center"] > 0.55)
            or (d["u_center"] > 0.70 and d["rel_bottom_z"] < 0.22
                and d["rel_center"][2] < 0.38
                and d["rel_dims"][1] > 0.35
                and d["rel_dims"][0] < 0.22))


def rear_bipod_faces(name, u, z, yrel, normal, state):
    # splayed feet under the butt: rear, low, well off the centreline
    # (stock/grip faces sit near yrel 0.5 and are spared)
    return u > 0.72 and z < 0.25 and abs(yrel - 0.5) > 0.25


def is_revolver_front_block(d):
    """White grip block in front of the trigger guard, under the barrel:
    front half, hanging low, boxy.  The thin trigger guard is spared by
    its shallow bottom and thin Y."""
    n = d["object"].lower()
    if "grippanel" in n and d["u_center"] < 0.55:
        return True
    return (d["white_frac"] >= 0.5 and d["u_center"] < 0.48
            and d["rel_center"][2] < 0.45
            and d["rel_bottom_z"] < 0.30
            and d["rel_dims"][2] > 0.20
            and d["rel_dims"][0] < 0.28
            and d["dims_m"][1] > 0.012)


def revolver_front_block_faces(name, u, z, yrel, normal, state):
    return (state in BAD_STATES and u < 0.45 and z < 0.26
            and abs(normal.y) > 0.5)


# ---------------------------------------------------------------- recolouring
def weapon_assign(kind, P):
    """Material for a white face, by part name first, then by u/z zone.
    HL2 palette: blued receiver/barrel, oil-sheen small steel, rough
    polymer furniture, walnut wood, olive ammo box, gunmetal belt."""
    def assign(name, u, z, yrel):
        n = name.lower()
        if "ammo" in n:
            return P["olive"]
        if "belt" in n:
            return P["gunmetal"]
        if "walnut" in n or "wood" in n:
            return P["walnut"]
        if "grip" in n:
            return P["walnut"] if kind == "revolver" else P["polymer_rough"]
        if "stock" in n or "butt" in n:
            return P["walnut"] if kind == "m60" else P["polymer_rough"]
        if "mag" in n:
            return P["polymer_rough"]
        if "handguard" in n or "forend" in n or "shroud" in n:
            return P["polymer_rough"]
        if any(s in n for s in ("cylinder", "toprib", "topstrap")) \
                and kind == "revolver":
            return P["chrome"]
        if any(s in n for s in ("carry", "rail", "sight", "gas", "front",
                                "receiver", "barrel", "bipod", "trigger",
                                "slide", "frame", "hammer", "selector",
                                "bolt", "charging", "ejection")):
            return P["blued"]
        if kind == "m16":
            if u > 0.78:
                return P["polymer_rough"]          # stock
            if 0.40 < u < 0.65 and z < 0.42:
                return P["polymer_rough"]          # magazine
            if u < 0.40 and 0.35 < z < 0.80:
                return P["polymer_rough"]          # handguard
            return P["blued"]                      # receiver/front-block
        if kind == "mp5":
            if u > 0.78:
                return P["polymer_rough"]          # stock
            if 0.40 < u < 0.68 and z < 0.42:
                return P["polymer_rough"]          # magazine
            if u < 0.42 and 0.35 < z < 0.82:
                return P["polymer_rough"]          # handguard
            return P["blued"]                      # receiver/front-block
        if kind == "m60":
            if yrel < 0.28 and 0.32 < u < 0.68 and 0.12 < z < 0.58:
                return P["olive"]                  # side ammo box
            if u > 0.80:
                return P["walnut"]                 # wood stock
            if 0.60 < u < 0.80 and z < 0.42:
                return P["polymer_rough"]          # pistol grip
            return P["blued"]                      # receiver/barrel/belt
        if kind == "revolver":
            if u > 0.66 and z < 0.52:
                return P["walnut"]                 # real rear grip
            if z > 0.58:
                return P["chrome"]                 # barrel/cylinder/rib
            return P["blued"]
        return P["gunmetal"]
    return assign


def recolour_white_faces(meshes, mn, dims, muzzle_sign, assign, log, label):
    """Assign PBR to every white/missing/linked-nonimage face.  Coloured
    and image-textured faces are left exactly as imported."""
    counts = {}
    for o in meshes:
        for p in o.data.polygons:
            if slot_state(o, p.material_index) not in BAD_STATES:
                continue
            r = rel(p.center, mn, dims)
            material = assign(o.name, u_of_relx(r[0], muzzle_sign), r[2], r[1])
            p.material_index = _ensure_slot(o, material)
            counts[material.name] = counts.get(material.name, 0) + 1
    log.append({"recoloured_white_faces": counts})
    print("RECOLOUR", label, counts)
    return counts


# ---------------------------------------------------------------- Beretta
def build_beretta():
    """Clean procedural 92FS. X length (muzzle +X), Y width, Z up.
    Overall L=0.217 H=0.137 W=0.035 by construction."""
    clear_scene()
    P = palette()
    objs = []
    grip_ang = math.radians(15)  # grip axis 105 deg from +X barrel line

    # slide: slim, beveled, matte gunmetal, H=0.028, front at x=+0.0965
    objs.append(box("Beretta_Slide", (-0.004, 0, 0.118), (0.201, 0.026, 0.028),
                    P["gunmetal"], bevel=0.003))
    # open-top slot hint: dark recess strip along the slide top centre
    objs.append(box("Beretta_SlideSlot", (0.010, 0, 0.1318), (0.150, 0.010, 0.0016),
                    P["dark"], bevel=0.0006))
    # thin frame / dust cover below the slide
    objs.append(box("Beretta_Frame", (-0.004, 0, 0.096), (0.192, 0.024, 0.016),
                    P["gunmetal"], bevel=0.002))
    objs.append(box("Beretta_Rail", (0.055, 0, 0.0865), (0.070, 0.020, 0.004),
                    P["gunmetal"], bevel=0.001))
    # cylindrical barrel, extends exactly 0.012 past the slide front
    objs.append(cyl("Beretta_Barrel", (0.064, 0, 0.119), 0.0072, 0.089,
                    P["steel"], axis='X', vertices=32))
    objs.append(cyl("Beretta_MuzzleRing", (0.1035, 0, 0.119), 0.0082, 0.009,
                    P["steel"], axis='X', vertices=32))
    objs.append(cyl("Beretta_Bore", (0.1078, 0, 0.119), 0.0038, 0.0016,
                    P["dark"], axis='X', vertices=24, bevel=0.0))
    objs.append(cyl("Beretta_GuideRod", (0.070, 0, 0.098), 0.003, 0.050,
                    P["steel"], axis='X', vertices=20))
    # sights: rear notch posts + front post, tops at H=0.137
    for s in (-1, 1):
        objs.append(box(f"Beretta_RearSight_{s:+d}", (-0.098, s * 0.007, 0.1345),
                        (0.010, 0.006, 0.005), P["gunmetal"], bevel=0.001))
    objs.append(box("Beretta_FrontSight", (0.088, 0, 0.1345),
                    (0.004, 0.003, 0.005), P["gunmetal"], bevel=0.0008))
    # rear slide serrations + ejection port (flush, no floating parts)
    for s in (-1, 1):
        for i in range(5):
            objs.append(box(f"Beretta_Serration_{s:+d}_{i}",
                            (-0.092 + i * 0.006, s * 0.0131, 0.118),
                            (0.0025, 0.0012, 0.018), P["dark"],
                            rot=(0, math.radians(12), 0), bevel=0.0004))
    objs.append(box("Beretta_EjectionPort", (-0.010, 0.0131, 0.122),
                    (0.034, 0.0012, 0.011), P["dark"], bevel=0.0004))
    # hammer + beavertail at the rear (rear extreme x=-0.1085)
    objs.append(box("Beretta_Hammer", (-0.1015, 0, 0.110), (0.009, 0.008, 0.016),
                    P["gunmetal"], rot=(0, math.radians(-18), 0), bevel=0.0015))
    objs.append(box("Beretta_Beavertail", (-0.099, 0, 0.097), (0.017, 0.020, 0.008),
                    P["gunmetal"], rot=(0, math.radians(10), 0), bevel=0.002))
    # grip: matte-black polymer, 105 deg, panels proud to W=0.035
    objs.append(box("Beretta_Grip", (-0.070, 0, 0.058), (0.033, 0.030, 0.100),
                    P["polymer"], rot=(0, grip_ang, 0), bevel=0.006))
    for s in (-1, 1):
        objs.append(box(f"Beretta_GripPanel_{s:+d}", (-0.070, s * 0.016, 0.058),
                        (0.028, 0.003, 0.082), P["polymer"],
                        rot=(0, grip_ang, 0), bevel=0.0012))
        objs.append(cyl(f"Beretta_PanelScrew_{s:+d}", (-0.072, s * 0.0169, 0.045),
                        0.0028, 0.0012, P["steel"], axis='Y', vertices=16,
                        bevel=0.0))
    # magazine baseplate following the grip angle
    objs.append(box("Beretta_Baseplate", (-0.084, 0, 0.0085), (0.036, 0.034, 0.008),
                    P["polymer"], rot=(0, grip_ang, 0), bevel=0.002))
    # trigger guard + trigger as lofted tubes (continuous, no loose boxes)
    guard_pts = [(0.030, 0, 0.090), (0.032, 0, 0.068), (0.020, 0, 0.056),
                 (-0.008, 0, 0.051), (-0.034, 0, 0.053), (-0.046, 0, 0.066)]
    # tube binormal is Y here, so ellipse (1.0, 0.65) thins the guard in Y
    c, r, e, m = catmull_sample(guard_pts, [0.0038] * 6, [(1.0, 0.65)] * 6,
                                [0] * 5, subdiv=4)
    v, f, fm, _ = tube_data(c, r, m, radial=14, ellipses=e)
    objs.append(make_object("Beretta_TriggerGuard", v, f, [P["gunmetal"]], fm,
                            bevel=0.0006))
    trig_pts = [(-0.004, 0, 0.088), (-0.006, 0, 0.074), (-0.011, 0, 0.062)]
    c, r, e, m = catmull_sample(trig_pts, [0.0032, 0.0030, 0.0026],
                                [(1.0, 0.6)] * 3, [0, 0], subdiv=4)
    v, f, fm, _ = tube_data(c, r, m, radial=12, ellipses=e)
    objs.append(make_object("Beretta_Trigger", v, f, [P["steel"]], fm,
                            bevel=0.0005))
    # controls: slide stop, decocker, mag release (all seated on the frame)
    objs.append(box("Beretta_SlideStop", (-0.030, -0.0135, 0.100),
                    (0.022, 0.003, 0.005), P["gunmetal"], bevel=0.001))
    objs.append(box("Beretta_Decocker", (-0.088, -0.014, 0.124),
                    (0.014, 0.004, 0.006), P["gunmetal"],
                    rot=(0, math.radians(-10), 0), bevel=0.001))
    objs.append(cyl("Beretta_MagRelease", (-0.042, -0.0155, 0.084), 0.0045,
                    0.004, P["gunmetal"], axis='Y', vertices=20))
    # HL2 realism: worn slide edge, stamped marking, grip checkering,
    # scratches, extractor, lanyard loop (all flush, silhouette unchanged)
    add_edge_strip(objs, "Beretta_SlideEdgeWear", (-0.004, -0.0134, 0.131),
                   (0.190, 0.0015, 0.002), P)
    add_marking(objs, "Beretta_Marking", "92FS  9mm", (-0.010, -0.0138, 0.118),
                0.007, P)
    for i in range(6):
        gz = 0.032 + i * 0.011
        objs.append(box(f"Beretta_GripCheckering_{i}",
                        (-0.070 + (gz - 0.058) * math.tan(grip_ang), -0.0180, gz),
                        (0.024, 0.0012, 0.002), P["polymer_rough"],
                        rot=(0, grip_ang, 0), bevel=0.0004))
    add_scratches(objs, "Beretta", -0.0136, -0.090, 0.080, 0.108, 0.128, 6, P,
                  seed=53)
    objs.append(box("Beretta_Extractor", (-0.028, -0.0138, 0.126),
                    (0.018, 0.002, 0.005), P["oil"], bevel=0.0006))
    objs.append(torus("Beretta_LanyardLoop", (-0.092, 0, 0.006), 0.007, 0.0018,
                      P["blued"], rot=(math.radians(90), 0, 0)))
    mn, mx = bbox(objs)
    dims = mx - mn
    info = {"source": "procedural rebuild, v12 silhouette unchanged; "
                      "v13 export-safe PBR (polymer grip) + HL2 detail",
            "target_dims_m": [0.217, 0.035, 0.137],
            "dims_before_ground_m": [round(float(d), 4) for d in dims]}
    # centre XY, ground Z (translation only -- designed dims preserved)
    off = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in objs:
        o.data.transform(off)
    info["material_audit"] = enforce_materials(objs, P["polymer"], [],
                                               "SM_Beretta92FS")
    return objs, info


# ---------------------------------------------------------------- FPS hands
def build_one_hand(side, P):
    """One continuous lofted mesh: forearm -> cuff -> wrist -> palm, with
    finger/thumb tubes bridged into the palm rings. side=+1 is +X hand.
    Material indices: 0 sleeve, 1 glove, 2 skin."""
    s = side
    cx = s * 0.166  # palm centre x
    radial = 16
    # spine: elbow cut -> forearm -> cuff -> wrist -> palm heel/mid/knuckles
    spine = [(s * 0.205, -0.300, -0.115), (s * 0.195, -0.220, -0.075),
             (s * 0.185, -0.145, -0.035), (s * 0.178, -0.085, -0.005),
             (s * 0.172, -0.035, 0.022), (cx + s * 0.002, 0.010, 0.045),
             (cx, 0.055, 0.058), (cx, 0.095, 0.062), (cx, 0.112, 0.057)]
    radii = [0.048, 0.045, 0.041, 0.041, 0.032, 0.036, 0.040, 0.038, 0.028]
    # cuff ridge at index 3 (r 0.041 > wrist 0.032) reads as glove cuff;
    # palm flattens: wide in X, thin in thickness
    ellipses = [(1.0, 0.92), (1.0, 0.92), (1.0, 0.94), (1.02, 0.96),
                (1.0, 0.92), (1.10, 0.72), (1.18, 0.62), (1.20, 0.58),
                (1.15, 0.55)]
    seg_mats = [0, 0, 0, 1, 1, 1, 1, 1]  # sleeve to cuff, then glove
    subdiv = 4
    centers, rads, ells, mats = catmull_sample(spine, radii, ellipses,
                                               seg_mats, subdiv=subdiv)
    verts, faces, face_mats, rings = tube_data(centers, rads, mats,
                                               radial=radial, ellipses=ells)
    knuckle_ring = rings[7 * subdiv]   # spine index 7 = knuckles
    palm_ring = rings[6 * subdiv]      # spine index 6 = palm mid (thumb)

    def add_tube(centers_t, radii_t, mats_t, bridge_ring):
        v, f, fm, r = tube_data(centers_t, radii_t, mats_t, radial=radial)
        base = len(verts)
        verts.extend(v)
        faces.extend(tuple(base + i for i in face) for face in f)
        face_mats.extend(fm)
        # weld: bridge quads from the palm ring to this tube's base ring.
        # The base ring sits inside/at the palm surface, so the bridge is
        # hidden webbing -- topologically one island, visually zero gap.
        for j in range(radial):
            j1 = (j + 1) % radial
            faces.append((bridge_ring + j, bridge_ring + j1,
                          base + r[0] + j1, base + r[0] + j))
            face_mats.append(1)  # glove webbing

    # 4 curled fingers, inner (thumb side) -> outer: index..pinky.
    # Curl arc in the YZ plane around an imaginary grip bar.
    finger_specs = [  # (length, base radius)
        (0.078, 0.0105), (0.088, 0.0110), (0.082, 0.0105), (0.064, 0.0095)]
    for i, (length, r0) in enumerate(finger_specs):
        fx = cx - s * (1.5 - i) * 0.021
        arc_r = 0.032
        yc, zc = 0.128, 0.028
        phi0 = -0.70
        phi1 = phi0 + length / arc_r
        steps = 14
        centers_t, radii_t, mats_t = [], [], []
        for k in range(steps + 1):
            t = k / steps
            phi = phi0 + (phi1 - phi0) * t
            # slight fan + phalanx bulges with joint dips
            bulge = 1.0 - 0.16 * (0.5 + 0.5 * math.cos(t * 3 * 2 * math.pi))
            taper = 1.0 - 0.42 * t * t
            centers_t.append((fx - s * (1.5 - i) * 0.002 * t,
                              yc + arc_r * math.sin(phi),
                              zc + arc_r * math.cos(phi)))
            radii_t.append(r0 * bulge * taper)
            if k < steps:
                mats_t.append(1 if t < 0.25 else 2)  # fingerless: skin past 25%
        # rounded fingertip: two shrinking rings past the last centre
        tip_dir = Vector(centers_t[-1]) - Vector(centers_t[-2])
        tip_dir.normalize()
        for shrink, dist in ((0.62, 0.006), (0.45, 0.010)):
            centers_t.append(tuple(Vector(centers_t[-1]) + tip_dir * dist))
            radii_t.append(radii_t[-1] * shrink)
            mats_t.append(2)
        add_tube(centers_t, radii_t, mats_t, knuckle_ring)

    # thumb: base buried in the palm heel, sweeping across the front
    thumb_pts = [(cx - s * 0.028, 0.018, 0.040), (cx - s * 0.050, 0.052, 0.052),
                 (cx - s * 0.047, 0.092, 0.058), (cx - s * 0.027, 0.120, 0.046)]
    c, r, e, m = catmull_sample(thumb_pts, [0.0130, 0.0125, 0.0110, 0.0085],
                                [(1.0, 0.9)] * 4, [1, 1, 2], subdiv=5)
    add_tube(c, r, m, palm_ring)

    name = "FPS_Hand_R" if s > 0 else "FPS_Hand_L"
    o = make_object(name, verts, faces, [P["sleeve"], P["glove"], P["skin"]],
                    face_mats, bevel=0.0012)
    return o


def build_hands():
    clear_scene()
    P = palette()
    objs = [build_one_hand(-1, P), build_one_hand(1, P)]
    islands = {o.name: island_count(o.data) for o in objs}
    mn, mx = bbox(objs)
    off = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in objs:
        o.data.transform(off)
    info = {"source": "Option B procedural loft, one continuous mesh per "
                      "side; v13 exact PBR sleeves #2B382A/0.82, gloves "
                      "#1F2124/0.62, skin #C89678/0.58",
            "islands_per_hand": islands,
            "elbow_r_m": 0.048, "wrist_r_m": 0.032,
            "note": "1 island/hand = forearm-cuff-palm-fingers-thumb welded, "
                    "zero disconnected cylinders, zero air gap"}
    if any(v != 1 for v in islands.values()):
        info["warning"] = "hand mesh is not a single island -- inspect"
    info["material_audit"] = enforce_materials(objs, P["glove"], [],
                                               "SM_FPS_Hands")
    return objs, info


# ---------------------------------------------------------------- HL2 realism detail
# Geometry-based wear/detail: exports in GLB/FBX exactly as rendered,
# unlike linked procedural shader nodes (the v12 white-clay bug).
def add_marking(meshes, name, text, loc, size, P):
    """Stamped marking/serial as raised mesh lettering on the -Y side."""
    bpy.ops.object.text_add(location=loc, rotation=(math.radians(90), 0, 0))
    txt = bpy.context.view_layer.objects.active
    txt.name = name
    txt.data.body = text
    txt.data.size = size
    txt.data.align_x = 'CENTER'
    txt.data.align_y = 'CENTER'
    txt.data.extrude = 0.00035
    for o in bpy.context.scene.objects:
        o.select_set(o is txt)
    bpy.context.view_layer.objects.active = txt
    with bpy.context.temp_override(selected_objects=[txt],
                                   selected_editable_objects=[txt],
                                   active_object=txt):
        bpy.ops.object.convert(target='MESH')
    o = bpy.context.view_layer.objects.active
    o.name = name
    meshes.append(finish(o, P["marking"], bevel=0.0, smooth=False))
    return o


def add_scratches(meshes, prefix, y, x_lo, x_hi, z_lo, z_hi, count, P,
                  seed=7):
    """Deterministic worn-steel scratch lines on a side surface."""
    state = seed
    for i in range(count):
        state = (state * 1103515245 + 12345) % (2 ** 31)
        fx = state / 2 ** 31
        state = (state * 1103515245 + 12345) % (2 ** 31)
        fz = state / 2 ** 31
        state = (state * 1103515245 + 12345) % (2 ** 31)
        fl = state / 2 ** 31
        meshes.append(box(
            f"{prefix}_Scratch_{i}",
            (x_lo + fx * (x_hi - x_lo), y, z_lo + fz * (z_hi - z_lo)),
            (0.012 + fl * 0.034, 0.0007, 0.0009), P["worn"],
            rot=(0, math.radians((fx - 0.5) * 36), 0), bevel=0.0003))


def add_edge_strip(meshes, name, loc, dims, P, rot=(0, 0, 0)):
    meshes.append(box(name, loc, dims, P["worn"], rot=rot, bevel=0.0006))


def add_selector(meshes, prefix, x, y, z, P):
    meshes.append(cyl(f"{prefix}_SelectorDisc", (x, y, z), 0.009, 0.006,
                      P["oil"], axis='Y', vertices=20))
    meshes.append(box(f"{prefix}_SelectorLever", (x + 0.010, y - 0.002, z - 0.006),
                      (0.028, 0.005, 0.007), P["blued"],
                      rot=(0, math.radians(24), 0), bevel=0.0015))


def add_sling_mount(meshes, prefix, x, z, P):
    meshes.append(torus(f"{prefix}_SlingMount", (x, 0, z), 0.011, 0.0025,
                        P["blued"], rot=(math.radians(90), 0, 0)))


def add_flash_hider(meshes, prefix, centre_x, bz, P, radius=0.011,
                    length=0.048):
    meshes.append(cyl(f"{prefix}_FlashHider", (centre_x, 0, bz), radius,
                      length, P["blued"], axis='X', vertices=24))
    meshes.append(cyl(f"{prefix}_MuzzleRingWorn",
                      (centre_x, 0, bz), radius + 0.0015, 0.006,
                      P["worn"], axis='X', vertices=24))
    for i, ang in enumerate((45, 135, 225, 315)):
        a = math.radians(ang)
        meshes.append(box(
            f"{prefix}_FlashSlot_{i}",
            (centre_x, math.cos(a) * radius, bz + math.sin(a) * radius),
            (length * 0.55, 0.0045, 0.0045), P["dark"], bevel=0.001))


def add_mag_ribs(meshes, prefix, centre_x, z_top, z_bottom, width_y, P,
                 count=4, x_shift=0.0):
    for i in range(count):
        t = i / max(count - 1, 1)
        meshes.append(box(
            f"{prefix}_MagRib_{i}",
            (centre_x + x_shift * t, 0, z_top + (z_bottom - z_top) * t),
            (0.038, width_y + 0.004, 0.004), P["polymer"], bevel=0.0012))


def add_wood_grain(meshes, prefix, centre_x, y, z_lo, z_hi, length, P,
                   rot_y=0.0, count=5):
    for i in range(count):
        t = i / max(count - 1, 1)
        meshes.append(box(
            f"{prefix}_WoodGrain_{i}",
            (centre_x, y, z_lo + (z_hi - z_lo) * t),
            (length, 0.0012, 0.0024),
            P["wood_dark"] if i % 2 == 0 else P["wood_light"],
            rot=(0, rot_y, 0), bevel=0.0005))


def add_handguard_ribs(meshes, prefix, xs, bz, radius, P):
    for i, x in enumerate(xs):
        meshes.append(torus(f"{prefix}_HandguardRib_{i}", (x, 0, bz),
                            radius, 0.0022, P["polymer"]))


def add_pins(meshes, prefix, positions, y, P):
    for i, (x, z) in enumerate(positions):
        meshes.append(cyl(f"{prefix}_Pin_{i}", (x, y, z), 0.0032, 0.004,
                          P["worn"], axis='Y', vertices=14))


def add_trigger(meshes, prefix, x, z_top, muzzle_sign, P):
    meshes.append(box_between_xz(
        f"{prefix}_Trigger", (x, 0, z_top),
        (x + muzzle_sign * 0.004, 0, z_top - 0.020), 0.005, 0.004, P["oil"]))
    meshes.append(box_between_xz(
        f"{prefix}_TriggerTip", (x + muzzle_sign * 0.004, 0, z_top - 0.020),
        (x - muzzle_sign * 0.006, 0, z_top - 0.034), 0.005, 0.004, P["oil"]))


# ---------------------------------------------------------------- M16A2
def fix_m16():
    name = "SM_M16A2"
    meshes, P, log, mn, mx, dims, sign = prep_weapon(name)
    # 1) giant flat white plate off the front barrel tip: delete completely
    meshes = delete_stray(meshes, is_front_plate, mn, dims, sign, log,
                          "M16 giant flat white plate off front barrel tip",
                          face_predicate=front_plate_faces)
    # v12 A-frame/gas block landed at the stock end (muzzle is -X): rebuild
    meshes = delete_named(meshes, ["frontsight", "gasblock"], mn, dims, sign,
                          log, "v12 front sight at wrong (stock) end")
    mn, mx, dims, scale = normalize(meshes, TARGET_LEN[name])
    added = []
    # 2) PBR for every white part: stock/mag polymer, front-block gunmetal
    recolour_white_faces(meshes, mn, dims, sign, weapon_assign("m16", P),
                         log, name)
    bz = barrel_axis_z(meshes, mn, dims, sign)
    sx = x_at_u(0.16, mn, dims, sign)
    meshes.append(box("M16_GasBlock", (sx, 0, bz + 0.004), (0.045, 0.020, 0.030),
                      P["blued"], bevel=0.002))
    apex = (sx, 0, bz + 0.038)
    meshes.append(box_between_xz("M16_FrontSightLegF", (sx + 0.026, 0, bz + 0.006),
                                 apex, 0.008, 0.006, P["blued"]))
    meshes.append(box_between_xz("M16_FrontSightLegR", (sx - 0.026, 0, bz + 0.006),
                                 apex, 0.008, 0.006, P["blued"]))
    meshes.append(cyl("M16_FrontSightPost", (sx, 0, bz + 0.022), 0.0022, 0.032,
                      P["oil"], axis='Z', vertices=12))
    added.append("A-frame front sight H=0.038 W=0.008 + gas block at true muzzle")
    if not any("carryhandle" in o.name.lower() for o in meshes):
        top = top_z(meshes, mn, dims, sign, 0.45, 0.72)
        for i, u in enumerate((0.50, 0.66)):
            meshes.append(box(f"M16_CarryHandlePost_{i}",
                              (x_at_u(u, mn, dims, sign), 0, top + 0.012),
                              (0.018, 0.022, 0.032), P["blued"], bevel=0.002))
        meshes.append(box("M16_CarryHandleBar",
                          (x_at_u(0.58, mn, dims, sign), 0, top + 0.031),
                          (0.210, 0.024, 0.010), P["blued"], bevel=0.002))
        meshes.append(box("M16_CarryHandleGroove",
                          (x_at_u(0.58, mn, dims, sign), 0, top + 0.0365),
                          (0.190, 0.008, 0.002), P["dark"], bevel=0.0006))
        added.append("open carry handle built (absent in v12)")
    else:
        added.append("v12 carry handle kept, recoloured blued steel")
    # HL2 realism detail
    sy = side_y(meshes, mn, dims, sign, 0.42, 0.72, 0.42, 0.78)
    add_flash_hider(meshes, "M16", x_at_u(0.028, mn, dims, sign), bz, P)
    add_handguard_ribs(meshes, "M16",
                       [x_at_u(u, mn, dims, sign) for u in (0.24, 0.29, 0.34, 0.39)],
                       bz, 0.027, P)
    meshes.append(cyl("M16_DeltaRing", (x_at_u(0.42, mn, dims, sign), 0, bz),
                      0.030, 0.018, P["oil"], axis='X', vertices=28))
    meshes.append(box("M16_EjectionPort",
                      (x_at_u(0.52, mn, dims, sign), sy - 0.001, bz + 0.012),
                      (0.055, 0.002, 0.018), P["dark"], bevel=0.001))
    meshes.append(box("M16_BrassDeflector",
                      (x_at_u(0.575, mn, dims, sign), sy - 0.004, bz + 0.012),
                      (0.014, 0.010, 0.016), P["blued"], bevel=0.002))
    meshes.append(cyl_between("M16_ForwardAssist",
                              (x_at_u(0.60, mn, dims, sign), sy, bz + 0.004),
                              (x_at_u(0.63, mn, dims, sign), sy - 0.012, bz - 0.004),
                              0.006, P["oil"]))
    meshes.append(box("M16_ChargingHandle",
                      (x_at_u(0.74, mn, dims, sign), 0, bz + 0.038),
                      (0.030, 0.048, 0.008), P["blued"], bevel=0.002))
    meshes.append(box("M16_BoltCatch",
                      (x_at_u(0.50, mn, dims, sign), sy - 0.002, bz - 0.012),
                      (0.010, 0.004, 0.022), P["oil"], bevel=0.001))
    meshes.append(cyl("M16_MagRelease", (x_at_u(0.56, mn, dims, sign), sy - 0.003,
                                         bz - 0.020), 0.007, 0.006, P["oil"],
                      axis='Y', vertices=18))
    add_selector(meshes, "M16", x_at_u(0.68, mn, dims, sign), sy - 0.003,
                 bz - 0.018, P)
    add_trigger(meshes, "M16", x_at_u(0.60, mn, dims, sign), bz - 0.038, sign, P)
    add_mag_ribs(meshes, "M16", x_at_u(0.53, mn, dims, sign),
                 mn.z + 0.55 * dims.z, mn.z + 0.10 * dims.z, 0.024, P,
                 count=4, x_shift=sign * 0.020)
    add_sling_mount(meshes, "M16_Front", x_at_u(0.20, mn, dims, sign), bz - 0.038, P)
    add_sling_mount(meshes, "M16_Rear", x_at_u(0.92, mn, dims, sign),
                    mn.z + 0.38 * dims.z, P)
    add_pins(meshes, "M16", [(x_at_u(0.46, mn, dims, sign), bz - 0.005),
                             (x_at_u(0.70, mn, dims, sign), bz - 0.005)],
             sy - 0.001, P)
    handle_top = top_z(meshes, mn, dims, sign, 0.45, 0.72)
    meshes.append(torus("M16_RearSightAperture",
                        (x_at_u(0.66, mn, dims, sign), 0, handle_top - 0.020),
                        0.008, 0.0025, P["oil"]))
    add_marking(meshes, "M16_Marking", "CAL 5.56 NATO  SER 482913",
                (x_at_u(0.57, mn, dims, sign), sy - 0.0012, bz - 0.002), 0.009, P)
    add_scratches(meshes, "M16", sy - 0.0006,
                  min(x_at_u(0.45, mn, dims, sign), x_at_u(0.70, mn, dims, sign)),
                  max(x_at_u(0.45, mn, dims, sign), x_at_u(0.70, mn, dims, sign)),
                  bz - 0.022, bz + 0.026, 10, P, seed=11)
    add_edge_strip(meshes, "M16_ReceiverEdgeWear",
                   (x_at_u(0.57, mn, dims, sign), sy + 0.002, bz + 0.033),
                   (0.240, 0.002, 0.0025), P)
    add_edge_strip(meshes, "M16_ButtEdgeWear",
                   (x_at_u(0.985, mn, dims, sign), 0, mn.z + 0.55 * dims.z),
                   (0.004, 0.030, 0.55 * dims.z), P)
    added.append("HL2 detail: flash hider, handguard ribs, delta ring, "
                 "ejection port/deflector, forward assist, charging handle, "
                 "selector, trigger, mag ribs, sling mounts, pins, rear "
                 "aperture, stamped marking, scratches, edge wear")
    audit = enforce_materials(meshes, P["blued"], log, name)
    return meshes, {"deletions": log, "additions": added,
                    "renormalised_scale": round(scale, 4),
                    "muzzle_sign": sign, "material_audit": audit}


# ---------------------------------------------------------------- MP5
def fix_mp5():
    name = "SM_MP5"
    meshes, P, log, mn, mx, dims, sign = prep_weapon(name)
    meshes = delete_stray(meshes, is_front_plate, mn, dims, sign, log,
                          "MP5 giant flat white plate off front barrel tip",
                          face_predicate=front_plate_faces)
    meshes = delete_named(meshes, ["frontsight"], mn, dims, sign, log,
                          "v12 front-sight ring at wrong (stock) end")
    mn, mx, dims, scale = normalize(meshes, TARGET_LEN[name])
    added = []
    recolour_white_faces(meshes, mn, dims, sign, weapon_assign("mp5", P),
                         log, name)
    bz = barrel_axis_z(meshes, mn, dims, sign)
    sx = x_at_u(0.10, mn, dims, sign)
    meshes.append(box("MP5_FrontSightStem", (sx, 0, bz + 0.012),
                      (0.010, 0.008, 0.026), P["blued"], bevel=0.0015))
    meshes.append(torus("MP5_FrontSightRing", (sx, 0, bz + 0.030),
                        0.012, 0.0028, P["blued"]))
    meshes.append(cyl("MP5_FrontSightPost", (sx, 0, bz + 0.024), 0.0018, 0.014,
                      P["oil"], axis='Z', vertices=10))
    added.append("hooded front-sight ring r=0.012 at true muzzle")
    mag_verts = zone_verts_u(meshes, mn, dims, sign, 0.42, 0.68, 0.0, 0.30)
    if len(mag_verts) > 20:
        added.append(f"existing curved magazine kept ({len(mag_verts)} verts "
                     "in mag zone), recoloured polymer")
    else:
        for i in range(5):
            t = i / 4
            meshes.append(box(
                f"MP5_Magazine_{i}",
                (x_at_u(0.55, mn, dims, sign) + sign * 0.045 * t * t, 0,
                 mn.z + (0.58 - 0.13 * i) * dims.z),
                (0.032, 0.024, 0.036), P["polymer_rough"],
                rot=(0, -sign * math.radians(14 * t), 0), bevel=0.003))
        added.append("curved 9mm magazine built (absent in v12), polymer")
    # HL2 realism detail
    sy = side_y(meshes, mn, dims, sign, 0.42, 0.75, 0.42, 0.82)
    add_flash_hider(meshes, "MP5", x_at_u(0.030, mn, dims, sign), bz, P,
                    radius=0.010, length=0.040)
    meshes.append(cyl("MP5_CockingTube", (x_at_u(0.24, mn, dims, sign), 0,
                                          bz + 0.028), 0.009, 0.30 * dims.x,
                      P["blued"], axis='X', vertices=20))
    meshes.append(cyl("MP5_ChargingHandleKnob",
                      (x_at_u(0.16, mn, dims, sign), sy + 0.010, bz + 0.028),
                      0.008, 0.020, P["polymer"], axis='Y', vertices=16))
    meshes.append(cyl("MP5_RearDrumSight", (x_at_u(0.72, mn, dims, sign), 0,
                                            bz + 0.038), 0.016, 0.024,
                      P["blued"], axis='X', vertices=24))
    meshes.append(cyl("MP5_RearSightAperture", (x_at_u(0.72, mn, dims, sign), 0,
                                                bz + 0.038), 0.005, 0.027,
                      P["dark"], axis='X', vertices=16))
    add_handguard_ribs(meshes, "MP5",
                       [x_at_u(u, mn, dims, sign) for u in (0.20, 0.26, 0.32, 0.38)],
                       bz, 0.026, P)
    meshes.append(box("MP5_EjectionPort",
                      (x_at_u(0.55, mn, dims, sign), sy - 0.001, bz + 0.010),
                      (0.042, 0.002, 0.016), P["dark"], bevel=0.001))
    add_selector(meshes, "MP5", x_at_u(0.68, mn, dims, sign), sy - 0.003,
                 bz - 0.020, P)
    add_trigger(meshes, "MP5", x_at_u(0.62, mn, dims, sign), bz - 0.040, sign, P)
    add_mag_ribs(meshes, "MP5", x_at_u(0.55, mn, dims, sign),
                 mn.z + 0.50 * dims.z, mn.z + 0.10 * dims.z, 0.024, P,
                 count=4, x_shift=sign * 0.030)
    add_sling_mount(meshes, "MP5_Front", x_at_u(0.18, mn, dims, sign), bz - 0.034, P)
    add_sling_mount(meshes, "MP5_Rear", x_at_u(0.90, mn, dims, sign),
                    mn.z + 0.42 * dims.z, P)
    add_pins(meshes, "MP5", [(x_at_u(0.46, mn, dims, sign), bz - 0.008),
                             (x_at_u(0.74, mn, dims, sign), bz - 0.008)],
             sy - 0.001, P)
    add_marking(meshes, "MP5_Marking", "MP5  9mmx19  SER 73104",
                (x_at_u(0.58, mn, dims, sign), sy - 0.0012, bz - 0.004), 0.009, P)
    add_scratches(meshes, "MP5", sy - 0.0006,
                  min(x_at_u(0.45, mn, dims, sign), x_at_u(0.72, mn, dims, sign)),
                  max(x_at_u(0.45, mn, dims, sign), x_at_u(0.72, mn, dims, sign)),
                  bz - 0.024, bz + 0.024, 9, P, seed=23)
    add_edge_strip(meshes, "MP5_ReceiverEdgeWear",
                   (x_at_u(0.58, mn, dims, sign), sy + 0.002, bz + 0.030),
                   (0.200, 0.002, 0.0025), P)
    added.append("HL2 detail: flash hider, cocking tube + charging knob, "
                 "rear drum sight, handguard ribs, ejection port, selector, "
                 "trigger, mag ribs, sling mounts, pins, stamped marking, "
                 "scratches, edge wear")
    audit = enforce_materials(meshes, P["blued"], log, name)
    return meshes, {"deletions": log, "additions": added,
                    "renormalised_scale": round(scale, 4),
                    "muzzle_sign": sign, "material_audit": audit}


# ---------------------------------------------------------------- M60
def fix_m60():
    name = "SM_M60"
    meshes, P, log, mn, mx, dims, sign = prep_weapon(name)
    # boxy scope on the receiver: delete
    meshes = delete_stray(meshes, is_m60_scope, mn, dims, sign, log,
                          "M60 boxy scope on receiver",
                          face_predicate=m60_scope_faces)
    # extra rear bipod sticking below the stock: delete
    meshes = delete_stray(meshes, is_rear_bipod, mn, dims, sign, log,
                          "M60 extra rear bipod below stock",
                          face_predicate=rear_bipod_faces)
    meshes = delete_named(meshes, ["bipod", "frontsightpost"], mn, dims, sign,
                          log, "v12 bipod/front post rebuilt at muzzle end")
    mn, mx, dims, scale = normalize(meshes, TARGET_LEN[name])
    added = []
    # receiver/barrel/belt gunmetal-blued, ammo box olive, stock walnut
    recolour_white_faces(meshes, mn, dims, sign, weapon_assign("m60", P),
                         log, name)
    bz = barrel_axis_z(meshes, mn, dims, sign)
    if not any("toprail" in o.name.lower() for o in meshes):
        top = top_z(meshes, mn, dims, sign, 0.28, 0.62)
        rail_x = x_at_u(0.45, mn, dims, sign)
        meshes.append(box("M60_TopRail", (rail_x, 0, top + 0.002),
                          (0.360, 0.030, 0.008), P["blued"], bevel=0.0015))
        for i in range(9):
            meshes.append(box(f"M60_RailRidge_{i}",
                              (rail_x - 0.160 + i * 0.040, 0, top + 0.007),
                              (0.012, 0.030, 0.004), P["oil"], bevel=0.0008))
        meshes.append(box("M60_RearSight", (x_at_u(0.62, mn, dims, sign), 0,
                                            top + 0.014),
                          (0.008, 0.020, 0.020), P["blued"], bevel=0.001))
        added.append("flat top rail + ridges + rear iron sight built")
    else:
        added.append("v12 flat top rail kept, recoloured blued steel")
    fx = x_at_u(0.18, mn, dims, sign)
    meshes.append(cyl_between("M60_FrontSightPost", (fx, 0, bz),
                              (fx, 0, bz + 0.070), 0.0025, P["oil"],
                              vertices=10))
    meshes.append(torus("M60_FrontSightRing", (fx, 0, bz + 0.058),
                        0.011, 0.0025, P["blued"]))
    added.append("front iron sight post + ring at muzzle end")
    ammo_verts = zone_verts_u(meshes, mn, dims, sign, 0.30, 0.60, 0.05, 0.45)
    side_verts = [v for v in ammo_verts if v.y < mn.y + 0.25 * dims.y]
    if len(side_verts) > 20:
        added.append(f"existing side ammo box/belt kept ({len(side_verts)} "
                     "verts), ammo olive / belt gunmetal")
    else:
        bx = x_at_u(0.48, mn, dims, sign)
        meshes.append(box("M60_AmmoBox", (bx, mn.y + 0.020, mn.z + 0.30 * dims.z),
                          (0.170, 0.070, 0.130), P["olive"], bevel=0.006))
        for i in range(6):
            t = i / 5
            meshes.append(box(f"M60_BeltLink_{i}",
                              (bx + 0.010 * i, mn.y + 0.045 + 0.030 * t,
                               mn.z + (0.38 + 0.22 * t) * dims.z),
                              (0.014, 0.045, 0.020), P["gunmetal"], bevel=0.002))
        added.append("olive ammo box + gunmetal belt built (absent in v12)")
    bipod_verts = zone_verts_u(meshes, mn, dims, sign, 0.05, 0.35, 0.0, 0.18)
    if len(bipod_verts) > 20:
        added.append(f"existing front bipod kept ({len(bipod_verts)} verts)")
    else:
        mount = (x_at_u(0.20, mn, dims, sign), 0, bz - 0.035)
        for s in (-1, 1):
            foot = (x_at_u(0.12, mn, dims, sign), s * 0.110, mn.z + 0.006)
            meshes.append(cyl_between(f"M60_BipodLeg_{s:+d}", mount, foot,
                                      0.007, P["blued"]))
            meshes.append(box(f"M60_BipodFoot_{s:+d}",
                              (foot[0], foot[1], mn.z + 0.004),
                              (0.050, 0.030, 0.008), P["oil"], bevel=0.002))
        added.append("front bipod built at muzzle end: splayed legs + feet")
    # HL2 realism detail
    sy = side_y(meshes, mn, dims, sign, 0.35, 0.70, 0.45, 0.85)
    add_flash_hider(meshes, "M60", x_at_u(0.030, mn, dims, sign), bz, P,
                    radius=0.014, length=0.060)
    meshes.append(cyl("M60_GasCylinder", (x_at_u(0.26, mn, dims, sign), 0,
                                          bz - 0.038), 0.014, 0.34 * dims.x,
                      P["blued"], axis='X', vertices=24))
    meshes.append(box("M60_BarrelCarryHandle",
                      (x_at_u(0.30, mn, dims, sign), 0, bz + 0.052),
                      (0.120, 0.022, 0.012), P["polymer_rough"], bevel=0.003))
    for i, u in enumerate((0.25, 0.35)):
        meshes.append(box(f"M60_CarryHandlePost_{i}",
                          (x_at_u(u, mn, dims, sign), 0, bz + 0.030),
                          (0.012, 0.016, 0.036), P["blued"], bevel=0.002))
    meshes.append(box("M60_FeedCoverLatch",
                      (x_at_u(0.60, mn, dims, sign), sy - 0.004, bz + 0.030),
                      (0.030, 0.008, 0.014), P["oil"], bevel=0.002))
    meshes.append(cyl_between("M60_ChargingHandle",
                              (x_at_u(0.66, mn, dims, sign), sy, bz - 0.010),
                              (x_at_u(0.70, mn, dims, sign), sy - 0.030, bz - 0.010),
                              0.007, P["polymer"]))
    add_selector(meshes, "M60", x_at_u(0.70, mn, dims, sign), sy - 0.003,
                 bz - 0.030, P)
    add_trigger(meshes, "M60", x_at_u(0.64, mn, dims, sign), bz - 0.045, sign, P)
    ammo_y = side_y(meshes, mn, dims, sign, 0.35, 0.62, 0.10, 0.50)
    add_marking(meshes, "M60_AmmoMarking", "7.62 MM",
                (x_at_u(0.48, mn, dims, sign), ammo_y - 0.0012,
                 mn.z + 0.30 * dims.z), 0.016, P)
    meshes.append(box("M60_AmmoBoxLatch",
                      (x_at_u(0.48, mn, dims, sign), ammo_y - 0.004,
                       mn.z + 0.44 * dims.z),
                      (0.040, 0.008, 0.018), P["oil"], bevel=0.002))
    for i in range(7):  # belt link detail, brass tips over gunmetal links
        t = i / 6
        meshes.append(box(f"M60_BeltDetail_{i}",
                          (x_at_u(0.42 + 0.10 * t, mn, dims, sign),
                           ammo_y + 0.030 + 0.035 * t,
                           mn.z + (0.46 + 0.16 * t) * dims.z),
                          (0.013, 0.040, 0.016), P["gunmetal"], bevel=0.0015))
        meshes.append(cyl(f"M60_BeltTip_{i}",
                          (x_at_u(0.42 + 0.10 * t, mn, dims, sign),
                           ammo_y + 0.030 + 0.035 * t,
                           mn.z + (0.50 + 0.16 * t) * dims.z),
                          0.004, 0.020, P["brass"], axis='Z', vertices=12))
    add_sling_mount(meshes, "M60_Front", x_at_u(0.22, mn, dims, sign), bz - 0.055, P)
    add_sling_mount(meshes, "M60_Rear", x_at_u(0.90, mn, dims, sign),
                    mn.z + 0.40 * dims.z, P)
    stock_y = side_y(meshes, mn, dims, sign, 0.82, 0.98, 0.25, 0.75)
    add_wood_grain(meshes, "M60_Stock", x_at_u(0.90, mn, dims, sign),
                   stock_y - 0.001, mn.z + 0.32 * dims.z, mn.z + 0.68 * dims.z,
                   0.13 * dims.x, P)
    add_edge_strip(meshes, "M60_ButtplateWear",
                   (x_at_u(0.985, mn, dims, sign), 0, mn.z + 0.52 * dims.z),
                   (0.005, 0.040, 0.60 * dims.z), P)
    add_marking(meshes, "M60_Marking", "M60  CAL 7.62  SER 109384",
                (x_at_u(0.55, mn, dims, sign), sy - 0.0012, bz + 0.005), 0.010, P)
    add_scratches(meshes, "M60", sy - 0.0006,
                  min(x_at_u(0.38, mn, dims, sign), x_at_u(0.68, mn, dims, sign)),
                  max(x_at_u(0.38, mn, dims, sign), x_at_u(0.68, mn, dims, sign)),
                  bz - 0.028, bz + 0.032, 12, P, seed=37)
    add_edge_strip(meshes, "M60_ReceiverEdgeWear",
                   (x_at_u(0.52, mn, dims, sign), sy + 0.002, bz + 0.042),
                   (0.300, 0.002, 0.0025), P)
    added.append("HL2 detail: muzzle brake, gas cylinder, barrel carry "
                 "handle, feed latch, charging handle, selector, trigger, "
                 "ammo stencil/latch, belt links + brass tips, sling mounts, "
                 "wood-grain stock, buttplate wear, stamped marking, "
                 "scratches, edge wear")
    audit = enforce_materials(meshes, P["blued"], log, name)
    return meshes, {"deletions": log, "additions": added,
                    "renormalised_scale": round(scale, 4),
                    "muzzle_sign": sign, "material_audit": audit}


# ---------------------------------------------------------------- Revolver
def fix_revolver():
    name = "SM_Revolver357"
    meshes, P, log, mn, mx, dims, sign = prep_weapon(name)
    # white grip block in front of the trigger guard: delete
    meshes = delete_stray(meshes, is_revolver_front_block, mn, dims, sign, log,
                          "Revolver white grip block in front of trigger guard",
                          face_predicate=revolver_front_block_faces)
    # v12 barrel/rib/strap/panels were built at the wrong end / floating:
    # delete by name and rebuild flush at the true muzzle below
    meshes = delete_named(meshes, ["revolver_barrel", "revolver_cylinder",
                                   "revolver_toprib", "revolver_topstrap",
                                   "revolver_frontpost", "revolver_muzzlebore",
                                   "revolver_grippanel"],
                          mn, dims, sign, log,
                          "v12 revolver barrel/rib/strap/panels rebuilt flush")
    mn, mx, dims, scale = normalize(meshes, TARGET_LEN[name])
    added = []
    # walnut to the real rear grip, chrome barrel/cylinder, blued frame
    recolour_white_faces(meshes, mn, dims, sign, weapon_assign("revolver", P),
                         log, name)
    bz = barrel_axis_z(meshes, mn, dims, sign, u_lo=0.02, u_hi=0.35)
    meshes.append(cyl("Revolver_Barrel", (x_at_u(0.24, mn, dims, sign), 0, bz),
                      0.0115, 0.48 * dims.x, P["chrome"], axis='X', vertices=32))
    meshes.append(cyl("Revolver_Cylinder", (x_at_u(0.52, mn, dims, sign), 0,
                                            bz - 0.004),
                      0.020, 0.050, P["chrome"], axis='X', vertices=32))
    meshes.append(cyl("Revolver_MuzzleBore", (x_at_u(0.005, mn, dims, sign), 0, bz),
                      0.004, 0.004, P["dark"], axis='X', vertices=20, bevel=0.0))
    meshes.append(cyl("Revolver_MuzzleCrownWear",
                      (x_at_u(0.012, mn, dims, sign), 0, bz),
                      0.0122, 0.005, P["worn"], axis='X', vertices=32))
    # top rib LOWERED FLUSH: bottom embedded 0.0055 into the barrel top
    # (barrel r=0.0115, rib bottom at axis+0.006) -- zero floating gap;
    # strap at the same height, bottom embedded into the cylinder top
    rib_bot = bz + 0.006
    rib_top = rib_bot + 0.014
    ends = sorted([(x_at_u(0.48, mn, dims, sign), 0.0045),
                   (x_at_u(0.03, mn, dims, sign), 0.0030)])
    (x_lo, w_lo), (x_hi, w_hi) = ends
    verts = [(x_lo, -w_lo, rib_bot), (x_lo, w_lo, rib_bot),
             (x_lo, w_lo, rib_top), (x_lo, -w_lo, rib_top),
             (x_hi, -w_hi, rib_bot), (x_hi, w_hi, rib_bot),
             (x_hi, w_hi, rib_top), (x_hi, -w_hi, rib_top)]
    faces = [(0, 1, 2, 3), (5, 4, 7, 6), (0, 4, 5, 1), (3, 2, 6, 7),
             (0, 3, 7, 4), (1, 5, 6, 2)]
    meshes.append(make_object("Revolver_TopRib", verts, faces, [P["chrome"]],
                              [0] * len(faces), bevel=0.0012))
    meshes.append(box("Revolver_TopStrap",
                      (x_at_u(0.57, mn, dims, sign), 0, (rib_bot + rib_top) / 2),
                      (0.18 * dims.x, 0.009, 0.014), P["chrome"], bevel=0.0015))
    meshes.append(box("Revolver_FrontPost",
                      (x_at_u(0.045, mn, dims, sign), 0, rib_top + 0.002),
                      (0.003, 0.003, 0.006), P["blued"], bevel=0.0006))
    meshes.append(box("Revolver_RearSight",
                      (x_at_u(0.64, mn, dims, sign), 0, rib_top + 0.001),
                      (0.010, 0.014, 0.005), P["blued"], bevel=0.001))
    added.append("tapered top rib H=0.014 lowered flush (embedded) on barrel "
                 "+ strap embedded into cylinder top + front/rear sights")
    # walnut rear grip panels, seated on the real handle
    grip_verts = zone_verts_u(meshes, mn, dims, sign, 0.66, 1.0, 0.0, 0.50)
    gy = max((abs(v.y) for v in grip_verts), default=dims.y / 2)
    for s in (-1, 1):
        meshes.append(box(f"Revolver_GripPanel_{s:+d}",
                          (x_at_u(0.84, mn, dims, sign), s * (gy - 0.001),
                           mn.z + 0.25 * dims.z),
                          (0.12 * dims.x, 0.006, 0.45 * dims.z), P["walnut"],
                          rot=(0, sign * math.radians(18), 0), bevel=0.002))
    added.append("walnut rear grip (recolour + seated side panels)")
    # HL2 realism detail
    for i in range(6):  # cylinder flutes
        a = math.radians(i * 60 + 30)
        meshes.append(box(f"Revolver_CylinderFlute_{i}",
                          (x_at_u(0.52, mn, dims, sign),
                           math.cos(a) * 0.019, bz - 0.004 + math.sin(a) * 0.019),
                          (0.040, 0.006, 0.006), P["oil"], bevel=0.0015))
    meshes.append(cyl("Revolver_EjectorRod", (x_at_u(0.30, mn, dims, sign), 0,
                                              bz - 0.019), 0.004, 0.34 * dims.x,
                      P["steel"], axis='X', vertices=16))
    meshes.append(box("Revolver_Underlug", (x_at_u(0.30, mn, dims, sign), 0,
                                            bz - 0.013),
                      (0.36 * dims.x, 0.014, 0.010), P["chrome"], bevel=0.002))
    meshes.append(box("Revolver_Hammer", (x_at_u(0.72, mn, dims, sign), 0,
                                          bz + 0.008),
                      (0.016, 0.008, 0.030), P["blued"],
                      rot=(0, -sign * math.radians(24), 0), bevel=0.002))
    for i in range(3):
        meshes.append(box(f"Revolver_HammerSpur_{i}",
                          (x_at_u(0.735, mn, dims, sign), 0,
                           bz + 0.018 + i * 0.004),
                          (0.014, 0.009, 0.002), P["worn"], bevel=0.0005))
    meshes.append(box("Revolver_CylinderRelease",
                      (x_at_u(0.64, mn, dims, sign), -(gy + 0.002), bz - 0.006),
                      (0.022, 0.006, 0.010), P["oil"], bevel=0.0015))
    add_trigger(meshes, "Revolver", x_at_u(0.62, mn, dims, sign), bz - 0.032,
                sign, P)
    for i in range(8):  # rib serrations
        meshes.append(box(f"Revolver_RibSerration_{i}",
                          (x_at_u(0.08 + i * 0.05, mn, dims, sign), 0,
                           rib_top + 0.0005),
                          (0.003, 0.007, 0.0015), P["oil"], bevel=0.0004))
    meshes.append(cyl("Revolver_GripScrew",
                      (x_at_u(0.84, mn, dims, sign), -(gy + 0.003),
                       mn.z + 0.25 * dims.z), 0.004, 0.003, P["worn"],
                      axis='Y', vertices=16))
    add_wood_grain(meshes, "Revolver_Grip", x_at_u(0.84, mn, dims, sign),
                   -(gy + 0.0025), mn.z + 0.10 * dims.z, mn.z + 0.40 * dims.z,
                   0.09 * dims.x, P, rot_y=sign * math.radians(18))
    add_marking(meshes, "Revolver_Marking", ".357 MAGNUM",
                (x_at_u(0.24, mn, dims, sign), -0.0125, bz), 0.008, P)
    add_scratches(meshes, "Revolver", -0.0125,
                  min(x_at_u(0.06, mn, dims, sign), x_at_u(0.42, mn, dims, sign)),
                  max(x_at_u(0.06, mn, dims, sign), x_at_u(0.42, mn, dims, sign)),
                  bz - 0.008, bz + 0.008, 6, P, seed=41)
    add_edge_strip(meshes, "Revolver_FrameEdgeWear",
                   (x_at_u(0.60, mn, dims, sign), -(gy + 0.001), bz + 0.014),
                   (0.060, 0.002, 0.0025), P)
    added.append("HL2 detail: cylinder flutes, ejector rod, underlug, hammer "
                 "+ spur checkering, cylinder release, trigger, rib "
                 "serrations, grip screw, wood grain, barrel marking, "
                 "scratches, edge wear, muzzle crown wear")
    audit = enforce_materials(meshes, P["chrome"], log, name)
    return meshes, {"deletions": log, "additions": added,
                    "renormalised_scale": round(scale, 4),
                    "muzzle_sign": sign, "material_audit": audit}


# ---------------------------------------------------------------- proof sheet
PROOF_AUDIT = {}


def proof_sheet():
    """ONLY proof render: 5 fixed weapons + hands, side profile, labelled,
    per-cell normalised (not to relative scale). Imports the exported v13
    GLBs so the sheet shows exactly what shipped."""
    clear_scene()
    scene = bpy.context.scene
    cells = [("SM_Beretta92FS", "Beretta 92FS"), ("SM_M16A2", "M16A2"),
             ("SM_MP5", "MP5"), ("SM_M60", "M60"),
             ("SM_Revolver357", "Revolver .357"), ("SM_FPS_Hands", "FPS Hands")]
    label_mat = mat("ProofLabel_v13", "#D8DEE6", 0.0, 0.5)
    for idx, (name, label) in enumerate(cells):
        col, row = idx % 3, idx // 3
        cell_c = Vector(((col - 1) * 1.30, 0, 0.42 - row * 0.86))
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=str(OUT / "weapons" / f"{name}.glb"))
        bpy.context.view_layer.update()
        objs = [o for o in bpy.context.scene.objects
                if o not in before and o.type == 'MESH']
        for o in list(bpy.context.scene.objects):
            if o not in before and o.type != 'MESH':
                bpy.data.objects.remove(o, do_unlink=True)
        for o in objs:
            o.data = o.data.copy()
            o.data.transform(o.matrix_world)
            o.parent = None
            o.matrix_world = Matrix.Identity(4)
        PROOF_AUDIT[name] = audit_materials(objs)
        mn, mx = bbox(objs)
        dims = mx - mn
        scale = min(1.16 / max(dims.x, 1e-6), 0.56 / max(dims.z, 1e-6))
        centre = (mn + mx) / 2
        m = (Matrix.Translation(cell_c)
             @ Matrix.Scale(scale, 4)
             @ Matrix.Translation(-centre))
        for o in objs:
            o.data.transform(m)
        # label under the cell, turned to face the proof camera
        bpy.ops.object.text_add(location=(cell_c.x, 0, cell_c.z - 0.36))
        txt = bpy.context.view_layer.objects.active
        txt.data.body = f"{label}  {dims.x:.3f}x{dims.z:.3f}m"
        txt.data.size = 0.075
        txt.data.align_x = 'CENTER'
        txt.data.materials.append(label_mat)
        txt.rotation_euler = ((Vector((0.9, -6.0, 0.75)) - txt.location)
                              .to_track_quat('Z', 'Y')).to_euler()
    # camera + lights + backdrop
    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except Exception:
        scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("ProofWorld_v13")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.012, 0.014, 0.020, 1)
    bg.inputs[1].default_value = 0.45
    cam = bpy.data.cameras.new("ProofCam_v13")
    cam.type = 'ORTHO'
    cam.ortho_scale = 3.95
    co = bpy.data.objects.new("ProofCam_v13", cam)
    scene.collection.objects.link(co)
    # near-side profile with a slight 3/4 offset so hand depth/curl reads
    co.location = (0.9, -6.0, 0.75)
    co.rotation_euler = ((Vector((0, 0, 0)) - co.location)
                         .to_track_quat('-Z', 'Y')).to_euler()
    scene.camera = co
    # HL2 cinematic proof light: warm key, cool RIM from behind so
    # edge wear/scratches/markings read, low fill, dark backdrop
    for loc, energy, color in (((3, -4, 4), 3.4, (1.0, 0.92, 0.80)),
                               ((-2.5, 4.5, 3.5), 2.6, (0.62, 0.78, 1.0)),
                               ((-3, -3, 1.5), 0.9, (0.85, 0.90, 1.0))):
        ld = bpy.data.lights.new("ProofSun_v13", 'SUN')
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new("ProofSun_v13", ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = ((Vector((0, 0, 0)) - lo.location)
                             .to_track_quat('-Z', 'Y')).to_euler()
    proof_dir = OUT / "proof"
    proof_dir.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(proof_dir / "sheet_weapons_hands_v13.png")
    bpy.ops.render.render(write_still=True)
    return scene.render.filepath, dict(PROOF_AUDIT)



# ---------------------------------------------------------------- main
def main():
    assert OUT not in (V12, V11, BASE), "v13 output must be its own folder"
    OUT.mkdir(parents=True, exist_ok=True)
    report = {"version": "elroble-nonchar-v13-2026-12-21",
              "gemini_v12_scores": {"vehicles": 8.4, "props": 8.3,
                                    "weapons": 6.5, "fps_hands": 5.6,
                                    "overall": 7.2},
              "hl2_realism_pass": True,
              "frozen": [], "fixed": [], "proof": None,
              "proof_material_audit": None}
    report["frozen"] = copy_frozen()
    builders = {"SM_Beretta92FS": build_beretta, "SM_M16A2": fix_m16,
                "SM_MP5": fix_mp5, "SM_M60": fix_m60,
                "SM_Revolver357": fix_revolver, "SM_FPS_Hands": build_hands}
    for name in FIXED:
        try:
            objs, info = builders[name]()
            entry = export_asset(objs, "weapons", name)
            entry.update(info)
            print("OK", name, entry["dims_m"], info)
        except Exception as e:
            entry = {"name": name, "cat": "weapons", "error": str(e),
                     "trace": traceback.format_exc()[-2000:]}
            print("FAIL", name, e)
        report["fixed"].append(entry)
    try:
        report["proof"], report["proof_material_audit"] = proof_sheet()
        print("PROOF", report["proof"], report["proof_material_audit"])
    except Exception as e:
        report["proof_error"] = str(e)
        report["proof_trace"] = traceback.format_exc()[-2000:]
        print("PROOF FAIL", e)
    (OUT / "report.json").write_text(json.dumps(report, indent=2))
    frozen_ok = sum(1 for r in report["frozen"] if "error" not in r)
    fixed_ok = sum(1 for r in report["fixed"] if "error" not in r)
    print(f"DONE frozen {frozen_ok}/{len(report['frozen'])} "
          f"fixed {fixed_ok}/{len(report['fixed'])} -> {OUT}")


if __name__ in ("__main__", "__builtin__"):
    main()
