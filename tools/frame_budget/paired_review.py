"""Compare matched baseline and candidate captures without pooling trials."""
import argparse
import csv
import json
from pathlib import Path

from sync_review import review

MODES = ("default", "driver_sync")
HIGHER_WORSE = ("over_budget_frames", "over_budget_pct", "frame_p99_ms",
                "worst_ms", "longest_miss_streak")
LOWER_WORSE = ("average_fps", "low_1pct_fps")


def assess(default_base, sync_base, default_new, sync_new, fps, source):
    size = len(default_base)
    if size < 2 or not all(len(run) == size for run in (sync_base, default_new, sync_new)):
        raise ValueError("Supply at least two matched runs in every group")
    # One review call keeps duplicate-file detection across all four groups.
    runs = review(default_base + default_new, sync_base + sync_new, fps, source)["runs"]
    trials = []
    for i, (base, new) in enumerate(zip(runs[:size], runs[size:]), 1):
        for mode in MODES:
            a, b = base[mode], new[mode]
            limits = set(base["limitations"] + new["limitations"])
            if abs(a["seconds"] - b["seconds"]) > .05 * a["seconds"]:
                limits.add("between_build_duration_mismatch")
            if a["channel_p99_ms"].keys() != b["channel_p99_ms"].keys():
                limits.add("between_build_channel_mismatch")
            row = dict(trial=i, mode=mode, limitations=sorted(limits),
                       baseline=a, candidate=b)
            if not limits:
                worse = [key for key in HIGHER_WORSE if b[key] > a[key]]
                worse.extend(key for key in LOWER_WORSE if b[key] < a[key])
                row["regressions"] = worse
                row["default_miss"] = mode == "default" and b["over_budget_frames"] > 0
            trials.append(row)
    return dict(target_fps=fps, source=source, trials=trials,
                inconclusive=sum(bool(t["limitations"]) for t in trials),
                flagged=sum(bool(t.get("regressions") or t.get("default_miss")) for t in trials))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("default-base", "sync-base", "default-new", "sync-new"):
        parser.add_argument("--" + name, type=Path, nargs="+", required=True)
    parser.add_argument("--fps", type=float, required=True)
    parser.add_argument("--source", choices=["ue", "proxy"], required=True)
    args = parser.parse_args()
    try:
        report = assess(**vars(args))
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, csv.Error, OSError, OverflowError) as exc:
        parser.error(str(exc))
    return 2 if report["inconclusive"] else int(report["flagged"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
