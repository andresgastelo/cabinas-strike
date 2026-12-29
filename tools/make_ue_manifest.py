"""Numbers the Unreal build is checked against -> data/ue_manifest.json. Run after every export: python tools/make_ue_manifest.py
Source metres: x east, y north, z up. Expected Unreal centimetres: (100x, -100y, 100z). That mapping is UNVERIFIED until task U3 measures it."""
import json, math, struct, pathlib, collections
R = pathlib.Path(__file__).resolve().parents[1]; L = json.loads((R/"data/layout.json").read_text(encoding="utf-8")); W = json.loads((R/"data/walk.json").read_text())["frames"]
ue = lambda p: [round(100*p[0], 1), round(-100*p[1], 1), round(100*(p[2] if len(p) > 2 else 0), 1)]
yaw = lambda a, b: round(math.degrees(math.atan2(-(b[1]-a[1]), b[0]-a[0])), 2)
pitch = lambda a, b: round(math.degrees(math.atan2(b[2]-a[2], math.dist(a[:2], b[:2]))), 2)
REF = dict(overview=["aerial_plans/", "falabella/01", "falabella/02"], la_marina=["exterior/01", "exterior/02", "falabella/04"], forecourt=["forecourt_entrance/03", "forecourt_entrance/13", "vertical_circulation/01"], ripley_stair=["forecourt_entrance/04", "forecourt_entrance/05", "forecourt_entrance/10"],
    escalators=["vertical_circulation/05", "vertical_circulation/09", "courtyard_interior/17"], boulevard=["cineplanet_boulevard/01", "cineplanet_boulevard/03", "exterior/09"], courtyard=["courtyard_interior/02", "courtyard_interior/04", "courtyard_centre/04"], restaurant_deck=["food_restaurants/01", "food_restaurants/03"],
    gallery=["courtyard_interior/03", "courtyard_interior/05", "vertical_circulation/08"], shopping_center=["shopping_center_san_miguel/01", "shopping_center_san_miguel/02", "shopping_center_san_miguel/03"], gap=["shopping_center_san_miguel/05", "shopping_center_san_miguel/08", "boulevard_and_gap/01"],
    amphitheatre=["cineplanet_boulevard/09", "cineplanet_boulevard/10", "exterior/06"], coney=["parking_neighbours/01", "parking_neighbours/04", "video_walkthroughs/11"])
def files(q):
    d, _, n = q.partition("/"); f = sorted(x["file"] for x in json.loads((R/"references"/d/"index.json").read_text(encoding="utf-8")) if x.get("file", "").startswith(n)); assert f, q; return [f"references/{d}/{x}" for x in f]
cams = [dict(name="CAM_"+n, source_m=v["eye"], look_at_m=v["at"], ue_cm=ue(v["eye"]), ue_yaw=yaw(v["eye"], v["at"]), ue_pitch=pitch(v["eye"], v["at"]), lens_mm=30 if n in ("overview", "la_marina") else 24, sensor_mm=36, blender_still=f"renders/v3_day_{n}.png", photos=sum((files(q) for q in REF[n]), [])) for n, v in L["views"].items()]
way = [W[0][:2]]
for x, y, *_ in W:
    if math.dist((x, y), way[-1]) >= 5: way.append([x, y])
