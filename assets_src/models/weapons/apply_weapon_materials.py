"""
Cabinas Strike 1.6 — Blender 4.5.10 LTS Batch Weapon Material Applier
Windows PowerShell (one-line run command):
  & "C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe" --background --python "C:\\Users\\andre\\cabinas-strike-publish\\cs_sanmiguel\\assets_src\\models\\weapons\\apply_weapon_materials.py"

Batch-processes the 11 flat-grey .fbx weapons inside:
  C:\\Users\\andre\\cabinas-strike-publish\\cs_sanmiguel\\assets_src\\models\\weapons\\

Features:
- Safely backs up originals into _backup_grey/ (never overwrites an existing backup).
- Resets the Blender scene cleanly per weapon.
- Preserves existing +X forward orientation, grip pivot, and centimeter scale.
- Applies CS:Source-style PBR Principled BSDF materials using ONLY Blender 4.x socket names.
- Prints a clear PASS/FAIL summary per weapon.
"""

import os
import shutil
import sys
import traceback
from pathlib import Path

import bpy


WEAPONS_DIR = Path(
    r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\weapons"
)
BACKUP_DIR = WEAPONS_DIR / "_backup_grey"

WEAPON_FILES = [
    "SM_AKM65.fbx",
    "SM_Beretta92FS.fbx",
    "SM_M16A2.fbx",
    "SM_M60.fbx",
    "SM_MP5.fbx",
    "SM_Revolver357.fbx",
    "SM_Shotgun12G.fbx",
    "SM_Sniper.fbx",
    "SM_Launcher40mm.fbx",
    "SM_GrenadeHE.fbx",
    "SM_GrenadeFlash.fbx",
]

# Weapon material profiles
WOOD_WEAPONS = {"SM_AKM65.fbx", "SM_Shotgun12G.fbx", "SM_Sniper.fbx"}
CHROME_WEAPONS = {"SM_Revolver357.fbx"}
HE_GRENADE_WEAPONS = {"SM_GrenadeHE.fbx"}
FLASH_GRENADE_WEAPONS = {"SM_GrenadeFlash.fbx"}

# Slot/object keyword lists for multi-material weapons
WOOD_KEYWORDS = ("wood", "stock", "handguard", "forend", "forearm", "furniture", "walnut")
POLYMER_KEYWORDS = (
    "polymer",
    "plastic",
    "rubber",
    "grip",
    "handle",
    "cheek",
    "pad",
    "buttpad",
    "mag",
    "magazine",
    "pistolgrip",
)
CHROME_KEYWORDS = ("chrome", "steel", "stainless", "silver", "cylinder", "barrel")
BAND_KEYWORDS = ("band", "blue", "stripe", "ring", "label", "collar")
OLIVE_KEYWORDS = ("olive", "od", "body", "shell", "grenade", "hull", "canister")


def set_bsdf_input(bsdf, name, value):
    """Safely assign a Blender 4.x Principled BSDF socket value."""
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value
    else:
        raise KeyError(f"Principled BSDF socket not found in Blender 4.5: '{name}'")


def create_pbr_material(
    mat_name,
    base_color,
    metallic=0.0,
    roughness=0.5,
    specular_ior_level=0.5,
    coat_weight=0.0,
    coat_roughness=0.25,
    anisotropic=0.0,
):
    """Create a clean Blender 4.5.10 LTS Principled BSDF PBR material."""
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out_node = nodes.new(type="ShaderNodeOutputMaterial")
    out_node.location = (320, 0)

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)

    set_bsdf_input(bsdf, "Base Color", base_color)
    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "Specular IOR Level", specular_ior_level)
    set_bsdf_input(bsdf, "Coat Weight", coat_weight)
    set_bsdf_input(bsdf, "Coat Roughness", coat_roughness)
    set_bsdf_input(bsdf, "Anisotropic", anisotropic)

    links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    # Viewport display color matches base color for quick visual sanity checks
    mat.diffuse_color = base_color
    mat.metallic = metallic
    mat.roughness = roughness
    return mat


