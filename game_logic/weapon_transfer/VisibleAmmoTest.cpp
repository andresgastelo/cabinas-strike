#include "SlotReplica.h"
#include "PendingLoot.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;
int main() {
    constexpr WeaponContext life{12,1};
    constexpr PickupChecks clear{true,true,true};
    auto gun = std::make_unique<WeaponTransfer>(7);
    assert(gun->InitializeAmmo({5,3,2}));
    WeaponSlot slot{1,0};
    assert(gun->Pickup(slot,0,clear)==Transfer::Applied);
    const SlotSnapshot first{life,slot};
    const auto full = WeaponSnapshot::Capture(12,*gun);
    assert(gun->CommitAmmo(slot,life,{12,{1,1,7,1}},true,
                           WeaponTransfer::AmmoEvent::Shot)==Transfer::Applied);
    const auto shot = WeaponSnapshot::Capture(12,*gun);
    assert(gun->Drop(slot,2,true,true)==Transfer::Applied);
    const SlotSnapshot releasedSlot{life,slot};
    assert(!slot.pickupRevision && !gun->PickupRevision());
    assert(gun->Pickup(slot,3,clear)==Transfer::Applied);
    const SlotSnapshot second{life,slot};
    const auto again = WeaponSnapshot::Capture(12,*gun);
    // Switching weapons must not erase the first weapon's pickup history.
    {
        SlotReplica view(life,1);
        WeaponReplica delayed(12,7);
        assert(view.Accept(first) && delayed.Accept(full));
        assert(view.Accept(releasedSlot));
        assert(view.Accept({life,{1,8,3,1}}));
        assert(view.Accept({life,{1,9,5,1}}));
        assert(view.Accept({life,{1,0,6}}));
        assert(!view.Accept({life,{1,7,7,1}}));
        assert(!view.VisibleAmmo(delayed));
        assert(view.State()->version == 6);
        assert(view.Accept({life,{1,7,7,again.pickupRevision}}));
        assert(!view.VisibleAmmo(delayed));
        assert(delayed.Accept(again));
        assert(view.VisibleAmmo(delayed)->loaded == 2);
        assert(!view.Accept({life,{1,8,9,2}}));
        assert(view.Accept({life,{1,8,9,3}}));
        SlotReplica nextLife({12,2},1);
        assert(nextLife.Accept({{12,2},{1,8,1,1}}));
    }
    // A newer slot version must not resurrect the previous pickup's HUD.
    for (bool receivedDrop : {false,true}) {
        SlotReplica view(life,1);
        WeaponReplica delayed(12,7);
        assert(view.Accept(first) && delayed.Accept(full));
        if (receivedDrop) assert(view.Accept(releasedSlot));
        auto mixedSlot = second;
        mixedSlot.slot.pickupRevision = first.slot.pickupRevision;
        assert(!view.Accept(mixedSlot));
        assert(!receivedDrop || !view.VisibleAmmo(delayed));
        ++mixedSlot.slot.pickupRevision; // no room for release and pickup
        assert(!view.Accept(mixedSlot));
        assert(view.Accept(second));
        assert(!view.VisibleAmmo(delayed));
        assert(delayed.Accept(again));
        assert(view.VisibleAmmo(delayed)->loaded == 2);
        auto legacySlot = second;
        legacySlot.slot.version += 2;
        legacySlot.slot.pickupRevision = 0;
        assert(view.Accept(legacySlot));
        mixedSlot.slot.version = legacySlot.slot.version + 2;
        assert(!view.Accept(mixedSlot));
    }

    for (bool slotFirst : {false,true}) {
        SlotReplica inventory(life,1);
        WeaponReplica weapon(12,7);
        assert(inventory.Accept(first));
        assert(!inventory.VisibleAmmo(weapon));
        assert(weapon.Accept(full));
        assert(inventory.VisibleAmmo(weapon).value().loaded==3);
        // Skip the drop packet. Same player and instance, different pickup.
        if (slotFirst) assert(inventory.Accept(second));
        else assert(weapon.Accept(again));
        assert(!inventory.VisibleAmmo(weapon));
        if (slotFirst) assert(weapon.Accept(again));
        else assert(inventory.Accept(second));
        assert(!weapon.Accept(shot));
        assert(!inventory.Accept(first));
        assert(inventory.VisibleAmmo(weapon).value().loaded==2);
        WeaponReplica foreign(13,7);
        assert(foreign.Accept(WeaponSnapshot::Capture(13,*gun)));
        assert(!inventory.VisibleAmmo(foreign));
    }
    SlotReplica inventory(life,1);
    WeaponReplica weapon(12,7);
    assert(inventory.Accept(first) && weapon.Accept(shot));
    assert(inventory.VisibleAmmo(weapon).value().loaded==2);
    // A newer packet cannot reuse an old acquisition after release.
    WeaponReplica ordered(12,7);
    assert(ordered.Accept(full));
    auto mixed = shot;
    mixed.owner = 2;
    assert(!ordered.Accept(mixed));
    mixed = shot;
    mixed.pickupRevision = 2; // no intervening release
    assert(!ordered.Accept(mixed));
    assert(ordered.Accept(shot));
    assert(ordered.Accept({12,7,0,3,shot.ammo,0}));
    mixed = again;
    mixed.pickupRevision = 1;
    assert(!ordered.Accept(mixed));
    assert(ordered.Accept(again)); // corrected packet at same revision
    mixed = again;
    mixed.revision = 5;
    mixed.pickupRevision = 1;
    assert(!ordered.Accept(mixed));
    assert(ordered.State()->revision == 4);
    assert(inventory.Accept(second));
    assert(inventory.VisibleAmmo(ordered).value().loaded == 2);

    // A legacy packet hides ammo but cannot erase the last known pickup.
    WeaponReplica legacy(12,7);
    assert(legacy.Accept(again));
    auto unknown = again;
    unknown.revision = 5;
    unknown.pickupRevision = 0;
    assert(legacy.Accept(unknown));
    assert(!inventory.VisibleAmmo(legacy));
    auto stale = unknown;
    stale.revision = 6;
    stale.pickupRevision = 1;
    assert(!legacy.Accept(stale));
    assert(legacy.State()->revision == 5);
    auto corrected = stale;
    corrected.pickupRevision = 4;
    assert(legacy.Accept(corrected));
    assert(inventory.VisibleAmmo(legacy).value().loaded == 2);

    WeaponReplica released(12,7);
    assert(released.Accept({12,7,0,3,shot.ammo,0}));
    assert(released.Accept(unknown));
    assert(!released.Accept(stale));
    assert(released.Accept(corrected));
    // A later, distinct acquisition remains possible across missing packets.
    auto later = corrected;
    later.revision = later.pickupRevision = 8;
    later.owner = 2;
    assert(released.Accept(later));

    SlotReplica pendingView(life,1);
    assert(pendingView.Accept(second));
    assert(!pendingView.Accept({life,{1,0,4,4}}));
    PendingLoot pending;
    assert(pending.Capture({12,{1,1,7,4}},life,slot,gun));
    assert(!slot.pickupRevision && pendingView.Accept({life,slot}));
    assert(!pendingView.VisibleAmmo(ordered));
}
