#pragma once
#include "CycleGroup.h"

namespace Cabinas::Cycling {
enum class SweepState { Unavailable, Clear, Hit, Overlap };

// A missing member rejects the entire snapshot. A valid member with no
// clearTo restriction means that the sweep covered the full remaining lane.
inline std::optional<LaneMember> FromSweep(const Limits& lane, Direction direction,
    Rider rider, SweepState state, double fraction, double bufferMeters) {
    if (!Advance(lane,direction,rider,1.0) ||
        !std::isfinite(bufferMeters) || bufferMeters < 0) return std::nullopt;
    if (state == SweepState::Clear) return LaneMember{rider,false};
    if (state != SweepState::Hit || !std::isfinite(fraction) ||
        fraction < 0 || fraction > 1) return std::nullopt;
    const bool east = direction == Direction::Increasing;
    const double end = east ? lane.end : lane.start;
    // The sweep already accounts for capsule size. Subtract only extra clearance.
    const double travel = (std::max)(0.,std::abs(end-rider.station)*fraction-bufferMeters);
    return LaneMember{rider,false,std::clamp(rider.station+(east ? travel : -travel),
                                            lane.start,lane.end)};
}
}
