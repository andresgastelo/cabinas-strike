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
    assert(!loot.Capture({0,death},{0,1},live,held));
    assert(!loot.Capture({11,death},{12,1},live,held));
    assert(!loot.Capture({12,death},{12,2},live,held));
    assert(!loot.Capture({12,{7,1,12,1}},{12,1},live,held));
    assert(live.version==1);
    assert(held.get()==original && live.weapon==11);
    assert(loot.Capture({12,death},{12,1},live,held));
    assert(live.version==2);
    assert(!held && !live.weapon && loot.Pending());
    std::unique_ptr<WeaponTransfer> ground;
    assert(loot.Place({12,death},12,false,ground)==Transfer::Blocked);
    // Reused IDs, life and revision cannot authorize cross-match placement.
    assert(loot.Place({11,death},12,true,ground)==Transfer::Stale);
    assert(loot.Place({12,death},13,true,ground)==Transfer::Stale);
    assert(loot.Place({13,death},13,true,ground)==Transfer::Stale);
    assert(loot.Pending());
    assert(!ground && original->Owner()==7 && original->Revision()==1);
    held=std::make_unique<WeaponTransfer>(12);
    assert(held->Pickup(live,0,clear)==Transfer::Applied);
    WeaponRequest next{7,2,12,1};
    assert(!loot.Capture({12,next},{12,2},live,held));
    assert(loot.Place({12,death},12,true,held)==Transfer::SlotOccupied);
    assert(loot.Place({12,{7,2,11,1}},12,true,ground)==Transfer::Stale);
    assert(loot.Place({12,death},12,true,ground)==Transfer::Applied);
    assert(ground.get()==original && !ground->Owner() && ground->Revision()==2);
    assert(live.version==3);
    assert(live.weapon==12 && held->Owner()==7 && !loot.Pending());
    assert(loot.Capture({12,next},{12,2},live,held));
    assert(loot.Place({12,death},12,true,held)==Transfer::Stale);
    assert(loot.Place({12,next},12,true,held)==Transfer::Applied);
    assert(loot.Place({12,next},12,true,held)==Transfer::Stale);
    assert(live.version==4);

    const auto limit = (std::numeric_limits<EntityId>::max)();
    WeaponSlot last{9,0,limit-2};
    WeaponTransfer gun(33);
    assert(gun.InitializeAmmo({4,3,1}));
    assert(gun.Pickup(last,0,clear)==Transfer::Applied);
    assert(gun.CommitAmmo(last,{12,1},{12,{9,1,33,1}},true,
                          WeaponTransfer::AmmoEvent::Shot)==Transfer::Applied);
    assert(gun.Drop(last,2,true,false)==Transfer::Blocked);
    assert(last.version==limit-1);
    assert(gun.Drop(last,2,true,true)==Transfer::Applied);
    assert(last.version==limit);
    assert(gun.Pickup(last,3,clear)==Transfer::Stale);
    assert(!last.weapon && !gun.Owner() && gun.Revision()==3);
    --last.version;
    assert(gun.Pickup(last,3,clear)==Transfer::Stale);
}
