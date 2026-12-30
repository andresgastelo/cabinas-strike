# Simultaneous FFA respawns

Run both C++17 tests from this directory with assertions enabled.

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic RespawnTest.cpp -o single_test
    ./single_test
    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic RespawnBatchTest.cpp -o batch_test
    ./batch_test

On the authoritative server, build one bounded pool of physically disjoint, unreserved spawn volumes. Shuffle the pool once per tick with server randomness. Keep the same column order for every player. Use one row per waiting player with a captured life ID in the adapter. Prioritize longer waits, randomizing ties. Populate death distances in centimeters per player and use current floor, capsule and bounds checks.

PlanRespawns returns a maximum number of assignments within the supplied pool. Earlier matched players keep an assignment but their slot may change. Randomized ordering does not imply uniform sampling of all possible matchings. Reject the batch if row lengths disagree. Retry unassigned players with fresh probes. Reserve all final choices before issuing any spawn. Recheck life ID, eligibility and collision immediately before placement, disable automatic relocation into another slot and commit the new life only on success. Release reservations on failure or cancellation.

After local clearance on V, in a disposable two-client FFA match arrange simultaneous deaths. Give one player two valid points and the other only the first point. At five seconds expect two distinct spawns. Repeat with just one safe point and verify the second player waits. Block one reserved point before placement and verify no duplicate life or score event. Test both arrival orders. This portable planner does not perform engine collision checks or replication.

## Cross-tick reservations

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic SpawnReservationsTest.cpp -o reservation_test
    ./reservation_test

Keep one SpawnReservations instance per authoritative match. Assign nonzero session and spawn-volume IDs that cannot be reused in that match. A session has increasing life IDs. Keep the physical slot mapping stable across streaming. Never alias the same volume under multiple IDs. Include pending volumes when checking disjointness. Supply only current dead lives from the server. Order longest waits first.

Call Reserve with aligned player rows and slot columns. A missing result rejects the entire batch. An empty ticket list means no new assignments. Retain each ticket until the matching operation finishes. Before any placement, check the match owner, Current(ticket), dead life, slot mapping and live collision. After successful placement and life commit call Finish(ticket,true). Ensure the new pawn blocks subsequent probes before releasing the reservation. On failed placement, disconnect, cancellation or timeout, stop the operation and call Finish(ticket,false). There is no automatic expiry. Ignore stale callbacks and discard all tickets on match teardown.

After V-only clearance, delay one client's placement by a tick and reverse the two slot IDs in the next snapshot. The other client must use the remaining spot. Fail and retry the first placement, then deliver the old completion. Confirm the replacement stays reserved, only one pawn appears and the same dead life cannot spawn again.

## Overlapping candidate volumes

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic SpawnSpaceTest.cpp -o spawn_space_test
    ./spawn_space_test

Use SpatialReservations as the single match owner instead of SpawnReservations when candidate volumes may intersect. Supply world-space upright capsule centers in cm and scaled dimensions large enough for every eligible pawn. Use the same coordinate frame for pending and current volumes. Cancel outstanding work before rebasing coordinates. Include any safety margin in both radius and half height. Tangency counts as a conflict.

The wrapper excludes locations touching pending capsules even when their IDs differ or a prior location has streamed out. For batches beyond the small-pool limits below, conflicts inside a tentative batch are handled as follows. Within each attempt, earlier assigned rows win and conflicting columns are removed before retrying. This conservative policy can defer players even when another arrangement would fit more. Keep pools bounded and prioritize longer waits. Only dispatch returned tickets. Continue to check live geometry immediately before placement and release on cancellation.

After V clearance in a two-client UE test use three points at X 0, 70 and 200 cm with equal Y and Z, radius 40 cm and half height 90 cm. Expect the first and third points. Keep the first pending and offer the second alone next tick. Expect no assignment. Cancel the first and retry. Verify a stale cancellation cannot release the new reservation. Repeat with separate floors and validate floor and ceiling collision independently.

## Small overlapping pools

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic ConflictTest.cpp -o conflict_test
    ./conflict_test

With at most eight candidate volumes and 16 waiting players, compare maximal disjoint subsets before reserving. Prefer maximum simultaneous placements, then earlier waiting rows. Shuffle the input slots and supply longest waits first. The search checks at most 255 nonempty subsets. Larger inputs keep conservative conflict removal. The cutoffs bound work and require profiling before tuning.

On V after clearance place three test volumes at X 70, 0 and 140 cm with 40 cm radii. Make all three safe for two waiting players. Expect the two outer points in all six input orders. Keep the middle point pending in a separate trial and confirm both outer points remain unavailable until release. Record server frame cost at the search limit.

## Spawn planner microbenchmark

    g++ -std=c++17 -O2 SpawnBenchmark.cpp -o benchmark
    ./benchmark

