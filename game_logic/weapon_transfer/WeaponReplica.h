#pragma once
#include "WeaponTransfer.h"

namespace Cabinas {

// Publish only complete, committed server states. Retired slots stay private.
struct WeaponSnapshot {
    EntityId weapon, owner, revision;
    std::optional<WeaponAmmo> ammo;

    static WeaponSnapshot Capture(const WeaponTransfer& item) {
        return {item.Id(), item.Owner(), item.Revision(), item.Ammo()};
    }
};

// One per match and weapon instance. Keep across actor relevancy changes.
class WeaponReplica {
    const EntityId id_;
    std::optional<WeaponSnapshot> state_;
public:
    explicit WeaponReplica(EntityId id) : id_(id) {}
    std::optional<WeaponSnapshot> State() const { return state_; }

    bool Accept(const WeaponSnapshot& next) {
        if (!id_ || next.weapon != id_ || (!next.revision && next.owner)) return false;
        if (next.ammo && (!next.ammo->capacity || next.ammo->loaded > next.ammo->capacity))
            return false;
        if (state_) {
            if (next.revision <= state_->revision ||
                next.ammo.has_value() != state_->ammo.has_value()) return false;
            if (next.ammo && next.ammo->capacity != state_->ammo->capacity) return false;
        }
        state_ = next;
        return true;
    }
};
}
