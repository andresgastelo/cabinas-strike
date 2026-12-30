#pragma once
#include "Transit.h"

namespace Cabinas::Transit {

// Game thread, one queue per committed takeover. Driver AI stays separate.
class PassengerExits {
    SeatMask waiting_;
    unsigned cursor_ = 0;
    bool busy_ = false;
public:
    explicit PassengerExits(Evacuation event) : waiting_(event.fleeingPassengers) {}
    PassengerExits(const PassengerExits&) = delete;
    PassengerExits& operator=(const PassengerExits&) = delete;

    SeatMask Waiting() const { return waiting_; }

    void Departed(unsigned seat) {
        if (seat < 64) waiting_ &= ~(SeatMask{1} << seat);
    }

    // Try one rider per call. Return true from tryExit only after the
    // actor is safely outside and its flee action has been committed.
    template<class TryExit>
    std::optional<unsigned> Advance(TryExit&& tryExit) {
        if (busy_ || !waiting_) return std::nullopt;
        while (!(waiting_ & (SeatMask{1} << cursor_)))
            cursor_ = (cursor_ + 1) % 64;
        const unsigned seat = cursor_;
        cursor_ = (cursor_ + 1) % 64;
        busy_ = true;
        struct Guard {
            bool& busy;
            ~Guard() { busy = false; }
        } guard{busy_};
        if (!tryExit(seat)) return std::nullopt;
        Departed(seat);
        return seat;
    }
};
}
