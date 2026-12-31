#include "WeaponTransfer.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
#include <random>

using namespace Cabinas;
constexpr PickupChecks valid{true,true,true};

int main() {
    WeaponTransfer gun(100);
    WeaponSlot first{1,0}, second{2,0}, invalid{0,0}, full{3,22};
    assert(gun.Pickup(invalid,0,valid) == Transfer::InvalidActor);
    assert(gun.Pickup(full,0,valid) == Transfer::SlotOccupied);
    assert(full.weapon == 22);
    assert(gun.Pickup(first,0,{false,true,true}) == Transfer::Blocked);
    assert(gun.Pickup(first,0,{true,false,true}) == Transfer::Blocked);
    assert(gun.Pickup(first,0,{true,true,false}) == Transfer::Blocked);
    assert(gun.Pickup(first,0,valid) == Transfer::Applied);
    assert(gun.Pickup(second,0,valid) == Transfer::Stale);
    assert(gun.Pickup(second,1,valid) == Transfer::Unavailable);
    assert(gun.Drop(second,1,true,true) == Transfer::NotOwner);
    assert(gun.Drop(first,1,true,false) == Transfer::Blocked);
    assert(gun.Drop(first,1,false,true) == Transfer::Blocked);
    assert(gun.Drop(first,1,true,true) == Transfer::Applied);
    assert(gun.Pickup(second,0,valid) == Transfer::Stale);
    assert(gun.Pickup(second,2,valid) == Transfer::Applied);
    assert(gun.DeathLoot(second,3,false) == Transfer::Blocked);
    assert(second.weapon == 100 && gun.Owner() == 2);
    assert(gun.DeathLoot(second,3,true) == Transfer::Applied);
    assert(gun.DeathLoot(second,3,true) == Transfer::Stale);
    assert(gun.Pickup(first,4,valid) == Transfer::Applied);
    assert(gun.Drop(first,1,true,true) == Transfer::Stale);

    std::mt19937 rng(87);
    for (int i=0; i<100000; ++i) {
        auto& slot = (rng()%2) ? first : second;
        const auto before = gun.Revision();
        const auto owner = gun.Owner();
        const auto expected = rng()%3 ? before : before-1;
        Transfer result;
        switch (rng()%3) {
            case 0: result = gun.Pickup(slot,expected,valid); break;
            case 1: result = gun.Drop(slot,expected,true,rng()%2!=0); break;
            default: result = gun.DeathLoot(slot,expected,rng()%2!=0);
        }
        assert(gun.Revision() == before + (result == Transfer::Applied ? 1u : 0u));
        if (result != Transfer::Applied) assert(owner == gun.Owner());
        assert((first.weapon == 100) == (gun.Owner() == 1));
        assert((second.weapon == 100) == (gun.Owner() == 2));
        assert(!first.weapon || !second.weapon);
    }
}
