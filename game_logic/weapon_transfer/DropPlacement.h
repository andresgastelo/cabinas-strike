#pragma once
#include "PendingDrops.h"

namespace Cabinas {

// Synchronous game-thread adapter. Reserve may run other placement callbacks.
// The caller keeps the match storage and adapter alive through this call.
template<class World>
Transfer TryPlaceDrop(PendingDrops& drops, WeaponCommand event, World& world) {
    if (!drops.IsPending(event, world.ActiveMatch())) return Transfer::Stale;
    auto reservation = world.Reserve(event);
    if (!reservation)
        return drops.IsPending(event, world.ActiveMatch()) ? Transfer::Blocked : Transfer::Stale;

    std::unique_ptr<WeaponTransfer> item;
    static_assert(noexcept(world.Release(*reservation)));
    static_assert(noexcept(world.Publish(*reservation, std::move(item))));
    static_assert(noexcept(world.ActiveMatch()));
    const auto result = drops.Place(event, world.ActiveMatch(), true, item);
    if (result == Transfer::Applied)
        world.Publish(*reservation, std::move(item));
    else
        world.Release(*reservation);
    return result;
}
}
