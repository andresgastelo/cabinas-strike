# FFA life transitions

Run LifeCycleTest.cpp as C++17 with assertions enabled. In a scratch directory use g++ -std=c++17 -Wall -Wextra -Werror LifeCycleTest.cpp -o life-test and run the output. Use V only on EL-ROBLE.

Proposed integration for the reconciled UE server. Use one monotonic gameplay clock per match. Capture the player identity and life ID on the server when binding each pawn. IDs are local to that player. Never reuse callbacks across disconnects or map changes.

Only a successful Die call triggers scoring and the separate death loot transaction. Bind the returned timer to the old pawn by weak reference. After ten seconds verify the same pawn and life before removing that body. Never look up the replacement through the controller for cleanup.

After Ready, use the candidate selector from PR #7 with fresh collision checks and elapsed time since death. If placement fails, retry next tick. Serialize placement and CommitSpawn on the game thread before exposing a replacement. Discard uncommitted placements. No client-supplied time, placement flags or identities.

Desktop acceptance after recovery: two LAN clients, duplicate lethal and boundary events, blocked spawns and two consecutive deaths within ten seconds. Verify one score and loot transition per death, five seconds minimum before respawn and no removal of the new pawn. Ten seconds is the proposed body lifetime from the approximate design rule.
