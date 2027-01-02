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
    struct Possession {
        EntityId owner, revision, pickup;
    };
    std::optional<Possession> lastKnown_;

    static bool Consistent(Possession prior, const WeaponSnapshot& next) {
        if (next.pickupRevision <= prior.revision)
            return next.owner == prior.owner &&
                   (!prior.pickup || next.pickupRevision == prior.pickup);
        // Switching from a held item requires a release and a pickup.
        return !prior.owner || next.pickupRevision - prior.revision >= 2;
    }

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
            // Legacy packets omit pickup IDs but cannot skip a required release.
            if (state_->owner && next.owner && state_->owner != next.owner &&
                next.revision - state_->revision < 2) return false;
            if (next.pickupRevision) {
                const Possession recent{state_->owner, state_->revision, state_->pickupRevision};
                if (!Consistent(recent, next) ||
                    (lastKnown_ && !Consistent(*lastKnown_, next))) return false;
            }
            if (next.ammo && next.ammo->capacity != state_->ammo->capacity) return false;
            // Ownership changes consume a revision. A gap may hide ammo events.
            if (next.ammo && next.owner != state_->owner &&
                next.revision - state_->revision == 1 &&
                (next.ammo->loaded != state_->ammo->loaded ||
                 next.ammo->reserve != state_->ammo->reserve)) return false;
        }
        // Legacy held snapshots omit the pickup ID. Preserve the last
        // verified boundary without using it to display unverified ammo.
        if (!next.owner || next.pickupRevision)
            lastKnown_ = Possession{next.owner, next.revision, next.pickupRevision};
        state_ = next;
        return true;
    }
};
}
