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
