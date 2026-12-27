# Ground weapon replenishment

Portable extension to the transfer rules. Spawn placement, weapon type, ammunition, meshes and random point selection remain server adapter responsibilities. Use a positive configurable cooldown in seconds. The test delay is illustrative.

Keep one WeaponSupply per active source on the match thread. Use monotonic match time and a match-wide increasing ID allocator. After Ready, reserve an unoccupied legal ground point and prepare the actor before Place. Release the reservation on failure. Never publish a second actor for the same supply. If an old dropped gun blocks the point, retry with a fresh placement check.

For pickup resolve the requested instance and revision, the authoritative inventory slot and its owning pointer on the server. A successful Take moves ownership and arms the cooldown. Source weapons start at revision zero, so check both ID and revision. On G drop or death use the held object's existing transfer methods and move its pointer to a separate world pickup on success. Preserve its ammo and identity. Do not schedule replacements for those drops.

Run WeaponSupplyTest.cpp beside the two headers with assertions enabled. Cloud uses g++ -std=c++17 -Wall -Wextra -Werror -pedantic WeaponSupplyTest.cpp followed by the executable. Use a fresh V scratch directory and cl /std:c++17 /EHsc WeaponSupplyTest.cpp for MSVC review. UE acceptance requires a contested pickup, failed placement during cooldown expiry, a second pickup with the original gun still circulating and a delayed packet for its old ID. Check both clients see exactly one owner or world actor per weapon.
