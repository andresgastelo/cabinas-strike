#pragma once
#include "WeaponTransfer.h"
#include <memory>
#include <utility>

namespace Cabinas {

// Server-owned retired inventory slot. Keep outside pawn and corpse lifetimes.
class PendingLoot {
    EntityId capturedMatch_ = 0;
    WeaponRequest event_{};
    WeaponSlot retired_{};
    std::unique_ptr<WeaponTransfer> item_;
public:
    PendingLoot() = default;
    PendingLoot(const PendingLoot&) = delete;
    PendingLoot& operator=(const PendingLoot&) = delete;

    bool Pending() const { return bool(item_); }

    static bool ValidDeath(WeaponCommand event, WeaponContext active,
                           const WeaponSlot& slot, const WeaponTransfer* held) {
        if (!active.match || event.match != active.match) return false;
        const auto& death = event.request;
        if (!slot.CanAdvance() || !held || !active.life || death.life!=active.life ||
            !slot.player || death.player!=slot.player || held->Owner()!=slot.player ||
            !slot.weapon || death.weapon!=slot.weapon || held->Id()!=slot.weapon ||
            slot.pickupRevision != held->PickupRevision() ||
            death.revision!=held->Revision() ||
            death.revision==(std::numeric_limits<EntityId>::max)()) return false;
        return true;
    }

    // Call synchronously on confirmed death, before reusing the live slot.
    bool Capture(WeaponCommand event, WeaponContext active, WeaponSlot& slot,
                 std::unique_ptr<WeaponTransfer>& held) {
        if (item_ || !ValidDeath(event, active, slot, held.get())) return false;
        capturedMatch_=active.match;
        event_=event.request;
        retired_=slot;
        item_=std::move(held);
        slot.weapon=0;
        slot.pickupRevision=0;
        ++slot.version;
        return true;
    }

    bool Matches(const WeaponCommand& event, EntityId activeMatch) const {
        const auto& death = event.request;
        return item_ && activeMatch && event.match == activeMatch &&
               capturedMatch_ == activeMatch && death.player == event_.player &&
               death.life == event_.life && death.weapon == event_.weapon &&
               death.revision == event_.revision;
    }

    // Destination is a reserved, unpublished ground actor's inventory.
    Transfer Place(WeaponCommand event, EntityId activeMatch, bool ready,
                   std::unique_ptr<WeaponTransfer>& destination) {
        if (!Matches(event, activeMatch)) return Transfer::Stale;
        if (destination) return Transfer::SlotOccupied;
        const auto result=item_->DeathLoot(retired_,event_.revision,ready);
        if (result==Transfer::Applied) destination=std::move(item_);
        return result;
    }
};
}