def build_material_library():
    """Build the CS:Source-style PBR material palette for all 11 weapons."""
    return {
        "gunmetal": create_pbr_material(
            "MI_Weapon_Gunmetal",
            base_color=(0.14, 0.145, 0.155, 1.0),
            metallic=0.88,
            roughness=0.32,
            specular_ior_level=0.55,
            coat_weight=0.0,
            coat_roughness=0.3,
            anisotropic=0.25,
        ),
        "polymer": create_pbr_material(
            "MI_Weapon_Polymer",
            base_color=(0.045, 0.045, 0.048, 1.0),
            metallic=0.04,
            roughness=0.58,
            specular_ior_level=0.45,
            coat_weight=0.0,
            coat_roughness=0.5,
        ),
        "walnut": create_pbr_material(
            "MI_Weapon_Walnut",
            base_color=(0.24, 0.115, 0.048, 1.0),
            metallic=0.0,
            roughness=0.38,
            specular_ior_level=0.50,
            coat_weight=0.35,
            coat_roughness=0.22,
        ),
        "steel_chrome": create_pbr_material(
            "MI_Weapon_SteelChrome",
            base_color=(0.72, 0.74, 0.77, 1.0),
            metallic=0.96,
            roughness=0.20,
            specular_ior_level=0.60,
            coat_weight=0.0,
            coat_roughness=0.2,
            anisotropic=0.35,
        ),
        "olive_drab": create_pbr_material(
            "MI_Weapon_OliveDrab",
            base_color=(0.18, 0.22, 0.12, 1.0),
            metallic=0.22,
            roughness=0.48,
            specular_ior_level=0.50,
            coat_weight=0.10,
            coat_roughness=0.40,
        ),
        "aluminum": create_pbr_material(
            "MI_Weapon_Aluminum",
            base_color=(0.62, 0.64, 0.67, 1.0),
            metallic=0.85,
            roughness=0.36,
            specular_ior_level=0.55,
            coat_weight=0.0,
            coat_roughness=0.35,
        ),
        "flash_blue": create_pbr_material(
            "MI_Weapon_FlashBlue",
            base_color=(0.08, 0.30, 0.72, 1.0),
            metallic=0.18,
            roughness=0.38,
            specular_ior_level=0.50,
            coat_weight=0.25,
            coat_roughness=0.25,
        ),
    }


def reset_scene():
    """Reset the Blender scene completely cleanly without loading user startup."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01  # Centimeters (UE5 convention)


def ensure_backup(src_path):
    """Copy original flat-grey FBX to _backup_grey/ if not already backed up."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_path = BACKUP_DIR / src_path.name
    if not backup_path.exists():
        shutil.copy2(src_path, backup_path)
        return f"backed up -> {backup_path.name}"
    return "backup exists (kept original)"


def choose_material_for_slot(weapon_name, obj_name, slot_name, mats):
    """Pick the best PBR material for a named mesh/material slot."""
    token = f"{obj_name} {slot_name}".lower()

    if weapon_name in FLASH_GRENADE_WEAPONS:
        if any(k in token for k in BAND_KEYWORDS):
            return mats["flash_blue"]
        if any(k in token for k in POLYMER_KEYWORDS):
            return mats["polymer"]
        return mats["aluminum"]

    if weapon_name in HE_GRENADE_WEAPONS:
        if any(k in token for k in ("pin", "spoon", "lever", "fuse", "ring")):
            return mats["gunmetal"]
        if any(k in token for k in OLIVE_KEYWORDS):
            return mats["olive_drab"]
        return mats["olive_drab"]

    if weapon_name in CHROME_WEAPONS:
        if any(k in token for k in POLYMER_KEYWORDS):
            return mats["polymer"]
        if any(k in token for k in WOOD_KEYWORDS):
            return mats["walnut"]
        return mats["steel_chrome"]

    if weapon_name in WOOD_WEAPONS:
        if any(k in token for k in WOOD_KEYWORDS):
            return mats["walnut"]
        if any(k in token for k in POLYMER_KEYWORDS):
            return mats["polymer"]
        return mats["gunmetal"]

    # Default firearm palette: dark gunmetal + matte black polymer accents
    if any(k in token for k in POLYMER_KEYWORDS):
        return mats["polymer"]
    return mats["gunmetal"]


