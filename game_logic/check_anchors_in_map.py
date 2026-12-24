"""Checks that every anchor is inside the playable polygon. Exit code 1 if any is outside. Stdlib only."""
import json, math, sys
from pathlib import Path
M = json.loads((Path(__file__).parents[1] / 'map' / 'manifest.json').read_text(encoding='utf-8'))
POLY = M['polygon_latlon']; K = math.cos(math.radians(M['origin'][0])) * 111320
ANCHORS = {'Libreria 887': (-12.08440, -77.07757), 'Hostal Dorado 312': (-12.07975, -77.08749), 'Manuel Estacio 117': (-12.08721, -77.08472),
           'Comisaria': (-12.08954, -77.08783), 'Mercado La Paz': (-12.08636, -77.09078), 'Plaza San Miguel': (-12.07696, -77.08285), 'Wong': (-12.07700, -77.08131), 'Tottus': (-12.0792, -77.0886)}
def inside(p):
    r = False
    for (a, b), (c, d) in zip(POLY, POLY[1:] + POLY[:1]):
        if (b > p[1]) != (d > p[1]) and p[0] < (c - a) * (p[1] - b) / (d - b) + a: r = not r
    return r
def edge_m(p):
    def seg(a, b):
        ax, ay, bx, by = (a[1] - p[1]) * K, (a[0] - p[0]) * 110540, (b[1] - p[1]) * K, (b[0] - p[0]) * 110540
        dx, dy = bx - ax, by - ay; t = max(0, min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy))); return math.hypot(ax + t * dx, ay + t * dy)
    return min(seg(a, b) for a, b in zip(POLY, POLY[1:] + POLY[:1]))
bad = 0
for n, p in ANCHORS.items():
    ok = inside(p); bad += not ok; print(f"{'OK     ' if ok else 'OUTSIDE'} {n}: {edge_m(p):.0f} m from the border")
sys.exit(1 if bad else 0)
