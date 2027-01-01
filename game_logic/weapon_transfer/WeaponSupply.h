#pragma once
#include "WeaponTransfer.h"
#include <cmath>
#include <memory>

namespace Cabinas {

// One server-owned supply slot. A successful pickup transfers the original
// object to inventory. Dropped guns must never be reattached to a supply.
class WeaponSupply {
    std::unique_ptr<WeaponTransfer> item_;
    const EntityId match_, source_;
    EntityId lastId_ = 0;
    double readyAt_ = 0;
    double placedAt_ = 0;
    double delay_;

public:
    struct Restock {
        EntityId match, source, previousWeapon;
    };

    WeaponSupply(EntityId match, EntityId source, double delaySeconds)
        : match_(match), source_(source), delay_(delaySeconds) {}

    // Capture once when scheduling the initial spawn or a post-pickup timer.
    Restock Ticket() const { return {match_, source_, lastId_}; }
    EntityId Available() const { return item_ ? lastId_ : 0; }

    bool Ready(double now) const {
        return match_ && source_ && !item_ && std::isfinite(now) && now >= readyAt_ &&
               std::isfinite(delay_) && delay_ > 0;
    }

    // Commit only after reserving a valid ground placement. The server's
    // global allocator issues strictly increasing nonzero match IDs.
    bool Place(Restock scheduled, EntityId activeMatch, EntityId id,
               double now, bool placementReady) {
        if (activeMatch != match_ || scheduled.match != match_ ||
            scheduled.source != source_ || scheduled.previousWeapon != lastId_)
            return false;
        if (!placementReady || !Ready(now) || id <= lastId_) return false;
        item_ = std::make_unique<WeaponTransfer>(id);
        lastId_ = id;
        placedAt_ = now;
        return true;
    }

    // Capture match and life with the input. Resolve activeMatch, currentLife and
    // the inventory from the authenticated connection at execution time.
    Transfer TryTake(EntityId observedMatch, EntityId activeMatch,
                     EntityId player, EntityId observedLife, EntityId currentLife,
                     EntityId expected, std::uint64_t revision, double now,
                     WeaponSlot& slot, PickupChecks checks,
                     std::unique_ptr<WeaponTransfer>& held) {
        if (!activeMatch || activeMatch != match_ || observedMatch != activeMatch)
            return Transfer::Stale;
        if (!player || player != slot.player || !currentLife)
            return Transfer::InvalidActor;
        if (observedLife != currentLife) return Transfer::Stale;
        return Take(expected,revision,now,slot,checks,held);
    }

    // Internal use only after authoritative life validation.
    Transfer Take(EntityId expected, std::uint64_t revision, double now,
                  WeaponSlot& slot, PickupChecks checks,
                  std::unique_ptr<WeaponTransfer>& held) {
        if (!item_) return Transfer::Unavailable;
        if (expected != lastId_) return Transfer::Stale;
        if (held) return Transfer::SlotOccupied;
        const double deadline = now + delay_;
        if (!std::isfinite(now) || now < placedAt_ ||
            !std::isfinite(deadline) || deadline <= now) return Transfer::Blocked;
        const auto result = item_->Pickup(slot, revision, checks);
        if (result == Transfer::Applied) {
            held = std::move(item_);
            readyAt_ = deadline;
        }
        return result;
    }
};
}
