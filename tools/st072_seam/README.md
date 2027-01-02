# ST_072 ground seam review

After V clearance and independent confirmation of a visible seam in gameplay,
use a private V scratch copy. Keep assets unchanged. Pick a short line across
the join and mark the seam as index 0. Before capture record build, location,
spacing, sample count on each side, trace channel and thresholds locally.
Use equal horizontal spacing and world Z centimeters. For each approach
independently trace down at identical fixed XY marks using the same vertical
range, floor channel and streaming conditions. Exclude moving props and pawns.
Do not reverse a single recording to manufacture the second approach.

Use two private UTF-8 CSVs. Each starts with a metadata row in this order.

    transect_v1,center_x,center_y,stride_x,stride_y,top_z,bottom_z,world_path,channel

All six coordinates use centimeters. Both passes must match exactly.
Recapture older files without metadata. Never infer missing fields.
Keep world paths private and verify the build and streaming state manually.
The second row is the header index,ground_z_cm and one row per mark.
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

## Editor capture

After V clearance, review capture_seam.py and import it from a disposable
V copy with Python bytecode disabled. In the editor world identify the
verified floor-only TraceTypeQuery channel for simple collision. Check
that the intended cells are loaded. Use world centimeters throughout.
Center is the XY join and stride is the XY displacement per mark. Top
and bottom are absolute Z limits. Example with locally measured variables:

    from capture_seam import export
    export(r"V:\Review\out.csv", center, stride, 10, top, bottom, False, channel)

Approach independently from the opposite side, verify streaming again,
then repeat with a fresh filename and True. Keep stride unchanged. Each
call makes a static editor sweep in index order. It does not move the
player or reproduce runtime streaming. Existing files cannot be replaced.
Check a known flat surface and a known void first. Confirm 21 rows per
sweep plus the metadata and header rows. Compare using seam.py and verify in gameplay.
Run python -B -m unittest in this directory for the synthetic checks.

## Locating a failed crossing locally

Add --local-details to the seam.py command only for private review on V.
Each finding gives signed station indices in the original forward frame.
Equal start and end mark one station. Adjacent indices bound a step.
For example, a reverse step from -2 to -1 means inspect that interval
while walking from -1 toward -2. A disagreement implicates the pair
without assigning fault. Count a shared step once. If one trace misses,
the other can still reveal a step. Return to the same camera and spacing
after a correction. Share only default aggregate output.

## Comparing a repair

In a disposable V review copy, use four distinct files from independent
captures. Preserve the baseline. Verify build identity, streaming and
the intended single change locally. Use the original thresholds for both
pairs. Example with illustrative limits only:

    python -B repair.py old-forward.csv old-reverse.csv new-forward.csv new-reverse.csv --half 10 --step-cm 3 --drift-cm 1

The report matches each missing hit and step by direction and index.
A step seen in both directions counts twice here. A disagreement counts
once per station. A moved step therefore clears one interval and introduces
another even when totals match. Obscured findings lack a required hit
after the change. Newly observable findings lacked one before. Neither
proves a fix or a regression. Persistent findings can still change severity.
Use seam.py --local-details on each pair to locate issues privately.

Exit 2 means invalid inputs, 1 means findings remain and 0 means no flags
remain in the second pair. A clean baseline and repeat do not prove a
repair. Confirm visually in both directions at walking speed.

For repairs with a known vertical tolerance, add `--max-shift-cm N` to
repair.py. A uniformly raised or lowered surface can still look flat in
both directions. Each station exceeding N on either matched approach
counts once in shifted_stations and causes exit 1. Equality passes.
Missing hits have no measurable shift and retain normal missing-hit
checks. The remaining count still covers only after-capture defects.
Omit the option when no displacement budget has been agreed.

For a private walk-through checklist, add `--local-details` alongside
`--max-shift-cm` in repair.py. Each shift_details entry uses the original
station index in forward order. Positive delta_cm means the floor rose,
negative means it fell. Only approaches with two hits exceeding the change
budget appear. Keep station details local on V and share aggregate counts only.

### Incomplete vertical comparisons

With `--max-shift-cm`, unmeasured_approaches counts station and direction
pairs missing a hit before or after repair. Two misses in the same pair
count once. A restored floor can clear a gap while its displacement remains
unknown. Exit 3 means incomplete evidence with no detected failure. Review
the missing baseline against an independent reference before signing off.
Known defects or excessive shifts take precedence (1). Invalid input returns
2. Only a complete clean comparison returns 0 with this option enabled.
Without a shift budget the original defect-only behavior is unchanged.

