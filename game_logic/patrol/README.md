# City patrol allocation

Use one authoritative city roster across streaming cells. Calculate the 7% target once across all city NPCs. Exclude players. After confirmed departures, pass the desired total, retained total and retained officers to PlanPatrol. Include pending reservations exactly once in the retained counts. Reject an invalid snapshot and refresh it.

For 100 NPCs with 99 retained and five officers, the only vacancy goes to patrol. The roster remains one officer short until another slot opens. If eight officers remain, fill vacancies with other NPCs and report one excess officer. Keep visible NPCs in their existing roles.

Construct PatrolBatch from a successful plan. While slots remain, pass Take a uniform integer from zero through Remaining() minus one. Reserve each assigned role before replanning. On failed spawns release the reservation and rebuild from current counts, discarding unused draws.

Run from this directory with assertions enabled.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic PatrolPlanTest.cpp -o patrol-test
    ./patrol-test

UE integration is pending. After recovery approval, test two streaming cells on V: with 50 NPCs each. Expect seven officers overall. Unload and refill one cell and verify retained roles stay unchanged and canceled reservations are replaced once.

## Dispatch and backup

Keep one PatrolDispatch per authoritative world outside streaming cells.
Supply only open incidents with unique world-lifetime IDs. Use stable
officer IDs and fresh route times appropriate to foot, moto or cruiser.
Exclude unavailable actors and mark failed paths unreachable. Dispatch
uses existing officers without changing the city quota. Equal times
favor the lower ID for reproducibility.

Request one responder at a time with the desired total including backup.
An empty result issues no orders. Check Current before dispatching delayed
orders. Release the exact assignment after a failed route or confirmed
departure. Once the incident ends, stop its orders and Resolve it. The
incident owner must discard late requests for closed incidents.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic PatrolDispatchTest.cpp -o dispatch-test
    ./dispatch-test

After V clearance, test two simultaneous incidents on a disposable San
Miguel map with a blocked street. Verify distinct reachable officers,
one additional responder when requested, and no change in city patrol
count. Close one incident and verify the other response continues.

### Incident lifetime

Call Open once when the server confirms a new incident. Keep the returned
ID with that incident and pass it to every Request and Resolve callback.
Never open an incident from a route completion or delayed backup request.
Resolve even when no officer was assigned. Unknown and closed IDs cannot
reserve officers. Keep the same dispatcher across streaming cells and
discard callbacks through a weak world owner on teardown.

After V clearance, delay a backup path result until after incident closure
and officer reassignment. Expect no extra dispatch and no cancellation
of the new assignment when the old closure event is replayed.

## Simultaneous calls

Before requesting backup, submit one Cover batch per server snapshot
in priority order. Include one row per open incident with current route
estimates. Closed or duplicate calls and duplicate officer IDs in a row
invalidate the batch. Existing assignments stay fixed. Cover maximizes
newly covered calls, favoring earlier rows in contention. Calls sharing reachable officers form groups, including indirect links
through spare officers. Each group of up to eight new leads minimizes
summed route seconds independently. Larger groups retain the coverage
matching without disabling optimization elsewhere. Existing assignments stay fixed. If all sums
overflow, retain the original matching. This objective does not minimize
the slowest arrival.
Dispatch only returned current tickets and refresh unmatched calls later.

After V clearance, place two incidents on opposite sides of a blocked
street in a disposable San Miguel session. Officer 1 reaches either and
is fastest to A. Officer 2 reaches only A. Submit A first and expect
officer 2 at A and officer 1 at B. Repeat without duplicating orders.

After V clearance, profile an eight-call batch with realistic UE paths.
For a controlled two-call trial give A times of 1 and 2 seconds and B
times of 2 and 90 seconds in officer order. Expect officer 2 on A and
officer 1 on B for four estimated seconds total. Record actual arrival
times separately and verify both incidents retain coverage.

Repeat the two-call timing trial with seven unrelated incidents whose
officers cannot reach either original call. All nine calls should receive
distinct leads and the original pair should retain its four-second sum.
Profile the full batch in UE before enabling this on a live server.

## Simultaneous backup requests

Run Cover first. Submit only incidents authorized for backup to Reinforce
with the current route snapshot. Its default round adds one officer to
calls with exactly one responder. Pass 2 for a separately requested third
responder. Process rounds in ascending order. Each round maximizes the
number of eligible incidents receiving one additional officer. Existing
assignments stay fixed. After departures recalculate demand before retrying.
This does not reserve units for future incidents.

After V clearance, keep two leads active and request backup together.
Give A two reachable spare units and B only the faster of those two.
Expect both incidents to receive backup and both original leads to stay.
Replay the first round with another spare and verify no extra order.

## Issuing AI orders

Call Issue(ticket, probe, send) on the server game thread for each new
assignment. Both callbacks are synchronous and must not throw. Probe
returns a fresh Candidate for this officer and incident. Check the actor,
current role and route, excluding the ticket's own reservation from busy
checks. Send returns true only when AI accepts the order. A rejected
order or invalid route releases that reservation for replanning.

Duplicate or stale callbacks return false without cancelling live work.
Never release solely because Issue returned false. Release accepted
tickets on confirmed departure or route failure. The engine owner must
stop movement if an incident closes during dispatch.

After V clearance, block a route between allocation and dispatch in UE.
Require no order to the blocked officer, one accepted replacement order
and no repeat movement command on replay.

## Fixed offline patrol suite

After V clearance review a disposable copy of the runner and its eleven
pinned inputs. From a configured MSVC shell with an existing separate
V scratch directory run

    python -B test_patrol_runner.py
    python -I run_patrol.py V:/scratch

Require nine passes and exit zero. Keep diagnostics private. On Linux
use a local scratch path and optionally --ubsan. The runner normalizes
CRLF and rejects missing or modified inputs before building. It does
not download files, schedule jobs or change the game project.

PatrolFlowTest runs 256 two-incident trials. Block one assigned route
before orders are issued, replace the unavailable lead, replay its stale
order, request both backups and close the calls independently. Reproduce
in UE with seven officers among 100 NPCs. Expect four distinct movement
orders, none to the blocked unit, and the second incident still active
when the first closes.