def apply_single_mesh_wood_heuristic(obj, mats):
    """
    If a wood-stocked weapon (AKM65 / Shotgun12G / Sniper) was exported as a
    single merged grey mesh with 1 material slot, assign Walnut to rear stock
    and lower handguard faces along local +X forward, Polymer to grip zone,
    and Gunmetal to receiver/barrel.
    """
    mesh = obj.data
    if not mesh.polygons:
        return

    xs = [v.co.x for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    min_x, max_x = min(xs), max(xs)
    min_z, max_z = min(zs), max(zs)
    length_x = max(max_x - min_x, 1e-5)
    height_z = max(max_z - min_z, 1e-5)

    mesh.materials.clear()
    mesh.materials.append(mats["gunmetal"])  # index 0
    mesh.materials.append(mats["walnut"])    # index 1
    mesh.materials.append(mats["polymer"])   # index 2

    for poly in mesh.polygons:
        cx = poly.center.x
        cz = poly.center.z
        nx = (cx - min_x) / length_x
        nz = (cz - min_z) / height_z

        # Rear stock region
        if nx < 0.28:
            poly.material_index = 1
        # Lower handguard / forend region
        elif 0.48 <= nx <= 0.72 and nz < 0.56:
            poly.material_index = 1
        # Pistol grip area slightly ahead of stock
        elif 0.28 <= nx <= 0.40 and nz < 0.38:
            poly.material_index = 2
        else:
            poly.material_index = 0


def apply_single_mesh_flash_heuristic(obj, mats):
    """
    If SM_GrenadeFlash is a single merged grey mesh with 1 material slot,
    paint a clean blue ID band around the middle third in local Z.
    """
    mesh = obj.data
    if not mesh.polygons:
        return

    zs = [v.co.z for v in mesh.vertices]
    min_z, max_z = min(zs), max(zs)
    height_z = max(max_z - min_z, 1e-5)

    mesh.materials.clear()
    mesh.materials.append(mats["aluminum"])    # index 0
    mesh.materials.append(mats["flash_blue"])  # index 1

    for poly in mesh.polygons:
        nz = (poly.center.z - min_z) / height_z
        if 0.42 <= nz <= 0.58:
            poly.material_index = 1
        else:
            poly.material_index = 0


def assign_materials(weapon_name, mesh_objects, mats):
    """Replace flat grey materials across all mesh objects of one weapon."""
    is_single_merged_mesh = len(mesh_objects) == 1 and len(mesh_objects[0].material_slots) <= 1

    if is_single_merged_mesh and weapon_name in WOOD_WEAPONS:
        apply_single_mesh_wood_heuristic(mesh_objects[0], mats)
        return "multi-zone heuristic (gunmetal + walnut + polymer)"

    if is_single_merged_mesh and weapon_name in FLASH_GRENADE_WEAPONS:
        apply_single_mesh_flash_heuristic(mesh_objects[0], mats)
        return "multi-zone heuristic (aluminum + blue band)"

    assigned = set()
    for obj in mesh_objects:
        if len(obj.material_slots) == 0:
            chosen = choose_material_for_slot(weapon_name, obj.name, "", mats)
            obj.data.materials.append(chosen)
            assigned.add(chosen.name)
        else:
            for slot in obj.material_slots:
                old_name = slot.material.name if slot.material else ""
                chosen = choose_material_for_slot(weapon_name, obj.name, old_name, mats)
                slot.material = chosen
                assigned.add(chosen.name)

    return ", ".join(sorted(assigned))


def process_weapon(weapon_name):
    """Import, re-material, and re-export one weapon FBX while preserving transform/scale."""
    fbx_path = WEAPONS_DIR / weapon_name
    if not fbx_path.exists():
        return False, f"File not found: {fbx_path}"

    backup_note = ensure_backup(fbx_path)
    reset_scene()
    mats = build_material_library()

    # Exact identity round-trip for axes/scale/pivot (+X forward, centimeter scale preserved)
    bpy.ops.import_scene.fbx(
        filepath=str(fbx_path),
        use_custom_normals=True,
        ignore_leaf_bones=False,
        automatic_bone_orientation=False,
        axis_forward="-Z",
        axis_up="Y",
        global_scale=1.0,
        use_prepost_rot=True,
        bake_space_transform=False,
    )

    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not mesh_objects:
        return False, "No mesh objects found after FBX import"

    # Keep all original pivots, locations, rotations, and scales untouched
    mat_summary = assign_materials(weapon_name, mesh_objects, mats)

    # Export only imported scene objects with matching axes and unscaled centimeters
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        obj.select_set(True)

    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        object_types={"MESH", "ARMATURE", "EMPTY"},
        apply_unit_scale=False,
        apply_scale_options="FBX_SCALE_NONE",
        global_scale=1.0,
        axis_forward="-Z",
        axis_up="Y",
        use_space_transform=True,
        bake_space_transform=False,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=False,
        add_leaf_bones=False,
        embed_textures=False,
        path_mode="AUTO",
    )

    return True, f"{len(mesh_objects)} mesh(es) | {mat_summary} | {backup_note}"


def main():
    print("=" * 72)
    print("Cabinas Strike 1.6 — Weapon PBR Material Batch Processor (Blender 4.5)")
    print(f"Target dir: {WEAPONS_DIR}")
    print("=" * 72)

    if not WEAPONS_DIR.exists():
        print(f"[FAIL] Weapons directory does not exist: {WEAPONS_DIR}")
        sys.exit(1)

    results = []
    for weapon_name in WEAPON_FILES:
        try:
            ok, detail = process_weapon(weapon_name)
        except Exception as exc:
            ok = False
            detail = f"{exc.__class__.__name__}: {exc}"
            traceback.print_exc()

        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {weapon_name:<20} — {detail}")
        results.append((weapon_name, ok, detail))

    passed = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - passed

    print("-" * 72)
    print(f"Summary: {passed}/{len(results)} PASS, {failed} FAIL")
    print("=" * 72)

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
