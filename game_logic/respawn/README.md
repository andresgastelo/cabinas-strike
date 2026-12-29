# Simultaneous FFA respawns

Run both C++17 tests from this directory with assertions enabled.

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic RespawnTest.cpp -o single_test
    ./single_test
    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic RespawnBatchTest.cpp -o batch_test
    ./batch_test

On the authoritative server, build one bounded pool of physically disjoint, unreserved spawn volumes. Shuffle the pool once per tick with server randomness. Keep the same column order for every player. Use one row per waiting player with a captured life ID in the adapter. Prioritize longer waits, randomizing ties. Populate death distances in centimeters per player and use current floor, capsule and bounds checks.

PlanRespawns returns a maximum number of assignments within the supplied pool. Earlier matched players keep an assignment but their slot may change. Randomized ordering does not imply uniform sampling of all possible matchings. Reject the batch if row lengths disagree. Retry unassigned players with fresh probes. Reserve all final choices before issuing any spawn. Recheck life ID, eligibility and collision immediately before placement, disable automatic relocation into another slot and commit the new life only on success. Release reservations on failure or cancellation.

After local clearance on V, in a disposable two-client FFA match arrange simultaneous deaths. Give one player two valid points and the other only the first point. At five seconds expect two distinct spawns. Repeat with just one safe point and verify the second player waits. Block one reserved point before placement and verify no duplicate life or score event. Test both arrival orders. This portable planner does not perform engine collision checks or replication.
