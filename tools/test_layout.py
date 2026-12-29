"""Checks: walking routes, clear widths, open courtyard, floating pieces, overall size."""
import json, pathlib, sys
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
R = pathlib.Path(__file__).resolve().parents[1]; L = json.loads((R/"data/layout.json").read_text(encoding="utf-8")); S = json.loads((R/"data/site.json").read_text(encoding="utf-8"))
G = [(Polygon(p["o"], p["h"]).buffer(0), p) for p in L["prisms"]]; ok = True
def chk(n, c, d=""):
    global ok; ok &= bool(c); print("PASS" if c else "FAIL", n, d)
obst = unary_union([g for g, p in G if p["s"] and p["z"][0] < 1.8 and p["z"][1] > .45]); world = next(g for g, p in G if p["k"] == "ground")
def room(w):
    f = world.difference(obst.buffer(w/2)); return next((g for g in getattr(f, "geoms", [f]) if g.contains(Point(L["start"]["p"]))), None)
def widest(goal):
    best = 0
    for w in [.7, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 7.5, 7.9]:
        r = room(w)
        if r is None or r.distance(Point(goal)) > w: break
        best = w
    return best
for n, g in L["goals"].items(): w = widest(g); chk(f"walk start -> {n}", w >= .7, f"widest clear route tested {w} m")
yard = unary_union([Polygon(c["outline"]) for c in S["mall"]["courtyards"]]).difference(unary_union([Polygon(i) for i in S["mall"]["islands"]]))
over = unary_union([g for g, p in G if p["z"][0] > 2.5 and p["k"] not in ("landing", "stair", "isldeck", "passlight", "lift", "entry", "entryland", "entryrail", "rail")]).buffer(-.08).intersection(yard); chk("courtyard open to the sky", over.area < 1, f"{over.area:.2f} m2 covered")
from shapely.strtree import STRtree
tr = STRtree([g for g, _ in G]); bad = []
for i, (g, p) in enumerate(G):                      # rests on, hangs from, or is fixed to the side of something (within 15 cm)
    if p["z"][0] <= .05: continue
    held = False
    for j in tr.query(g.buffer(.15)):
        h, o = G[j]
        if j == i or h.distance(g) > .15: continue
        if o["z"][0] <= p["z"][1]+.03 and o["z"][1] >= p["z"][0]-.03 and (o["z"][1]-o["z"][0]) >= (p["z"][1]-p["z"][0])*.02: held = True; break
    if not held: bad.append((p["k"], p["m"], p["z"], [round(v) for v in g.bounds]))
chk("nothing floating", not bad, f"{len(bad)} unsupported {bad[:4]}")
b = unary_union([g for g, p in G if p["k"] == "slab2"]).bounds; chk("mall size", abs(b[2]-b[0]-387.3) < 1 and abs(b[3]-b[1]-172.8) < 1, f"{b[2]-b[0]:.1f} x {b[3]-b[1]:.1f} m")
land = unary_union([g for g, p in G if p["k"] == "landing"]); gal = unary_union([g for g, p in G if p["k"] == "slab2"])
chk("stair landing joins the upper gallery", land.boundary.intersection(gal.buffer(.03)).length > 1.5, f"shared edge {land.boundary.intersection(gal.buffer(.03)).length:.1f} m")
rail = unary_union([g for g, p in G if p["k"] == "rail"]); st = [g for g, p in G if p["k"] == "stair"]
up = unary_union([land, gal, st[-1]]).buffer(.03).buffer(-.03)  # ignore rounding gaps under 6 cm
up = up.difference(rail.buffer(.35)).difference(unary_union([g for g, p in G if p["s"] and p["z"][0] < 6.8 and p["z"][1] > 5.45 and p["k"] != "rail"]).buffer(.35))
part = next((g for g in getattr(up, "geoms", [up]) if g.distance(st[-1].centroid) < .3), None); chk("top of stair reaches the gallery on foot", part is not None and part.area > 200, f"{part.area if part else 0:.0f} m2 reachable upstairs")
en = [g for g, p in G if p["k"] == "entry" and p["m"] != "hidden"]; el = unary_union([g for g, p in G if p["k"] in ("terrace", "deckA", "isldeck")]); allup = unary_union([el, land, gal, en[-1], st[-1]]).buffer(.03).buffer(-.03)
rl = unary_union([g for g, p in G if p["k"] in ("rail", "entryrail") and p["z"][1] > 5.45]); sol = unary_union([g for g, p in G if p["s"] and p["z"][0] < 6.8 and p["z"][1] > 5.45 and p["k"] not in ("rail", "entryrail")])
u2 = allup.difference(rl.buffer(.35)).difference(sol.buffer(.35)); pc = next((g for g in getattr(u2, "geoms", [u2]) if g.distance(en[-1].centroid) < .3), None)
chk("entrance stair -> terrace -> upper street -> courtyard bridge", pc is not None and pc.distance(land.centroid) < .5, f"{pc.area if pc else 0:.0f} m2 connected")
foot = en[0].centroid; rm = room(.7); chk("foot of entrance stair reachable", rm is not None and rm.distance(foot) < 1.2, f"{rm.distance(foot):.2f} m")
sys.exit(not ok)
