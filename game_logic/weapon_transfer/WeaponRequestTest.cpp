#include "WeaponTransfer.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    WeaponTransfer gun(10), replacement(11);
    WeaponSlot alice{1,0}, bob{2,0};
    const PickupChecks clear{true,true,true};
    const WeaponRequest old{1,1,10,0};
    assert(gun.TryPickup(alice,2,old,clear)==Transfer::Stale);
    assert(gun.TryPickup(bob,1,old,clear)==Transfer::InvalidActor);
    assert(gun.TryPickup(alice,0,old,clear)==Transfer::InvalidActor);
    assert(replacement.TryPickup(alice,1,old,clear)==Transfer::Stale);
    assert(!alice.weapon && !bob.weapon && !gun.Owner() && !replacement.Owner());
    assert(gun.Revision()==0 && replacement.Revision()==0);
    for (EntityId life=2;life<=501;++life) {
        WeaponRequest grab{1,life,10,gun.Revision()};
        assert(gun.TryPickup(alice,life,grab,{true,true,false})==Transfer::Blocked);
        assert(gun.TryPickup(alice,life,grab,clear)==Transfer::Applied);
        assert(gun.TryPickup(bob,1,{2,1,10,grab.revision},clear)==Transfer::Stale);
        WeaponRequest drop{1,life,10,gun.Revision()};
        assert(gun.TryDrop(alice,life,{1,life-1,10,drop.revision},true,true)==Transfer::Stale);
        assert(gun.TryDrop(alice,life,{1,life,11,drop.revision},true,true)==Transfer::Stale);
        assert(gun.TryDrop(alice,life,drop,true,false)==Transfer::Blocked);
        assert(gun.Owner()==1 && alice.weapon==10 && gun.Revision()==drop.revision);
        assert(gun.TryDrop(alice,life,drop,true,true)==Transfer::Applied);
        assert(gun.TryDrop(alice,life,drop,true,true)==Transfer::Stale);
        assert(!gun.Owner() && !alice.weapon && !bob.weapon);
    }
}
