"""Shortest collision-free route at walking height through the waypoints -> data/walk.json camera path."""
import json, heapq, pathlib, math, numpy as np
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from shapely import contains_xy
R = pathlib.Path(__file__).resolve().parents[1]; L = json.loads((R/"data/layout.json").read_text(encoding="utf-8"))
ob = unary_union([Polygon(p["o"], p["h"]).buffer(0) for p in L["prisms"] if p["s"] and p["z"][0] < 2 and p["z"][1] > .3]+[Point(q["p"][:2]).buffer(.4) for q in L["props"] if q["p"][2] < 1])
X, Y = np.arange(60, 260, .5), np.arange(-12, 196, .5); gx, gy = np.meshgrid(X, Y, indexing="ij"); hard = contains_xy(ob.buffer(.6), gx, gy); soft = contains_xy(ob.buffer(1.8), gx, gy)
ix = lambda p: (round((p[0]-60)*2), round((p[1]+12)*2)); WP = [(106, -8), (118, 33), (205, 78), (193, 104), (193, 160), (178, 178)]; path = []
for a, b in zip(WP, WP[1:]):
    a, b = ix(a), ix(b); assert not hard[a] and not hard[b], (a, b); D = {a: 0}; prev = {}; h = [(0, a)]
    while h:
        d, u = heapq.heappop(h)
        if u == b: break
        if d > D[u]: continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                v = (u[0]+dx, u[1]+dy)
                if (dx or dy) and 0 <= v[0] < len(X) and 0 <= v[1] < len(Y) and not hard[v]:
                    n = d+math.hypot(dx, dy)*(4 if soft[v] else 1)
                    if n < D.get(v, 1e9): D[v] = n; prev[v] = u; heapq.heappush(h, (n, v))
    assert b in prev, "no route"; q = [b]
    while q[-1] != a: q.append(prev[q[-1]])
    path += [(X[i], Y[j]) for i, j in q[::-1]]
P = np.array(path, float)
for _ in range(60):
    N = P.copy(); N[1:-1] = (P[:-2]+2*P[1:-1]+P[2:])/4; bad = contains_xy(ob.buffer(.35), N[:, 0], N[:, 1]); N[bad] = P[bad]; P = N
ln = LineString(P); n = 36*24; fr = []
for i in range(n): s = ln.length*i/(n-1); a = ln.interpolate(s); b = ln.interpolate(min(ln.length, s+9)) if s < ln.length-9 else Point(ln.coords[-1][0]-30*(1-(ln.length-s)/9)-(0 if s >= ln.length else 0), ln.coords[-1][1]+1); fr.append([a.x, a.y, b.x, b.y])
F = np.array(fr); k = np.ones(25)/25
for c in (2, 3): F[:, c] = np.convolve(np.pad(F[:, c], 12, "edge"), k, "valid")
hit = int(contains_xy(ob.buffer(.25), F[:, 0], F[:, 1]).sum()); (R/"data/walk.json").write_text(json.dumps(dict(frames=F.round(3).tolist()))); print("route %.0f m, %d frames, frames inside a wall: %d" % (ln.length, n, hit)); assert hit == 0
