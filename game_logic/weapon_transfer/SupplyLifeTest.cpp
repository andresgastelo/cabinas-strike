#include "WeaponSupply.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;
int main() {
    WeaponSupply source(12,5,10);
    WeaponSlot slot{7,0};
    constexpr PickupChecks clear{true,true,true};
    std::unique_ptr<WeaponTransfer> held;
    WeaponSupply unbound(0,5,10);
    assert(!unbound.Ready(0) && !unbound.Place(unbound.Ticket(),12,1,0,true));
    for (EntityId id=1;id<=500;++id) {
        const double placed=20.0*id;
        assert(source.Place(source.Ticket(),12,id,placed,true));
        auto request=[&](EntityId player, EntityId life, EntityId current) {
            return source.TryTake(12,12,player,life,current,{0,0},id,0,placed+1,slot,clear,held);
        };
        // Simulate a restart reusing player, life, weapon and revision.
        auto delayed = [&](EntityId observed, EntityId active) {
            return source.TryTake(observed,active,7,id,id,{0,0},id,0,placed+1,slot,clear,held);
        };
        assert(delayed(11,12)==Transfer::Stale); // old input, fresh source
        assert(delayed(12,13)==Transfer::Stale); // old callback and source
        assert(delayed(13,13)==Transfer::Stale); // fresh input, retired source
        assert(delayed(0,0)==Transfer::Stale);
        assert(!held && !slot.weapon && source.Available()==id);
        assert(request(8,id,id)==Transfer::InvalidActor);
        assert(request(7,0,0)==Transfer::InvalidActor);
        assert(request(7,id,id+1)==Transfer::Stale);
        assert(!held && !slot.weapon && source.Available()==id);
        assert(source.TryTake(12,12,7,id+1,id+1,{0,0},id-1,0,placed+2,slot,clear,held)==Transfer::Stale);
        assert(source.TryTake(12,12,7,id+1,id+1,{0,0},id,0,placed+3,slot,clear,held)==Transfer::Applied);
        assert(held->Owner()==7 && slot.weapon==id);
        assert(source.TryTake(12,12,7,id+1,id+1,{0,0},id,0,placed+4,slot,clear,held)==Transfer::Unavailable);
        assert(!source.Ready(placed+12.99) && source.Ready(placed+13));
        assert(held->Drop(slot,1,true,true)==Transfer::Applied);
        held.reset();
    }
}
