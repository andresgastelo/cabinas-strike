#include "SupplyPickup.h"
#include "PendingLoot.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

int main() {
    constexpr WeaponContext active{12,1};
    constexpr PickupChecks clear{true,true,true};
    WeaponSupply source(12,5,10);
    auto held = std::make_unique<WeaponTransfer>(11);
    assert(held->InitializeAmmo({5,3,8}));
    assert(source.PlacePrepared(source.Ticket(),12,held,0,true));
    WeaponSlot slot{7,0};
    SlotReplica client(active,7);
    assert(client.Accept({active,slot}));
    const auto delayed = client.ObservePickup(11,0).value();
    WeaponTransfer other(22);
    assert(other.Pickup(slot,0,clear)==Transfer::Applied);
    assert(other.Drop(slot,1,true,true)==Transfer::Applied);
    assert(TakeFromSupply(source,delayed,active,1,slot,clear,held)==Transfer::Stale);
    assert(!held && source.Available()==11 && slot.version==2);
    assert(client.Accept({active,slot}));
    const auto fresh = client.ObservePickup(11,0).value();
    assert(TakeFromSupply(source,fresh,{12,2},2,slot,clear,held)==Transfer::Stale);
    assert(TakeFromSupply(source,fresh,{13,1},2,slot,clear,held)==Transfer::Stale);
    assert(TakeFromSupply(source,fresh,active,3,slot,clear,held)==Transfer::Applied);
    assert(!source.Ready(12) && source.Ready(13));
    WeaponReplica weapon(12,11);
    assert(weapon.Accept(WeaponSnapshot::Capture(12,*held)));
    assert(!client.VisibleAmmo(weapon));
    assert(client.Accept({active,slot}));
    assert(client.VisibleAmmo(weapon).value().loaded==3);
    PendingLoot pending;
    const WeaponCommand death{12,{7,1,11,1}};
    assert(pending.Capture(death,active,slot,held));
    assert(client.Accept({active,slot}));
    assert(!client.VisibleAmmo(weapon));
    assert(pending.Place(death,12,false,held)==Transfer::Blocked);
    assert(source.Place(source.Ticket(),12,12,13,true));
    assert(TakeFromSupply(source,fresh,active,14,slot,clear,held)==Transfer::Stale);
    assert(pending.Place(death,12,true,held)==Transfer::Applied);
    assert(source.Available()==12 && held->Id()==11 && !held->Owner());
}
