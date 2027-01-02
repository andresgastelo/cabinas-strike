"""Compare two paired ST_072 captures with identical sampling settings."""
import argparse
import csv
import json
import math
from itertools import combinations
from pathlib import Path

from seam import classify, read, slope_points


def findings(pair, half, step, drift, points, max_slope):
    details = []
    classify(*pair, half, step, drift, details, points, max_slope)
    return {(d["kind"], d["start"], d["end"], (direction,)) for d in details
            for direction in (d["passes"] if d["kind"] != "disagreeing_stations" else ["both"])}


def obscured(key, pair, half):
    kind, start, end, passes = key
    if kind == "missing_stations":
        return False
    return any(series[i+half] is None
               for name, series in zip(("forward", "reverse"), pair) if name in passes or "both" in passes
               for i in range(start, end+1))


def compare_repair(paths, half, step, drift, *, shift=None, local_details=False, max_slope=None,
                   local_changes=False):
    if local_details and shift is None:
        raise ValueError("Local shift details require a displacement threshold")
    if shift is not None and (not math.isfinite(shift) or shift < 0):
        raise ValueError
    if len(paths) != 4 or any(a.samefile(b) for a, b in combinations(paths, 2)):
        raise ValueError
    if not 1 <= half <= 10000 or not all(math.isfinite(x) and x >= 0 for x in (step, drift)):
        raise ValueError
    samples = []
    for i, path in enumerate(paths):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            meta, heights = read(stream, half, bool(i % 2))
        if i == 0:
            reference = meta
        elif meta != reference:
            raise ValueError
        samples.append(heights)
    before, after = samples[:2], samples[2:]
    points = slope_points(reference[0], half, max_slope)
    old = findings(before, half, step, drift, points, max_slope)
    new = findings(after, half, step, drift, points, max_slope)
    report = dict(persistent=0, cleared=0, obscured=0, introduced=0,
                  newly_observable=0, remaining=len(new))
    if local_changes:
        report["changes"] = []
    keys = old | new
    for key in sorted(keys) if local_changes else keys:
        if key in old and key in new:
            status = "persistent"
        elif key in old:
            status = "obscured" if obscured(key, after, half) else "cleared"
        else:
            status = "newly_observable" if obscured(key, before, half) else "introduced"
        report[status] += 1
        if local_changes:
            kind, start, end, passes = key
            report["changes"].append(dict(kind=kind, start=start, end=end,
                                          approach=passes[0], status=status))
    if shift is not None:
        report["shifted_stations"] = 0
        report["unmeasured_approaches"] = 0
        if local_details:
            report["shift_details"] = []
        for index, (f0, r0, f1, r1) in enumerate(zip(*samples), start=-half):
            changes = {}
            for name, a, b in (("forward", f0, f1), ("reverse", r0, r1)):
                if a is None or b is None:
                    report["unmeasured_approaches"] += 1
                    continue
                delta = b - a
                if not math.isfinite(delta):
                    raise ValueError("Unrepresentable displacement")
                if abs(delta) > shift:
                    changes[name] = delta
            if changes:
                report["shifted_stations"] += 1
                if local_details:
                    report["shift_details"].append(dict(index=index, delta_cm=changes))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", nargs=4, type=Path)
    parser.add_argument("--half", type=int, required=True)
    parser.add_argument("--step-cm", type=float, required=True)
    parser.add_argument("--drift-cm", type=float, required=True)
    parser.add_argument("--max-slope-deg", type=float,
                        help="Apply the same sampled incline limit before and after repair")
    parser.add_argument("--max-shift-cm", type=float,
                        help="Flag vertical changes between paired before/after hits")
    parser.add_argument("--local-details", action="store_true",
                        help="Include private station indices and signed changes per approach")
    parser.add_argument("--local-changes", action="store_true",
                        help="Include private finding locations, approaches and repair status")
    args = parser.parse_args()
    if args.local_details and args.max_shift_cm is None:
        parser.error("--local-details requires --max-shift-cm")
    try:
        report = compare_repair(args.captures, args.half, args.step_cm, args.drift_cm,
                                shift=args.max_shift_cm, local_details=args.local_details,
                                max_slope=args.max_slope_deg, local_changes=args.local_changes)
    except (OSError, ValueError, csv.Error):
        parser.error("Expected four distinct matched captures and valid thresholds")
    print(json.dumps(report))
    failed = report["remaining"] or report.get("shifted_stations")
    if failed:
        raise SystemExit(1)
    if report.get("unmeasured_approaches"):
        raise SystemExit(3)
