"""cs_sanisidro greybox blockout — UE 5.5.4 Editor Python.

Run inside Unreal Editor (Python console / Execute Python Script) with this file
dropped at ue5/MAPS/cs_sanisidro/ alongside cs_sanisidro_anchors.json.
Creates Content/Maps/cs_sanisidro.umap with zone volumes, ground/cliff/beach
greybox, 36 PlayerStarts, weapon/vendor/PNP markers, traffic spline actors,
and the AM Garua lighting preset. Safe to re-run: it rebuilds the level fresh.
Does not touch Source/, Config/, PROGRESS.md, or localization files.
"""
import json
import os

import unreal

MAP_PACKAGE = "/Game/Maps/cs_sanisidro"
CUBE = "/Engine/BasicShapes/Cube"
CYLINDER = "/Engine/BasicShapes/Cylinder"
SPHERE = "/Engine/BasicShapes/Sphere"


def load_anchors():
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    for candidate in (os.path.join(here, "cs_sanisidro_anchors.json"),
                      os.path.join(os.getcwd(), "cs_sanisidro_anchors.json")):
        if os.path.exists(candidate):
            with open(candidate, encoding="utf-8") as f:
                return json.load(f)
    raise RuntimeError("cs_sanisidro_anchors.json not found next to this script")


def ue_loc(p_m):
    """anchors: x=east, y=north, z=up (meters) -> UE X=north, Y=east, Z=up (cm)."""
    return unreal.Vector(p_m[1] * 100.0, p_m[0] * 100.0, p_m[2] * 100.0)


def spawn_mesh(mesh_path, label, loc, scale, yaw=0.0, tags=None):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_object(
        unreal.load_asset(mesh_path), loc, unreal.Rotator(0.0, yaw, 0.0))
    actor.set_actor_label(label)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    if tags:
        actor.tags = [unreal.Name(t) for t in tags]
    return actor


def spawn_marker(label, p_m, tags, mesh=CUBE, size=0.6):
    return spawn_mesh(mesh, label, ue_loc(p_m), (size, size, size), tags=tags)


