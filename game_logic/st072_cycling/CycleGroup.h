#pragma once
#include "CycleLane.h"
#include <numeric>
#include <vector>

namespace Cabinas::Cycling {
struct LaneMember {
    Rider current;
    bool blocked; // Already stopped by collision, a signal, or path unavailability.
    // Furthest safe center station from an authoritative forward sweep.
    // Includes vehicle footprint and buffer. Empty means clear to lane end.
    std::optional<double> clearTo = std::nullopt;
};

// One directed lane per call. Output indices match the original snapshot.
// Do not apply partial results when an observation is inconsistent.
inline std::optional<std::vector<Movement>> AdvanceGroup(
    const Limits& lane, Direction direction, const std::vector<LaneMember>& snapshot,
    double seconds) {
    if (snapshot.empty()) {
        if (!Advance(lane,direction,{lane.start,0},seconds)) return std::nullopt;
        return std::vector<Movement>{};
    }
    for (const auto& member : snapshot) {
        if (!std::isfinite(member.current.station) ||
            (member.blocked && member.current.speed != 0)) return std::nullopt;
    }
    std::vector<std::size_t> order(snapshot.size());
    std::iota(order.begin(),order.end(),std::size_t{0});
    std::sort(order.begin(),order.end(),[&](std::size_t a, std::size_t b) {
        const double x=snapshot[a].current.station, y=snapshot[b].current.station;
        return direction==Direction::Increasing ? x>y : x<y;
    });
    std::vector<Movement> result(snapshot.size());
    std::optional<double> ahead;
    for (auto i : order) {
        const auto& member=snapshot[i];
        auto move=Advance(lane,direction,member.current,seconds,ahead);
        if (!move) return std::nullopt;
        if (member.clearTo) {
            const double limit = *member.clearTo;
            const bool increasing = direction == Direction::Increasing;
            const double x = member.current.station;
            if (!std::isfinite(limit) || limit < lane.start || limit > lane.end ||
                (increasing ? limit < x : limit > x)) return std::nullopt;
            // A nearer leader already limits travel. Keep its full separation.
            if (!ahead || (increasing ? limit < *ahead-lane.separation
                                      : limit > *ahead+lane.separation)) {
                if (limit == x) {
                    move = Movement{{x,0},false,member.current.speed>0};
                } else {
                    Limits clear = lane;
                    if (increasing) clear.end = limit;
                    else clear.start = limit;
                    move = Advance(clear,direction,member.current,seconds);
                }
            }
        }
        if (!move) return std::nullopt;
        const double boundary=direction==Direction::Increasing ? lane.end : lane.start;
        move->atBoundary = move->next.station == boundary;
        result[i]=member.blocked ? Movement{member.current,member.current.station==boundary,false}
                                 : *move;
        ahead=member.current.station;
    }
    return result;
}
}
