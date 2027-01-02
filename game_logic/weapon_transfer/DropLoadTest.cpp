#include "DropRetry.h"
#include <algorithm>
#include <cassert>
#include <map>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

struct LoadWorld {
    std::map<EntityId, unsigned> lastAttempt;
    unsigned tick = 0;
    unsigned attempts = 0;
    unsigned published = 0;
    bool draining = false;

    EntityId ActiveMatch() const noexcept { return 12; }

    std::optional<EntityId> Reserve(WeaponCommand event) {
        ++attempts;
        const auto id = event.request.weapon;
        auto& last = lastAttempt.at(id);
        assert(last < tick);  // no duplicate selections within one tick
        last = tick;
        if (!draining && (id <= 2 || (tick + id) % 11 == 0))
            return std::nullopt;
        return id;
    }

    void Publish(EntityId id, std::unique_ptr<WeaponTransfer> gun) noexcept {
        assert(gun && gun->Id() == id && !gun->Owner());
        assert(gun->Ammo().value().loaded == id % 10);
        assert(lastAttempt.erase(id) == 1);
        ++published;
    }

    void Release(EntityId) noexcept { assert(false); }
};

static void Run(unsigned capacity, unsigned budget) {
    PendingDrops drops(12,capacity,budget);
    DropRetry dispatcher(drops);
    LoadWorld world;
    unsigned created = 0;
    const unsigned rotation = (capacity + budget - 1) / budget;
    for (unsigned tick = 1; tick <= 500 + rotation; ++tick) {
        world.draining = tick > 500;
        while (!world.draining && drops.Size() < capacity) {
            const unsigned id = ++created;
            WeaponSlot slot{id,0};
            auto item = std::make_unique<WeaponTransfer>(id);
            assert(item->InitializeAmmo({10,id%10,0}));
            assert(item->Pickup(slot,0,{true,true,true}) == Transfer::Applied);
            assert(drops.Capture({12,{id,1,id,1}},{12,1},slot,item)
                   == PendingDrops::CaptureResult::Stored);
            world.lastAttempt.emplace(id,tick-1);
        }
        world.tick = tick;
        world.attempts = 0;
        const auto expected = std::min<std::size_t>(drops.Size(),budget);
        const auto before = world.published;
        const auto placed = dispatcher.Tick(tick,world);
        assert(DropRetry(drops).Tick(tick,world) == 0);
        assert(world.attempts == expected && world.published-before == placed);
        assert(drops.Size() == world.lastAttempt.size());
        assert(created == world.published + drops.Size());
        for (const auto& entry : world.lastAttempt)
            assert(tick - entry.second < rotation);
    }
    assert(created > capacity && drops.Size() == 0 && created == world.published);
}

int main() {
    for (unsigned capacity : {3u, 7u, 17u})
        for (unsigned budget : {1u, 2u, 5u, 20u})
            Run(capacity,budget);
}
