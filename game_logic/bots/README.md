# FFA bot roster

Portable C++17 match policy for the ten-bot limit in docs/MASTER_RULES.md. Requested bots are a desired count, subject to room for humans. Easy, Normal and Hard are proposed settings for future spawns. BotReaction uses the spawn setting to select a reaction delay.

## Server adapter

Keep one roster per match on the game thread. Bind callbacks to that match with a weak reference. Never route stale events to a new roster. Supply validated nonnegative settings and count connected players plus reserved joins exactly once. Retain the reservation across player deaths.

1. Call Configure on changes and drain Next until None. Schedule each returned order once. Send cancellations before retiring active controllers. Use MatchSlots below to determine which pending humans fit. Handle excess humans in the session layer.
2. Create bots inactive. Before enabling movement, input or replication, call Activate with the ticket. If it returns false, discard that provisional actor only. A callback for a bot already active must never destroy its controller. The policy conservatively rejects pending activations during oversubscription. Confirm cleanup before releasing a reservation.
3. Call Gone only after confirmed cancellation or controller departure. A pawn death does not free a slot. Reconcile again on the next tick, backing off repeated failures. Never acknowledge a timeout without checking the controller and outstanding spawn operation.

## Validation

Use a fresh scratch directory on V for workstation testing. Run cl /std:c++17 /EHsc BotRosterTest.cpp and BotRosterTest.exe with assertions enabled. Cloud tests also use g++ -std=c++17 -Wall -Wextra -Werror -pedantic BotRosterTest.cpp followed by the binary.

After UE recovery, test a full LAN lobby, a join during pending spawn, a disconnect during retirement, ten simultaneous bot deaths and a failed spawn. Verify both clients agree on roster size, no extra AI controllers appear on respawn and human admission waits for cleanup.

## Human joins while bots leave

Use MatchSlots as the sole roster owner from match start. Fix capacity at
construction. ConfigureBots sets the desired bot count and future difficulty.
Reserve once per accepted human connection, including the host. Keep its
ticket through admission and respawns. Drain Next after changes, with the
same activation and confirmed cleanup rules above. Admit returns true once
per ticket when a seat is free after counting bots, connected humans and
older pending reservations. Retry pending joins after each confirmed
departure or timeout. Only the oldest pending reservations that fit can
enter, regardless of callback order.
Call Leave for confirmed cancellations or disconnects using the original
ticket. Bind callbacks to the match lifetime. Network timeouts and identity
validation stay with the server.

After V clearance, fill a two-slot LAN session with one playing and one
pending bot. Reserve two humans and delay cancellation acknowledgement.
After the first confirmed departure admit only the older reservation.
After the second departure admit the other player. Rejoin
and replay the previous disconnect. The replacement must retain its seat.

## Pending LAN join timeout

The session layer owns the deadline. When reserving a slot, capture the
exact Join ticket in a one-shot server timer bound to a weak match owner.
On expiry call ExpirePending on the game thread. Only on true should the
adapter reject that pending connection and drain Next. Gate every late
connection completion through Admit before enabling gameplay. Never use
Leave for a timer because a player may already have joined. Whichever
event succeeds first wins. Timers from old reservations cannot remove a
reconnecting player. An in-flight bot retirement still requires Gone.

After V clearance, stall a LAN join during bot retirement. Verify the
server rejects the late join and refills only after confirmed departure.
Repeat with admission first and confirm that timer delivery leaves the
connected player in the match.

## Failed bot creation

Once provisional cleanup is confirmed, use SpawnFailed for a failed
pending spawn. Use Gone for cancelled tickets and departed controllers.
Drive RetryTick from a fixed server interval independent of Next calls.
After each tick drain Next. The proposed roster-wide delay starts at one
interval and doubles to 64. Failures during the same cooldown share it.
Activation outside cooldown resets the delay. Confirm the interval in UE.
Cancellation, retirement and human admission remain available throughout.

