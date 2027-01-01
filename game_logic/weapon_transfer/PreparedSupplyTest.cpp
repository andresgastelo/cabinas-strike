#include "WeaponSupply.h"
#include <cassert>
#ifdef NDEBUG
#error Assertions required
#endif

using namespace Cabinas;

int main() {
    WeaponSupply pad(12,5,10);
    auto ticket = pad.Ticket();
    std::unique_ptr<WeaponTransfer> item;
    assert(!pad.PlacePrepared(ticket,12,item,0,true));
    item = std::make_unique<WeaponTransfer>(11);
    auto* original = item.get();
    assert(!pad.PlacePrepared(ticket,13,item,0,true));
    assert(!pad.PlacePrepared(ticket,12,item,0,false));
    assert(item.get() == original && !pad.Available());
    assert(pad.PlacePrepared(ticket,12,item,0,true));
    assert(!item && pad.Available() == 11);
    WeaponSlot slot{7,0};
    assert(pad.TryTake(12,12,7,1,1,{0,0},11,0,1,slot,{true,true,true},item)
           == Transfer::Applied);
    assert(item.get() == original);
    auto next = pad.Ticket();
    auto used = std::make_unique<WeaponTransfer>(15);
    WeaponSlot other{8,0};
    assert(used->Pickup(other,0,{true,true,true}) == Transfer::Applied);
    assert(!pad.PlacePrepared(next,12,used,11,true));
    assert(used->Drop(other,1,true,true) == Transfer::Applied);
    assert(!pad.PlacePrepared(next,12,used,11,true));
    assert(used && pad.Ready(11));
    auto fresh = std::make_unique<WeaponTransfer>(16);
    assert(!pad.PlacePrepared(ticket,12,fresh,11,true));
    assert(!pad.PlacePrepared(next,12,fresh,10,true));
    assert(pad.PlacePrepared(next,12,fresh,11,true));
    assert(!fresh && pad.Available() == 16);
}
