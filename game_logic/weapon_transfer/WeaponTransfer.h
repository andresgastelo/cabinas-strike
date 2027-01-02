#pragma once
#include <cstdint>
#include <limits>
#include <optional>

namespace Cabinas {
using EntityId = std::uint64_t;

// IDs are stable for a match. Zero means no holder or an empty slot.
struct WeaponSlot {
    EntityId player;
    EntityId weapon;
    std::uint64_t version = 0;
    std::uint64_t pickupRevision = 0;

    bool CanAdvance() const {
        return version != (std::numeric_limits<std::uint64_t>::max)();
    }
};

// Capture at request time. Never substitute the current life on delayed delivery.
struct WeaponRequest {
    EntityId player, life, weapon;
    std::uint64_t revision;
};

// Resolve context from the authoritative session at delivery. Preserve the
// command's original match even for delayed server-side reload callbacks.
struct WeaponContext {
    EntityId match, life;
};

struct WeaponCommand {
    EntityId match;
    WeaponRequest request;
};

struct WeaponAmmo {
    std::uint32_t capacity, loaded, reserve;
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
    std::optional<WeaponAmmo> ammo_;
    EntityId owner_ = 0;
    std::uint64_t pickupRevision_ = 0;
    std::uint64_t revision_ = 0;

    Transfer Check(const WeaponSlot& slot, std::uint64_t expected) const {
        if (!id_ || !slot.player) return Transfer::InvalidActor;
        if (expected != revision_ ||
            revision_ == (std::numeric_limits<std::uint64_t>::max)()) return Transfer::Stale;
        return Transfer::Applied;
    }

    Transfer Match(const WeaponSlot& slot, WeaponContext current,
                   const WeaponCommand& command) const {
        if (!current.match || command.match != current.match) return Transfer::Stale;
        const auto& request = command.request;
        if (!current.life || !slot.player || request.player != slot.player)
            return Transfer::InvalidActor;
        if (request.life != current.life || request.weapon != id_)
            return Transfer::Stale;
        return Check(slot,command.request.revision);
    }

    Transfer Release(WeaponSlot& slot, bool placementReady) {
        if (owner_ != slot.player || slot.weapon != id_) return Transfer::NotOwner;
        if (slot.pickupRevision != pickupRevision_) return Transfer::Stale;
        if (!placementReady) return Transfer::Blocked;
        if (!slot.CanAdvance()) return Transfer::Stale;
        slot.weapon = 0;
        slot.pickupRevision = pickupRevision_ = 0;
        ++slot.version;
        owner_ = 0;
        ++revision_;
        return Transfer::Applied;
    }

public:
    explicit WeaponTransfer(EntityId id) : id_(id) {}
    WeaponTransfer(const WeaponTransfer&) = delete;
    WeaponTransfer& operator=(const WeaponTransfer&) = delete;

    EntityId Id() const { return id_; }
    std::uint64_t PickupRevision() const { return pickupRevision_; }
    EntityId Owner() const { return owner_; }
    std::uint64_t Revision() const { return revision_; }

    // Initialize once at creation, before publishing the first pickup.
    bool InitializeAmmo(WeaponAmmo initial) {
        if (!id_ || revision_ || ammo_ || !initial.capacity ||
            initial.loaded > initial.capacity) return false;
        ammo_=initial;
        return true;
    }

    std::optional<WeaponAmmo> Ammo() const { return ammo_; }

    // Only after the server approves a shot or completes a reload.
    enum class AmmoEvent { Shot, Reload };
    Transfer CommitAmmo(const WeaponSlot& slot, WeaponContext current,
                        WeaponCommand command, bool alive, AmmoEvent event) {
        const auto status=Match(slot,current,command);
        if (status!=Transfer::Applied) return status;
        if (owner_!=slot.player || slot.weapon!=id_) return Transfer::NotOwner;
        if (slot.pickupRevision != pickupRevision_) return Transfer::Stale;
        if (!alive || !ammo_) return Transfer::Blocked;
        auto& a=*ammo_;
        if (event==AmmoEvent::Shot) {
            if (!a.loaded) return Transfer::Blocked;
            --a.loaded;
        } else if (event==AmmoEvent::Reload) {
            const auto room=a.capacity-a.loaded;
            const auto count=room<a.reserve ? room : a.reserve;
            if (!count) return Transfer::Blocked;
            a.reserve-=count;
            a.loaded+=count;
        } else return Transfer::Blocked;
        ++revision_;
        return Transfer::Applied;
    }

    Transfer Pickup(WeaponSlot& slot, std::uint64_t expected, PickupChecks checks) {
        const auto status = Check(slot, expected);
        if (status != Transfer::Applied) return status;
        if (owner_) return Transfer::Unavailable;
        if (slot.weapon) return Transfer::SlotOccupied;
        if (!checks.alive || !checks.inReach || !checks.unobstructed) return Transfer::Blocked;
        // Reserve one more increment for the eventual release.
        if (slot.version >= (std::numeric_limits<std::uint64_t>::max)() - 1)
            return Transfer::Stale;
        owner_ = slot.player;
        ++slot.version;
        slot.weapon = id_;
        ++revision_;
        slot.pickupRevision = pickupRevision_ = revision_;
        return Transfer::Applied;
    }

    Transfer Drop(WeaponSlot& slot, std::uint64_t expected, bool alive, bool placementReady) {
        const auto status = Check(slot, expected);
        if (status != Transfer::Applied) return status;
        if (!alive) return Transfer::Blocked;
        return Release(slot, placementReady);
    }

    // Network-facing adapter entry points. Resolve slot and life on the server.
    Transfer TryPickup(WeaponSlot& slot, WeaponContext current,
                       WeaponCommand command, std::uint64_t observedSlotVersion,
                       PickupChecks checks) {
        const auto status = Match(slot,current,command);
        if (status != Transfer::Applied) return status;
        if (observedSlotVersion != slot.version) return Transfer::Stale;
        return Pickup(slot, command.request.revision, checks);
    }

    Transfer TryDrop(WeaponSlot& slot, WeaponContext current, WeaponCommand command,
                     bool alive, bool placementReady) {
        const auto status = Match(slot,current,command);
        return status == Transfer::Applied
            ? Drop(slot,command.request.revision,alive,placementReady) : status;
    }

    // Only the authoritative death handler may initiate this operation.
    Transfer DeathLoot(WeaponSlot& slot, std::uint64_t expected, bool placementReady) {
        const auto status = Check(slot, expected);
        if (status != Transfer::Applied) return status;
        return Release(slot, placementReady);
    }
};
}
