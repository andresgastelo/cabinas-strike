#pragma once
#include "DropPlacement.h"

namespace Cabinas {

// Server game thread only. Dispatchers share the queue’s tick guard.
class DropRetry {
    PendingDrops& drops_;
public:
    explicit DropRetry(PendingDrops& drops) : drops_(drops) {}
    DropRetry(const DropRetry&) = delete;
    DropRetry& operator=(const DropRetry&) = delete;

    template<class World>
    std::size_t Tick(std::uint64_t tick, World& world) {
        if (drops_.retryRunning_ || !drops_.retryBudget_) return 0;
        auto& lastTick = drops_.lastRetryTick_;
        if (lastTick && tick <= *lastTick) return 0;
        struct Guard {
            bool& running;
            ~Guard() { running = false; }
        } guard{drops_.retryRunning_};
        drops_.retryRunning_ = true;
        const auto match = world.ActiveMatch();
        if (!drops_.ForMatch(match)) return 0;
        lastTick = tick;
        std::size_t placed = 0;
        for (const auto& event : drops_.SelectBatch(match, drops_.retryBudget_)) {
            if (world.ActiveMatch() != match) break;
            if (TryPlaceDrop(drops_, event, world) == Transfer::Applied) ++placed;
        }
        return placed;
    }
};
}
