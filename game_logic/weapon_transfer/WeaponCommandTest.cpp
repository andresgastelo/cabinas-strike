#include "WeaponTransfer.h"
#include <initializer_list>
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

int main() {
    using Event = WeaponTransfer::AmmoEvent;
    WeaponTransfer gun(7);
    assert(gun.InitializeAmmo({5,3,8}));
    WeaponSlot slot{2,0};
    const WeaponContext active{12,1};
    const PickupChecks clear{true,true,true};
    const WeaponRequest grab{2,1,7,0};
    assert(gun.TryPickup(slot,{0,1},{0,grab},0,clear) == Transfer::Stale);
    assert(gun.TryPickup(slot,active,{11,grab},0,clear) == Transfer::Stale);
    assert(!slot.weapon && !gun.Owner() && !gun.Revision());
    assert(gun.TryPickup(slot,active,{12,grab},0,clear) == Transfer::Applied);

    // All fields except match collide after restart.
    const WeaponRequest held{2,1,7,1};
    for (EntityId match : {0,11,13}) {
        const WeaponCommand other{match,held};
        assert(gun.TryDrop(slot,active,other,true,true) == Transfer::Stale);
        assert(gun.CommitAmmo(slot,active,other,true,Event::Shot) == Transfer::Stale);
        assert(gun.CommitAmmo(slot,active,other,true,Event::Reload) == Transfer::Stale);
        assert(slot.weapon == 7 && gun.Owner() == 2 && gun.Revision() == 1);
        assert(gun.Ammo()->loaded == 3 && gun.Ammo()->reserve == 8);
    }
    assert(gun.CommitAmmo(slot,active,{12,held},true,Event::Reload) == Transfer::Applied);
    assert(gun.Ammo()->loaded == 5 && gun.Ammo()->reserve == 6);
    assert(gun.TryDrop(slot,active,{12,{2,1,7,2}},true,true) == Transfer::Applied);
}
