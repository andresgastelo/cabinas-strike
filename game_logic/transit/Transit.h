#pragma once
#include <array>
#include <cstdint>
#include <cstddef>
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
    struct RestoreTag {};
    static void Write64(std::uint8_t* dest, std::uint64_t value) {
        for (unsigned i=0; i<8; ++i)
            dest[i] = static_cast<std::uint8_t>(value >> (8*i));
    }
    static std::uint64_t Read64(const std::uint8_t* src) {
        std::uint64_t value = 0;
        for (unsigned i=0; i<8; ++i)
            value |= std::uint64_t{src[i]} << (8*i);
        return value;
    }
public:
    Occupancy(SeatMask occupied, bool driver) : passengers_(occupied), driver_(driver) {}
    Occupancy(const Occupancy&) = delete;
    Occupancy& operator=(const Occupancy&) = delete;

    // Version, flags, persistent vehicle ID and occupied passenger mask.
    using Record = std::array<std::uint8_t, 18>;
    std::optional<Record> Save(std::uint64_t vehicle) const {
        if (!vehicle || Count(passengers_) > 5) return std::nullopt;
        Record out{};
        out[0] = 1;
        out[1] = static_cast<std::uint8_t>((driver_ ? 1 : 0) | (committed_ ? 2 : 0));
        Write64(out.data()+2, vehicle);
        Write64(out.data()+10, passengers_);
        return out;
    }

    Occupancy(RestoreTag, SeatMask seats, unsigned flags)
        : passengers_(seats), driver_((flags & 1) != 0), committed_((flags & 2) != 0) {}

    static std::optional<Occupancy> Load(const std::uint8_t* data, std::size_t size,
                                         std::uint64_t vehicle, SeatMask usable) {
        if (!data || size != Record{}.size() || data[0] != 1 || data[1] > 3 ||
            !vehicle || Read64(data+2) != vehicle) return std::nullopt;
        const auto seats = Read64(data+10);
        if ((seats & ~usable) || Count(seats) > 5) return std::nullopt;
        return std::optional<Occupancy>(std::in_place, RestoreTag{}, seats, data[1]);
    }

    SeatMask Passengers() const { return passengers_; }
    bool HasDriver() const { return driver_; }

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
