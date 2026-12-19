"""cs_callao greybox blockout — UE 5.5.4 Editor Python.

Run inside Unreal Editor (Python console / Execute Python Script) with this file
dropped at ue5/MAPS/cs_callao/ alongside cs_callao_anchors.json.
Creates Content/Maps/cs_callao.umap with zone volumes, ground/cliff/beach
greybox, 36 PlayerStarts, weapon/vendor/PNP markers, traffic spline actors,
and the AM Garua lighting preset. Safe to re-run: it rebuilds the level fresh.
Does not touch Source/, Config/, PROGRESS.md, or localization files.
"""
import json
import os

import unreal

MAP_PACKAGE = "/Game/Maps/cs_callao"
CUBE = "/Engine/BasicShapes/Cube"
CYLINDER = "/Engine/BasicShapes/Cylinder"
SPHERE = "/Engine/BasicShapes/Sphere"


def load_anchors():
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    for candidate in (os.path.join(here, "cs_callao_anchors.json"),
                      os.path.join(os.getcwd(), "cs_callao_anchors.json")):
        if os.path.exists(candidate):
            with open(candidate, encoding="utf-8") as f:
                return json.load(f)
    raise RuntimeError("cs_callao_anchors.json not found next to this script")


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

    # Ground slabs: coast, peninsula, city, airport apron, ocean.
    spawn_mesh(CUBE, "GREY_OceanPacific", ue_loc([0, -235, -2]), (5.6, 0.6, 0.02))
    spawn_mesh(CUBE, "GREY_CostaneraCoast", ue_loc([0, -160, -1]), (5.0, 1.0, 0.02))
    spawn_mesh(CUBE, "GREY_LaPuntaPeninsula", ue_loc([-180, -60, -1]), (1.8, 2.1, 0.02))
    spawn_mesh(CUBE, "GREY_CityCallao", ue_loc([10, 25, -1]), (2.4, 2.1, 0.02))
    spawn_mesh(CUBE, "GREY_AirportApron", ue_loc([180, 125, -1]), (1.8, 1.7, 0.02))

    # Zone landmark greyboxes (Zone 1 -> 4 build order).
    landmarks = [
        ("Z1_ParqueGaelito", [40, -165, 2], (0.70, 0.35, 0.04)),
        ("Z1_EstatuaPapaLeonXIV_14m", [40, -175, 9], (0.18, 0.18, 0.18)),
        ("Z1_ViaCostanera", [0, -145, 1], (4.6, 0.22, 0.02)),
        ("Z2_PlazaGrau_LaPunta", [-205, -55, 3], (0.55, 0.55, 0.06)),
        ("Z2_IglesiaLaPunta", [-175, -25, 10], (0.35, 0.35, 0.20)),
        ("Z2_Chucuito", [-125, -95, 4], (0.60, 0.45, 0.08)),
        ("Z3_RealFelipe", [-55, 55, 8], (0.95, 0.80, 0.16)),
        ("Z3_CallaoMonumental", [35, 15, 6], (0.65, 0.55, 0.12)),
        ("Z3_MercadoCentralCallao", [75, -25, 6], (0.65, 0.55, 0.12)),
        ("Z4_AntiguoTerminalJorgeChavez", [185, 140, 9], (1.05, 0.45, 0.18)),
        ("Z4_TorreControlAntigua", [135, 165, 16], (0.16, 0.16, 0.32)),
        ("Z4_HangaresFaucett", [235, 95, 7], (0.60, 0.70, 0.14)),
        ("Z4_AvElmerFaucett", [150, 80, 1], (0.24, 2.2, 0.02)),
    ]
    for label, p, s in landmarks:
        spawn_mesh(CUBE, label, ue_loc(p), s, tags=["cs_callao", "greybox"])

    # 36 random FFA spawns as PlayerStarts.
    for s in data["ffa_spawns"]:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.PlayerStart, ue_loc(s["position_m"]),
            unreal.Rotator(0.0, float(s["yaw_deg"]), 0.0))
        actor.set_actor_label(s["id"])
        actor.tags = [unreal.Name("cs_callao"), unreal.Name(s["zone"])]

    # 48 weapon scatter markers (core system swaps in real pickups by weapon_id).
    for w in data["weapon_scatter"]:
        spawn_marker("WPN_" + w["id"] + "_" + w["weapon_id"], w["position_m"],
                     ["cs_callao", "weapon_scatter", w["weapon_id"], w["rarity"]],
                     mesh=SPHERE, size=0.35)

    # 8 fixed street vendors (60 s respawn, 15% armor / 5% gravity loot in core).
    for v in data["street_vendors"]:
        spawn_marker("VENDOR_" + v["type"], v["position_m"],
                     ["cs_callao", "street_vendor", v["type"]], mesh=CYLINDER, size=0.9)

    # 8% local-witness PNP candidate nodes.
    for n in data["pnp_witness_nodes"]:
        spawn_marker(n["id"], n["position_m"],
                     ["cs_callao", "pnp_witness", "chance_0.08"], size=0.5)

    # 4 hijackable traffic splines (waypoint markers + spline component actor).
    for sp in data["traffic_splines"]:
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.Actor, ue_loc(sp["points_m"][0]))
        actor.set_actor_label(sp["id"])
        actor.tags = [unreal.Name("cs_callao"), unreal.Name("traffic_spline"),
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
                         ["cs_callao", "traffic_waypoint"], size=0.4)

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
    unreal.log("cs_callao blockout built: %d spawns, %d weapons, %d vendors, "
               "%d splines -> %s.umap" % (len(data["ffa_spawns"]),
               len(data["weapon_scatter"]), len(data["street_vendors"]),
               len(data["traffic_splines"]), MAP_PACKAGE))


if __name__ == "__main__":
    build()
