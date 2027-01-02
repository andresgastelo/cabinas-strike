#include "DropPlacement.h"
#include <cassert>
#include <optional>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

struct TestWorld {
    PendingDrops& drops;
    EntityId match = 12;
    int attempts = 0, released = 0, published = 0;
    bool restart = false, nested = false, blocked = false;
    std::unique_ptr<WeaponTransfer> ground{};

    EntityId ActiveMatch() const noexcept { return match; }
    std::optional<int> Reserve(WeaponCommand event) {
        const int ticket = ++attempts;
        if (restart) ++match;
        if (nested && ticket == 1)
            assert(TryPlaceDrop(drops,event,*this)==Transfer::Applied);
        if (blocked) return std::nullopt;
        return ticket;
    }
    void Release(int ticket) noexcept {
        assert(ticket==1);
        ++released;
    }
    void Publish(int ticket, std::unique_ptr<WeaponTransfer> gun) noexcept {
        assert(ticket==2 && !ground && drops.Size()==0);
        ground = std::move(gun);
        ++published;
    }
};

int main() {
    for (bool nested : {false,true}) {
        PendingDrops drops(12,1);
        WeaponSlot slot{7,0};
        auto held = std::make_unique<WeaponTransfer>(11);
        const auto original = held.get();
        assert(held->Pickup(slot,0,{true,true,true})==Transfer::Applied);
        WeaponCommand event{12,{7,1,11,1}};
        assert(drops.Capture(event,{12,1},slot,held)==PendingDrops::CaptureResult::Stored);
        TestWorld world{drops};
        world.nested = nested;
        world.restart = !nested;
        assert(TryPlaceDrop(drops,event,world)==Transfer::Stale);
        assert(world.released==1);
        if (nested) {
            assert(world.published==1 && world.ground.get()==original);
            assert(!world.ground->Owner() && world.ground->Revision()==2);
            assert(TryPlaceDrop(drops,event,world)==Transfer::Stale);
            assert(world.attempts==2 && world.released==1);
        } else {
            assert(world.attempts==1 && !world.published && drops.Size()==1);
            assert(TryPlaceDrop(drops,event,world)==Transfer::Stale);
            assert(world.attempts==1);
            TestWorld retry{drops};
            retry.blocked = true;
            assert(TryPlaceDrop(drops,event,retry)==Transfer::Blocked);
            assert(!retry.released && !retry.published && drops.Size()==1);
            retry.blocked = false;
            assert(TryPlaceDrop(drops,event,retry)==Transfer::Applied);
            assert(retry.ground.get()==original && retry.published==1 && !retry.released);
        }
    }
}
