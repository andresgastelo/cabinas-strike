# Weapon pickup, G drop and death loot

Portable C++17 state transitions for a single weapon and a compatible inventory slot. Requires an authoritative adapter in the recovered UE project. No engine or network execution is claimed.

Run from a scratch copy (V only on EL-ROBLE) with assertions enabled.

    g++ -std=c++17 -Wall -Wextra -Werror -pedantic WeaponTransferTest.cpp -o weapon-test
    ./weapon-test

With MSVC use cl /std:c++17 /EHsc WeaponTransferTest.cpp and run WeaponTransferTest.exe.

## Adapter contract

- Allocate a unique nonzero match ID for every weapon, including replacements spawned at a world pickup point. Keep the same weapon instance, ammo and revision across drops. Never recycle IDs in the same match.
- Process requests sequentially on the server game thread. Resolve the caller from its connection and the slot from authoritative inventory. Treat weapon ID and observed revision as requests only. Replicate owner and revision together. Rejected requests must leave inventory and world unchanged.
- Before pickup check life, range, collision visibility and compatible slot. Occupied slots reject pickup until a deliberate drop. Before G drop reserve a valid ground placement with sweep and floor checks. Only commit visible changes after Applied. Ensure placement cannot fail after reservation.
- Capture the equipped weapon and revision in the authoritative death event. If placement fails, retain the slot and retry at a validated fallback before destroying the inventory. Never grant clients a death-loot RPC.
- On V, after reconciliation, test two LAN clients racing the same pickup and replaying stale requests after a drop. Verify exactly one holder, matching ammo and one visible ground item on release. Repeat with blocked placement and NPC death. Record server and client outcomes before integration.

## Delayed LAN requests

For player commands use TryPickup and TryDrop. Capture the observed life,
weapon instance and revision with the input. Bind player identity to the
connection on the server. Resolve currentLife independently from the
authoritative pawn, using unique nonzero life IDs per session. Never
reuse session IDs in a match. Keep the old input life on delayed delivery.
Use fresh server checks and release unused placement reservations on
rejection. The lower-level methods remain for trusted internal operations.
DeathLoot remains server-only.

After V clearance, delay a pickup across a respawn while leaving the same
weapon untouched. Require no transfer. Repeat with a different weapon at
the same revision. Then verify a fresh pickup and G drop on both clients.

## Blocked death drops across respawns

On the authoritative match thread allocate a PendingLoot per unresolved
weapon death before pawn cleanup. Capture once from the confirmed event,
using the server dead life and original slot. On failure retain the live
inventory for reconciliation. On success the retired slot owns the same
object until placement. Keep actor metadata keyed by instance.
Never destroy a pending record during streaming, disconnect or corpse
cleanup. Route retries by the original event, never by current inventory.

Reserve a legal fallback and prepare an empty ground actor before Place.
Publish only on Applied. Otherwise release that placement reservation
and keep unresolved loot for a later validated attempt. This path creates
no supply timer. Never expose Capture or Place to client input.

After V clearance in a disposable UE LAN match, block the death point,
respawn with another weapon and then clear a fallback. Verify the old
weapon appears once with original ammunition and the new slot stays intact.

## Per-instance ammunition

InitializeAmmo once with server-supplied capacity, loaded rounds and
weapon-bound reserve before publishing a new weapon. Existing unconfigured
instances still support ownership transfers but reject ammo events.
Do not initialize again on pickup. This model assumes reserve travels
with the weapon. Verify that assumption before integrating shared ammo pools.

CommitAmmo runs only for a server-approved shot or completed reload. Check
cadence and restrictions separately. Publish effects only on Applied.
Replicate ammo, owner and revision together. Each successful change advances
the same revision, so capture a fresh revision for later drops or death.
After V clearance test a partially loaded weapon across a blocked death
drop and a second player's pickup in UE. Verify both clients agree on
counts before and after a partial reload, with no refill on transfer.

## Match restarts and delayed replication

Allocate a nonzero server match ID that stays unique while old packets can
arrive. Capture it together with the weapon state before queuing an update.
Never label a delayed packet with the receiving client's current match ID.
Bind WeaponReplica(match, weapon) from trusted match startup state. Replace
it on confirmed match transition only, never on receipt of a weapon packet.
Revisions can start again at zero in a new match. For TryPickup, TryDrop and CommitAmmo pass WeaponContext from the active
server session and WeaponCommand from the original input. Retain the original
match through reload completion. Never rebuild it on delivery. Keep internal
death events and pending loot scoped to their server match and discard
callbacks from a retired session before resolving any actors.

For pending loot, wrap the server death record in WeaponCommand with its
original match ID. Capture takes the active match and dead life. Place takes
the same immutable event and the server match ID resolved at retry time.
Never expose these methods to client RPCs. A stale retry leaves the retired
item intact for its owning session to dispose of at teardown.

