# Vehicle roster lifetime

This integration draft depends on two unmerged headers. In a reviewed V-only scratch copy provide the following sibling directories under game_logic.

* transit/Transit.h from #33 at 7947d771767f4acdacb4ee96886381fefed83491
* traffic_plates/PlateRegistry.h from #34 at d9c4d8acd38cd5665aebd6fb2ccde2fb9e05f9f3

From game_logic/vehicle_sessions with C++17 and assertions enabled run

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic -I../traffic_plates -I../transit VehicleSessionsTest.cpp -o sessions_test
    ./sessions_test

Use one server game-thread owner per world. Begin assumes a new NPC driver and bus or combi passengers. Capture the returned ticket in every callback. Report failed seat spawns as departures. Keep actor mappings and tickets outside streaming cells. Reattach existing actors on reload without calling Begin. Only dispatch Takeover after gameplay confirms success. EndRoster after teardown, retaining the plate and last ticket. Retire permanently with the current ticket, even between groups. Never reuse vehicle IDs.

Tickets are local to one world lifetime. Bind callbacks through a weak owner reference and discard them on world teardown. Plates() exposes only plate bindings. Persisting active riders and takeover state across save/load requires separate engine work.

After local clearance, replace a bus roster while delaying its first departure callback. Deliver that callback and a stale retirement after the replacement. Verify all new occupants remain, one takeover response occurs, and the plate stays unchanged. End the second roster and retire the empty vehicle. Only then should its plate become available.
