#include "DropRetry.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

struct World {
    DropRetry& retry;
    PendingDrops& queue;
    EntityId match = 11;
    unsigned attempts = 0, published = 0, released = 0;
    bool restart = false;
    EntityId ActiveMatch() const noexcept { return match; }
    std::optional<EntityId> Reserve(WeaponCommand event) {
        ++attempts;
        assert(queue.RetryBatch(match,1).empty());
        assert(retry.Tick(999,*this)==0);
        if (event.request.weapon==1) return std::nullopt;
        if (restart) ++match;
        return event.request.weapon;
    }
    void Publish(EntityId id, std::unique_ptr<WeaponTransfer> item) noexcept {
        assert(id==item->Id());
        ++published;
        assert(retry.Tick(999,*this)==0);
    }
    void Release(EntityId) noexcept {
        ++released;
        assert(retry.Tick(999,*this)==0);
    }
};

int main() {
    PendingDrops drops(12,4,2);
    DropRetry retry(drops);
    World world{retry,drops};
    for (EntityId id=1; id<=4; ++id) {
        WeaponSlot slot{id,0};
        auto gun = std::make_unique<WeaponTransfer>(id);
        assert(gun->Pickup(slot,0,{true,true,true})==Transfer::Applied);
        assert(drops.Capture({12,{id,1,id,1}},{12,1},slot,gun)
               == PendingDrops::CaptureResult::Stored);
    }
    assert(retry.Tick(0,world)==0 && !world.attempts);
    world.match = 12;
    assert(retry.Tick(0,world)==1 && world.attempts==2);
    assert(retry.Tick(0,world)==0 && world.attempts==2);
    DropRetry replacement(drops);
    assert(replacement.Tick(0,world)==0 && world.attempts==2);
    world.restart = true;
    assert(retry.Tick(1,world)==0 && world.attempts==3);
    assert(world.released==1 && drops.Size()==3);
    world.match = 12;
    world.restart = false;
    assert(retry.Tick(0,world)==0 && world.attempts==3);
    assert(replacement.Tick(2,world)==1 && world.attempts==5);
    assert(retry.Tick(2,world)==0 && world.attempts==5);
    assert(retry.Tick(3,world)==1 && world.attempts==7);
    assert(world.published==3 && drops.Size()==1);
    assert(retry.Tick(4,world)==0 && world.attempts==8);
    assert(DropRetry(drops).Tick(4,world)==0 && world.attempts==8);

    PendingDrops independent(12,1,1);
    WeaponSlot slot{9,0};
    auto gun = std::make_unique<WeaponTransfer>(1);
    assert(gun->Pickup(slot,0,{true,true,true})==Transfer::Applied);
    assert(independent.Capture({12,{9,1,1,1}},{12,1},slot,gun)
           ==PendingDrops::CaptureResult::Stored);
    DropRetry second(independent);
    World other{second,independent};
    other.match = 12;
    assert(second.Tick(4,other)==0 && other.attempts==1);
}
