"""Compare opposing ground traces on the same ST_072 seam transect."""
import argparse
import csv
import json
import math
from pathlib import Path


def read(stream, half, reverse):
    rows = csv.reader(stream, strict=True)
    meta = next(rows, [])
    if len(meta) != 9 or meta[0] != "transect_v1" or not all(s.strip() for s in meta[7:]):
        raise ValueError
    coords = tuple(map(float, meta[1:7]))
    x, y, dx, dy, top, bottom = coords
    if not all(map(math.isfinite, coords)) or top <= bottom or not (dx or dy):
        raise ValueError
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


def compare(forward, reverse, half, step, drift):
    if not 1 <= half <= 10000 or not all(math.isfinite(x) and x >= 0 for x in (step, drift)):
        raise ValueError
    first, a = read(forward, half, False)
    second, b = read(reverse, half, True)
    if first != second:
        raise ValueError
    return {
        "missing_stations": sum(x is None or y is None for x, y in zip(a, b)),
        "disagreeing_stations": sum(x is not None and y is not None and abs(x-y) > drift
                                   for x, y in zip(a, b)),
        "step_intervals": sum(any(p is not None and q is not None and abs(p-q) > step
                                  for p, q in ((x, y), (u, v)))
                              for x, y, u, v in zip(a, a[1:], b, b[1:])),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forward", type=Path)
    parser.add_argument("reverse", type=Path)
    parser.add_argument("--half", type=int, required=True)
    parser.add_argument("--step-cm", type=float, required=True)
    parser.add_argument("--drift-cm", type=float, required=True)
    args = parser.parse_args()
    try:
        if args.forward.samefile(args.reverse):
            raise ValueError
        with args.forward.open(encoding="utf-8-sig", newline="") as f, args.reverse.open(
                encoding="utf-8-sig", newline="") as r:
            report = compare(f, r, args.half, args.step_cm, args.drift_cm)
    except (OSError, ValueError, csv.Error):
        parser.error("Invalid thresholds, mismatched transects or incomplete captures")
    print(json.dumps(report))
    raise SystemExit(int(any(report.values())))
