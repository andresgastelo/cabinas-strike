#pragma once
#include <cstdint>
#include <limits>

namespace Cabinas {
using EntityId = std::uint64_t;

// IDs are stable for a match. Zero means no holder or an empty slot.
struct WeaponSlot {
    EntityId player;
    EntityId weapon;
};

// Capture at request time. Never substitute the current life on delayed delivery.
struct WeaponRequest {
    EntityId player, life, weapon;
    std::uint64_t revision;
};

struct PickupChecks {
    bool alive;
    bool inReach;
    bool unobstructed;
};

enum class Transfer {
    Applied, InvalidActor, Stale, Unavailable, SlotOccupied, NotOwner, Blocked
};

// Keep one authoritative instance per weapon on the server game thread.
// The caller resolves all IDs, inventory slots and physical checks server-side.
class WeaponTransfer {
    const EntityId id_;
    EntityId owner_ = 0;
    std::uint64_t revision_ = 0;

    Transfer Check(const WeaponSlot& slot, std::uint64_t expected) const {
        if (!id_ || !slot.player) return Transfer::InvalidActor;
        if (expected != revision_ ||
            revision_ == (std::numeric_limits<std::uint64_t>::max)()) return Transfer::Stale;
        return Transfer::Applied;
    }

    Transfer Match(const WeaponSlot& slot, EntityId currentLife,
                   const WeaponRequest& request) const {
        if (!currentLife || !slot.player || request.player != slot.player)
            return Transfer::InvalidActor;
        if (request.life != currentLife || request.weapon != id_)
            return Transfer::Stale;
        return Check(slot,request.revision);
    }

    Transfer Release(WeaponSlot& slot, bool placementReady) {
        if (owner_ != slot.player || slot.weapon != id_) return Transfer::NotOwner;
        if (!placementReady) return Transfer::Blocked;
        slot.weapon = 0;
        owner_ = 0;
        ++revision_;
        return Transfer::Applied;
    }

public:
    explicit WeaponTransfer(EntityId id) : id_(id) {}
    WeaponTransfer(const WeaponTransfer&) = delete;
    WeaponTransfer& operator=(const WeaponTransfer&) = delete;

    EntityId Id() const { return id_; }
    EntityId Owner() const { return owner_; }
    std::uint64_t Revision() const { return revision_; }

    Transfer Pickup(WeaponSlot& slot, std::uint64_t expected, PickupChecks checks) {
        const auto status = Check(slot, expected);
        if (status != Transfer::Applied) return status;
        if (owner_) return Transfer::Unavailable;
        if (slot.weapon) return Transfer::SlotOccupied;
        if (!checks.alive || !checks.inReach || !checks.unobstructed) return Transfer::Blocked;
        owner_ = slot.player;
        slot.weapon = id_;
        ++revision_;
        return Transfer::Applied;
    }

    Transfer Drop(WeaponSlot& slot, std::uint64_t expected, bool alive, bool placementReady) {
        const auto status = Check(slot, expected);
        if (status != Transfer::Applied) return status;
        if (!alive) return Transfer::Blocked;
        return Release(slot, placementReady);
    }

    // Network-facing adapter entry points. Resolve slot and life on the server.
    Transfer TryPickup(WeaponSlot& slot, EntityId currentLife,
                       WeaponRequest request, PickupChecks checks) {
        const auto status = Match(slot,currentLife,request);
        return status == Transfer::Applied ? Pickup(slot,request.revision,checks) : status;
    }

    Transfer TryDrop(WeaponSlot& slot, EntityId currentLife, WeaponRequest request,
                     bool alive, bool placementReady) {
        const auto status = Match(slot,currentLife,request);
        return status == Transfer::Applied
            ? Drop(slot,request.revision,alive,placementReady) : status;
    }

    // Only the authoritative death handler may initiate this operation.
    Transfer DeathLoot(WeaponSlot& slot, std::uint64_t expected, bool placementReady) {
        const auto status = Check(slot, expected);
        if (status != Transfer::Applied) return status;
        return Release(slot, placementReady);
    }
};
}
