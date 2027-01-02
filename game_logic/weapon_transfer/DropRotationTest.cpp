#include "PendingDrops.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

int main() {
    PendingDrops drops(12,4);
    auto add = [&](EntityId id) {
        WeaponSlot slot{id+100,0};
        auto gun = std::make_unique<WeaponTransfer>(id);
        assert(gun->Pickup(slot,0,{true,true,true})==Transfer::Applied);
        WeaponCommand death{12,{slot.player,1,id,1}};
        assert(drops.Capture(death,{12,1},slot,gun)==PendingDrops::CaptureResult::Stored);
        return death;
    };
    assert(drops.RetryBatch(12,1).empty());
    auto first = add(50);
    auto second = add(2);
    add(10);
    assert(drops.RetryBatch(13,1).empty());
    assert(drops.RetryBatch(12,0).empty());
    auto batch = drops.RetryBatch(12,2);
    assert(batch.size()==2 && batch[0].request.weapon==50 && batch[1].request.weapon==2);
    std::unique_ptr<WeaponTransfer> ground;
    assert(drops.Place(batch[0],12,false,ground)==Transfer::Blocked);
    // A separate callback completes the second entry before this batch does.
    assert(drops.Place(second,12,true,ground)==Transfer::Applied);
    assert(drops.Place(batch[1],12,true,ground)==Transfer::Stale);
    add(3);
    auto all = drops.RetryBatch(12,100);
    assert(all.size()==3 && all[0].request.weapon==10 &&
           all[1].request.weapon==50 && all[2].request.weapon==3);
    assert(drops.Place(all[0],12,true,ground)==Transfer::SlotOccupied);
    for (int i=0; i<300; ++i) {
        const auto one = drops.RetryBatch(12,1);
        assert(one.size()==1 && one.front().request.weapon==all[i%3].request.weapon);
    }
    assert(drops.Size()==3);
    for (const auto& event : all) {
        std::unique_ptr<WeaponTransfer> destination;
        assert(drops.Place(event,12,true,destination)==Transfer::Applied);
        assert(destination->Id()==event.request.weapon);
    }
    assert(drops.Place(first,12,true,ground)==Transfer::Stale);
    assert(drops.Size()==0 && drops.RetryBatch(12,4).empty());
}
