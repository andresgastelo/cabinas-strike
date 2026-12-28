# Combi and bus occupancy

Portable C++17 implementation of the vehicle rules in docs/MASTER_RULES.md. Run with assertions enabled from this folder.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic TransitTest.cpp -o transit_test
    ./transit_test

On the server, assign stable passenger socket indices 0 through 63. Exclude driver, disabled and reserved slots. Draw a count index uniformly from zero through min(5, usable count) minus one. For that index plus one passengers draw ranks uniformly from zero to remaining count minus one, removing one slot each time. Zero usable seats yields no plan. Defer that vehicle spawn or select another layout.

Create one Occupancy per vehicle session from successfully seated NPCs. Keep the mapping to actors stable. Report departures before takeover. Replace the session on reseating and reject stale callbacks by vehicle session ID in the engine adapter. After confirmed takeover, pass a designer-configured small resistance percentage and uniform 0–99 roll. No probability is baked in. Dispatch one flee request per returned passenger and the separate driver action. A missing result means invalid input or a repeated commit. Keep movement and safe exit retries in the engine adapter.

After local clearance on V, test one full combi and one partly occupied bus. Remove one passenger before takeover, then replay the same event. Verify one exit per remaining passenger, none for the departed actor, one driver response and no duplicate AI actions. Record any blocked exits. Engine integration and navigation checks remain pending.

## Save and reload

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic SaveTest.cpp -o save_test
    ./save_test

Occupancy::Save returns an optional 18-byte record. Byte 0 is version 1. Byte 1 stores driver presence in bit 0 and takeover committed in bit 1. Bytes 2–9 hold the persistent nonzero vehicle ID and bytes 10–17 hold the occupied passenger mask, both little endian. Load requires the exact record length, matching vehicle ID and current usable passenger slots. Check for an empty result before replacing any existing state.

Keep one record per active roster in a consistent world snapshot. Save after dispatch completes, alongside stable seat mappings, rider identities, AI state and plate bindings. The record alone cannot identify an older save of the same vehicle or detect arbitrary corruption. No active roster and an active roster with zero remaining passengers are distinct. Do not restore stale callbacks.

After local clearance on V, test one save after a passenger leaves and another after a successful takeover. Verify the departed rider stays absent and the second save emits no duplicate AI reactions. The UE save adapter and actor restoration are pending.

## Restore rider identities

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic RiderRestoreTest.cpp -o rider_test
    ./rider_test

Save a SavedRoster with each active occupancy record, using stable NPC IDs and seat indices from the same simulation tick. In the UE adapter decode all records before calling PrepareRiders. Supply the expected active vehicle layouts independently and restrict availableRiders to actors eligible for attachment. Preserve duplicate rows until validation. Zero driver means absent. A missing seat in RiderLocation denotes the driver, distinct from passenger seat zero.

On failure keep the live world unchanged. On success stage attachments from the returned index and restore the associated occupancy records without firing gameplay events. Actor resolution, rollback on attachment failure, save serialization and AI state belong to the engine adapter. This validates consistency only. A swap of two otherwise valid IDs cannot be detected without independent evidence.

On V after clearance, reload two vehicles with distinguishable riders, one previously departed rider and one committed takeover. Compare each actor ID and seat to the pre-save snapshot. Expect no departed actor or replay. In a separate test copy duplicate a driver ID across vehicles and verify rejection before either vehicle changes.
