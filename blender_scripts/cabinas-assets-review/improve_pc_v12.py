"""Cabinas Strike PC NON-character surgical fix v12, El-Roble 2026-12-21.

Gemini v11 scores: Vehicles 8.4 PASS, Props 8.3 PASS, Weapons 7.4 FAIL,
FPS Hands 4.8 FAIL, Overall 7.6.

v12 rules (strict):
  * Output: assets_src/models/elroble-nonchar-v12-2026-12-21/
  * Originals AND the v11 folder are read-only inputs, never overwritten.
  * STRICT FREEZE: all 4 vehicles, all 14 props and the 6 passing weapons
    (SM_Sniper, SM_GrenadeHE, SM_GrenadeFlash, SM_AKM65, SM_Launcher40mm,
    SM_Shotgun12G) are copied byte-for-byte (FBX+GLB) from
    improved-2026-12-21-pc-v11, sha256-verified in report.json. They are
    never re-imported, re-materialled or re-exported.
  * Only 5 weapons are fixed, each starting from its v11 GLB except the
    Beretta, which is rebuilt clean procedural (floating black front-muzzle
    cube + rear silver cylinder deleted by construction):
      - SM_Beretta92FS  clean 9mm pistol L=0.217 H=0.137 W=0.035, slim
        beveled matte-gunmetal slide H=0.028, thin frame below, cylindrical
        barrel extending 0.012 past the slide front, trigger guard+trigger,
        105-degree matte-black polymer grip.
      - SM_M16A2        giant flat grey plate off the front barrel tip
        deleted; sleek triangular A-frame front sight H=0.038 W=0.008 +
        clean open carry handle (posts + top bar, no slab).
      - SM_MP5          giant flat grey plate off the front barrel tip
        deleted; sleek hooded front-sight ring r=0.012 + curved 9mm
        magazine in polymer/gunmetal (kept+recoloured if present in v11,
        built curved only if absent -- never duplicated).
      - SM_M60          boxy scope on the receiver deleted; flat iron-sight
        top rail, olive ammo box + belt and bipod kept if present in v11,
        added only if absent -- never duplicated.
      - SM_Revolver357  oversized boxy block atop the barrel deleted; slim
        tapered top-rib H=0.014 flush on the cylindrical barrel, joined to
        the cylinder frame by a top strap with zero floating gap (rib and
        strap bottoms are embedded into the barrel/frame), walnut grip.
  * SM_FPS_Hands Option B, procedural in-script: ONE continuous mesh per
    side. Forearm (elbow r=0.048) tapers to wrist (r=0.032) and lofts
    seamlessly through the glove cuff into a sculpted flattened palm;
    4 curled fingers + thumb are lofted tubes whose base rings are bridged
    face-to-face into the palm rings, so each hand is a single connected
    island (verified in-script, logged) with zero detached cylinders and
    zero air gap. Bevel (angle-limited) + smooth shading + weighted
    normals. Matte olive sleeves, fingerless charcoal gloves, warm skin
    fingers.
  * Proof: ONLY proof/sheet_weapons_hands_v12.png (5 fixed weapons +
    hands, side profile, per-cell normalised, labelled). No proof renders
    of frozen assets.
  * Keeps the v11 temp_override FBX/GLB export fix.

Run in Blender 4.5 GUI on El-Roble (Scripting workspace > Open > Run Script)
or:  blender --background --python improve_pc_v12.py
WARNING: the script clears the current Blender scene between assets --
run it in a fresh Blender session, not over unsaved work. Files on disk
outside the v12 output folder are never touched.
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
V11 = BASE / "improved-2026-12-21-pc-v11"          # frozen-copy source (read-only)
OUT = BASE / "elroble-nonchar-v12-2026-12-21"      # only folder written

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
# the offending part is deleted, so a plate that stuck past the muzzle does
# not shrink the gun
TARGET_LEN = {"SM_Beretta92FS": 0.217, "SM_M16A2": 1.0, "SM_MP5": 0.68,
              "SM_M60": 1.10, "SM_Revolver357": 0.28}


# ---------------------------------------------------------------- materials
def mat(name, color, metal=0.0, rough=0.55, grit=0.25):
    """Principled PBR + procedural noise grit (same recipe as v11)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if grit > 0:
        tex = nt.nodes.new("ShaderNodeTexCoord")
        tex.location = (-620, 0)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-420, 0)
        noise.inputs["Scale"].default_value = 18.0
        noise.inputs["Detail"].default_value = 4.0
        noise.inputs["Roughness"].default_value = 0.8
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-220, 120)
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (*(c * 0.72 for c in color), 1)
        ramp.color_ramp.elements[1].position = 0.75
        ramp.color_ramp.elements[1].color = (
            *(min(1, c * 1.18 + 0.03) for c in color), 1)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-60, -220)
        bump.inputs["Strength"].default_value = grit
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = (*color, 1)
    return m


