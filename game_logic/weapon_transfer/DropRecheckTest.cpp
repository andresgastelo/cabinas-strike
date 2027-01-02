#include "PendingDrops.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

int main() {
    PendingDrops drops(12,1);
    auto item = std::make_unique<WeaponTransfer>(7);
    const auto* original = item.get();
    assert(item->InitializeAmmo({5,3,8}));
    WeaponCommand previous{};
    for (EntityId life=1; life<=500; ++life) {
        WeaponSlot slot{1+life%2,0};
        assert(item->Pickup(slot,item->Revision(),{true,true,true})==Transfer::Applied);
        const WeaponCommand death{12,{slot.player,life,7,item->Revision()}};
        assert(drops.Capture(death,{12,life},slot,item)==PendingDrops::CaptureResult::Stored);
        const auto callback = drops.RetryBatch(12,1).at(0);
        assert(drops.IsPending(callback,12));
        assert(!drops.IsPending(callback,13));
        if (life>1) {
            // The same weapon is pending again, now under a different death.
            assert(!drops.IsPending(previous,12));
            assert(drops.Place(previous,12,true,item)==Transfer::Stale);
            auto stale = callback;
            stale.request.revision = previous.request.revision;
            assert(!drops.IsPending(stale,12));
            assert(drops.Place(stale,12,true,item)==Transfer::Stale);
        }
        assert(drops.Place(callback,12,false,item)==Transfer::Blocked);
        assert(drops.IsPending(callback,12));
        // Another callback wins while this one is checking the ground.
        assert(drops.Place(death,12,true,item)==Transfer::Applied);
        assert(!drops.IsPending(callback,12));
        std::unique_ptr<WeaponTransfer> duplicate;
        assert(drops.Place(callback,12,true,duplicate)==Transfer::Stale);
        assert(!duplicate && !drops.Size() && item.get()==original);
        assert(item->Revision()==2*life && !item->Owner());
        assert(item->Ammo()->loaded==3 && item->Ammo()->reserve==8);
        previous = callback;
    }
}
