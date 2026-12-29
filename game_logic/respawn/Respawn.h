#pragma once
#include <cmath>
#include <cstddef>

namespace Cabinas {
struct SpawnCandidate {
    double DeathDistanceCm;
    bool HasFloor;
    bool CapsuleClear;
    bool InBounds;
};

inline bool SafeRespawnPoint(const SpawnCandidate& p, double exclusionCm) {
    return std::isfinite(exclusionCm) && exclusionCm >= 0 && p.HasFloor &&
           p.CapsuleClear && p.InBounds && std::isfinite(p.DeathDistanceCm) &&
           p.DeathDistanceCm > exclusionCm;
}

// Server supplies fresh collision probes and uniform random rolls in [0, n).
// Return count when no safe candidate exists. Retry with fresh probes next tick.
template<class Roll>
std::size_t SelectRespawn(double elapsedSeconds, double exclusionCm,
                          const SpawnCandidate* points, std::size_t count, Roll roll) {
    if (!points || !std::isfinite(elapsedSeconds) || elapsedSeconds < 5.0 ||
        !std::isfinite(exclusionCm) || exclusionCm < 0.0) return count;
    std::size_t selected = count;
    std::size_t valid = 0;
    for (std::size_t i = 0; i < count; ++i) {
        if (!SafeRespawnPoint(points[i], exclusionCm)) continue;
        ++valid;
        if (valid == 1 || roll(valid) == 0) selected = i;
    }
    return selected;
}
}
