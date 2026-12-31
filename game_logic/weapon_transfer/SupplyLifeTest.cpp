#include "WeaponSupply.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;
int main() {
    WeaponSupply source(10);
    WeaponSlot slot{7,0};
    constexpr PickupChecks clear{true,true,true};
    std::unique_ptr<WeaponTransfer> held;
    for (EntityId id=1;id<=500;++id) {
        const double placed=20.0*id;
        assert(source.Place(id,placed,true));
        auto request=[&](EntityId player, EntityId life, EntityId current) {
            return source.TryTake(player,life,current,id,0,placed+1,slot,clear,held);
        };
        assert(request(8,id,id)==Transfer::InvalidActor);
        assert(request(7,0,0)==Transfer::InvalidActor);
        assert(request(7,id,id+1)==Transfer::Stale);
        assert(!held && !slot.weapon && source.Available()==id);
        assert(source.TryTake(7,id+1,id+1,id-1,0,placed+2,slot,clear,held)==Transfer::Stale);
        assert(source.TryTake(7,id+1,id+1,id,0,placed+3,slot,clear,held)==Transfer::Applied);
        assert(held->Owner()==7 && slot.weapon==id);
        assert(source.TryTake(7,id+1,id+1,id,0,placed+4,slot,clear,held)==Transfer::Unavailable);
        assert(!source.Ready(placed+12.99) && source.Ready(placed+13));
        assert(held->Drop(slot,1,true,true)==Transfer::Applied);
        held.reset();
    }
}
