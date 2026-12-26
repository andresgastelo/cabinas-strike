# PERF-SYNC handoff

Follow README.md for CSV units, warmup and private V-only capture handling. Use a single build, route, scene density, cap, FPS target and resolution. Change only sync mode. Alternate run order to control thermal bias. Pair by argument position. Label synthetic or non-engine data proxy. Replace the example target with the approved target.

    python -B sync_review.py --source ue --fps 144 --default d1.csv d2.csv --sync s1.csv s2.csv

Only the JSON output is suitable for aggregate review. Errors can contain filenames. Distinct files are required. Short runs, proxies, mismatched channels and durations differing by more than 5% suppress deltas. Verify route and build manually. There is no automatic pass decision. Never pool separate runs or use proxy results to certify gameplay.

A burst is one uninterrupted sequence of frames strictly over budget. Worst frame is the first maximum, numbered from one. Concurrent counts can overlap. Missing channels mean unknown. Misses without a measured channel overrun may involve waits or missing measurements. GPU frame alignment must be checked in Unreal Insights before drawing conclusions. Preserve the failing trace locally.
