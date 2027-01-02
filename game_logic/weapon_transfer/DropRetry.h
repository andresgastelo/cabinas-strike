#pragma once
#include "DropPlacement.h"

namespace Cabinas {

// Keep one dispatcher per match queue on the server game thread.
class DropRetry {
    PendingDrops& drops_;
    const std::size_t budget_;
    std::optional<std::uint64_t> lastTick_;
    bool running_ = false;
public:
    DropRetry(PendingDrops& drops, std::size_t budget) : drops_(drops), budget_(budget) {}
    DropRetry(const DropRetry&) = delete;
    DropRetry& operator=(const DropRetry&) = delete;

    template<class World>
    std::size_t Tick(std::uint64_t tick, World& world) {
        if (running_ || !budget_ || (lastTick_ && tick <= *lastTick_)) return 0;
        struct Guard {
            bool& running;
            ~Guard() { running = false; }
        } guard{running_};
        running_ = true;
        const auto match = world.ActiveMatch();
        if (!drops_.ForMatch(match)) return 0;
        lastTick_ = tick;
        std::size_t placed = 0;
        for (const auto& event : drops_.RetryBatch(match, budget_)) {
            if (world.ActiveMatch() != match) break;
            if (TryPlaceDrop(drops_, event, world) == Transfer::Applied) ++placed;
        }
        return placed;
    }
};
}
