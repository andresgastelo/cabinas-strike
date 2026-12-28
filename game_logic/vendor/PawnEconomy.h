#pragma once
#include "Sprint.h"
#include <limits>

namespace Cabinas {

// Server-owned across pawn changes. Capture life IDs at event creation.
class PawnEconomy {
    Buyer buyer_;
    Sprint sprint_;
    const Sprint::Tuning tuning_;
    std::uint64_t life_ = 0;
    std::uint64_t lastMs_ = 0;
    bool alive_ = false;

public:
    PawnEconomy(int coins, Sprint::Tuning tuning)
        : buyer_{{0,0},{0,0},coins}, tuning_(tuning) {}

    const Buyer& State() const { return buyer_; }

    // Only after the authoritative spawn succeeds.
    bool Spawn(std::uint64_t life, std::uint64_t nowMs, Meter health, Meter stamina) {
        if (alive_ || life <= life_ || nowMs < lastMs_ || buyer_.coins < 0 ||
            !health.Valid() || !health.value || !stamina.Valid() ||
            !tuning_.drainMs || !tuning_.restMs) return false;
        buyer_.health = health;
        buyer_.stamina = stamina;
        sprint_ = Sprint{};
        lastMs_ = nowMs;
        life_ = life;
        alive_ = true;
        return true;
    }

    bool Damage(std::uint64_t life, int points) {
        if (!alive_ || life != life_ || points <= 0) return false;
        if (points >= buyer_.health.value) return Die(life);
        buyer_.health.value -= points;
        return true;
    }

    bool Die(std::uint64_t life) {
        if (!alive_ || life != life_) return false;
        alive_ = false;
        buyer_.health.value = 0;
        return true;
    }

    // Advance exactly once per server interval, splitting at input and shop events.
    std::optional<Sprint::Step> Advance(std::uint64_t life, std::uint64_t nowMs,
                                       bool held, bool eligible) {
        if (!alive_ || life != life_ || nowMs <= lastMs_) return std::nullopt;
        const auto dt = nowMs - lastMs_;
        if (dt > (std::numeric_limits<unsigned>::max)()) return std::nullopt;
        auto step = sprint_.Advance(buyer_, tuning_, static_cast<unsigned>(dt), held, eligible);
        if (step) lastMs_ = nowMs;
        return step;
    }

    PurchaseResult Buy(std::uint64_t life, std::uint64_t request,
                       Product offer, VendorChecks checks) {
        if (!alive_ || life != life_) return PurchaseResult::Unavailable;
        return buyer_.Buy(request, offer, checks);
    }
};
}
