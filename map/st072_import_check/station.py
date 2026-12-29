"""Read-only ST_072 planar checks in a local east/south Unreal frame."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

DIGEST = '5d6ce3ca41929c3fd735f9e40f8b2f73399cf1c0d8bcb9173285c0cc9b3d7b96'
FIELDS = ['station_m', 'x_cm', 'y_cm']


def load(path):
    survey = json.loads(path.read_text(encoding='utf-8-sig'))
    canonical = json.dumps(survey, sort_keys=True, separators=(',', ':')).encode()
    if hashlib.sha256(canonical).hexdigest() != DIGEST:
        raise ValueError('Survey differs from reviewed revision')
    points = survey['centerline']
    origin = points[0]
    result = []
    distance = 0
    for p in points:
        x = (p['lon']-origin['lon'])*11132000*math.cos(math.radians(-12.0835))
        y = (origin['lat']-p['lat'])*11054000
        if result:
            distance += math.dist(result[-1][1:], (x, y))/100
        if abs(distance-p['m']) > 0.05:
            raise ValueError('Station mismatch')
        result.append((p['m'], x, y))
    return result


def sample(points, station):
    if not 0 <= station <= points[-1][0]:
        raise ValueError('Station out of range')
    for (a, x, y), (b, u, v) in zip(points, points[1:]):
        if station <= b:
            t = (station-a)/(b-a)
            return (station, x+t*(u-x), y+t*(v-y))


def compare(points, stream, tolerance, *, diagnostic=False):
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Invalid tolerance')
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != FIELDS:
        raise ValueError('Expected station_m,x_cm,y_cm')
    previous = -1
    missing = {p[0] for p in points}
    failures = []
    for row in rows:
        station, x, y = map(float, row)
        if not all(map(math.isfinite, (station, x, y))) or station <= previous:
            raise ValueError('Expected finite coordinates in increasing station order')
        # Permit ordinary floating-point subtraction noise at exact meter steps.
        if not diagnostic and previous >= 0 and station - previous > 1.0 + 1e-9:
            raise ValueError(f'Coverage gap from {previous:.6f} to {station:.6f} m')
        previous = station
        missing.discard(station)
        error = math.dist((x, y), sample(points, station)[1:])
        if error > tolerance:
            failures.append((station, round(error, 3)))
    if missing:
        raise ValueError('Missing surveyed vertices')
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--tolerance-cm', type=float, required=True)
    parser.add_argument('--diagnostic', action='store_true',
                        help='Allow sparse captures for diagnosis only (exit 3 if within tolerance)')
    args = parser.parse_args()
    try:
        points = load(args.survey)
        with args.capture.open(encoding='utf-8-sig', newline='') as stream:
            errors = compare(points, stream, args.tolerance_cm, diagnostic=args.diagnostic)
        print(json.dumps({'coverage_mode': 'diagnostic' if args.diagnostic else 'one_meter',
                          'failed_station_m_and_error_cm': errors}))
        raise SystemExit(1 if errors else (3 if args.diagnostic else 0))
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
