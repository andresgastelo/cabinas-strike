#pragma once
#include "CycleGroup.h"

namespace Cabinas::Cycling {
enum class SweepState { Unavailable, Clear, Hit, Overlap };

// A missing member rejects the entire snapshot. A valid member with no
// clearTo restriction means that the required sweep found no obstruction.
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

namespace Cabinas::Cycling {
// Fraction of the remaining straight segment required for one simulation step.
// Reserve both the full step and a stop from the highest possible speed.
inline std::optional<double> ProbeFraction(const Limits& lane, Direction direction,
    Rider rider, double seconds, double bufferMeters) {
    if (!std::isfinite(seconds) || seconds <= 0 ||
        !FromSweep(lane,direction,rider,SweepState::Clear,1,bufferMeters))
        return std::nullopt;
    const double end = direction == Direction::Increasing ? lane.end : lane.start;
    const double remaining = std::abs(end-rider.station);
    if (remaining == 0) return 1.0;
    const double speed = (std::max)(rider.speed,lane.cruise);
    const double reach = speed*seconds + speed*speed/(2*lane.braking) + bufferMeters;
    if (!std::isfinite(reach) || reach <= 0 || reach >= remaining) return 1.0;
    return reach/remaining;
}
}