def palette():
    # _v12 suffix: never clobber a material imported from a v11 GLB
    return {
        "gunmetal": mat("MI_Gunmetal_v12", (0.025, 0.030, 0.036), 0.78, 0.44, 0.08),
        "polymer":  mat("MI_PolymerBlack_v12", (0.008, 0.010, 0.013), 0.0, 0.62, 0.10),
        "steel":    mat("MI_BarrelSteel_v12", (0.16, 0.17, 0.19), 0.90, 0.32, 0.06),
        "chrome":   mat("MI_SteelChrome_v12", (0.42, 0.44, 0.47), 0.92, 0.28, 0.08),
        "walnut":   mat("MI_WalnutWood_v12", (0.105, 0.032, 0.009), 0.0, 0.58, 0.30),
        "olive":    mat("MI_OliveDrab_v12", (0.050, 0.066, 0.032), 0.10, 0.52, 0.30),
        "dark":     mat("MI_BoreDark_v12", (0.004, 0.004, 0.005), 0.2, 0.7, 0.0),
        "skin":     mat("MI_FPS_Skin_v12", (0.45, 0.26, 0.15), 0.0, 0.58, 0.15),
        "glove":    mat("MI_FPS_GloveCharcoal_v12", (0.014, 0.014, 0.016), 0.0, 0.64, 0.35),
        "sleeve":   mat("MI_FPS_SleeveOlive_v12", (0.045, 0.065, 0.028), 0.0, 0.82, 0.40),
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
        mod = o.modifiers.new("Bevel_v12", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(40)
    wn = o.modifiers.new("WeightedNormal_v12", 'WEIGHTED_NORMAL')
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
        mod = o.modifiers.new("Bevel_v12", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(45)
    wn = o.modifiers.new("WeightedNormal_v12", 'WEIGHTED_NORMAL')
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
    }


# ---------------------------------------------------------------- frozen copy
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_frozen():
    """Byte-for-byte copy of every PASS asset from v11. Never re-exported;
    a missing frozen file is reported, never rebuilt (that would break the
    freeze)."""
    results = []
    for cat, names in FROZEN.items():
        (OUT / cat).mkdir(parents=True, exist_ok=True)
        for name in names:
            entry = {"name": name, "cat": cat, "frozen_copy": True, "files": {}}
            for ext in ("fbx", "glb"):
                src = V11 / cat / f"{name}.{ext}"
                dst = OUT / cat / f"{name}.{ext}"
                if not src.exists():
                    entry["files"][ext] = {"error": f"missing in v11: {src}"}
                    entry["error"] = "frozen source missing (not rebuilt)"
                    continue
                shutil.copy2(src, dst)
                entry["files"][ext] = {
                    "bytes": dst.stat().st_size,
                    "sha256_match": sha256(src) == sha256(dst),
                }
            print("FROZEN", name, entry["files"])
            results.append(entry)
    return results


# ---------------------------------------------------------------- v11 editing
def import_v11_weapon(name):
    """Import the v11 GLB, bake world transforms, drop non-mesh objects."""
    src = V11 / "weapons" / f"{name}.glb"
    if not src.exists():
        raise RuntimeError(f"v11 source missing, refusing to fall back to "
                           f"originals: {src}")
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
        raise RuntimeError(f"{name}: no meshes in v11 GLB")
    return meshes


def describe(o, mn, dims):
    omn, omx = obj_bbox(o)
    c = (omn + omx) / 2
    return {"object": o.name,
            "rel_center": [round(v, 3) for v in rel(c, mn, dims)],
            "rel_dims": [round(float((omx[i] - omn[i]) / dims[i]), 3)
                         if dims[i] > 1e-9 else 0 for i in range(3)],
            "rel_bottom_z": round(rel(omn, mn, dims)[2], 3)}


def delete_objects(meshes, predicate, mn, dims, log, why):
    """Delete whole objects matching predicate(desc, omn, omx). The largest
    object (main body) is never deleted. Returns surviving meshes."""
    if not meshes:
        return meshes
    largest = max(meshes, key=lambda o: (lambda a, b: (b.x - a.x) * (b.y - a.y)
                                         * (b.z - a.z))(*obj_bbox(o)))
    keep = []
    for o in meshes:
        omn, omx = obj_bbox(o)
        if o is not largest and predicate(describe(o, mn, dims), omn, omx):
            log.append({"deleted_object": describe(o, mn, dims), "why": why})
            print("DELETE", why, o.name)
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            keep.append(o)
    return keep


def delete_faces(meshes, predicate, mn, dims, log, why):
    """Fallback when the defect is fused into a larger mesh: delete faces
    whose centroid/normal match predicate(rel_center, normal)."""
    total = 0
    for o in meshes:
        me = o.data
        kill = [p.index for p in me.polygons
                if predicate(rel(p.center, mn, dims), p.normal)]
        if not kill:
            continue
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill],
                         context='FACES_ONLY')
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(me)
        bm.free()
        me.update()
        total += len(kill)
    if total:
        log.append({"deleted_faces": total, "why": why})
        print("DELETE FACES", why, total)
    return [o for o in meshes if len(o.data.polygons) > 0], total


