"""Metrics from one trimmed Unreal CSV capture, FrameTime in milliseconds."""
import csv
import math
from statistics import fmean, median


def metrics(stream):
    rows = csv.reader(stream, strict=True)
    header = [s.strip().casefold() for s in next(rows, [])]
    if header.count('frametime') != 1:
        raise ValueError('Expected one FrameTime column')
    column = header.index('frametime')
    times = []
    for row in rows:
        if not row or [s.strip().casefold() for s in row] == header:
            continue
        if len(row) != len(header):
            raise ValueError('Incomplete frame')
        ms = float(row[column])
        if not math.isfinite(ms) or ms <= 0 or not math.isfinite(1000 / ms):
            raise ValueError('Invalid frame duration')
        times.append(ms)
    if len(times) < 100:
        raise ValueError('Need at least 100 frames for a full percentile')
    times.sort(reverse=True)
    tail = times[:(len(times) + 99) // 100]
    return dict(median=median([1000 / ms for ms in times]),
                low1=1000 / fmean(tail))
