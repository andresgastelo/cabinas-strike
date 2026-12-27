"""Trace Manuel Estacio from its western end using the pinned OSM extract."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path

SOURCE = 'e6d13cf135af2e90c78c2f5d890e06e1516b1087f89782eeac33dae1ac8e9f10'
NAME = 'Calle Manuel Estacio'


def point(raw):
    lat, lon = raw['lat'], raw['lon']
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError('Bad road coordinate')
    return lat, lon


def length(a, b):
    return math.hypot((a[1]-b[1])*111320*math.cos(math.radians(-12.0835)),
                      (a[0]-b[0])*110540)


def trace(elements):
    edges = defaultdict(dict)
    candidates = defaultdict(set)
    for way in elements:
        tags = way.get('tags', {})
        if way.get('type') != 'way' or not tags.get('highway'):
            continue
        points = list(map(point, way['geometry']))
        if tags.get('name') != NAME:
            for p in points:
                candidates[p].add((way['id'], tags.get('name') or '(unnamed)',
                                   tags['highway'], tags.get('layer', '0'),
                                   tags.get('bridge', 'no'), tags.get('tunnel', 'no')))
            continue
        for a, b in zip(points, points[1:]):
            if a == b or b in edges[a]:
                raise ValueError('Zero-length or duplicate segment')
            edges[a][b] = edges[b][a] = way['id']
    ends = [p for p in edges if len(edges[p]) == 1]
    if len(ends) != 2 or any(len(adj) > 2 for adj in edges.values()):
        raise ValueError('Expected a single open chain')
    here = min(ends, key=lambda p: (p[1], p[0]))
    previous = None
    distance = 0.0
    route = []
    while True:
        onward = [p for p in edges[here] if p != previous]
        nxt = onward[0] if onward else None
        matches = [dict(way=w, name=n, highway=h, layer=l, bridge=b, tunnel=t)
                   for w, n, h, l, b, t in sorted(candidates[here])]
        route.append(dict(meters=round(distance, 2), lat=here[0], lon=here[1],
                          next_way=edges[here].get(nxt), candidates=matches))
        if not nxt:
            break
        distance += length(here, nxt)
        previous, here = here, nxt
    if len(route) != len(edges):
        raise ValueError('Disconnected geometry')
    return route, distance


def verify(source, registry):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError('Unexpected OSM revision')
    route, distance = trace(json.loads(raw)['elements'])
    rows = json.loads(registry.read_text(encoding='utf8'))['streets']
    row, = [r for r in rows if r['street_id'] == 'ST_072']
    way_count = len({p['next_way'] for p in route[:-1]})
    if (row['osm_name'] != NAME or row['segments'] != len(route)-1
            or row['ways'] != way_count or round(distance,1) != row['length_m']):
        raise ValueError('ST_072 registry mismatch')
    return dict(street='ST_072', length_m=round(distance,1), way_count=way_count,
                source='OpenStreetMap contributors, ODbL, 2026-12-24T16:21:06Z',
                vertex_matches_only=True, route=route)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('--registry', type=Path, default=Path(__file__).resolve().parents[1]
                        / 'editable174' / 'registry174.json')
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.source, args.registry), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))
