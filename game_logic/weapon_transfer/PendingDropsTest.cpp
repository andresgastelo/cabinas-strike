#include "PendingDrops.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;
using Result = PendingDrops::CaptureResult;

int main() {
    PendingDrops drops(12,2);
    WeaponSlot slot{7,0};
    constexpr PickupChecks clear{true,true,true};
    auto equip = [&](EntityId id) {
        auto item = std::make_unique<WeaponTransfer>(id);
        assert(item->InitializeAmmo({10,static_cast<unsigned>(id),2}));
        assert(item->Pickup(slot,0,clear)==Transfer::Applied);
        return item;
    };
    const WeaponCommand first{12,{7,1,1,1}}, second{12,{7,2,2,1}}, third{12,{7,3,3,1}};
    auto held = equip(1);
    assert(drops.Capture(first,{12,2},slot,held)==Result::Rejected);
    assert(drops.Size()==0 && held && slot.version==1);
    assert(drops.Capture(first,{12,1},slot,held)==Result::Stored);
    std::unique_ptr<WeaponTransfer> ground;
    assert(drops.Place(first,12,false,ground)==Transfer::Blocked);

    held = equip(2);
    assert(drops.Capture(first,{12,1},slot,held)==Result::Rejected);
    assert(drops.Capture(second,{12,2},slot,held)==Result::Stored);
    held = equip(3);
    // Saturation must never turn stale or invalid events into retry requests.
    assert(drops.Capture(third,{12,4},slot,held)==Result::Rejected);
    assert(drops.Capture({12,{8,3,3,1}},{12,3},slot,held)==Result::Rejected);
    assert(drops.Capture({12,{7,3,3,0}},{12,3},slot,held)==Result::Rejected);
    assert(drops.Capture({12,{7,3,4,1}},{12,3},slot,held)==Result::Rejected);
    assert(drops.Capture(third,{12,3},slot,ground)==Result::Rejected);
    assert(drops.Capture(third,{12,3},slot,held)==Result::Full);
    assert(drops.Size()==2 && held->Id()==3 && slot.weapon==3 && slot.version==5);
    assert(drops.Place(second,13,true,ground)==Transfer::Stale);
    assert(drops.Place({12,{7,1,2,1}},12,true,ground)==Transfer::Stale);
    assert(drops.Place(second,12,true,held)==Transfer::SlotOccupied);
    assert(drops.Size()==2);
    assert(drops.Place(second,12,true,ground)==Transfer::Applied);
    assert(ground->Id()==2 && ground->Ammo()->loaded==2 && !ground->Owner());
    assert(drops.Capture(third,{12,3},slot,held)==Result::Stored);
    assert(drops.Place(second,12,true,held)==Transfer::Stale);
    assert(drops.Place(first,12,true,held)==Transfer::Applied);
    assert(held->Id()==1 && held->Ammo()->loaded==1 && !held->Owner());
    std::unique_ptr<WeaponTransfer> last;
    assert(drops.Place(third,12,true,last)==Transfer::Applied);
    assert(last->Id()==3 && last->Ammo()->loaded==3 && !last->Owner());
    assert(!slot.weapon && slot.version==6 && drops.Size()==0);
}
