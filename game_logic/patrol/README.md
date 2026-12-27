# City patrol allocation

Use one authoritative city roster across streaming cells. Calculate the 7% target once across all city NPCs. Exclude players. After confirmed departures, pass the desired total, retained total and retained officers to PlanPatrol. Include pending reservations exactly once in the retained counts. Reject an invalid snapshot and refresh it.

For 100 NPCs with 99 retained and five officers, the only vacancy goes to patrol. The roster remains one officer short until another slot opens. If eight officers remain, fill vacancies with other NPCs and report one excess officer. Keep visible NPCs in their existing roles.

Construct PatrolBatch from a successful plan. While slots remain, pass Take a uniform integer from zero through Remaining() minus one. Reserve each assigned role before replanning. On failed spawns release the reservation and rebuild from current counts, discarding unused draws.

Run from this directory with assertions enabled.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic PatrolPlanTest.cpp -o patrol-test
    ./patrol-test

UE integration is pending. After recovery approval, test two streaming cells on V: with 50 NPCs each. Expect seven officers overall. Unload and refill one cell and verify retained roles stay unchanged and canceled reservations are replaced once.