Run the same benchmark source alongside the headers from #55 and this revision in separate scratch directories. Alternate three pairs using the same compiler and machine. Each line gives mode, assignment checksum and mean microseconds per batch over 10,000 iterations. Compare checksums before comparing the median of the three means. Mode 0 uses eight disjoint spots. Mode 1 uses three isolated clusters of 3, 3 and 2 with every player eligible. Mode 2 uses the clusters with seeded sparse eligibility and includes random generation cost. All modes use 16 players and a fresh reservation book per batch.

The small-pool search skips disjoint pools, restores original probe bits for each trial and stops when the theoretical placement bound and earliest possible player priority are both reached. The fixed storage assumes the existing eight-slot and 16-player limits. Update storage and bit widths before raising limits. Measure live server costs separately using Unreal Insights after V-only clearance.

### Optional Unreal floor probe

On the server game thread call Cabinas::ProbeSpawn for each candidate before
reservation and again before placement. Use the exact scaled upright capsule
center and dimensions, authoritative bounds and death distance, a verified
pawn collision profile and a floor channel that ignores pawns and transient
props. Release and replan if the second probe fails. Nine rays sample the
center and a ring, so narrow holes between samples can escape detection.
Measure query cost before enabling large batches.

Portable regression from this directory:

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic SpawnFloorTest.cpp -o /tmp/floor-test && /tmp/floor-test

Pending approved V-only UE validation in an isolated test world (Core,
CoreUObject, Engine, PhysicsCore): include UnrealSpawnProbe.h and try radius
40 cm, half-height 90 cm, center Z 92 cm and FloorLimits{12,10,.75,.75}.
Expect a flat floor at Z 0 to pass. Remove support under one ring sample,
add a blocking ceiling or lower the floor by 20 cm in separate trials.
Each must reject the spot and allow a clear alternative. Repeat on San Miguel
without saving changes to original assets.

Immediately before placement, call SpatialReservations::Recheck(ticket,
exclusionCm, probe) on the game thread with the authoritative exclusion
distance and a synchronous probe returning SpawnCandidate for the supplied
volume. Verify the session is still dead on that life first, cancelling
obsolete tickets. An empty result means skip placement. Unsafe probes
release their ticket for replanning, and stale callbacks leave replacements
alone. On success use the returned capsule without yielding, then call
Finish(ticket, placed) with the actual placement result. Recheck alone
does not consume a life or guarantee exactly one placement across callers.

For synchronous server placement prefer TryPlace(ticket, exclusionCm, probe,
commit) instead of separate Recheck and Finish calls. On the game thread,
supply nonthrowing callbacks. Probe returns fresh SpawnCandidate data.
Commit receives DeadPlayer and the held SpawnVolume, verifies that exact
dead life is still eligible, places and possesses the pawn and updates
authoritative life state. Return true only on full success. Roll back
partial work before returning false. Neither callback may yield.

Current reports false during both callbacks to prevent nested consumption.
The book keeps the slot occupied until TryPlace finishes. Failure permits
a new reservation. A duplicate callback returns false without changing
the outer attempt, so never undo another attempt based on false alone.

### Contested spawn priority

Use ReserveLongestWaiting from SpawnPriority.h when building the server
batch from unordered sessions. Pass one WaitingSpawn per dead life, the
shared shuffled volume list and a persistent server random generator.
Measure elapsed seconds from the original death, including retries.
Longer waits take precedence within the planner's matching rules. Exact
ties use a fresh shuffle. Invalid timers cannot win a slot. Apply every
ticket by session and life, never by its position in the input list.

On V after clearance, contest one safe point with waits of 5 and 12
seconds in both input orders. Expect the 12-second player first. Block
that player's point alone and verify the other player can still spawn.

### Randomizing a map-ordered pool

Use ReserveRandomPool in SpawnPool.h for a server snapshot in stable map
order. Supply each player's points in that same order and a persistent
server RNG. The helper shuffles entire columns together once per batch,
then applies longest-wait priority. Skip the manual shuffle in this path.
Ticket slots remain map IDs. This randomizes preference among supplied
locations without promising equal odds across constrained matchings.

On V after clearance, repeat a solo respawn with four disjoint safe
locations on San Miguel. Check that selection varies. Then exclude three
points by death distance and verify only the remaining ID is chosen.

### Fixed offline respawn suite

Use a reviewed copy of this directory and an existing scratch directory
outside the checkout. On EL-ROBLE use only a cleared disposable V workspace
and V scratch after hardware verification. Review the runner and test
sources before use. This adds no scheduled jobs or network downloads.

    python -I run_respawns.py V:/scratch

Windows defaults to cl in a configured developer shell. Linux defaults to
g++ and supports --ubsan with a local scratch path. Require exit zero and
SUMMARY passed=10 failed=0 total=10. Keep diagnostics private. The runner
stages seven portable headers and ten test sources from PR #61 with fixed
SHA-256 checks before compiling. Changes require review and updated pins.
Extra files, the benchmark and the Unreal adapter are excluded.

In a disposable review copy, python -B test_runner.py checks CRLF handling,
extra files and rejection of missing or changed inputs before compiler launch.
