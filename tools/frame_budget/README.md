# Tasks 86–87 | Frame budget review

Use a reviewed copy on V with Python 3.11+. Keep original captures private. Record build SHA, map, start/end landmarks, resolution, scalability, FPS cap, VSync, dynamic resolution, weather and NPC count locally. Use the same camera route and warmup. Take two baseline passes before testing a single reversible change. Revert after testing. Compare against baseline variability and check matched images for lost detail.

Export UTF-8 CSV with one row per frame, FrameTime in milliseconds and optional GameThread, RenderThread and GPU in milliseconds. Trim metadata and warmup in a copy. Keep all hitches inside the route. If Unreal uses other column names, map them only after verifying units. Repeated headers are accepted. Do not concatenate runs.

    python -B -m unittest
    python -B frame_budget.py baseline.csv --fps 60
    python -B frame_budget.py baseline.csv candidate.csv --fps 60

Use the actual approved target in place of 60. Comparison requires at least 60 seconds each and duration within 5% of baseline. The tool cannot verify matched routes. Use the single-file mode for shorter diagnostic samples only.

The report contains aggregate numbers. Average FPS is total frames divided by seconds. The 1% low is 1000 divided by the mean of the slowest 1% of frame times rounded up to whole frames. P99 is nearest rank. Frames exactly on budget pass. Deltas subtract baseline from candidate. The percentage delta is in percentage points. Lower p99 and fewer missed budgets are favorable. Per-channel p99 values may occur on different frames. Use Unreal Insights for attribution. No automatic graphics approval.
