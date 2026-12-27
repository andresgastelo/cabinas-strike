#pragma once
#include <array>
#include <cstdint>
#include <optional>

namespace Cabinas::Transit {

// Passenger slots only. The driver has a separate seat.
using SeatMask = std::uint64_t;

constexpr unsigned Count(SeatMask seats) {
    unsigned count = 0;
    while (seats) {
        seats &= seats - 1;
        ++count;
    }
    return count;
}

// Supply uniform zero-based draws, first for the count, then for each
// seat among the remaining usable passenger slots.
inline std::optional<SeatMask> PlanPassengers(
    SeatMask usable, unsigned countDraw, const std::array<unsigned, 5>& draws) {
    unsigned left = Count(usable);
    if (countDraw >= left || countDraw >= 5) return std::nullopt;
    SeatMask selected = 0;
    for (unsigned i = 0; i <= countDraw; ++i) {
        if (draws[i] >= left) return std::nullopt;
        SeatMask candidates = usable;
        for (unsigned j = 0; j < draws[i]; ++j) candidates &= candidates - 1;
        const SeatMask seat = candidates & (~candidates + 1);
        selected |= seat;
        usable ^= seat;
        --left;
    }
    return selected;
}

enum class DriverAction { Absent, Flee, Resist };
struct Evacuation {
    SeatMask fleeingPassengers;
    DriverAction driver;
};

// One instance per NPC occupancy session, owned by the authoritative vehicle.
// Commit only after the gameplay layer confirms a successful takeover.
class Occupancy {
    SeatMask passengers_;
    bool driver_;
    bool committed_ = false;
public:
    Occupancy(SeatMask occupied, bool driver) : passengers_(occupied), driver_(driver) {}
    Occupancy(const Occupancy&) = delete;
    Occupancy& operator=(const Occupancy&) = delete;

    void PassengerLeft(unsigned seat) {
        if (seat < 64) passengers_ &= ~(SeatMask{1} << seat);
    }
    void DriverLeft() { driver_ = false; }

    std::optional<Evacuation> CommitTakeover(unsigned resistancePercent, unsigned roll) {
        if (committed_ || resistancePercent > 100 || roll >= 100) return std::nullopt;
        committed_ = true;
        const auto action = !driver_ ? DriverAction::Absent :
            (roll < resistancePercent ? DriverAction::Resist : DriverAction::Flee);
        return Evacuation{passengers_, action};
    }
};
}
