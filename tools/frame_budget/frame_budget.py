"""Offline comparison of trimmed Unreal CSV profiler captures, in milliseconds."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import fmean

CHANNELS = ("FrameTime", "GameThread", "RenderThread", "GPU")


def capture(stream):
    rows = csv.reader(stream, strict=True)
    header = [v.strip().casefold() for v in next(rows, [])]
    indexes = {}
    for key in CHANNELS:
        name = key.casefold()
        if header.count(name) > 1:
            raise ValueError(f"Ambiguous {key} column")
        if name in header:
            indexes[key] = header.index(name)
    if "FrameTime" not in indexes:
        raise ValueError("Need FrameTime in milliseconds")
    data = {key: [] for key in indexes}
    for row in rows:
        if not row:
            continue
        if [v.strip().casefold() for v in row] == header:
            continue
        if len(row) != len(header):
            raise ValueError(f"Unexpected row length at line {rows.line_num}. Trim metadata.")
        for key, idx in indexes.items():
            try:
                value = float(row[idx])
            except ValueError:
                raise ValueError(f"Invalid {key} at line {rows.line_num}") from None
            if not math.isfinite(value) or value < 0 or (key == "FrameTime" and not value):
                raise ValueError(f"Invalid {key} at line {rows.line_num}")
            data[key].append(value)
    if not data["FrameTime"]:
        raise ValueError("No frames")
    return data


def p99(values):
    return sorted(values)[math.ceil(len(values) * .99) - 1]


def summarize(data, target):
    if not math.isfinite(target) or not 1 <= target <= 1000:
        raise ValueError("Target must be between 1 and 1000 FPS")
    budget = 1000 / target
    frames = data["FrameTime"]
    n = len(frames)
    over = sum(t > budget for t in frames)
    slowest = sorted(frames, reverse=True)[:math.ceil(n / 100)]
    return dict(frames=n, seconds=math.fsum(frames) / 1000,
                average_fps=1000 / fmean(frames), low_1pct_fps=1000 / fmean(slowest),
                frame_p99_ms=p99(frames), over_budget_frames=over,
                over_budget_pct=100 * over / n, worst_ms=max(frames),
                channel_p99_ms={k: p99(v) for k, v in data.items() if k != "FrameTime"})


def compare(base, candidate):
    if min(base["seconds"], candidate["seconds"]) < 60:
        raise ValueError("Need at least 60 seconds per run")
    if abs(candidate["seconds"] - base["seconds"]) > base["seconds"] * .05:
        raise ValueError("Capture durations differ by more than 5%")
    return {key: candidate[key] - base[key] for key in
            ("frame_p99_ms", "over_budget_pct", "average_fps", "low_1pct_fps")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--fps", required=True, type=float)
    args = parser.parse_args()
    report = {"target_fps": args.fps}
    try:
        for key in ("baseline", "candidate"):
            path = getattr(args, key)
            if path:
                with path.open(encoding="utf-8-sig", newline="") as stream:
                    report[key] = summarize(capture(stream), args.fps)
        if args.candidate:
            report["candidate_minus_baseline"] = compare(report["baseline"], report["candidate"])
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
