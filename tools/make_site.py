"""osm_raw.json -> site.json. Metres, EPSG:32718, origin at the SW corner of the mall outline's bounding box.
(c) OpenStreetMap contributors, ODbL."""
import json, pathlib
from pyproj import Transformer
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import polygonize, unary_union
ROOT = pathlib.Path(__file__).resolve().parents[1]
MALL_REL, SITE_WAY = 6932724, 201423241
MIN_AREA, RADIUS = 50, 50
SHOPPING_CENTER = 225365961  # Shopping Center San Miguel, 88 m north; included at the user's request
raw = json.loads((ROOT/"data/osm_raw.json").read_text(encoding="utf-8"))
T = Transformer.from_crs(4326, 32718, always_xy=True)
xy = lambda g: [T.transform(q["lon"], q["lat"]) for q in g]
E = raw["elements"]
rel = next(e for e in E if e["type"] == "relation" and e["id"] == MALL_REL)
def rings(role):
    ls = [LineString(xy(m["geometry"])) for m in rel["members"] if m["role"] == role and m.get("geometry")]
    return sorted(polygonize(unary_union(ls)), key=lambda p: -p.area)
outer, inner = rings("outer"), rings("inner")
shell = Polygon(outer[0].exterior.coords)
holes = unary_union(inner)
# outer rings nested inside a courtyard are free-standing buildings
islands = [p for p in outer[1:] if p.intersection(holes).area > 0.9*p.area]
nested_solid = [p for p in outer[1:] if p not in islands]
print("islands in courtyard", [round(p.area) for p in islands], "| outer rings already inside solid mall", [round(p.area) for p in nested_solid])
mall = Polygon(shell.exterior.coords, [i.exterior.coords for i in inner])
assert abs(mall.bounds[2]-mall.bounds[0]-387) < 5 and abs(mall.bounds[3]-mall.bounds[1]-173) < 5
ox, oy = mall.bounds[:2]
R = lambda c: [[round(x-ox, 2), round(y-oy, 2)] for x, y in c]
def rect(p):
    c = list(p.minimum_rotated_rectangle.exterior.coords)
    return sorted((round(Point(c[i]).distance(Point(c[i+1])), 1) for i in range(2)), reverse=True)
KEEP = ("name", "building", "shop", "amenity", "height", "building:levels", "brand", "level")
def num(t, k):
    try: return float(t[k].split()[0])
    except (KeyError, ValueError): return None
sc = Polygon(xy(next(e for e in E if e["type"] == "way" and e["id"] == SHOPPING_CENTER)["geometry"]))
area = unary_union([mall, sc])  # everything within RADIUS of either centre is kept
blds, pois, roads = [], [], []
for e in E:
    t = e.get("tags", {})
    if e["type"] == "way" and "building" in t and len(e.get("geometry", [])) > 3:
        p = Polygon(xy(e["geometry"])).buffer(0)
        if p.geom_type == "Polygon" and p.area > MIN_AREA and p.distance(area) <= RADIUS:
            blds.append({"osm": f"way/{e['id']}", "name": t.get("name"), "outline": R(p.exterior.coords), "area_m2": round(p.area),
                "height_m": num(t, "height"), "levels": num(t, "building:levels"),
                "overlaps_mall_m2": round(p.intersection(mall).area), "in_courtyard_m2": round(sum(p.intersection(i).area for i in inner)),
                "tags": {k: t[k] for k in KEEP if k in t}})
    if "highway" in t and e.get("geometry"):
        l = LineString(xy(e["geometry"]))
        if l.distance(area) <= 60: roads.append({"osm": f"way/{e['id']}", "name": t.get("name"), "kind": t["highway"], "line": R(l.coords)})
    if "shop" in t or t.get("amenity") in ("cinema", "restaurant", "fast_food", "cafe", "bank", "pharmacy"):
        if e["type"] == "node": c = Point(T.transform(e["lon"], e["lat"]))
        elif e.get("geometry"): c = LineString(xy(e["geometry"])).centroid
        else: continue
        if t.get("name") and c.distance(area) <= RADIUS:
            pois.append({"osm": f"{e['type']}/{e['id']}", "name": t["name"], "xy": R(c.coords)[0], "in_outline": mall.contains(c), "in_shopping_center": sc.contains(c), "tags": {k: t[k] for k in KEEP if k in t}})
site = next(e for e in E if e["type"] == "way" and e["id"] == SITE_WAY)
out = {"credit": "(c) OpenStreetMap contributors, ODbL", "source": raw["_source_url"], "data_timestamp": raw["osm3s"]["timestamp_osm_base"],
  "status": "REAL (from OpenStreetMap)", "crs": "EPSG:32718", "origin_utm": [ox, oy], "axes": "x=east, y=north, metres",
  "mall": {"osm": f"relation/{MALL_REL}", "size_east_north_m": [round(mall.bounds[2]-ox, 1), round(mall.bounds[3]-oy, 1)], "rect_m": rect(mall), "area_m2": round(mall.area), "outer": R(mall.exterior.coords),
           "courtyards": [{"outline": R(i.exterior.coords), "area_m2": round(i.area), "rect_m": rect(i)} for i in inner],
           "islands": [R(p.exterior.coords) for p in islands], "inner_parts": [R(p.exterior.coords) for p in nested_solid]},
  "site_boundary": {"osm": f"way/{SITE_WAY}", "outline": R(xy(site["geometry"]))}, "shopping_center": {"osm": f"way/{SHOPPING_CENTER}", "name": "Shopping Center San Miguel", "outline": R(sc.exterior.coords), "area_m2": round(sc.area), "distance_to_mall_m": round(sc.distance(mall))}, "buildings": blds, "pois": pois, "roads": roads}
(ROOT/"data/site.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
if __name__ == "__main__":
    print("mall", out["mall"]["rect_m"], out["mall"]["area_m2"], "pts", len(out["mall"]["outer"]), "courtyards", [(c["area_m2"], c["rect_m"]) for c in out["mall"]["courtyards"]])
    print(len(blds), "buildings", len(pois), "pois", len(roads), "roads")
    for b in sorted(blds, key=lambda b: -b["area_m2"])[:16]: print(b["osm"], b["name"], b["area_m2"], "h", b["height_m"], b["levels"], "overlap", b["overlaps_mall_m2"], "yard", b["in_courtyard_m2"])
    for p in pois:
        if any(k in p["name"] for k in ("Ripley", "Falabella", "Wong", "Cineplanet", "Vea")): print(p)
