"""Compare opposing ground traces on the same ST_072 seam transect."""
import argparse
import csv
import json
import math
from pathlib import Path

from capture_seam import stations


def read(stream, half, reverse):
    rows = csv.reader(stream, strict=True)
    meta = next(rows, [])
    if len(meta) != 9 or meta[0] != "transect_v1" or not all(s.strip() for s in meta[7:]):
        raise ValueError
    coords = tuple(map(float, meta[1:7]))
    top, bottom = coords[4:]
    if not all(map(math.isfinite, coords)) or top <= bottom:
        raise ValueError
    stations(coords[:2], coords[2:4], half)
    if next(rows, None) != ["index", "ground_z_cm"]:
        raise ValueError
    samples = []
    for index in range(-half, half + 1):
        row = next(rows, [])
        if len(row) != 2 or row[0] != str(-index if reverse else index):
            raise ValueError
        height = None if row[1] == "MISS" else float(row[1])
        if height is not None and not bottom <= height <= top:
            raise ValueError
        samples.append(height)
    if next(rows, None) is not None:
        raise ValueError
    return (coords, meta[7:]), (samples[::-1] if reverse else samples)


def compare(forward, reverse, half, step, drift, *, details=None, max_slope=None):
    if not 1 <= half <= 10000 or not all(math.isfinite(x) and x >= 0 for x in (step, drift)):
        raise ValueError
    first, a = read(forward, half, False)
    second, b = read(reverse, half, True)
    if first != second:
        raise ValueError
    points = slope_points(first[0], half, max_slope)
    return classify(a, b, half, step, drift, details, points, max_slope)


def slope_points(coords, half, max_slope):
    if max_slope is None:
        return None
    if not 0 <= max_slope < 90:
        raise ValueError
    return stations(coords[:2], coords[2:4], half)


def classify(a, b, half, step, drift, details, points=None, max_slope=None):
    counts = dict(missing_stations=0, disagreeing_stations=0, step_intervals=0)

    if points is not None:
        counts["steep_intervals"] = 0

    def flag(kind, start, end, passes):
        counts[kind] += 1
        if details is not None:
            details.append(dict(kind=kind, start=start, end=end, passes=passes))

    for i, (x, y) in enumerate(zip(a, b)):
        index = i - half
        if x is None or y is None:
            missing = [name for name, z in (("forward", x), ("reverse", y)) if z is None]
            flag("missing_stations", index, index, missing)
        elif abs(x-y) > drift:
            flag("disagreeing_stations", index, index, ["forward", "reverse"])
        if i:
            affected = []
            steep = []
            if points is not None:
                run = math.dist(points[i-1][1], points[i][1])
                if not math.isfinite(run) or run <= 0:
                    raise ValueError
            for name, series in (("forward", a), ("reverse", b)):
                left, right = series[i-1], series[i]
                if left is None or right is None:
                    continue
                rise = abs(right-left)
                if rise > step:
                    affected.append(name)
                if points is not None and math.degrees(math.atan2(rise, run)) > max_slope:
                    steep.append(name)
            if steep:
                flag("steep_intervals", index-1, index, steep)
            if affected:
                flag("step_intervals", index-1, index, affected)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forward", type=Path)
    parser.add_argument("reverse", type=Path)
    parser.add_argument("--half", type=int, required=True)
    parser.add_argument("--step-cm", type=float, required=True)
    parser.add_argument("--drift-cm", type=float, required=True)
    parser.add_argument("--max-slope-deg", type=float,
                        help="Maximum sampled incline in degrees, from 0 to below 90")
    parser.add_argument("--local-details", action="store_true",
                        help="Include private station indices and affected passes")
    args = parser.parse_args()
    details = [] if args.local_details else None
    try:
        if args.forward.samefile(args.reverse):
            raise ValueError
        with args.forward.open(encoding="utf-8-sig", newline="") as f, args.reverse.open(
                encoding="utf-8-sig", newline="") as r:
            report = compare(f, r, args.half, args.step_cm, args.drift_cm, details=details,
                             max_slope=args.max_slope_deg)
    except (OSError, ValueError, csv.Error):
        parser.error("Invalid thresholds, mismatched transects or incomplete captures")
    print(json.dumps(report if details is None else dict(report, findings=details)))
    raise SystemExit(int(any(report.values())))
