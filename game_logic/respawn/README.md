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
