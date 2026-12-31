#pragma once
#include "BotRoster.h"
#include <map>
#include <optional>

namespace Cabinas {
// One server game-thread owner per match. Session keys are local, nonzero IDs.
class MatchSlots {
    using Id = std::uint64_t;
public:
    struct Join { Id player, serial; };

    explicit MatchSlots(unsigned capacity) : capacity_(capacity) {}
    MatchSlots(const MatchSlots&) = delete;
    MatchSlots& operator=(const MatchSlots&) = delete;

    void ConfigureBots(unsigned count, BotDifficulty difficulty) {
        requested_ = count;
        difficulty_ = difficulty;
        Refresh();
    }

    std::optional<Join> Reserve(Id player) {
        if (!player || humans_.size() >= capacity_ || humans_.count(player) ||
            serial_ == (std::numeric_limits<Id>::max)()) return std::nullopt;
        humans_.emplace(player, Entry{++serial_,false});
        Refresh();
        return Join{player,serial_};
    }

    bool Admit(Join ticket) {
        auto it = humans_.find(ticket.player);
        if (it == humans_.end() || it->second.serial != ticket.serial ||
            it->second.connected)
            return false;
        // Existing players and older pending joins each own a seat.
        // A later reservation cannot delay an earlier one.
        unsigned claimed = bots_.Occupied();
        if (claimed >= capacity_) return false;
        for (const auto& entry : humans_) {
            const auto& human = entry.second;
            if ((human.connected || human.serial < ticket.serial) && ++claimed >= capacity_)
                return false;
        }
        it->second.connected = true;
        return true;
    }

    // Only the server's deadline callback for this exact pending join.
    // A late timer must never disconnect a player who already got in.
    bool ExpirePending(Join ticket) {
        auto it = humans_.find(ticket.player);
        if (it == humans_.end() || it->second.connected) return false;
        return Leave(ticket);
    }

    // Confirmed join cancellation or disconnect only. Keep seats through deaths.
    bool Leave(Join ticket) {
        auto it = humans_.find(ticket.player);
        if (it == humans_.end() || it->second.serial != ticket.serial) return false;
        humans_.erase(it);
        Refresh();
        return true;
    }

    bool SpawnFailed(Id bot) { return bots_.SpawnFailed(bot); }
    void RetryTick() { bots_.RetryTick(); }
    BotOrder Next() { return bots_.Next(); }
    bool Activate(Id bot) { return bots_.Activate(bot); }
    bool Gone(Id bot) { return bots_.Gone(bot); }

private:
    struct Entry { Id serial; bool connected; };
    const unsigned capacity_;
    unsigned requested_ = 0;
    BotDifficulty difficulty_ = BotDifficulty::Normal;
    Id serial_ = 0;
    std::map<Id, Entry> humans_;
    BotRoster bots_;
    void Refresh() {
        bots_.Configure(requested_,capacity_,static_cast<unsigned>(humans_.size()),difficulty_);
    }
};
}
