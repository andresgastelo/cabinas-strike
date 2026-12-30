# Combi and bus occupancy

Portable C++17 implementation of the vehicle rules in docs/MASTER_RULES.md. Run with assertions enabled from this folder.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic TransitTest.cpp -o transit_test
    ./transit_test

On the server, assign stable passenger socket indices 0 through 63. Exclude driver, disabled and reserved slots. Draw a count index uniformly from zero through min(5, usable count) minus one. For that index plus one passengers draw ranks uniformly from zero to remaining count minus one, removing one slot each time. Zero usable seats yields no plan. Defer that vehicle spawn or select another layout.

Create one Occupancy per vehicle session from successfully seated NPCs. Keep the mapping to actors stable. Report departures before takeover. Replace the session on reseating and reject stale callbacks by vehicle session ID in the engine adapter. After confirmed takeover, pass a designer-configured small resistance percentage and uniform 0–99 roll. No probability is baked in. Dispatch one flee request per returned passenger and the separate driver action. A missing result means invalid input or a repeated commit. Keep movement and safe exit retries in the engine adapter.

After local clearance on V, test one full combi and one partly occupied bus. Remove one passenger before takeover, then replay the same event. Verify one exit per remaining passenger, none for the departed actor, one driver response and no duplicate AI actions. Record any blocked exits. Engine integration and navigation checks remain pending.

## Blocked passenger exits

Create PassengerExits once from the successful CommitTakeover result.
Keep it with the authoritative roster across streaming. Handle driver AI
separately. On a server retry tick call Advance once per available exit
opportunity. It rotates through waiting seats, including after a failure.
Use a synchronous callback that checks the current roster and rider,
door clearance, landing capsule and reachable escape route. Return false
without side effects when blocked. Return true only after a safe exit and
one committed flee action. Report departures to both Occupancy and
PassengerExits, including despawns. A null result means no successful exit.
Check Waiting() to distinguish a blocked queue from an empty one.

Never reuse the queue across rosters. Keep it alive through the callback
and reject stale events before dispatch. Asynchronous animation, navigation,
retry cadence and persistence across world reloads remain engine work.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic PassengerExitsTest.cpp -o exits_test
    ./exits_test

After V clearance test a blocked first rider in a disposable UE combi.
Let another rider leave, clear the first route and verify one exit per
remaining rider, no collision overlap and one independent driver reaction.

## Asynchronous passenger animations

For a shared doorway use AnimatedExits instead of driving PassengerExits
directly. Supply the nonzero vehicle ID and unique roster generation from
the server. Keep this single instance across cell reloads. Never recreate
it with the same IDs while callbacks can arrive. Bind through a weak world
owner and dispatch on the game thread.

Begin reserves one rider. Capture the entire ticket before starting an
animation. On a blocked route or failed start call Finish(ticket, false).
On timeout first stop the old animation and ensure the door is clear,
then finish it as failed. The caller owns the timeout. At completion
check Current and recheck the actor and landing. After a confirmed exit
dispatch flee only if Finish(ticket, true) succeeds. Update Occupancy
separately. For an external despawn cancel movement and report Departed
to both owners. Remaining includes the current rider.

After V clearance, delay the first callback through a cancellation and
retry. Verify a different rider can exit, the old callback cannot consume
a replacement ticket, and the retried rider flees exactly once.

## Stalled animations

TimedExits wraps AnimatedExits for server-controlled timeouts. Supply
monotonic simulation ticks and a positive duration appropriate for the
clip. Poll before processing callbacks each tick. At or beyond the
deadline Poll returns the ticket once. Retain it and request a stop.
Ordinary Finish callbacks are rejected during cancellation.

Only call ConfirmStopped after movement stops and the door is clear.
Pass false for a seated rider to retry, or true for an already completed
physical exit. Dispatch flee only for an accepted outside completion.
Use Departed for confirmed removal after clearance. If stop confirmation
never arrives, keep the doorway reserved and escalate to the actor owner.

After V clearance suppress a completion event in an isolated UE session.
Check one stop request, no overlapping rider, and a safe retry after
confirmation. Repeat with a late physical exit and verify no reseating.

## Missing stop confirmation

Call TakeOverdueStop(now, grace) after Poll each server tick. Use a positive
grace interval in the same monotonic simulation ticks. The interval starts
when Poll actually requests a stop. A missing confirmation returns the
original ticket once for actor-owner reconciliation. Retain that ticket.
Inspect authoritative movement, rider and doorway state before using
ConfirmStopped. Keep the hold if state is unknown. Never send a second
flee action or clear the door on elapsed time alone.

After V clearance, suppress one stop callback in an isolated UE session.
Require one escalation, no door overlap and safe recovery when the actor
owner verifies the rider is seated and movement has stopped.

## Fixed offline transit suite

After local clearance, review a disposable V copy including the runner and
all ten pinned inputs. From a configured MSVC developer shell with a
separate existing V scratch directory run

    python -B test_transit_runner.py
    python -I run_transit.py V:/scratch

The runner stages only reviewed headers and fixtures, normalizing CRLF.
Expect six passes, zero failures and exit zero. Keep diagnostics private.
Linux supports g++ with optional --ubsan. No downloads or queue changes.
EvacuationFlowTest exercises 64 five-seat layouts with one missed animation
event per layout. In UE verify one actual flee action per rider and door
clearance after cancellation before accepting the engine behavior.
