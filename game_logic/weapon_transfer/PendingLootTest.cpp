#include "PendingLoot.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    PendingLoot loot;
    WeaponSlot live{7,0};
    auto held=std::make_unique<WeaponTransfer>(11);
    const auto original=held.get();
    constexpr PickupChecks clear{true,true,true};
    assert(held->Pickup(live,0,clear)==Transfer::Applied);
    const WeaponRequest death{7,1,11,1};
    assert(!loot.Capture(death,2,live,held));
    assert(!loot.Capture({7,1,12,1},1,live,held));
    assert(held.get()==original && live.weapon==11);
    assert(loot.Capture(death,1,live,held));
    assert(!held && !live.weapon && loot.Pending());
    std::unique_ptr<WeaponTransfer> ground;
    assert(loot.Place(death,false,ground)==Transfer::Blocked);
    assert(!ground && original->Owner()==7 && original->Revision()==1);
    held=std::make_unique<WeaponTransfer>(12);
    assert(held->Pickup(live,0,clear)==Transfer::Applied);
    WeaponRequest next{7,2,12,1};
    assert(!loot.Capture(next,2,live,held));
    assert(loot.Place(death,true,held)==Transfer::SlotOccupied);
    assert(loot.Place({7,2,11,1},true,ground)==Transfer::Stale);
    assert(loot.Place(death,true,ground)==Transfer::Applied);
    assert(ground.get()==original && !ground->Owner() && ground->Revision()==2);
    assert(live.weapon==12 && held->Owner()==7 && !loot.Pending());
    assert(loot.Capture(next,2,live,held));
    assert(loot.Place(death,true,held)==Transfer::Stale);
    assert(loot.Place(next,true,held)==Transfer::Applied);
    assert(loot.Place(next,true,held)==Transfer::Stale);
}
