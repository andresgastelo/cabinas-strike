#pragma once
#include "WeaponTransfer.h"

namespace Cabinas {

// Publish only complete, committed server states. Retired slots stay private.
struct WeaponSnapshot {
    EntityId match, weapon, owner, revision;
    std::optional<WeaponAmmo> ammo;
    std::uint64_t pickupRevision = 0;

    static WeaponSnapshot Capture(EntityId match, const WeaponTransfer& item) {
        return {match, item.Id(), item.Owner(), item.Revision(), item.Ammo(), item.PickupRevision()};
    }
};

// One per match and weapon instance. Keep across actor relevancy changes.
class WeaponReplica {
    const EntityId match_, id_;
    std::optional<WeaponSnapshot> state_;
public:
    WeaponReplica(EntityId match, EntityId id) : match_(match), id_(id) {}
    std::optional<WeaponSnapshot> State() const { return state_; }

    bool Accept(const WeaponSnapshot& next) {
        if (!match_ || next.match != match_) return false;
        if (!id_ || next.weapon != id_ || (!next.revision && next.owner)) return false;
        if (next.pickupRevision > next.revision || (!next.owner && next.pickupRevision))
            return false;
        if (next.ammo && (!next.ammo->capacity || next.ammo->loaded > next.ammo->capacity))
            return false;
        if (state_) {
            if (next.revision <= state_->revision ||
                next.ammo.has_value() != state_->ammo.has_value()) return false;
            // A pickup already covered by our history must still be the
            // same possession. A new one requires a release if held.
            if (next.pickupRevision) {
                if (next.pickupRevision <= state_->revision) {
                    if (next.owner != state_->owner ||
                        (state_->pickupRevision && next.pickupRevision != state_->pickupRevision))
                        return false;
                } else if (state_->owner && next.pickupRevision - state_->revision < 2) {
                    return false;
                }
            }
            if (next.ammo && next.ammo->capacity != state_->ammo->capacity) return false;
        }
        state_ = next;
        return true;
    }
};
}
