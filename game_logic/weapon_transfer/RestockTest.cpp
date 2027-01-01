#include "WeaponSupply.h"
#include <cassert>
#ifdef NDEBUG
#error Assertions required
#endif

using namespace Cabinas;

int main() {
    WeaponSupply pad(12,5,10), neighbor(12,6,10), restarted(13,5,10);
    assert(!WeaponSupply(12,0,10).Ready(0));
    auto initial = pad.Ticket();
    assert(!neighbor.Place(initial,12,1,0,true));
    assert(!restarted.Place(initial,13,1,0,true));
    assert(!pad.Place(initial,13,1,0,true));
    assert(pad.Place(initial,12,1,0,true));

    WeaponSlot slot{7,0};
    constexpr PickupChecks clear{true,true,true};
    std::unique_ptr<WeaponTransfer> held;
    assert(pad.Take(1,0,1,slot,clear,held)==Transfer::Applied);
    auto first = pad.Ticket();
    assert(!pad.Place(first,12,2,10.99,true));
    assert(!pad.Place(first,12,2,11,false));
    assert(!pad.Place(initial,12,99,11,true));
    assert(pad.Ready(11) && !pad.Available());
    assert(pad.Place(first,12,2,11,true));

    assert(held->Drop(slot,1,true,true)==Transfer::Applied);
    auto ground = std::move(held);
    assert(pad.Take(2,0,12,slot,clear,held)==Transfer::Applied);
    auto second = pad.Ticket();
    // A duplicate timer arrives when the next cycle is already eligible.
    assert(!pad.Place(first,12,100,22,true));
    assert(pad.Ready(22) && !pad.Available());
    assert(pad.Place(second,12,3,22,true));
    assert(pad.Available()==3 && slot.weapon==2 && held->Owner()==7 && !ground->Owner());
}
