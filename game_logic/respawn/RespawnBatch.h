#pragma once
#include "Respawn.h"
#include <algorithm>
#include <optional>
#include <vector>

namespace Cabinas {
struct RespawnRequest {
    double elapsedSeconds;
    double exclusionCm;
    std::vector<SpawnCandidate> points;
};

// One snapshot per server tick. All rows share the same shuffled column order.
// Each column represents one distinct, mutually non-overlapping spawn volume.
// An empty assignment means retry this life with fresh probes next tick.
using SpawnAssignments = std::vector<std::optional<std::size_t>>;
inline std::optional<SpawnAssignments> PlanRespawns(const std::vector<RespawnRequest>& rows) {
    const auto players = rows.size();
    const auto slots = rows.empty() ? 0 : rows.front().points.size();
    for (const auto& row : rows)
        if (row.points.size() != slots) return std::nullopt;

    SpawnAssignments result(players);
    std::vector<std::size_t> owner(slots, players), via(slots), queue;
    queue.reserve(players);
    for (std::size_t root = 0; root < players; ++root) {
        if (!std::isfinite(rows[root].elapsedSeconds) || rows[root].elapsedSeconds < 5)
            continue;
        // Breadth-first search for a free spot, reassigning only when needed.
        std::fill(via.begin(), via.end(), players);
        queue.clear();
        queue.push_back(root);
        for (std::size_t head = 0; head < queue.size() && !result[root]; ++head) {
            const auto player = queue[head];
            const auto& row = rows[player];
            for (std::size_t slot = 0; slot < slots; ++slot) {
                if (via[slot] != players || !SafeRespawnPoint(row.points[slot], row.exclusionCm))
                    continue;
                via[slot] = player;
                if (owner[slot] != players) {
                    queue.push_back(owner[slot]);
                    continue;
                }
                auto freeSlot = slot;
                for (;;) {
                    const auto next = via[freeSlot];
                    const auto old = result[next];
                    result[next] = freeSlot;
                    owner[freeSlot] = next;
                    if (!old) break;
                    freeSlot = *old;
                }
                break;
            }
        }
    }
    return result;
}
}
