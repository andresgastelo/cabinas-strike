#pragma once
#include "SlotReplica.h"
#include "WeaponSupply.h"

namespace Cabinas {

// Run on the server thread. Resolve slot and held from the connection,
// and active from the server session immediately before the transfer.
inline Transfer TakeFromSupply(WeaponSupply& source, const PickupIntent& input,
                               WeaponContext active, double now, WeaponSlot& slot,
                               PickupChecks checks, std::unique_ptr<WeaponTransfer>& held) {
    const auto& request = input.command.request;
    return source.TryTake(input.command.match, active.match, request.player,
                          request.life, active.life, {input.observedSlotVersion, slot.version},
                          request.weapon, request.revision, now, slot, checks, held);
}
}
