#pragma once
#include "PendingLoot.h"
#include <map>

namespace Cabinas {

// Match-owned storage. Retry by original death command in any order.
class PendingDrops {
    const EntityId match_;
    const std::size_t capacity_;
    std::map<EntityId, PendingLoot> drops_;
public:
    enum class CaptureResult { Stored, Rejected, Full };

    PendingDrops(EntityId match, std::size_t capacity)
        : match_(match), capacity_(capacity) {}
    std::size_t Size() const { return drops_.size(); }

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
        auto entry = drops_.try_emplace(id).first;
        if (!entry->second.Capture(event, active, slot, held)) {
            drops_.erase(entry);
            return CaptureResult::Rejected;
        }
        return CaptureResult::Stored;
    }

    Transfer Place(WeaponCommand event, EntityId activeMatch, bool ready,
                   std::unique_ptr<WeaponTransfer>& destination) {
        const auto entry = drops_.find(event.request.weapon);
        if (entry == drops_.end()) return Transfer::Stale;
        const auto result = entry->second.Place(event, activeMatch, ready, destination);
        if (result == Transfer::Applied) drops_.erase(entry);
        return result;
    }
};
}
