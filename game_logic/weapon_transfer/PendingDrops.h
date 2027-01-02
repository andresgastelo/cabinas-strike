#pragma once
#include "PendingLoot.h"
#include <map>
#include <list>
#include <iterator>
#include <vector>

namespace Cabinas {

// Match-owned storage. Retry by original death command in any order.
class PendingDrops {
    friend class DropRetry;
    // Scheduling state survives replacement of a server tick handler.
    const std::size_t retryBudget_;
    std::optional<std::uint64_t> lastRetryTick_;
    bool retryRunning_ = false;
    const EntityId match_;
    const std::size_t capacity_;
    using Queue = std::list<WeaponCommand>;
    struct Entry {
        PendingLoot loot;
        Queue::iterator position;
    };
    Queue queue_;
    std::map<EntityId, Entry> drops_;
public:
    enum class CaptureResult { Stored, Rejected, Full };

    PendingDrops(EntityId match, std::size_t capacity, std::size_t retryBudget = 0)
        : retryBudget_(retryBudget), match_(match), capacity_(capacity) {}
    std::size_t Size() const { return drops_.size(); }
    bool ForMatch(EntityId match) const { return match && match == match_; }

    // Call once per retry tick. Copy before any adapter placement callbacks.
    std::vector<WeaponCommand> RetryBatch(EntityId activeMatch, std::size_t budget) {
        if (retryRunning_) return {};
        return SelectBatch(activeMatch, budget);
    }

private:
    std::vector<WeaponCommand> SelectBatch(EntityId activeMatch, std::size_t budget) {
        std::vector<WeaponCommand> batch;
        if (!activeMatch || activeMatch != match_) return batch;
        const auto count = budget < queue_.size() ? budget : queue_.size();
        batch.reserve(count);
        for (std::size_t i = 0; i < count; ++i) {
            batch.push_back(queue_.front());
            queue_.splice(queue_.end(), queue_, queue_.begin());
        }
        return batch;
    }

public:
    CaptureResult Capture(WeaponCommand event, WeaponContext active,
                          WeaponSlot& slot, std::unique_ptr<WeaponTransfer>& held) {
        const auto id = event.request.weapon;
        if (!match_ || active.match != match_ || event.match != match_ ||
            !id || drops_.count(id)) return CaptureResult::Rejected;
        // Only a valid death can require retention and a later retry.
        if (drops_.size() >= capacity_) {
            return PendingLoot::ValidDeath(event, active, slot, held.get())
                ? CaptureResult::Full : CaptureResult::Rejected;
        }
        // Allocate the queue node before transferring ownership.
        Queue staged{event};
        auto entry = drops_.try_emplace(id).first;
        if (!entry->second.loot.Capture(event, active, slot, held)) {
            drops_.erase(entry);
            return CaptureResult::Rejected;
        }
        queue_.splice(queue_.end(), staged);
        entry->second.position = std::prev(queue_.end());
        return CaptureResult::Stored;
    }

    // Check before expensive placement queries. Place rechecks after callbacks.
    bool IsPending(const WeaponCommand& event, EntityId activeMatch) const {
        const auto entry = drops_.find(event.request.weapon);
        return entry != drops_.end() && entry->second.loot.Matches(event, activeMatch);
    }

    Transfer Place(WeaponCommand event, EntityId activeMatch, bool ready,
                   std::unique_ptr<WeaponTransfer>& destination) {
        const auto entry = drops_.find(event.request.weapon);
        if (entry == drops_.end()) return Transfer::Stale;
        const auto result = entry->second.loot.Place(event, activeMatch, ready, destination);
        if (result == Transfer::Applied) {
            queue_.erase(entry->second.position);
            drops_.erase(entry);
        }
        return result;
    }
};
}
