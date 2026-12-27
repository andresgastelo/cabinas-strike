# Combi and bus occupancy

Portable C++17 implementation of the vehicle rules in docs/MASTER_RULES.md. Run with assertions enabled from this folder.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic TransitTest.cpp -o transit_test
    ./transit_test

On the server, assign stable passenger socket indices 0 through 63. Exclude driver, disabled and reserved slots. Draw a count index uniformly from zero through min(5, usable count) minus one. For that index plus one passengers draw ranks uniformly from zero to remaining count minus one, removing one slot each time. Zero usable seats yields no plan. Defer that vehicle spawn or select another layout.

Create one Occupancy per vehicle session from successfully seated NPCs. Keep the mapping to actors stable. Report departures before takeover. Replace the session on reseating and reject stale callbacks by vehicle session ID in the engine adapter. After confirmed takeover, pass a designer-configured small resistance percentage and uniform 0–99 roll. No probability is baked in. Dispatch one flee request per returned passenger and the separate driver action. A missing result means invalid input or a repeated commit. Keep movement and safe exit retries in the engine adapter.

After local clearance on V, test one full combi and one partly occupied bus. Remove one passenger before takeover, then replay the same event. Verify one exit per remaining passenger, none for the departed actor, one driver response and no duplicate AI actions. Record any blocked exits. Engine integration and navigation checks remain pending.
