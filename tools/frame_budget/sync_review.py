"""Separate timing runs. Never infer driver causality from correlated samples."""
import argparse
import csv
import json
import os
from pathlib import Path

from frame_budget import capture, summarize


def describe(data, fps):
    report = summarize(data, fps)
    limit = 1000 / fps
    times = data["FrameTime"]
    worst = max(range(len(times)), key=times.__getitem__)
    channels = [name for name in data if name != "FrameTime"]
    current = longest = bursts = unmatched = 0
    concurrent = dict.fromkeys(channels, 0)
    for index, value in enumerate(times):
        if value <= limit:
            current = 0
            continue
        if current == 0:
            bursts += 1
        current += 1
        longest = max(longest, current)
        matched = False
        for name in channels:
            if data[name][index] > limit:
                concurrent[name] += 1
                matched = True
        if not matched:
            unmatched += 1
    report.update(miss_bursts=bursts, longest_miss_streak=longest,
                  worst_frame_1based=worst + 1,
                  worst_frame_ms={name: data[name][worst] for name in data},
                  concurrent_misses=concurrent,
                  misses_without_measured_channel_overrun=unmatched if channels else None)
    return report


def review(default, sync, fps, source):
    if not default or len(default) != len(sync):
        raise ValueError("Supply equal nonzero counts of default and driver-sync runs")
    seen = set()
    pairs = []
    for left, right in zip(default, sync):
        pair = {}
        for mode, path in (("default", left), ("driver_sync", right)):
            with path.open(encoding="utf-8-sig", newline="") as stream:
                stat = os.fstat(stream.fileno())
                key = (stat.st_dev, stat.st_ino) if stat.st_ino else path.resolve()
                if key in seen:
                    raise ValueError("A capture was supplied twice")
                seen.add(key)
                pair[mode] = describe(capture(stream), fps)
        a, b = pair["default"], pair["driver_sync"]
        flags = []
        if source != "ue":
            flags.append("proxy")
        if min(a["seconds"], b["seconds"]) < 60:
            flags.append("short_capture")
        if abs(a["seconds"] - b["seconds"]) > .05 * a["seconds"]:
            flags.append("duration_mismatch")
        if a["channel_p99_ms"].keys() != b["channel_p99_ms"].keys():
            flags.append("channel_mismatch")
        pair["limitations"] = flags
        if not flags:
            pair["sync_minus_default"] = {
                "p99_ms": b["frame_p99_ms"] - a["frame_p99_ms"],
                "miss_percentage_points": b["over_budget_pct"] - a["over_budget_pct"]}
        pairs.append(pair)
    return dict(source=source, target_fps=fps, runs=pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--default", type=Path, nargs="+", required=True)
    parser.add_argument("--sync", type=Path, nargs="+", required=True)
    parser.add_argument("--fps", type=float, required=True)
    parser.add_argument("--source", choices=["ue", "proxy"], required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(review(args.default, args.sync, args.fps, args.source),
                         allow_nan=False, indent=2))
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        parser.error(str(exc))