Keep capture_seam.py beside seam.py for offline review. Both use the same
station calculation before tracing or accepting CSV heights. If adjacent
XY positions coincide at Python float precision or a position overflows,
discard the transect and check the origin, units and stride. This preflight
does not establish UE collision precision. Importing the helper offline
does not load Unreal.

Editor export now builds the complete set of Unreal vectors before tracing.
It rejects duplicate horizontal marks, nonfinite endpoints and rays that
are no longer vertical and downward after conversion. The ground helper
takes converted vectors directly. CSV metadata still describes the requested
grid. This check cannot detect additional rounding inside collision queries.

### Sampled incline

Use seam.py with optional `--max-slope-deg` and an agreed limit in
[0, 90). The steep_intervals count flags either approach once per interval
using absolute rise and horizontal XY distance. Equality passes. Missing
hits interrupt the calculation. Step and slope findings can overlap.
Use `--local-details` on V to locate the approach. This measures average
incline along the sample line. Only a UE walk test can confirm traversal
over a ledge or cross-slope between samples. Pass the same
`--max-slope-deg` to repair.py to include steep intervals in both captures.
Repair totals count each affected approach separately. An interval hidden
by a new miss is obscured, and one exposed by a restored hit is newly
observable. Omit the option to keep the original totals.

### Cross-track floor support

Run support.py with six independent CSVs in this order. Supply the center
forward and reverse pair, then the positive normal pair, then the negative
normal pair. Shift the center by plus or minus the chosen offset times
(-dy, dx) divided by stride length. Keep stride unchanged. Origin error
must be within 1e-8 times the offset. Use --half for the half count,
--offset-cm for the positive probe distance from center, --spread-cm for
the maximum height range across each approach and --drift-cm for the
allowed disagreement between approaches. Choose these from the reviewed
player footprint and movement settings. Counts can overlap. Exit 1 flags
missing, unstable or uneven support and 2 means invalid evidence.
See combined path review below. Three lines cannot prove
full capsule clearance or rule out holes between probes.

Optionally supply `--max-cross-slope-deg` in [0, 90) to support.py.
Each approach compares the center with each edge using the horizontal
distance between the requested marks at that station. Either side can
flag steep_cross_stations once per station, even within the spread limit.
Equality passes. A missing center prevents that approach from measuring
either slope and still flags missing support. All runs now check the
offset tolerance at every mark. Sampled angles cannot establish the
collision normal between marks.

For oblique ramps, add `--max-diagonal-slope-deg` in [0, 90) to support.py.
Both diagonals between adjacent center and edge marks are checked on each
side, independently for forward and reverse captures. The report counts
each affected station interval once in steep_diagonal_intervals. Missing
endpoints skip that diagonal and still flag missing support. This samples
additional directions without predicting the steepest possible direction.

### Combined path review

Supply --step-cm to support.py to run the longitudinal seam checks on
all three capture pairs in the same pass. Add --max-slope-deg for the
longitudinal incline limit. Combine with --max-cross-slope-deg and
--max-diagonal-slope-deg to check all sampled directions. A step spanning
the full path can be level across its width and still block movement.
Center, positive normal and negative normal counts remain separate.
An interval flagged in both approaches counts once per line. Any finding
returns 1. Use seam.py on the affected pair for private station details.
Omitting both longitudinal options preserves the support-only report.

### Fixed offline path regression

From the review directory run `python -B -m unittest test_path_matrix`.
The test creates six temporary synthetic CSVs beside the test in a private
scratch copy. Use V only on EL-ROBLE. It checks 72 cases across three
lines, two directions, three positions and four hit outcomes. Each case
compares the combined report with all three single-line reviews and
independent expected counts. The synthetic limits are test fixtures only.

### Oblique floor planes

Use `--max-plane-slope-deg` in [0, 90) to check inclines between sampled
directions. For each approach and each center-to-edge cell, support.py
fits a plane through each set of three valid corners. Either side can
flag steep_plane_intervals once per interval. Equality passes. Missing
corners still count as missing support. This conservative screen covers
both possible triangulations. Confirm flagged slopes against actual
collision geometry before deciding on repairs.

With `--max-plane-slope-deg`, add `--local-plane-details` only for private
review on V. The plane_findings list gives signed station indices, side,
approach and the steepest flagged triangle angle in degrees for each
affected side and approach. Multiple entries can describe one interval.
Keep this output local. Omit the flag for shareable counts.

### Reviewing repair changes locally

Add `--local-changes` to repair.py for a private list of findings by
kind, signed station range, approach and repair status. A slope moving
between approaches appears as cleared on one and introduced on the other.
A missing endpoint can obscure a prior failure without proving a repair.
Disagreements use both approaches. This option works independently of the
shift threshold and leaves exit codes unchanged. Keep details on V and
omit both local flags when sharing counts.