def normalize(meshes, target_len):
    """Uniform-scale to target length (X), centre XY, ground Z. v11 axes:
    X = length, muzzle +X, Z up."""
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


def zone_verts(meshes, mn, dims, x_lo, x_hi, z_lo, z_hi):
    out = []
    for o in meshes:
        for v in o.data.vertices:
            r = rel(v.co, mn, dims)
            if x_lo <= r[0] <= x_hi and z_lo <= r[2] <= z_hi:
                out.append(v.co)
    return out


def median(vals, default):
    if not vals:
        return default
    vals = sorted(vals)
    return vals[len(vals) // 2]


def barrel_axis_z(meshes, mn, dims, x_lo=0.78, x_hi=0.97):
    """Median Z of near-centreline vertices in the front zone."""
    cy = (mn.y + (mn.y + dims.y)) / 2
    zs = [v.co.z for o in meshes for v in o.data.vertices
          if x_lo <= rel(v.co, mn, dims)[0] <= x_hi
          and abs(v.co.y - cy) < 0.35 * dims.y]
    z = median(zs, mn.z + 0.65 * dims.z)
    return max(mn.z + 0.40 * dims.z, min(mn.z + 0.85 * dims.z, z))


def top_z(meshes, mn, dims, x_lo, x_hi, pct=0.92):
    zs = sorted(v.co.z for o in meshes for v in o.data.vertices
                if x_lo <= rel(v.co, mn, dims)[0] <= x_hi)
    if not zs:
        return mn.z + dims.z
    return zs[min(len(zs) - 1, int(pct * len(zs)))]


def plate_predicate(d, omn, omx):
    """Giant flat plate hanging off the front barrel tip: at the muzzle,
    thin in one axis, tall/wide in another, bottom hanging low."""
    cx, cy, cz = d["rel_center"]
    dx, dy, dz = d["rel_dims"]
    thin_y = dy < 0.35 * max(dx, 1e-6) and dy < 0.35 * max(dz, 1e-6)
    thin_z = dz < 0.35 * max(dx, 1e-6) and dz < 0.35 * max(dy, 1e-6)
    return (cx > 0.80 and d["rel_bottom_z"] < 0.40
            and ((thin_y and dz > 0.30) or (thin_z and dy > 0.50)))


def plate_faces(r, n):
    return ((r[0] > 0.88 and r[2] < 0.52 and abs(n.y) > 0.55)
            or (r[0] > 0.96 and r[2] < 0.58 and abs(n.y) > 0.55))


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
    mn, mx = bbox(objs)
    dims = mx - mn
    info = {"source": "procedural rebuild (v11 floating muzzle cube + rear "
                      "silver cylinder deleted by construction)",
            "target_dims_m": [0.217, 0.035, 0.137],
            "dims_before_ground_m": [round(float(d), 4) for d in dims]}
    # centre XY, ground Z (translation only -- designed dims preserved)
    off = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in objs:
        o.data.transform(off)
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
    info = {"source": "Option B procedural loft, one continuous mesh per side",
            "islands_per_hand": islands,
            "elbow_r_m": 0.048, "wrist_r_m": 0.032,
            "note": "1 island/hand = forearm-cuff-palm-fingers-thumb welded, "
                    "zero disconnected cylinders, zero air gap"}
    if any(v != 1 for v in islands.values()):
        info["warning"] = "hand mesh is not a single island -- inspect"
    return objs, info


# ---------------------------------------------------------------- M16A2
def fix_m16():
    name = "SM_M16A2"
    meshes = import_v11_weapon(name)
    P = palette()
    log = []
    mn, mx = bbox(meshes)
    dims = mx - mn
    meshes = delete_objects(meshes, plate_predicate, mn, dims, log,
                            "giant flat plate off front barrel tip")
    if not any("deleted_object" in e for e in log):
        meshes, _ = delete_faces(meshes, plate_faces, mn, dims, log,
                                 "front-tip plate faces (fused mesh fallback)")
    # delete the old slab carry handle so the clean open handle replaces it
    meshes = delete_objects(
        meshes,
        lambda d, a, b: (0.20 < d["rel_center"][0] < 0.70
                         and d["rel_bottom_z"] > 0.80
                         and d["rel_dims"][2] > 0.03),
        mn, dims, log, "old slab carry handle on receiver top")
    mn, mx, dims, scale = normalize(meshes, TARGET_LEN[name])
    added = []
    bz = barrel_axis_z(meshes, mn, dims)
    # triangular A-frame front sight: H=0.038, W=0.008, at the gas block
    sx = mn.x + 0.84 * dims.x
    meshes.append(box("M16_GasBlock", (sx, 0, bz + 0.004), (0.045, 0.020, 0.030),
                      P["gunmetal"], bevel=0.002))
    apex = (sx, 0, bz + 0.038)
    meshes.append(box_between_xz("M16_FrontSightLegF", (sx + 0.026, 0, bz + 0.006),
                                 apex, 0.008, 0.006, P["gunmetal"]))
    meshes.append(box_between_xz("M16_FrontSightLegR", (sx - 0.026, 0, bz + 0.006),
                                 apex, 0.008, 0.006, P["gunmetal"]))
    meshes.append(cyl("M16_FrontSightPost", (sx, 0, bz + 0.022), 0.0022, 0.032,
                      P["gunmetal"], axis='Z', vertices=12))
    added.append("A-frame front sight H=0.038 W=0.008 + gas block")
    # clean carry handle: two posts + top bar with an open channel
    top = top_z(meshes, mn, dims, 0.25, 0.60)
    for i, hx in enumerate((mn.x + 0.34 * dims.x, mn.x + 0.52 * dims.x)):
        meshes.append(box(f"M16_CarryHandlePost_{i}", (hx, 0, top + 0.012),
                          (0.018, 0.022, 0.032), P["gunmetal"], bevel=0.002))
    meshes.append(box("M16_CarryHandleBar",
                      (mn.x + 0.43 * dims.x, 0, top + 0.031),
                      (0.210, 0.024, 0.010), P["gunmetal"], bevel=0.002))
    meshes.append(box("M16_CarryHandleGroove",
                      (mn.x + 0.43 * dims.x, 0, top + 0.0365),
                      (0.190, 0.008, 0.002), P["dark"], bevel=0.0006))
    added.append("open carry handle (posts + bar, channel groove)")
    return meshes, {"deletions": log, "additions": added,
                    "renormalised_scale": round(scale, 4)}


# ---------------------------------------------------------------- MP5
def fix_mp5():
    name = "SM_MP5"
    meshes = import_v11_weapon(name)
    P = palette()
    log = []
    mn, mx = bbox(meshes)
    dims = mx - mn
    meshes = delete_objects(meshes, plate_predicate, mn, dims, log,
                            "giant flat plate off front barrel tip")
    if not any("deleted_object" in e for e in log):
        meshes, _ = delete_faces(meshes, plate_faces, mn, dims, log,
                                 "front-tip plate faces (fused mesh fallback)")
    mn, mx, dims, scale = normalize(meshes, TARGET_LEN[name])
    added = []
    bz = barrel_axis_z(meshes, mn, dims)
    # sleek hooded front sight: ring r=0.012 on a stem, centre post inside
    sx = mn.x + 0.90 * dims.x
    meshes.append(box("MP5_FrontSightStem", (sx, 0, bz + 0.012),
                      (0.010, 0.008, 0.026), P["gunmetal"], bevel=0.0015))
    meshes.append(torus("MP5_FrontSightRing", (sx, 0, bz + 0.030),
                        0.012, 0.0028, P["gunmetal"]))
    meshes.append(cyl("MP5_FrontSightPost", (sx, 0, bz + 0.024), 0.0018, 0.014,
                      P["gunmetal"], axis='Z', vertices=10))
    added.append("hooded front-sight ring r=0.012 + stem + post")
    # curved 9mm magazine: keep + recolour if v11 already has one
    mag_verts = zone_verts(meshes, mn, dims, 0.42, 0.68, 0.0, 0.30)
    if len(mag_verts) > 20:
        for o in meshes:
            omn, omx = obj_bbox(o)
            d = describe(o, mn, dims)
            if (0.42 < d["rel_center"][0] < 0.68
                    and d["rel_center"][2] < 0.35
                    and d["rel_dims"][2] > 0.25):
                o.data.materials.clear()
                o.data.materials.append(P["polymer"])
        added.append(f"existing curved magazine kept ({len(mag_verts)} verts "
                     "in mag zone), recoloured polymer")
    else:
        # build it: stacked segments along a forward-curving arc, bottom
        # segment grounded at mn.z, top segment buried in the receiver
        mx0 = mn.x + 0.52 * dims.x
        for i in range(5):
            t = i / 4
            meshes.append(box(
                f"MP5_Magazine_{i}",
                (mx0 + 0.045 * t * t, 0, mn.z + 0.138 - i * 0.030),
                (0.032, 0.024, 0.036), P["polymer"],
                rot=(0, math.radians(-14 * t), 0), bevel=0.003))
        added.append("curved 9mm magazine built (absent in v11), polymer")
    return meshes, {"deletions": log, "additions": added,
                    "renormalised_scale": round(scale, 4)}


# ---------------------------------------------------------------- M60
def fix_m60():
    name = "SM_M60"
    meshes = import_v11_weapon(name)
    P = palette()
    log = []
    mn, mx = bbox(meshes)
    dims = mx - mn
    # boxy scope (and v11's top carry slab): centred, high, mid-receiver
    meshes = delete_objects(
        meshes,
        lambda d, a, b: (0.20 < d["rel_center"][0] < 0.72
                         and d["rel_bottom_z"] > 0.68
                         and d["rel_dims"][2] > 0.05
                         and abs(d["rel_center"][1] - 0.5) < 0.25),
        mn, dims, log, "boxy scope / top slab on receiver")
    if not any("deleted_object" in e for e in log):
        meshes, _ = delete_faces(
            meshes,
            lambda r, n: 0.22 < r[0] < 0.72 and r[2] > 0.86,
            mn, dims, log, "scope faces (fused mesh fallback)")
    mn, mx, dims, scale = normalize(meshes, TARGET_LEN[name])
    added = []
    # flat iron-sight top rail, flush on the receiver top
    top = top_z(meshes, mn, dims, 0.28, 0.62)
    rail_x = mn.x + 0.45 * dims.x
    meshes.append(box("M60_TopRail", (rail_x, 0, top + 0.002),
                      (0.360, 0.030, 0.008), P["gunmetal"], bevel=0.0015))
    for i in range(9):
        meshes.append(box(f"M60_RailRidge_{i}",
                          (rail_x - 0.160 + i * 0.040, 0, top + 0.007),
                          (0.012, 0.030, 0.004), P["gunmetal"], bevel=0.0008))
    # low iron sights at both ends of the rail (flat, no scope silhouette)
    meshes.append(box("M60_RearSight", (rail_x - 0.170, 0, top + 0.014),
                      (0.008, 0.020, 0.020), P["gunmetal"], bevel=0.001))
    # front post stem runs from the barrel axis up, so it can never float
    # above a shroud/barrel whose top is below the receiver top
    bz60 = barrel_axis_z(meshes, mn, dims)
    fx60 = mn.x + 0.80 * dims.x
    meshes.append(cyl_between("M60_FrontSightPost", (fx60, 0, bz60),
                              (fx60, 0, bz60 + 0.070), 0.0025, P["gunmetal"],
                              vertices=10))
    added.append("flat top rail + ridges + low iron sights")
    # olive ammo box + belt: keep v11's if present, else add on camera side
    ammo_verts = zone_verts(meshes, mn, dims, 0.30, 0.60, 0.05, 0.45)
    side_verts = [v for v in ammo_verts if v.y < mn.y + 0.25 * dims.y]
    if len(side_verts) > 20:
        added.append(f"existing side ammo box/belt kept ({len(side_verts)} "
                     "verts on camera side)")
    else:
        bx = mn.x + 0.44 * dims.x
        meshes.append(box("M60_AmmoBox", (bx, mn.y + 0.010, mn.z + 0.30 * dims.z),
                          (0.170, 0.070, 0.130), P["olive"], bevel=0.006))
        for i in range(6):
            t = i / 5
            meshes.append(box(f"M60_BeltLink_{i}",
                              (bx + 0.010 * i, mn.y + 0.045 + 0.030 * t,
                               mn.z + (0.38 + 0.22 * t) * dims.z),
                              (0.014, 0.045, 0.020), P["chrome"], bevel=0.002))
        added.append("olive ammo box + belt built (absent in v11)")
    # bipod: keep if front-low geometry exists, else add splayed legs
    bipod_verts = zone_verts(meshes, mn, dims, 0.65, 0.95, 0.0, 0.18)
    if len(bipod_verts) > 20:
        added.append(f"existing bipod kept ({len(bipod_verts)} verts front-low)")
    else:
        bz = barrel_axis_z(meshes, mn, dims)
        mount = (mn.x + 0.78 * dims.x, 0, bz - 0.035)
        for s in (-1, 1):
            foot = (mn.x + 0.86 * dims.x, s * 0.110, mn.z + 0.006)
            meshes.append(cyl_between(f"M60_BipodLeg_{s:+d}", mount, foot,
                                      0.007, P["gunmetal"]))
            meshes.append(box(f"M60_BipodFoot_{s:+d}",
                              (foot[0], foot[1], mn.z + 0.004),
                              (0.050, 0.030, 0.008), P["gunmetal"], bevel=0.002))
        added.append("bipod built (absent in v11): splayed legs + feet")
    return meshes, {"deletions": log, "additions": added,
                    "renormalised_scale": round(scale, 4)}


# ---------------------------------------------------------------- Revolver
def fix_revolver():
    name = "SM_Revolver357"
    meshes = import_v11_weapon(name)
    P = palette()
    log = []
    mn, mx = bbox(meshes)
    dims = mx - mn
    # oversized boxy block atop the barrel (incl. v11's chrome top slab);
    # threshold spares the barrel cylinder itself (bottom ~0.63 rel)
    meshes = delete_objects(
        meshes,
        lambda d, a, b: (d["rel_center"][0] > 0.45
                         and d["rel_bottom_z"] > 0.68
                         and d["rel_dims"][2] > 0.08
                         and d["rel_dims"][0] > 0.06
                         and abs(d["rel_center"][1] - 0.5) < 0.25),
        mn, dims, log, "oversized boxy block atop barrel")
    if not any("deleted_object" in e for e in log):
        meshes, _ = delete_faces(
            meshes, lambda r, n: r[0] > 0.48 and r[2] > 0.84,
            mn, dims, log, "top-block faces (fused mesh fallback)")
    mn, mx, dims, scale = normalize(meshes, TARGET_LEN[name])
    added = []
    bz = barrel_axis_z(meshes, mn, dims, x_lo=0.60, x_hi=0.97)
    # cylindrical barrel + cylinder, seated on the estimated axis; these
    # overlap the surviving v11 barrel/frame so the rib has a round barrel
    # to sit flush on even if the block deletion took barrel faces with it
    meshes.append(cyl("Revolver_Barrel", (mn.x + 0.72 * dims.x, 0, bz),
                      0.0115, 0.56 * dims.x, P["chrome"], axis='X', vertices=32))
    meshes.append(cyl("Revolver_Cylinder", (mn.x + 0.40 * dims.x, 0, bz - 0.004),
                      0.020, 0.050, P["chrome"], axis='X', vertices=32))
    meshes.append(cyl("Revolver_MuzzleBore", (mx.x - 0.001, 0, bz), 0.004,
                      0.002, P["dark"], axis='X', vertices=20, bevel=0.0))
    # slim tapered top-rib H=0.014: bottom embedded 0.005 into the barrel
    # top (barrel r=0.0115, rib bottom at axis+0.006) = zero floating gap
    rib_bot = bz + 0.006
    rib_top = rib_bot + 0.014
    x_rear, x_front = mn.x + 0.42 * dims.x, mx.x - 0.004
    w_rear, w_front = 0.0045, 0.0030  # half-widths, tapered
    verts = [(x_rear, -w_rear, rib_bot), (x_rear, w_rear, rib_bot),
             (x_rear, w_rear, rib_top), (x_rear, -w_rear, rib_top),
             (x_front, -w_front, rib_bot), (x_front, w_front, rib_bot),
             (x_front, w_front, rib_top), (x_front, -w_front, rib_top)]
    faces = [(0, 1, 2, 3), (5, 4, 7, 6), (0, 4, 5, 1), (3, 2, 6, 7),
             (0, 3, 7, 4), (1, 5, 6, 2)]
    meshes.append(make_object("Revolver_TopRib", verts, faces, [P["chrome"]],
                              [0] * len(faces), bevel=0.0012))
    # top strap joining rib rear to the cylinder frame, same height/width,
    # overlapping both ends -- continuous metal, no gap
    meshes.append(box("Revolver_TopStrap",
                      (mn.x + 0.36 * dims.x, 0, (rib_bot + rib_top) / 2),
                      (0.16 * dims.x, 0.009, 0.014), P["chrome"], bevel=0.0015))
    # tiny front post integrated on the rib (slim, not a block)
    meshes.append(box("Revolver_FrontPost", (mx.x - 0.012, 0, rib_top + 0.002),
                      (0.003, 0.003, 0.006), P["gunmetal"], bevel=0.0006))
    added.append("tapered top-rib H=0.014 embedded flush on barrel + top "
                 "strap to cylinder frame + slim front post")
    # walnut grip: recolour rear-low objects, add seated side panels
    for o in meshes:
        d = describe(o, mn, dims)
        if d["rel_center"][0] < 0.35 and d["rel_center"][2] < 0.40:
            o.data.materials.clear()
            o.data.materials.append(P["walnut"])
    grip_verts = zone_verts(meshes, mn, dims, 0.0, 0.35, 0.0, 0.38)
    gy = max((abs(v.y) for v in grip_verts), default=dims.y / 2)
    for s in (-1, 1):
        meshes.append(box(f"Revolver_GripPanel_{s:+d}",
                          (mn.x + 0.16 * dims.x, s * (gy - 0.001),
                           mn.z + 0.25 * dims.z),
                          (0.12 * dims.x, 0.006, 0.45 * dims.z), P["walnut"],
                          rot=(0, math.radians(18), 0), bevel=0.002))
    added.append("walnut grip (rear-low recolour + seated side panels)")
    return meshes, {"deletions": log, "additions": added,
                    "renormalised_scale": round(scale, 4)}


# ---------------------------------------------------------------- proof sheet
def proof_sheet():
    """ONLY proof render: 5 fixed weapons + hands, side profile, labelled,
    per-cell normalised (not to relative scale). Imports the exported v12
    GLBs so the sheet shows exactly what shipped."""
    clear_scene()
    scene = bpy.context.scene
    cells = [("SM_Beretta92FS", "Beretta 92FS"), ("SM_M16A2", "M16A2"),
             ("SM_MP5", "MP5"), ("SM_M60", "M60"),
             ("SM_Revolver357", "Revolver .357"), ("SM_FPS_Hands", "FPS Hands")]
    label_mat = mat("ProofLabel_v12", (0.85, 0.87, 0.90), 0.0, 0.5, 0.0)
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
    scene.world = bpy.data.worlds.new("ProofWorld_v12")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.030, 0.035, 0.045, 1)
    bg.inputs[1].default_value = 0.6
    cam = bpy.data.cameras.new("ProofCam_v12")
    cam.type = 'ORTHO'
    cam.ortho_scale = 3.95
    co = bpy.data.objects.new("ProofCam_v12", cam)
    scene.collection.objects.link(co)
    # near-side profile with a slight 3/4 offset so hand depth/curl reads
    co.location = (0.9, -6.0, 0.75)
    co.rotation_euler = ((Vector((0, 0, 0)) - co.location)
                         .to_track_quat('-Z', 'Y')).to_euler()
    scene.camera = co
    for loc, energy in (((3, -4, 4), 3.2), ((-3, -3, 2), 1.4)):
        ld = bpy.data.lights.new("ProofSun_v12", 'SUN')
        ld.energy = energy
        lo = bpy.data.objects.new("ProofSun_v12", ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = ((Vector((0, 0, 0)) - lo.location)
                             .to_track_quat('-Z', 'Y')).to_euler()
    proof_dir = OUT / "proof"
    proof_dir.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(proof_dir / "sheet_weapons_hands_v12.png")
    bpy.ops.render.render(write_still=True)
    return scene.render.filepath


# ---------------------------------------------------------------- main
def main():
    assert OUT != V11 and OUT != BASE, "v12 output must be its own folder"
    OUT.mkdir(parents=True, exist_ok=True)
    report = {"version": "elroble-nonchar-v12-2026-12-21",
              "gemini_v11_scores": {"vehicles": 8.4, "props": 8.3,
                                    "weapons": 7.4, "fps_hands": 4.8,
                                    "overall": 7.6},
              "frozen": [], "fixed": [], "proof": None}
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
        report["proof"] = proof_sheet()
        print("PROOF", report["proof"])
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
