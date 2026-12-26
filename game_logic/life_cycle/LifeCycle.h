#pragma once
#include <cmath>
#include <cstdint>
#include <limits>

namespace Cabinas {
using LifeId = std::uint64_t;

// Copied to the old pawn. Never use the current pawn to handle this timer.
struct CorpseTimer {
    LifeId life;
    double deathSeconds;
    bool Due(LifeId pawnLife, double now) const {
        return life != 0 && pawnLife == life && std::isfinite(now)
            && now - deathSeconds >= 10.0;
    }
};

// Keep one per player on the authoritative game thread, across pawn changes.
class LifeCycle {
    LifeId life_ = 1;
    double born_;
    double death_ = 0;
    bool alive_ = true;
public:
    explicit LifeCycle(double now) : born_(now) {}
    LifeId Life() const { return life_; }
    bool Alive() const { return alive_; }

    // Route lethal damage and out-of-bounds through this same transition.
    bool Die(LifeId victimLife, double now, CorpseTimer& corpse) {
        if (!alive_ || victimLife != life_ || !std::isfinite(now)
            || !std::isfinite(born_) || now < born_) return false;
        alive_ = false;
        death_ = now;
        corpse = {life_, now};
        return true;
    }

    bool Ready(LifeId deadLife, double now) const {
        return !alive_ && deadLife == life_ && std::isfinite(now)
            && life_ != (std::numeric_limits<LifeId>::max)() && now - death_ >= 5.0;
    }

    // Call only with a successful safe placement for the captured dead life.
    bool CommitSpawn(LifeId deadLife, double now, bool placed) {
        if (!placed || !Ready(deadLife, now)) return false;
        ++life_;
        born_ = now;
        alive_ = true;
        return true;
    }
};
}
