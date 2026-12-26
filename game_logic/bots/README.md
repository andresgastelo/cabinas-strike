# FFA bot roster

Portable C++17 match policy for the ten-bot limit in docs/MASTER_RULES.md. Requested bots are a desired count, subject to room for humans. Easy, Normal and Hard are proposed settings for future spawns. This module carries the setting, without implementing AI behavior.

## Server adapter

Keep one roster per match on the game thread. Bind callbacks to that match with a weak reference. Never route stale events to a new roster. Supply validated nonnegative settings and count connected players plus reserved joins exactly once. Retain the reservation across player deaths.

1. Call Configure on changes and drain Next until None. Schedule each returned order once. Send cancellations before retiring active controllers. Admit a waiting human only after Occupied plus reserved humans fits capacity. Handle excess humans in the session layer.
2. Create bots inactive. Before enabling movement, input or replication, call Activate with the ticket. If it returns false, discard that provisional actor only. A callback for a bot already active must never destroy its controller. The policy conservatively rejects pending activations during oversubscription. Confirm cleanup before releasing a reservation.
3. Call Gone only after confirmed spawn failure, cancellation or controller departure. A pawn death does not free a slot. Reconcile again on the next tick, backing off repeated failures. Never acknowledge a timeout without checking the controller and outstanding spawn operation.

## Validation

Use a fresh scratch directory on V for workstation testing. Run cl /std:c++17 /EHsc BotRosterTest.cpp and BotRosterTest.exe with assertions enabled. Cloud tests also use g++ -std=c++17 -Wall -Wextra -Werror -pedantic BotRosterTest.cpp followed by the binary.

After UE recovery, test a full LAN lobby, a join during pending spawn, a disconnect during retirement, ten simultaneous bot deaths and a failed spawn. Verify both clients agree on roster size, no extra AI controllers appear on respawn and human admission waits for cleanup.