### Occupancy version

Replicate WeaponSlot.version with the slot contents. When reviewing with
the supply adapter from PR #115, pass the observed version from input and
the live server slot.version at delivery. Pickup and release advance the
counter automatically. Pending death capture clears the live slot once.
Retries operate on the retired copy. Ammo changes leave occupancy alone.
Do not increment again in the adapter or rebuild a slot within a life.
An exhausted counter rejects pickups until a new life establishes a new slot.

For ground pickups, capture the replicated destination slot version with
the input and pass it to TryPickup immediately before the physical checks.
Keep that original version through retries. The server compares it with
the current slot even if the slot is empty again. A stale result requires
fresh input. Internal Pickup still assumes server-side validation.

### Receiving slot updates

Bind SlotReplica to one player, match and life at trusted spawn. Keep it
through relevancy changes. Deliver complete authoritative SlotSnapshot
values together. Version gaps are valid. Never infer an empty slot before
the first update. ObservePickup captures the original command and slot
version together. Send both unchanged to TryPickup, which still requires
server-side checks. Route only one logical slot to this replica. Recreate
it on confirmed life or match changes.

### Ammo display during delayed transfers

Replicate pickupRevision with both the slot and weapon. It records the
weapon revision at acquisition and stays fixed through shots and reloads.
Recompute SlotReplica::VisibleAmmo after either stream changes. Hide the
counter on an empty result, including older snapshots lacking the field.
Do not cache the prior count across a mismatch. This assumes stable unique
weapon IDs and monotonic revisions for the entire match. It cannot predict
shots whose updates have not arrived.

When a weapon snapshot carries a pickup revision, the receiver checks
that the owner is consistent with any already observed possession.
Changing possession requires separate release and pickup revisions.
Intermediate packets may be skipped. Empty slots must clear the pickup
revision. Rejected updates leave the prior version available for a
corrected packet. Legacy snapshots with no acquisition identifier cannot
establish continuity and still suppress the ammo display.

A held update without a pickup ID still hides ammo. The receiver retains
the last identified pickup or ground revision separately, so subsequent
packets cannot revive a possession that predates that boundary. This
cannot reconstruct transfers that were never observed.

### Overlapping death drops

Use one PendingDrops per match on the authoritative game thread with a
configured capacity. Retain the original death command for every retry.
Only Stored transfers the item out of the live slot. On Full preserve the
dead inventory and command before reusing the slot, then retry after a
placement frees capacity. Never discard an older drop to make room.
A blocked placement does not prevent another weapon from being placed.
After successful placement publish the reserved actor exactly once.

Full indicates a valid death awaiting space. Rejected covers stale or
invalid events even when storage is saturated. Do not enqueue rejected
callbacks for retry. Both outcomes leave the original inventory intact.

### Placement retry budget

Call RetryBatch(activeMatch, budget) once per authoritative retry tick.
The budget counts placement attempts. Each pending weapon appears at most
once per batch. Selected entries rotate behind unselected entries and new
captures join the tail. Selection does not release ownership. Resolve a
fresh reservation and call Place for each returned command. Release unused
reservations on failure, including stale callbacks. Keep these operations
on the server game thread. No production tick interval or budget is assumed.

Check IsPending with the original retry command and the current server
match before a deferred sweep or actor reservation. A weapon can return
to the queue after a different death. A matching weapon ID alone does
not establish that the old callback is current. IsPending is advisory.
Place checks again at commit. Release any unused reservation on rejection.

### Synchronous ground reservations

TryPlaceDrop checks the original command before and after World::Reserve.
Reserve returns an optional exclusive token for a fully prepared unpublished
actor. Empty means no resources remain reserved. Keep the actor valid
until Release or Publish consumes that token. Both operations and
ActiveMatch must be noexcept. Publish must accept ownership without
failure. Complete fallible setup inside Reserve. Keep the original
PendingDrops and world adapter alive during nested callbacks. Use this
helper on the server thread only, after any asynchronous work finishes.

### Server retry dispatch

Construct PendingDrops(match, capacity, retryBudget) and pass the queue
to DropRetry. Omitting the budget disables automatic dispatch. Pass a
monotonic server tick ID to Tick. All dispatchers for that queue share
the budget and tick history, including during nested callbacks. Tick returns successful placements. Duplicate or older ticks
and nested calls do no work. The configured budget bounds selected
commands per tick. Direct TryPlaceDrop calls outside the dispatcher do
not share its budget. Keep the dispatcher and queue alive until Tick exits.

During Tick, manual RetryBatch calls return an empty batch so placement
callbacks cannot rotate the queue past weapons awaiting their turn.
