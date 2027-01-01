#include "WeaponSupply.h"
#include <cassert>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas;

int main() {
    WeaponSupply pad(12,5,10);
    assert(pad.Place(pad.Ticket(),12,11,0,true));
    WeaponSlot slot{7,0};
    constexpr PickupChecks clear{true,true,true};
    std::unique_ptr<WeaponTransfer> held;
    WeaponTransfer other(22);
    // A request was sent with an empty slot. A different pickup and
    // manual drop both complete before the delayed request arrives.
    assert(other.Pickup(slot,0,clear)==Transfer::Applied);
    assert(other.Drop(slot,1,true,true)==Transfer::Applied);
    assert(pad.TryTake(12,12,7,1,1,{0,2},11,0,2,slot,clear,held)==Transfer::Stale);
    assert(!held && !slot.weapon && pad.Available()==11);
    assert(pad.TryTake(12,12,7,1,1,{3,2},11,0,3,slot,clear,held)==Transfer::Stale);
    assert(pad.TryTake(12,12,7,1,1,{2,2},11,0,4,slot,clear,held)==Transfer::Applied);
    assert(held && held->Owner()==7 && slot.weapon==11);
    assert(!pad.Ready(13.99) && pad.Ready(14));
    assert(held->Drop(slot,1,true,true)==Transfer::Applied);
    auto ground = std::move(held);
    assert(pad.Place(pad.Ticket(),12,12,14,true));
    assert(pad.TryTake(12,12,7,1,1,{4,4},11,0,15,slot,clear,held)==Transfer::Stale);
    assert(!held && !slot.weapon && pad.Available()==12 && ground->Id()==11);
}
