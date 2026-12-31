#pragma once
#include <array>
#include <cstdint>
#include <limits>

namespace Cabinas {
enum class BotDifficulty { Easy, Normal, Hard };
enum class BotAction { None, Spawn, Cancel, Retire };
struct BotOrder {
    BotAction action = BotAction::None;
    std::uint64_t ticket = 0;
    BotDifficulty difficulty = BotDifficulty::Normal;
};

// One instance per authoritative match. Pending and retiring bots occupy
// slots until the adapter acknowledges their final disposition.
class BotRoster {
    enum class State { Empty, Pending, Playing, Cancelling, Retiring };
    struct Slot {
        State state = State::Empty;
        std::uint64_t ticket = 0;
        BotDifficulty difficulty = BotDifficulty::Normal;
    };
    std::array<Slot,10> slots_{};
    std::uint64_t serial_ = 0;
    unsigned target_ = 0;
    unsigned retryDelay_ = 0, remaining_ = 0;
    BotDifficulty difficulty_ = BotDifficulty::Normal;

    Slot* Find(std::uint64_t id) {
        if (id) for (auto& slot : slots_) if (slot.ticket == id) return &slot;
        return nullptr;
    }

public:
    // Include accepted human joins in reservedHumans before admitting them.
    // Changes in difficulty apply to future spawn orders.
    void Configure(unsigned requested, unsigned capacity, unsigned reservedHumans,
                   BotDifficulty difficulty) {
        const unsigned room = capacity > reservedHumans ? capacity - reservedHumans : 0;
        target_ = requested < room ? requested : room;
        if (target_ > slots_.size()) target_ = static_cast<unsigned>(slots_.size());
        difficulty_ = difficulty;
    }

    unsigned Occupied() const {
        unsigned count = 0;
        for (const auto& slot : slots_) count += slot.state != State::Empty;
        return count;
    }

    // Return one new command, marking it in flight before returning.
    BotOrder Next() {
        unsigned wanted = 0;
        Slot *pending = nullptr, *playing = nullptr, *empty = nullptr;
        for (auto& slot : slots_) {
            switch (slot.state) {
                case State::Pending: pending = &slot; ++wanted; break;
                case State::Playing: playing = &slot; ++wanted; break;
                case State::Empty: empty = &slot; break;
                default: break;
            }
        }
        if (wanted > target_) {
            Slot& slot = pending ? *pending : *playing;
            slot.state = pending ? State::Cancelling : State::Retiring;
            return {pending ? BotAction::Cancel : BotAction::Retire, slot.ticket, slot.difficulty};
        }
        if (!remaining_ && empty && Occupied() < target_ &&
            serial_ != (std::numeric_limits<std::uint64_t>::max)()) {
            *empty = {State::Pending, ++serial_, difficulty_};
            return {BotAction::Spawn, serial_, difficulty_};
        }
        return {};
    }

    // Call after draining Next() on roster changes, before activating a bot.
    bool Activate(std::uint64_t ticket) {
        Slot* slot = Find(ticket);
        if (!slot || slot->state != State::Pending || Occupied() > target_) return false;
        slot->state = State::Playing;
        if (!remaining_) retryDelay_ = 0;
        return true;
    }

    // Report only a confirmed failed spawn after provisional actor cleanup.
    // One shared cooldown prevents parallel failures from retrying every frame.
    bool SpawnFailed(std::uint64_t ticket) {
        Slot* slot = Find(ticket);
        if (!slot || slot->state != State::Pending) return false;
        *slot = {};
        if (!remaining_) {
            retryDelay_ = retryDelay_ == 0 ? 1 : (retryDelay_ < 64 ? retryDelay_ * 2 : 64);
            remaining_ = retryDelay_;
        }
        return true;
    }

    // Advance once per authoritative retry interval, never per Next() call.
    void RetryTick() {
        if (remaining_) --remaining_;
    }

    // Only after confirmed cancellation or controller departure.
    bool Gone(std::uint64_t ticket) {
        Slot* slot = Find(ticket);
        if (!slot) return false;
        *slot = {};
        return true;
    }
};
}