On V after clearance, simulate repeated failed bot creation and verify
no same-tick retry loop. Join a human during cooldown, then restore spawn
availability. Verify capacity, bot recovery and reset after activation.

## Bot reaction timing

After activation construct BotReaction from the spawn order difficulty,
designer-supplied Easy, Normal and Hard delays in milliseconds and the
maximum allowed perception sample gap. Recreate it on each bot respawn.
Use a monotonic server simulation clock. Pass the current target session
and life plus fresh server visibility and eligibility on every sample,
including false immediately on loss of sight. Feed only current observations.

A true result allows the AI to consider acting on that sample. Recheck
line of sight, weapon readiness and game rules before acting. The gate
does not select a target or issue a shot. Test values of 500, 300 and
150 ms are illustrative. Tune after V clearance in an isolated UE match.
Compare acquisition times under identical movement, break sight just
before eligibility and verify the full delay restarts on reacquisition.

## Stable bot focus

Use BotFocus once per bot life instead of driving BotReaction separately.
Submit complete server snapshots in centimeters, including empty frames.
Supply one contact per session. Duplicate non-self sessions invalidate
the sample. Use a common session ID space for bots and humans. Resolve
visibility and eligibility on the server before calling Update.

Initial selection favors the nearest valid opponent with session ID as
the tie breaker. Retain a visible opponent until another is closer by
more than the configured margin. Only a ready result for the current
session and life may proceed to fresh gameplay checks. No firing is
triggered here. Tune the margin in UE after V clearance. Have two players
cross at similar distances and then hide the selected player. Expect
stable focus within the margin and a full reaction delay on switching.

## Delayed perception callbacks

For asynchronous perception use BotPerception as the owner of BotFocus.
Create it for each bot session and life. Number complete snapshots from
one in capture order per bot life, including empty frames. Stamp capture
and delivery in the same monotonic server simulation milliseconds. Bind
callbacks through a weak match owner. Set the maximum accepted age from
measured server latency. A zero limit accepts only same-time delivery.

Receive ignores replay and foreign bot lives. Missing sequence numbers
reset focus because the skipped frame could have lost sight. Reaction
time uses capture timestamps. A rejected result grants no action. Always
check the returned opponent session and life against current server state
and confirm visibility again before acting.

After V clearance, delay an old-life callback across a bot respawn.
Deliver it between two fresh samples. Require no action from the stale
callback and uninterrupted timing on the new life. Then drop one frame
and verify the full reaction interval restarts.

## Delayed decisions

Treat a ready choice as provisional. Keep the observer session, observer
life, snapshot sequence and selected target session with the work item.
On the server game thread immediately before use call Consume with these
IDs, current server time, the target's current life and fresh visibility
and eligibility. For a missing target pass its original session, zero life
and false. Only a true result permits proceeding to the remaining gameplay
checks. Use one shared BotPerception instance per bot life across callbacks.
A newer observation supersedes pending work. A failed visibility or life
check consumes the decision and restarts reaction timing.

After V clearance in UE, delay a ready callback while the player moves
behind cover. Require no action, a full delay on reacquisition and at most
one accepted callback on replay. Repeat with a target respawn.

## Fixed offline LAN and bot suite

After V clearance review a disposable copy of the runner and its fifteen
pinned inputs. Use a configured MSVC developer shell and existing separate
V scratch directory.

    python -B test_bots_runner.py
    python -I run_bots.py V:/scratch

Require ten passes and exit zero. Linux supports g++ and optional --ubsan.
No scheduler changes or downloads. Keep diagnostics private. The runner
normalizes CRLF and rejects missing or modified inputs before compilation.

BotMatchFlowTest keeps a host connected and cycles the second seat between
a bot, a human and a replacement bot 300 times across three difficulties.
It uses disjoint synthetic IDs. In UE map human and bot sessions into one
unique namespace. Verify the old controller cannot affect the replacement,
the host stays connected and the replacement observes the full configured
delay. Portable results do not establish network or engine behavior.
