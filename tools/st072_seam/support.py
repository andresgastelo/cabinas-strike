"""Check cross-track support at three parallel ST_072 sampling lines."""
import argparse
import csv
import json
import math
from itertools import combinations
from pathlib import Path

from capture_seam import stations
from seam import classify, read


def steep_diagonal(lines, grids, index, limit):
    """Test both diagonals of each center-to-edge cell in each approach."""
    for side in (1, 2):
        for i, j in ((index, index + 1), (index + 1, index)):
            run = math.dist(grids[0][i][1], grids[side][j][1])
            if not math.isfinite(run) or run <= 0:
                raise ValueError
            for direction in (0, 1):
                a = lines[direction][i]
                b = lines[2 * side + direction][j]
                if a is None or b is None:
                    continue
                if math.degrees(math.atan2(abs(a - b), run)) > limit:
                    return True
    return False


def steep_plane(lines, grids, index, limit, details=None):
    """Check all three-corner planes without assuming a mesh diagonal."""
    peaks = {}
    for side in (1, 2):
        corners = [(line, i) for line in (0, side) for i in (index, index + 1)]
        for triangle in combinations(corners, 3):
            (x, y), (p, q), (r, s) = (grids[line][i][1] for line, i in triangle)
            dx, dy, ex, ey = p-x, q-y, r-x, s-y
            area = dx*ey - dy*ex
            if not math.isfinite(area) or not area:
                raise ValueError
            for direction in (0, 1):
                a, b, c = (lines[2*line + direction][i] for line, i in triangle)
                if None in (a, b, c):
                    continue
                # Horizontal and vertical components of the triangle normal.
                horizontal = math.hypot(dy*(c-a) - ey*(b-a), ex*(b-a) - dx*(c-a))
                if not math.isfinite(horizontal):
                    raise ValueError
                angle = math.degrees(math.atan2(horizontal, abs(area)))
                if angle > limit:
                    key = (side, direction)
                    peaks[key] = max(angle, peaks.get(key, 0))
    if details is not None:
        start = grids[0][index][0]
        for (side, direction), angle in sorted(peaks.items()):
            details.append(dict(start=start, end=start+1,
                                side=("positive", "negative")[side-1],
                                approach=("forward", "reverse")[direction],
                                peak_deg=angle))
    return bool(peaks)


def support(paths, half, offset, spread, drift, *, max_cross_slope=None,
            max_plane_slope=None, plane_details=None, max_diagonal_slope=None, step=None, max_slope=None):
    if plane_details is not None and max_plane_slope is None:
        raise ValueError
    if max_plane_slope is not None and not 0 <= max_plane_slope < 90:
        raise ValueError
    if step is not None and (not math.isfinite(step) or step < 0):
        raise ValueError
    if max_slope is not None and (step is None or not 0 <= max_slope < 90):
        raise ValueError
    if max_diagonal_slope is not None and not 0 <= max_diagonal_slope < 90:
        raise ValueError
    if max_cross_slope is not None and not 0 <= max_cross_slope < 90:
        raise ValueError
    if len(paths) != 6 or any(a.samefile(b) for a, b in combinations(paths, 2)):
        raise ValueError
    if offset <= 0 or not all(math.isfinite(v) and v >= 0 for v in (offset, spread, drift)):
        raise ValueError
    lines = []
    grids = []
    runs = []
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
            marks = stations(origin, (dx, dy), half)
            grids.append(marks)
            if i == 0:
                center = marks
            else:
                distances = []
                for (_, a), (_, b) in zip(center, marks):
                    vector = (b[0] - a[0], b[1] - a[1])
                    if math.dist(vector, expected) > offset * 1e-8:
                        raise ValueError
                    distances.append(math.hypot(*vector))
                runs.append(distances)
        elif coords[:2] != origin:
            raise ValueError
        lines.append(heights)

    counts = dict(missing_stations=0, unstable_stations=0, uneven_stations=0)
    if max_cross_slope is not None:
        counts["steep_cross_stations"] = 0
    for index, row in enumerate(zip(*lines)):
        if max_cross_slope is not None:
            # Compare each edge with the center in the same approach.
            angles = (math.degrees(math.atan2(abs(edge - middle), runs[side][index]))
                      for middle, *edges in (row[::2], row[1::2])
                      for side, edge in enumerate(edges)
                      if middle is not None and edge is not None)
            if any(angle > max_cross_slope for angle in angles):
                counts["steep_cross_stations"] += 1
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
    if max_plane_slope is not None:
        counts["steep_plane_intervals"] = sum(
            steep_plane(lines, grids, i, max_plane_slope, plane_details) for i in range(2 * half))
    if max_diagonal_slope is not None:
        counts["steep_diagonal_intervals"] = sum(
            steep_diagonal(lines, grids, i, max_diagonal_slope)
            for i in range(2 * half))
    if step is not None:
        # Keep each line separate so coincident edge failures remain visible.
        for i, name in enumerate(("center", "positive", "negative")):
            forward, reverse = lines[2*i:2*i+2]
            result = classify(forward, reverse, half, step, drift, None,
                              grids[i] if max_slope is not None else None, max_slope)
            counts[name + "_step_intervals"] = result["step_intervals"]
            if max_slope is not None:
                counts[name + "_steep_intervals"] = result["steep_intervals"]
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", nargs=6, type=Path, help="Center, +normal, -normal pairs")
    parser.add_argument("--half", type=int, required=True)
    for name in ("offset", "spread", "drift"):
        parser.add_argument(f"--{name}-cm", type=float, required=True)
    parser.add_argument("--max-cross-slope-deg", type=float,
                        help="Maximum absolute center-to-edge incline in degrees")
    parser.add_argument("--max-diagonal-slope-deg", type=float,
                        help="Maximum sampled incline across adjacent center and edge marks")
    parser.add_argument("--max-plane-slope-deg", type=float,
                        help="Maximum incline of sampled three-corner planes")
    parser.add_argument("--step-cm", type=float,
                        help="Also check longitudinal steps on all three lines")
    parser.add_argument("--max-slope-deg", type=float,
                        help="Longitudinal incline limit, requires --step-cm")
    parser.add_argument("--local-plane-details", action="store_true",
                        help="Include private interval indices and peak inclines per side and approach")
    args = parser.parse_args()
    details = [] if args.local_plane_details else None
    if args.max_slope_deg is not None and args.step_cm is None:
        parser.error("--max-slope-deg requires --step-cm")
    try:
        result = support(args.captures, args.half, args.offset_cm, args.spread_cm, args.drift_cm,
                         max_cross_slope=args.max_cross_slope_deg,
                         max_diagonal_slope=args.max_diagonal_slope_deg,
                         max_plane_slope=args.max_plane_slope_deg, plane_details=details,
                         step=args.step_cm, max_slope=args.max_slope_deg)
    except (ValueError, OSError, csv.Error):
        parser.error("Expected six aligned captures and valid limits")
    print(json.dumps(result if details is None else dict(result, plane_findings=details)))
    raise SystemExit(int(any(result.values())))
