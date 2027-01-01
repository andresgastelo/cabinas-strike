"""Check cross-track support at three parallel ST_072 sampling lines."""
import argparse
import csv
import json
import math
from itertools import combinations
from pathlib import Path

from seam import read


def support(paths, half, offset, spread, drift):
    if len(paths) != 6 or any(a.samefile(b) for a, b in combinations(paths, 2)):
        raise ValueError
    if offset <= 0 or not all(math.isfinite(v) and v >= 0 for v in (offset, spread, drift)):
        raise ValueError
    lines = []
    for i, path in enumerate(paths):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            (coords, labels), heights = read(stream, half, i % 2)
        if i == 0:
            x, y, dx, dy = coords[:4]
            settings = coords[2:], labels
            length = math.hypot(dx, dy)
            if not math.isfinite(length):
                raise ValueError
            nx, ny = -dy / length, dx / length
        if (coords[2:], labels) != settings:
            raise ValueError
        if i % 2 == 0:
            origin = coords[:2]
            distance = (0, offset, -offset)[i // 2]
            actual = (origin[0] - x, origin[1] - y)
            expected = (nx * distance, ny * distance)
            if math.dist(actual, expected) > offset * 1e-8:
                raise ValueError
        elif coords[:2] != origin:
            raise ValueError
        lines.append(heights)

    counts = dict(missing_stations=0, unstable_stations=0, uneven_stations=0)
    for row in zip(*lines):
        if None in row:
            counts["missing_stations"] += 1
        if any(abs(a-b) > drift for a, b in zip(row[::2], row[1::2])
               if a is not None and b is not None):
            counts["unstable_stations"] += 1
        for approach in (row[::2], row[1::2]):
            hits = [z for z in approach if z is not None]
            if hits and max(hits) - min(hits) > spread:
                counts["uneven_stations"] += 1
                break
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", nargs=6, type=Path, help="Center, +normal, -normal pairs")
    parser.add_argument("--half", type=int, required=True)
    for name in ("offset", "spread", "drift"):
        parser.add_argument(f"--{name}-cm", type=float, required=True)
    args = parser.parse_args()
    try:
        result = support(args.captures, args.half, args.offset_cm, args.spread_cm, args.drift_cm)
    except (ValueError, OSError, csv.Error):
        parser.error("Expected six aligned captures and valid limits")
    print(json.dumps(result))
    raise SystemExit(int(any(result.values())))
