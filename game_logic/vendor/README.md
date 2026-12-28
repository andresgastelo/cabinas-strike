# Street vendor purchases

Portable C++17 transaction for the health and stamina rule in docs/MASTER_RULES.md. Prices, amounts and ranges belong to server data. Example test prices are fixtures. A partial refill costs one full item. Full meters, dead buyers and rejected requests cost nothing. Weapons and armor have no purchase path.

For Unreal integration resolve the buyer from the connection. Bind requests to the current session, pawn life and vendor instance. Use a single ordered request stream per buyer across all vendors. Validate the expected sequence before calling Buy and reject jumps. Never accept prices, amounts or reachability from the client. Resolve the product against the current catalog, check life, range and line of sight on the server, then call once on the game thread. Retain lastRequest across respawn. Do not wrap sequence IDs. Replicate authoritative balances and meters together with the response. Keep death loot separate.

From a scratch copy run g++ -std=c++17 -Wall -Wextra -Werror -pedantic VendorTest.cpp -o vendor-test and run the executable. On EL-ROBLE use a V-only scratch directory and cl /std:c++17 /EHsc VendorTest.cpp with assertions enabled. After recovery, test two players at one stall and the heladero, blocked line of sight, a vendor despawn and duplicate requests across respawn. Verify Spanish feedback, no duplicated charges and no revival through purchases.

## Sprint and vendor stamina

Compile from this directory with assertions enabled.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic SprintTest.cpp -o sprint_test
    ./sprint_test

Keep one Sprint per living pawn and share the authoritative Buyer meter with vendor transactions. Reset Sprint on respawn. Keep Tuning constant for the life. Derive elapsed milliseconds from differences of cumulative simulation timestamps to avoid per-frame rounding losses. Split steps at input, movement eligibility and purchase events. Pass server-validated movement eligibility as canSprint. A missing result rejects invalid tuning, meters or dead players.

Use sprintMs for the sprint portion of this step and normal movement for the remainder. The meter spends whole points after their funded time elapses. Partial drain survives interruptions. Rest must first recover partial drain, rounded up to a millisecond. Resuming sprint discards unfinished recovery time. Releasing the key clears exhaustion. Holding an eligible sprint at exhaustion waits for release even after a purchase. Ineligible movement permits rest. These are proposed controls. The test rates are fixtures only.

After clearance on V, compare the same timed run at 30, 60 and 120 FPS on a flat route. Log cumulative sprint milliseconds, stamina, distance and purchases. Require equal sprint time and meter values with identical simulation event times, no repeated charges and no sprint beyond exhaustion. Review distance differences separately for movement integration and network prediction.

## Pawn lifetime and delayed events

From this directory run the standalone test first. For the optional integration test supply a reviewed copy of game_logic/life_cycle/LifeCycle.h from gameplay/life-cycle at 5ef1c84255d77baed31bc992cccf6191b6196a73 in the sibling life_cycle directory.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic PawnEconomyTest.cpp -o pawn_test
    ./pawn_test
    g++ -std=c++17 -Wall -Wextra -Werror -pedantic -I../life_cycle RespawnIntegration.cpp -o respawn_test
    ./respawn_test

Keep one PawnEconomy per authoritative player session. Use a monotonic server simulation clock and capture the originating life ID before queuing any event. Feed validated damage through Damage and notify LifeCycle on lethal damage. For off-map deaths call Die on both records. LifeCycle owns the respawn delay and safe placement decision. Call Spawn only after successful placement, with the new life ID and chosen starting meters. Check transition results for divergence. Advance to each input or purchase boundary using the preceding interval's controls. Same-time and out-of-order movement updates are rejected. Resolve prices and reach on the server. Use increasing purchase request IDs across lives.

The proposed policy preserves coins and purchase sequence while resetting sprint state on respawn. No loot deduction is modeled here. After local clearance on V, delay a shop request and movement event across a death. Verify neither changes the replacement pawn, a failed placement grants no stamina, and a valid purchase charges once after respawn.