# landmarks: read back from the GLB itself, compared with the layout, so a wrong axis or scale shows up as a number
f = open(R/"export/PlazaSanMiguel.glb", "rb"); f.read(12); n, _ = struct.unpack("<I4s", f.read(8)); g = json.loads(f.read(n)); par = {c: i for i, q in enumerate(g["nodes"]) for c in q.get("children", [])}
box = lambda q: (lambda ps: ([min(p["min"][i] for p in ps) for i in range(3)], [max(p["max"][i] for p in ps) for i in range(3)]))([g["accessors"][p["attributes"]["POSITION"]] for p in g["meshes"][q["mesh"]]["primitives"]])
lab = collections.defaultdict(list); [lab[l["t"]].append(l) for l in L["labels"]]; marks = []; lo, hi = [9e9]*3, [-9e9]*3
for i, q in enumerate(g["nodes"]):
    if "mesh" not in q or i in par or any(k in q for k in ("matrix", "rotation", "scale")): continue
    a, b = box(q); t = q.get("translation", [0, 0, 0]); a = [a[k]+t[k] for k in range(3)]; b = [b[k]+t[k] for k in range(3)]; lo = [min(u) for u in zip(lo, a)]; hi = [max(u) for u in zip(hi, b)]
    nm = q["name"]
    if nm.startswith("LOGO_") and len(lab.get(nm[5:], [])) == 1: c = [(a[k]+b[k])/2 for k in range(3)]; s = [c[0], -c[2], c[1]]; marks.append((math.dist(s, lab[nm[5:]][0]["p"]), nm, [round(v, 3) for v in s]))
marks.sort(); err = max(m[0] for m in marks); pick = [m for m in marks if any(m[1] == "LOGO_"+k for k in ("RIPLEY", "FALABELLA", "cineplanet PRIME", "WONG", "Coney Park", "KFC"))] or marks[:6]
pick += [m for m in marks if m not in pick][::max(1, len(marks)//8)]
inst = collections.Counter(p["k"] for p in L["props"])
out = dict(note=__doc__, status="UNVERIFIED in Unreal", player=dict(capsule_radius_cm=34, capsule_half_height_cm=88, eye_height_cm=170, walk_cm_s=150, run_cm_s=400, max_step_cm=45, floor_angle_deg=45),
    player_start=dict(source_m=L["start"]["p"], ue_cm=ue(L["start"]["p"]+[1.0]), ue_yaw=yaw(L["start"]["p"], L["start"]["look"])), goals={k: dict(source_m=v, ue_cm=ue(v)) for k, v in L["goals"].items()}, walk_route=dict(length_m=round(sum(math.dist(a[:2], b[:2]) for a, b in zip(W, W[1:]))), source_m=way, ue_cm=[ue(p) for p in way]),
    escalators=[dict(foot_m=e["p"], foot_ue_cm=ue(e["p"]+[e.get("z", 0)]), direction=e["d"], ue_yaw=yaw((0, 0), e["d"]), run_m=e["run"], rise_m=e["rise"], width_m=e["w"], evidence="photos; position and size ESTIMATED") for e in L["escalators"]],
    lamps=[dict(kind=p["k"], ue_cm=ue(p["p"])) for p in L["props"] if p["k"] in ("lamp", "post")], props_in_source=dict(inst), cameras=cams, landmarks=[dict(node=m[1], source_m=m[2], ue_cm=ue(m[2])) for m in pick],
    glb=dict(file="export/PlazaSanMiguel.glb", nodes=len(g["nodes"]), meshes=len(g["meshes"]), materials=len(g["materials"]), images=len(g["images"]), static_part_bounds_m=dict(min=[round(lo[0], 2), round(-hi[2], 2), round(lo[1], 2)], max=[round(hi[0], 2), round(-lo[2], 2), round(hi[1], 2)])),
    names=dict(PSM_="building part: PSM_<material>_<part>_<50 m tile x>_<tile y>", ESC_="escalator parts", LOGO_="transparent logo picture", PLATE_="sign backing", SIGN_="solid letters", I_="placed prop (tree, palm, lamp, car, pot, table)"), no_collision=["LOGO_", "PLATE_", "SIGN_", "leaf", "letters", "lampglow", "shoplight", "passglow"], translucent=["PSM_glass", "PSM_clearglass", "PSM_rail"])
(R/"data/ue_manifest.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print("PASS" if err < .6 and marks else "FAIL", f"{len(marks)} logos in the GLB sit where the layout puts them, worst {err*100:.0f} cm"); print(len(cams), "cameras,", len(way), "waypoints,", len(out["escalators"]), "escalators,", len(out["lamps"]), "lamps; bounds", out["glb"]["static_part_bounds_m"]); print([m[1] for m in pick])
