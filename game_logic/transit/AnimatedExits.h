#pragma once
#include "PassengerExits.h"
#include <limits>

namespace Cabinas::Transit {

// One authoritative queue per takeover. Serialize use of a shared doorway.
class AnimatedExits {
public:
    struct Ticket {
        std::uint64_t vehicle, generation, attempt;
        unsigned seat;
    };

    AnimatedExits(std::uint64_t vehicle, std::uint64_t generation, Evacuation event)
        : vehicle_(vehicle), generation_(generation), exits_(event) {}

    SeatMask Remaining() const { return exits_.Waiting(); }

    std::optional<Ticket> Begin() {
        if (!vehicle_ || !generation_ || active_ ||
            serial_ == (std::numeric_limits<std::uint64_t>::max)()) return std::nullopt;
        exits_.Advance([this](unsigned seat) {
            active_ = Ticket{vehicle_, generation_, ++serial_, seat};
            return false; // Keep the rider pending until completion.
        });
        return active_;
    }

    bool Current(Ticket t) const {
        return active_ && t.vehicle == vehicle_ && t.generation == generation_ &&
               t.seat == active_->seat && t.attempt == active_->attempt;
    }

    // True means this callback consumed the ticket. Only a successful exit
    // removes the rider. A blocked or cancelled attempt rotates to the back.
    bool Finish(Ticket t, bool exited) {
        if (!Current(t)) return false;
        active_.reset();
        if (exited) exits_.Departed(t.seat);
        return true;
    }

    void Departed(std::uint64_t vehicle, std::uint64_t generation, unsigned seat) {
        if (vehicle != vehicle_ || generation != generation_) return;
        if (active_ && active_->seat == seat) active_.reset();
        exits_.Departed(seat);
    }

private:
    const std::uint64_t vehicle_, generation_;
    PassengerExits exits_;
    std::uint64_t serial_ = 0;
    std::optional<Ticket> active_;
};
}
