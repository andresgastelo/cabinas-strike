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
    assert(gun.TryPickup(alice,{12,2},{12,old},clear)==Transfer::Stale);
    assert(gun.TryPickup(bob,{12,1},{12,old},clear)==Transfer::InvalidActor);
    assert(gun.TryPickup(alice,{12,0},{12,old},clear)==Transfer::InvalidActor);
    assert(replacement.TryPickup(alice,{12,1},{12,old},clear)==Transfer::Stale);
    assert(!alice.weapon && !bob.weapon && !gun.Owner() && !replacement.Owner());
    assert(gun.Revision()==0 && replacement.Revision()==0);
    for (EntityId life=2;life<=501;++life) {
        WeaponRequest grab{1,life,10,gun.Revision()};
        assert(gun.TryPickup(alice,{12,life},{12,grab},{true,true,false})==Transfer::Blocked);
        assert(gun.TryPickup(alice,{12,life},{12,grab},clear)==Transfer::Applied);
        assert(gun.TryPickup(bob,{12,1},{12,{2,1,10,grab.revision}},clear)==Transfer::Stale);
        WeaponRequest drop{1,life,10,gun.Revision()};
        assert(gun.TryDrop(alice,{12,life},{12,{1,life-1,10,drop.revision}},true,true)==Transfer::Stale);
        assert(gun.TryDrop(alice,{12,life},{12,{1,life,11,drop.revision}},true,true)==Transfer::Stale);
        assert(gun.TryDrop(alice,{12,life},{12,drop},true,false)==Transfer::Blocked);
        assert(gun.Owner()==1 && alice.weapon==10 && gun.Revision()==drop.revision);
        assert(gun.TryDrop(alice,{12,life},{12,drop},true,true)==Transfer::Applied);
        assert(gun.TryDrop(alice,{12,life},{12,drop},true,true)==Transfer::Stale);
        assert(!gun.Owner() && !alice.weapon && !bob.weapon);
    }
}
