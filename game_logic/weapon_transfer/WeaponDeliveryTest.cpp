#include "PendingLoot.h"
#include "WeaponReplica.h"
#include <algorithm>
#include <array>
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

int main() {
    using Event = WeaponTransfer::AmmoEvent;
    auto item = std::make_unique<WeaponTransfer>(7);
    assert(item->InitializeAmmo({5,3,2}));
    WeaponSlot a{1,0}, b{2,0};
    const WeaponContext context{12,1};
    const PickupChecks clear{true,true,true};
    std::array<WeaponSnapshot,6> history{};
    auto record = [&](unsigned index) {
        assert(item->Revision() == index);
        history[index] = WeaponSnapshot::Capture(12,*item);
    };
    record(0);
    assert(item->TryPickup(a,context,{12,{1,1,7,0}},0,clear) == Transfer::Applied);
    record(1);
    assert(item->CommitAmmo(a,context,{12,{1,1,7,1}},true,Event::Shot) == Transfer::Applied);
    record(2);
    PendingLoot pending;
    const WeaponRequest death{1,1,7,2};
    assert(pending.Capture({12,death},{12,1},a,item));
    assert(pending.Place({12,death},12,false,item) == Transfer::Blocked);
    assert(!item && !a.weapon);
    assert(pending.Place({12,death},12,true,item) == Transfer::Applied);
    record(3);
    assert(item->TryPickup(b,context,{12,{2,1,7,3}},0,clear) == Transfer::Applied);
    record(4);
    assert(item->CommitAmmo(b,context,{12,{2,1,7,4}},true,Event::Reload) == Transfer::Applied);
    record(5);

    // Drop any subset of earlier packets and permute all surviving deliveries.
    // The terminal packet must arrive at least once for convergence.
    unsigned cases = 0;
    for (unsigned mask = 0; mask < 32; ++mask) {
        std::array<unsigned,6> order{};
        unsigned count = 0;
        for (unsigned i = 0; i < 5; ++i)
            if (mask & (1u << i)) order[count++] = i;
        order[count++] = 5;
        do {
            WeaponReplica client(12,7);
            unsigned latest = 0;
            for (unsigned j = 0; j < count; ++j) {
                const auto index = order[j];
                assert(client.Accept(history[index]) == (j == 0 || index > latest));
                assert(!client.Accept(history[index]));
                latest = std::max(latest,index);
                const auto state = client.State().value();
                assert(state.revision == latest && state.owner == history[latest].owner);
                assert(state.ammo->loaded == history[latest].ammo->loaded);
                assert(state.ammo->reserve == history[latest].ammo->reserve);
            }
            const auto finalState = client.State().value();
            assert(finalState.owner == 2 && finalState.ammo->loaded == 4);
            assert(finalState.ammo->reserve == 0 && finalState.revision == 5);
            ++cases;
        } while (std::next_permutation(order.begin(),order.begin()+count));
    }
    assert(cases == 1631);
}
