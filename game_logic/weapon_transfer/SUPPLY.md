# Ground weapon replenishment

Portable extension to the transfer rules. Spawn placement, weapon type, ammunition, meshes and random point selection remain server adapter responsibilities. Use a positive configurable cooldown in seconds. The test delay is illustrative.

Keep one WeaponSupply per active source on the match thread. Use monotonic match time and a match-wide increasing ID allocator. After Ready, reserve an unoccupied legal ground point and prepare the actor before Place. Release the reservation on failure. Never publish a second actor for the same supply. If an old dropped gun blocks the point, retry with a fresh placement check.

For pickup resolve the requested instance and revision, the authoritative inventory slot and its owning pointer on the server. A successful Take moves ownership and arms the cooldown. Source weapons start at revision zero, so check both ID and revision. On G drop or death use the held object's existing transfer methods and move its pointer to a separate world pickup on success. Preserve its ammo and identity. Do not schedule replacements for those drops.

Run WeaponSupplyTest.cpp beside the two headers with assertions enabled. Cloud uses g++ -std=c++17 -Wall -Wextra -Werror -pedantic WeaponSupplyTest.cpp followed by the executable. Use a fresh V scratch directory and cl /std:c++17 /EHsc WeaponSupplyTest.cpp for MSVC review. UE acceptance requires a contested pickup, failed placement during cooldown expiry, a second pickup with the original gun still circulating and a delayed packet for its old ID. Check both clients see exactly one owner or world actor per weapon.

## Life checks at a replenishing source

Use TryTake for LAN input. Bind the original player and observed life
at request time. Independently resolve the current life and inventory
from the same server session on delivery. Never rewrite the observed
life after respawn. Keep IDs unique for the match. Supply pickup owns
the pointer move and timer, so do not also call a separate pickup method.

After V clearance, delay a request until the player respawns without
changing the source weapon. Confirm the original item remains visible.
Collect it with a fresh request and verify that only this successful
pickup determines the replacement deadline on the server.

## Restart isolation

Construct WeaponSupply(match, source, delaySeconds) with a nonzero server match
ID unique while old packets or callbacks can arrive. The first two
TryTake arguments are the match captured at input and the active match
resolved by the server on delivery. Both must match the source. Retire
placement timers with their match. Take remains internal and bypasses
session checks. Run SupplyLifeTest.cpp alongside WeaponSupplyTest.cpp
to verify stale requests leave the item and cooldown unchanged.

## Delayed restock callbacks

Construct each source with match ID, source ID and cooldown. Assign a unique
nonzero source ID per match, including when rebuilding a pad. Capture Ticket()
by value at initial scheduling and after each successful pickup. Pass that
original ticket to Place with the server's active match, fresh weapon ID,
current time and fresh placement result. Never regenerate a ticket in a
delayed callback. A blocked placement may retry the same ticket. Release
unused reservations on rejection. Resolve source lifetime before calling.
RestockTest.cpp covers late callbacks across pads, matches and cycles.

## Prepared inventory

Use PlacePrepared when the adapter needs to initialize the weapon before
publishing it. Pass a fresh server-allocated instance with revision zero.
The caller retains ownership on failure. Success moves that same instance
through the pad to the player. Never reuse dropped or held items as stock.

PreparedSupplyTest.cpp runs on this branch. For the optional cross-branch
test, copy integration/SupplyLoot.cpp, WeaponSupply.h from this review and
WeaponTransfer.h and PendingLoot.h from PR #99 into a separate scratch
directory. Compile SupplyLoot.cpp with C++17 and assertions enabled.
The standalone supply branch does not implement ammo or pending loot.

## Delayed input after a slot change

Pass SlotVersions{observed,current} after the life arguments to TryTake.
Capture observed from the replicated inventory slot at input time. Resolve
current independently from the authenticated server slot on delivery.
The inventory adapter owns this counter. Increment it on every successful
slot change across all sources, manual drops and world pickups. Zero is
valid initially. Never reuse a version within a life. A weapon revision
alone cannot detect an empty slot that was filled and emptied again.
