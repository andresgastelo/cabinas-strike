#pragma once
#include "AnimatedExits.h"

namespace Cabinas::Transit {

// Server simulation ticks. Expiry requests a stop but never frees a moving rider.
class TimedExits {
public:
    using Ticket = AnimatedExits::Ticket;
    using Tick = std::uint64_t;

    TimedExits(std::uint64_t vehicle, std::uint64_t generation, Evacuation event)
        : queue_(vehicle, generation, event) {}

    std::optional<Ticket> Begin(Tick now, Tick duration) {
        if (!duration || now < last_ || duration > (std::numeric_limits<Tick>::max)()-now)
            return std::nullopt;
        last_ = now;
        auto t = queue_.Begin();
        if (t) {
            active_ = t;
            deadline_ = now + duration;
            stopping_ = false;
        }
        return t;
    }

    // Poll before dispatching animation events each tick. Request cancellation once.
    std::optional<Ticket> Poll(Tick now) {
        if (now < last_) return std::nullopt;
        last_ = now;
        if (!active_ || stopping_ || now < deadline_) return std::nullopt;
        stopping_ = true;
        requested_ = now;
        reported_ = false;
        return active_;
    }

    // Call after Poll. Measure from the actual request, even on a late tick.
    // Escalation never grants permission to reuse the doorway.
    std::optional<Ticket> TakeOverdueStop(Tick now, Tick grace) {
        if (now < last_ || !grace) return std::nullopt;
        last_ = now;
        if (!stopping_ || reported_ || now - requested_ < grace)
            return std::nullopt;
        reported_ = true;
        return active_;
    }

    bool Finish(Ticket t, bool exited) {
        if (stopping_ || !queue_.Finish(t,exited)) return false;
        active_.reset();
        return true;
    }

    // Only after movement stops and the door clears. Reconcile a late physical exit.
    bool ConfirmStopped(Ticket t, bool outside) {
        if (!stopping_ || !queue_.Finish(t,outside)) return false;
        active_.reset();
        stopping_ = false;
        return true;
    }

    void Departed(std::uint64_t vehicle, std::uint64_t generation, unsigned seat) {
        queue_.Departed(vehicle,generation,seat);
        if (active_ && !queue_.Current(*active_)) {
            active_.reset();
            stopping_ = false;
        }
    }

    SeatMask Remaining() const { return queue_.Remaining(); }

private:
    AnimatedExits queue_;
    std::optional<Ticket> active_;
    Tick last_ = 0, deadline_ = 0;
    Tick requested_ = 0;
    bool stopping_ = false;
    bool reported_ = false;
};
}
