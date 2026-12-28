#pragma once
#include "Transit.h"
#include <map>
#include <set>
#include <vector>

namespace Cabinas::Transit {

using PersistentId = std::uint64_t;
struct SavedRider {
    unsigned seat;
    PersistentId actor;
};

struct SavedRoster {
    PersistentId vehicle;
    Occupancy::Record occupancy;
    PersistentId driver; // Zero means absent.
    std::vector<SavedRider> passengers;
};

struct RiderLocation {
    PersistentId vehicle;
    std::optional<unsigned> seat; // Empty for driver.
};
using RiderIndex = std::map<PersistentId, RiderLocation>;

// Validate the whole snapshot before attaching any actor. Supply only active
// rosters in layouts, including occupied sessions with no remaining riders.
inline std::optional<RiderIndex> PrepareRiders(
    const std::vector<SavedRoster>& records,
    const std::map<PersistentId, SeatMask>& layouts,
    const std::set<PersistentId>& availableRiders) {
    if (records.size() != layouts.size()) return std::nullopt;
    std::set<PersistentId> visited;
    RiderIndex staged;
    for (const auto& row : records) {
        const auto layout = layouts.find(row.vehicle);
        if (layout == layouts.end() || !visited.insert(row.vehicle).second)
            return std::nullopt;
        const auto& bytes = row.occupancy;
        const auto roster = Occupancy::Load(bytes.data(), bytes.size(),
                                            row.vehicle, layout->second);
        if (!roster || row.passengers.size() > 5) return std::nullopt;
        auto assign = [&](PersistentId actor, std::optional<unsigned> seat) {
            return actor && availableRiders.count(actor) &&
                   staged.emplace(actor, RiderLocation{row.vehicle, seat}).second;
        };
        if (row.driver && !assign(row.driver, std::nullopt)) return std::nullopt;
        SeatMask mask = 0;
        for (const auto& rider : row.passengers) {
            if (rider.seat >= 64) return std::nullopt;
            const SeatMask bit = SeatMask{1} << rider.seat;
            if ((mask & bit) || !assign(rider.actor, rider.seat)) return std::nullopt;
            mask |= bit;
        }
        if (mask != roster->Passengers() || (row.driver != 0) != roster->HasDriver())
            return std::nullopt;
    }
    return staged;
}
}
