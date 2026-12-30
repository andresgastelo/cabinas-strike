# ST_072 ground seam review

After V clearance and independent confirmation of a visible seam in gameplay,
use a private V scratch copy. Keep assets unchanged. Pick a short line across
the join and mark the seam as index 0. Before capture record build, location,
spacing, sample count on each side, trace channel and thresholds locally.
Use equal horizontal spacing and world Z centimeters. For each approach
independently trace down at identical fixed XY marks using the same vertical
range, floor channel and streaming conditions. Exclude moving props and pawns.
Do not reverse a single recording to manufacture the second approach.

Use two UTF-8 CSVs with header index,ground_z_cm and one row per mark.
For half=10 the first file runs from -10 through 10 and the second from
10 through -10. Keep the same index at each location. Write MISS for no hit.
Example values below illustrate usage only. Choose step limits appropriate
to the spacing and intended grade, and drift limits for repeatability.

    python -B -m unittest test_seam
    python -B seam.py forward.csv reverse.csv --half 10 --step-cm 3 --drift-cm 1

Exit 2 means invalid evidence. Exit 1 flags missing stations, opposing heights
differing beyond drift, or adjacent steps beyond the limit in either pass.
Each interval counts once. Missing samples are never bridged. Exit 0 means
no sampled flags. Inspect both approaches visually and walk the join in UE.
Narrow gaps, texture seams and collision between marks can escape detection.
The checker cannot verify capture provenance. Share aggregate counts only.
