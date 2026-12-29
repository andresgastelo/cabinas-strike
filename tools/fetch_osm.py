"""Download raw OpenStreetMap data around the mall. (c) OpenStreetMap contributors, ODbL."""
import json, pathlib, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
ROOT = pathlib.Path(__file__).resolve().parents[1]
Q = """[out:json][timeout:40];
(way["building"](around:420,-12.0771,-77.0820);
 relation["building"](around:420,-12.0771,-77.0820);
 way["shop"="mall"](around:420,-12.0771,-77.0820);
 relation["shop"="mall"](around:420,-12.0771,-77.0820);
 nwr["shop"](around:420,-12.0771,-77.0820);
 nwr["amenity"](around:420,-12.0771,-77.0820);
 way["highway"](around:420,-12.0771,-77.0820););
out body geom;"""
URLS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
def get(u):
    r = requests.post(u, data={"data": Q}, headers={"User-Agent": "graybox-builder/1.0"}, timeout=50)
    r.raise_for_status(); d = r.json()
    if not d.get("elements"): raise ValueError("empty: %s" % d.get("remark"))
    return u, d
ex = ThreadPoolExecutor(2)
for f in as_completed([ex.submit(get, u) for u in URLS]):
    try: u, d = f.result()
    except Exception as e: print("FAILED", e); continue
    d["_source_url"] = u
    (ROOT / "data" / "osm_raw.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print("OK", u, len(d["elements"]), "elements, data as of", d["osm3s"]["timestamp_osm_base"]); break
else: sys.exit("all Overpass servers failed")
import os
from pyproj import Transformer
from shapely.geometry import Polygon
T = Transformer.from_crs(4326, 32718, always_xy=True)
rows = []
for e in d["elements"]:
    t = e.get("tags", {})
    if e["type"] == "way" and e.get("geometry") and ("building" in t or t.get("shop") == "mall"):
        p = [T.transform(q["lon"], q["lat"]) for q in e["geometry"]]
        if len(p) > 3: rows.append((Polygon(p), e["id"], t, "way"))
    if e["type"] == "relation":
        for m in e.get("members", []):
            if m.get("geometry") and len(m["geometry"]) > 3:
                rows.append((Polygon([T.transform(q["lon"], q["lat"]) for q in m["geometry"]]), e["id"], t, "rel-" + m["role"]))
for p, i, t, k in sorted(rows, key=lambda r: -r[0].area)[:15]:
    b = p.minimum_rotated_rectangle.exterior.coords
    s = sorted(((b[n][0]-b[n+1][0])**2 + (b[n][1]-b[n+1][1])**2)**.5 for n in range(2))
    print(k, i, "area %.0f" % p.area, "rect %.0f x %.0f" % (s[1], s[0]), t.get("name"), t.get("building"), t.get("shop"), t.get("building:levels"))
sys.stdout.flush(); os._exit(0)