def build():
    data = load_anchors()
    # Fresh level (overwrites previous greybox of this map only).
    unreal.EditorLevelLibrary.new_level(MAP_PACKAGE)

    # Ground slabs: city plateau, Via Expresa trench, cliff, beach, ocean.
    spawn_mesh(CUBE, "GREY_CityPlateau", ue_loc([0, 0, -1]), (4.6, 4.0, 0.02))
    spawn_mesh(CUBE, "GREY_ViaExpresa_Trench", ue_loc([150, -95, -6]), (0.35, 2.4, 0.08))
    spawn_mesh(CUBE, "GREY_Cliff_Malecon", ue_loc([-140, -10, -8]), (0.45, 3.6, 0.16))
    spawn_mesh(CUBE, "GREY_Beach_CostaVerde", ue_loc([-190, -40, -16]), (0.65, 3.0, 0.02))
    spawn_mesh(CUBE, "GREY_OceanBoundary", ue_loc([-225, -40, -15]), (0.1, 4.0, 0.05))
    # Parque Kennedy is Miraflores: compressed south-edge connector only.
    spawn_mesh(CUBE, "GREY_Kennedy_Miraflores_Connector", ue_loc([-60, -190, -1]), (1.1, 0.35, 0.02))

    # Zone landmark greyboxes (Zone 1 -> 4 build order).
    landmarks = [
        ("Z1_BosqueElOlivar_Canopy", [-40, 105, 8], (1.2, 1.4, 0.10)),
        ("Z1_CountryClubLimaHotel", [-85, 150, 10], (0.55, 0.35, 0.20)),
        ("Z1_HotelLosDelfines", [5, 145, 12], (0.40, 0.30, 0.24)),
        ("Z1_Municipalidad", [-15, 55, 7], (0.45, 0.25, 0.14)),
        ("Z2_MiguelDasso_Bars", [105, 85, 5], (0.70, 0.18, 0.10)),
        ("Z2_Conquistadores_Bars", [85, 35, 5], (0.18, 0.80, 0.10)),
        ("Z2_WestinLimaHotel", [170, 120, 18], (0.45, 0.45, 0.36)),
        ("Z2_SwissotelLima", [150, 55, 15], (0.40, 0.40, 0.30)),
        ("Z2_CentroEmpresarial_Towers", [195, 150, 20], (0.50, 0.50, 0.40)),
        ("Z3_AvJavierPrado", [60, -55, 0], (3.4, 0.22, 0.01)),
        ("Z3_PaseoRepublica_ViaExpresa", [165, -95, -3], (0.30, 2.2, 0.02)),
        ("Z3_LimaGolfClub_Edge", [-35, -135, 1], (1.0, 0.70, 0.02)),
        ("Z3_ComisariaPNP_SanIsidro", [120, -25, 5], (0.28, 0.28, 0.10)),
        ("Z4_MaleconPaulHarris", [-125, 20, 2], (0.14, 3.2, 0.02)),
        ("Z4_Bajada_CostaVerde", [-160, -60, -8], (0.30, 0.25, 0.12)),
        ("Z4_ParqueKennedy_Miraflores", [-60, -190, 3], (0.80, 0.28, 0.06)),
    ]
    for label, p, scale in landmarks:
        spawn_mesh(CUBE, label, ue_loc(p), scale, tags=["cs_sanisidro", "greybox"])

    # 36 random FFA spawns as PlayerStarts.
    for s in data["ffa_spawns"]:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.PlayerStart, ue_loc(s["position_m"]),
            unreal.Rotator(0.0, float(s["yaw_deg"]), 0.0))
        actor.set_actor_label(s["id"])
        actor.tags = [unreal.Name("cs_sanisidro"), unreal.Name(s["zone"])]

    # 48 weapon scatter markers (core system swaps in real pickups by weapon_id).
    for w in data["weapon_scatter"]:
        spawn_marker("WPN_" + w["id"] + "_" + w["weapon_id"], w["position_m"],
                     ["cs_sanisidro", "weapon_scatter", w["weapon_id"], w["rarity"]],
                     mesh=SPHERE, size=0.35)

    # 8 fixed street vendors (60 s respawn, 15% armor / 5% gravity loot in core).
    for v in data["street_vendors"]:
        spawn_marker("VENDOR_" + v["type"], v["position_m"],
                     ["cs_sanisidro", "street_vendor", v["type"]], mesh=CYLINDER, size=0.9)

    # 8% local-witness PNP candidate nodes.
    for n in data["pnp_witness_nodes"]:
        spawn_marker(n["id"], n["position_m"],
                     ["cs_sanisidro", "pnp_witness", "chance_0.08"], size=0.5)

    # 4 hijackable traffic splines (waypoint markers + spline component actor).
    for sp in data["traffic_splines"]:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.Actor, ue_loc(sp["points_m"][0]))
        actor.set_actor_label(sp["id"])
        actor.tags = [unreal.Name("cs_sanisidro"), unreal.Name("traffic_spline"),
                      unreal.Name("hijackable")]
        spline = actor.add_component_by_class(unreal.SplineComponent, False,
                                              unreal.Transform(), False)
        if spline:
            spline.clear_spline_points()
            for p in sp["points_m"]:
                spline.add_spline_point(ue_loc(p), unreal.SplineCoordinateSpace.WORLD)
            spline.set_closed_loop(True)
        for i, p in enumerate(sp["points_m"]):
            spawn_marker("%s_wp%02d" % (sp["id"], i), p,
                         ["cs_sanisidro", "traffic_waypoint"], size=0.4)

    # Default lighting preset: AM Garua Overcast (others in anchors JSON).
    preset = data["lighting_presets"][0]
    sun = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.DirectionalLight, unreal.Vector(0, 0, 50000),
        unreal.Rotator(-55.0, 35.0, 0.0))
    sun.set_actor_label("Lighting_" + preset["id"])
    sky = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SkyLight, unreal.Vector(0, 0, 30000))
    sky.set_actor_label("SkyLight_Garua")
    fog = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    fog.set_actor_label("Fog_Garua")
    fog.component.set_editor_property("fog_density", float(preset["fog_density"]))

    unreal.EditorLevelLibrary.save_current_level()
    unreal.log("cs_sanisidro blockout built: %d spawns, %d weapons, %d vendors, "
               "%d splines -> %s.umap" % (len(data["ffa_spawns"]),
               len(data["weapon_scatter"]), len(data["street_vendors"]),
               len(data["traffic_splines"]), MAP_PACKAGE))


if __name__ == "__main__":
    build()
