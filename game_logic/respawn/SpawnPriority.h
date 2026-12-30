#pragma once
#include "SpawnSpace.h"
#include <random>
#include <utility>

namespace Cabinas {
struct WaitingSpawn {
    DeadPlayer player;
    RespawnRequest request;
};

// Bind identity to probes while ordering. Column order stays shared.
// Invalid timers remain in the batch for normal shape and identity checks.
template<class Generator>
std::optional<std::vector<SpawnTicket>> ReserveLongestWaiting(
    SpatialReservations& book, const std::vector<SpawnVolume>& volumes,
    std::vector<WaitingSpawn> waiting, Generator& serverRandom) {
    auto age=[](const WaitingSpawn& entry) {
        const double seconds=entry.request.elapsedSeconds;
        return std::isfinite(seconds) && seconds>=5 ? seconds : 0.;
    };
    std::shuffle(waiting.begin(),waiting.end(),serverRandom);
    std::stable_sort(waiting.begin(),waiting.end(),[&](const auto& a,const auto& b){
        return age(a)>age(b);
    });
    std::vector<DeadPlayer> players;
    std::vector<RespawnRequest> rows;
    players.reserve(waiting.size());
    rows.reserve(waiting.size());
    for (auto& entry:waiting) {
        players.push_back(entry.player);
        rows.push_back(std::move(entry.request));
    }
    return book.Reserve(players,volumes,std::move(rows));
}
}
