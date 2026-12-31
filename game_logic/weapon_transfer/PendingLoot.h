#pragma once
#include "WeaponTransfer.h"
#include <memory>
#include <utility>

namespace Cabinas {

// Server-owned retired inventory slot. Keep outside pawn and corpse lifetimes.
class PendingLoot {
    WeaponRequest event_{};
    WeaponSlot retired_{};
    std::unique_ptr<WeaponTransfer> item_;
public:
    PendingLoot() = default;
    PendingLoot(const PendingLoot&) = delete;
    PendingLoot& operator=(const PendingLoot&) = delete;

    bool Pending() const { return bool(item_); }

    // Call synchronously on confirmed death, before reusing the live slot.
    bool Capture(WeaponRequest death, EntityId deadLife, WeaponSlot& slot,
                 std::unique_ptr<WeaponTransfer>& held) {
        if (item_ || !held || !deadLife || death.life!=deadLife ||
            !slot.player || death.player!=slot.player || held->Owner()!=slot.player ||
            !slot.weapon || death.weapon!=slot.weapon || held->Id()!=slot.weapon ||
            death.revision!=held->Revision() ||
            death.revision==(std::numeric_limits<EntityId>::max)()) return false;
        event_=death;
        retired_=slot;
        item_=std::move(held);
        slot.weapon=0;
        return true;
    }

    // Destination is a reserved, unpublished ground actor's inventory.
    Transfer Place(WeaponRequest death, bool ready,
                   std::unique_ptr<WeaponTransfer>& destination) {
        if (!item_ || death.player!=event_.player || death.life!=event_.life ||
            death.weapon!=event_.weapon || death.revision!=event_.revision)
            return Transfer::Stale;
        if (destination) return Transfer::SlotOccupied;
        const auto result=item_->DeathLoot(retired_,event_.revision,ready);
        if (result==Transfer::Applied) destination=std::move(item_);
        return result;
    }
};
}
