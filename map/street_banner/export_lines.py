"""Export a private centimeter fixture from the reviewed OSM snapshot."""
import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

SOURCE = 'e6d13cf135af2e90c78c2f5d890e06e1516b1087f89782eeac33dae1ac8e9f10'
POLY = [(-12.0748,-77.0798),(-12.0778,-77.0975),(-12.0860,-77.0990),
        (-12.0938,-77.0900),(-12.0915,-77.0785)]
CLASSES = set('trunk primary secondary tertiary residential unclassified living_street service pedestrian primary_link secondary_link tertiary_link trunk_link footway path cycleway'.split())


def xy(lat, lon):
    return ((lon+77.0885)*111320*math.cos(math.radians(-12.0835)), (lat+12.0835)*110540)


def inside(y,x):
    hit = False
    for (a,b),(c,d) in zip(POLY, POLY[1:]+POLY[:1]):
        if (a>y) != (c>y) and x < (d-b)*(y-a)/(c-a)+b:
            hit = not hit
    return hit


def export(source, root, output):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError('Wrong OSM snapshot')
    rows = json.loads((root/'editable174/registry174.json').read_text(encoding='utf8'))['streets']
    names = {r['osm_name']:int(r['street_id'][3:]) for r in rows}
    if len(rows) != 174 or set(names.values()) != set(range(1,175)):
        raise ValueError('Invalid street roster')
    stats = defaultdict(list)
    lines = []
    for way in json.loads(raw)['elements']:
        tags = way.get('tags', {})
        name = tags.get('name')
        if name not in names or tags.get('highway') not in CLASSES:
            continue
        points = [(p['lat'],p['lon']) for p in way.get('geometry', [])]
        for a,b in zip(points,points[1:]):
            if not (inside(*a) or inside(*b) or inside((a[0]+b[0])/2,(a[1]+b[1])/2)):
                continue
            p,q = xy(*a), xy(*b)
            length = math.dist(p,q)
            if length >= 0.5:
                stats[name].append(length)
                lines.append((names[name], *(100*x for x in (*p,*q))))
    for row in rows:
        values = stats[row['osm_name']]
        if len(values) != row['segments'] or round(sum(values),1) != row['length_m']:
            raise ValueError('Street mismatch ' + row['street_id'])
    tests = json.loads((root/'minimap_gta/minimap_spec.json').read_text(encoding='utf8'))['tests']
    with output.open('x', encoding='ascii') as stream:
        print(len(lines), len(tests), file=stream)
        for line in lines:
            print(*line, file=stream)
        for case in tests:
            x,y = xy(*case['player_latlon'])
            print(names[case['banner_street_above_minimap']],100*x,100*y,file=stream)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('source','map_root','output'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    export(args.source,args.map_root,args.output)
