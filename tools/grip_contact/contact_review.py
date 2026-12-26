"""Compare one weapon's matched contact samples. Positive = gap, negative = overlap."""
import argparse
import csv
import json
import math
from pathlib import Path

FIELDS = ("rig", "pose", "frame", "marker", "signed_mm")
POSES = ("idle", "fire", "reload")


def read_samples(stream):
    rows = csv.reader(stream, strict=True)
    if tuple(next(rows, [])) != FIELDS:
        raise ValueError("Expected " + ",".join(FIELDS))
    samples = {}
    for line, row in enumerate(rows, 2):
        if len(row) != len(FIELDS):
            raise ValueError(f"Invalid column count at row {line}")
        rig, pose, frame, marker, raw = (v.strip() for v in row)
        if not rig or not marker or pose not in POSES or not frame.isascii() or not frame.isdecimal():
            raise ValueError(f"Invalid contact key at row {line}")
        key = (rig, pose, int(frame), marker)
        if key in samples:
            raise ValueError(f"Duplicate contact at row {line}")
        value = float(raw)
        if not math.isfinite(value):
            raise ValueError(f"Invalid distance at row {line}")
        samples[key] = value
    if not samples:
        raise ValueError("Empty sample set")
    return samples


def compare(before, after):
    if before.keys() != after.keys():
        raise ValueError("Unpaired contacts: %d missing and %d extra" %
                         (len(before.keys() - after.keys()), len(after.keys() - before.keys())))
    groups = {}
    for key in sorted(before):
        groups.setdefault(key[:2], []).append(key)
    rigs = {key[0] for key in before}
    if len(rigs) < 2 or len(groups) != len(POSES) * len(rigs):
        raise ValueError("Require test and control rigs, each with idle, fire and reload contacts")
    results = []
    for keys in groups.values():
        metrics = {}
        for label, sign in (("gap", 1), ("penetration", -1)):
            old = [max(0.0, sign * before[k]) for k in keys]
            new = [max(0.0, sign * after[k]) for k in keys]
            metrics[label] = {
                "before_max_mm": max(old),
                "after_max_mm": max(new),
                "worse_samples": sum(y > x for x, y in zip(old, new)),
                "improved_samples": sum(y < x for x, y in zip(old, new)),
            }
        results.append(metrics)
    # No raw rig or marker names in the shareable report.
    report = {"rig_count": len(rigs), "paired_samples": len(before),
              "sign_flips": sum((before[k] < 0 < after[k]) or
                                (after[k] < 0 < before[k]) for k in before)}
    for label in ("gap", "penetration"):
        report[label] = {
            "before_max_mm": max(r[label]["before_max_mm"] for r in results),
            "after_max_mm": max(r[label]["after_max_mm"] for r in results),
            "worse_samples": sum(r[label]["worse_samples"] for r in results),
            "improved_samples": sum(r[label]["improved_samples"] for r in results),
            "rig_pose_groups_worse": sum(r[label]["worse_samples"] > 0 for r in results)
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        if args.before.samefile(args.after):
            raise ValueError("Use distinct before and after captures")
        with args.before.open(encoding="utf-8-sig", newline="") as a, \
             args.after.open(encoding="utf-8-sig", newline="") as b:
            result = compare(read_samples(a), read_samples(b))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
