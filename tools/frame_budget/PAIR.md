# PERF-PAIR strict frame comparison

Use the input conventions in README.md and SYNC.md. Keep all files on V on EL-ROBLE. Record two or more warmed traversals per build per mode. Keep the same camera route, crowd seed, resolution, hardware and settings except the single reversible change. Alternate run order to reduce thermal bias. Supply captures in matched trial order. Verify units, provenance and route manually. Never pass a proxy as UE gameplay.

    python -B paired_review.py --source ue --fps 144 --default-base d1.csv d2.csv --sync-base s1.csv s2.csv --default-new n1.csv n2.csv --sync-new t1.csv t2.csv

144 is illustrative. Use the predeclared target. Each argument group needs separate files. The report compares baseline and candidate within each mode, without pooling. Any candidate default miss is flagged even if the baseline also missed. Either mode is flagged for any worsening in missed frames, miss percentage, longest miss streak, p99 or worst frame milliseconds, average FPS or 1% low FPS. No noise tolerance is applied. Review flags against repeat variability before attributing cause. An unchanged driver-sync miss is visible in the metrics but does not itself trigger the default zero-miss rule.

Exit 0 means no monitored regression or default miss. Exit 1 means flagged trials. Exit 2 means invalid inputs or inconclusive evidence including proxy data, captures below 60 seconds, duration mismatch above 5% or mismatched channels. Check both counts if inconclusive and flagged trials coexist. These codes never confer graphics approval. Share only aggregate numbers. Keep filesystem errors and raw capture details private.
