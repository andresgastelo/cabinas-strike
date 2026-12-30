#pragma once
#include "SpawnPriority.h"

namespace Cabinas {
// Inputs are in map order. Permute the entire column, including every
// player's collision and death-distance probes, before resolving ties.
template<class Generator>
std::optional<std::vector<SpawnTicket>> ReserveRandomPool(
    SpatialReservations& book, std::vector<SpawnVolume> volumes,
    std::vector<WaitingSpawn> waiting, Generator& serverRandom) {
    for (const auto& entry:waiting)
        if (entry.request.points.size()!=volumes.size()) return std::nullopt;
    for (std::size_t n=volumes.size();n>1;--n) {
        const auto j=std::uniform_int_distribution<std::size_t>(0,n-1)(serverRandom);
        if (j==n-1) continue;
        std::swap(volumes[n-1],volumes[j]);
        for (auto& entry:waiting) {
            auto& points=entry.request.points;
            std::swap(points[n-1],points[j]);
        }
    }
    return ReserveLongestWaiting(book,volumes,std::move(waiting),serverRandom);
}
}
