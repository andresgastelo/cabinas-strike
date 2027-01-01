#include "WeaponSupply.h"
#include <cassert>
#ifdef NDEBUG
#error Assertions required
#endif

using namespace Cabinas;
constexpr PickupChecks ok{true,true,true};

int main() {
    const double bad = std::numeric_limits<double>::quiet_NaN();
    assert(!WeaponSupply(12,5,bad).Ready(0));
    assert(!WeaponSupply(12,5,-1).Ready(0));
    assert(!WeaponSupply(12,5,0).Ready(0));
    WeaponSupply pad(12,5,12.5);
    WeaponSlot a{1,0}, b{2,0};
    std::unique_ptr<WeaponTransfer> one, two;
    assert(!pad.Place(pad.Ticket(),12,0,0,true));
    assert(!pad.Place(pad.Ticket(),12,1,bad,true));
    assert(!pad.Place(pad.Ticket(),12,1,0,false));
    assert(pad.Place(pad.Ticket(),12,1,1,true));
    assert(!pad.Place(pad.Ticket(),12,2,100,true));
    assert(pad.Take(1,0,0,a,ok,one)==Transfer::Blocked);
    assert(pad.Take(1,0,bad,a,ok,one)==Transfer::Blocked);
    assert(pad.Take(1,1,2,a,ok,one)==Transfer::Stale);
    assert(pad.Take(1,0,2,a,{true,false,true},one)==Transfer::Blocked);
    assert(!one && a.weapon==0 && pad.Available()==1);
    assert(pad.Take(1,0,3,a,ok,one)==Transfer::Applied);
    assert(pad.Take(1,0,3,b,ok,two)==Transfer::Unavailable);
    assert(!pad.Ready(15.499));
    assert(pad.Ready(15.5));
    assert(!pad.Place(pad.Ticket(),12,1,15.5,true));
    assert(!pad.Place(pad.Ticket(),12,2,15.5,false));
    assert(pad.Place(pad.Ticket(),12,2,16,true));
    assert(pad.Take(1,0,16,b,ok,two)==Transfer::Stale);
    assert(pad.Take(2,0,16,a,ok,one)==Transfer::SlotOccupied);
    assert(one->Drop(a,1,true,true)==Transfer::Applied);
    assert(one->Pickup(b,2,ok)==Transfer::Applied);
    assert(b.weapon==1 && pad.Available()==2);
    assert(pad.Take(2,0,17,a,ok,two)==Transfer::Applied);
    assert(a.weapon==2 && two->Owner()==1 && one->Owner()==2);
    assert(one->DeathLoot(b,3,true)==Transfer::Applied);
    assert(!pad.Ready(29.49) && pad.Ready(29.5));

    WeaponSupply repeated(12,5,1);
    for (EntityId id=1;id<=10000;++id) {
        std::unique_ptr<WeaponTransfer> gun;
        assert(repeated.Place(repeated.Ticket(),12,id,id,true));
        assert(repeated.Take(id-1,0,id,b,ok,gun)==Transfer::Stale);
        assert(repeated.Take(id,0,id,b,ok,gun)==Transfer::Applied);
        assert(!repeated.Place(repeated.Ticket(),12,id+1,id,true));
        assert(gun->Drop(b,1,true,true)==Transfer::Applied);
    }
}
