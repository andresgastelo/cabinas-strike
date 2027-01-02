#pragma once
#include "WeaponReplica.h"
#include <map>

namespace Cabinas {

struct SlotSnapshot {
    WeaponContext context;
    WeaponSlot slot;
};

struct PickupIntent {
    WeaponCommand command;
    std::uint64_t observedSlotVersion;
};

// One logical slot per player life. Bind on trusted spawn, never from a packet.
class SlotReplica {
    const WeaponContext context_;
    const EntityId player_;
    std::optional<WeaponSlot> state_;
    // One revision per verified weapon for this player life.
    std::map<EntityId, std::uint64_t> pickups_;
public:
    SlotReplica(WeaponContext context, EntityId player)
        : context_(context), player_(player) {}

    bool Accept(const SlotSnapshot& next) {
        if (!player_ || !context_.match || !context_.life ||
            next.context.match != context_.match || next.context.life != context_.life ||
            next.slot.player != player_) return false;
        if (!next.slot.weapon && next.slot.pickupRevision) return false;
        if (state_) {
            if (next.slot.version <= state_->version) return false;
            // Only pickups and releases advance the slot version.
            const auto gap = next.slot.version - state_->version;
            const bool changed = bool(next.slot.weapon) != bool(state_->weapon);
            if (changed != bool(gap % 2)) return false;
        }
        if (next.slot.pickupRevision) {
            const auto pickup = next.slot.pickupRevision;
            auto [entry, inserted] = pickups_.try_emplace(next.slot.weapon, pickup);
            if (!inserted) {
                const auto prior = entry->second;
                if (pickup <= prior || pickup - prior < 2) return false;
                entry->second = pickup;
            }
        }
        state_ = next.slot;
        return true;
    }

    std::optional<WeaponSlot> State() const { return state_; }

    // Hide the counter until both streams describe the same acquisition.
    std::optional<WeaponAmmo> VisibleAmmo(const WeaponReplica& replica) const {
        const auto item = replica.State();
        if (!state_ || !state_->weapon || !state_->pickupRevision || !item ||
            item->match != context_.match || item->owner != player_ ||
            item->weapon != state_->weapon || item->pickupRevision != state_->pickupRevision)
            return std::nullopt;
        return item->ammo;
    }

    // Copy at input time. Never refresh the version on retransmission.
    std::optional<PickupIntent> ObservePickup(EntityId weapon, std::uint64_t revision) const {
        if (!weapon || !state_ || state_->weapon ||
            state_->version >= (std::numeric_limits<std::uint64_t>::max)()-1)
            return std::nullopt;
        return PickupIntent{{context_.match,{player_,context_.life,weapon,revision}},
                            state_->version};
    }
};
}
