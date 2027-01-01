#include "SupplyPickup.h"
#include <algorithm>
#include <array>
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

static void Race(const std::array<int,6>& order) {
    constexpr WeaponContext life{12,2};
    constexpr PickupChecks clear{true,true,true};
    WeaponSupply source(12,5,10);
    auto stock = std::make_unique<WeaponTransfer>(11);
    assert(stock->InitializeAmmo({5,3,8}));
    assert(source.PlacePrepared(source.Ticket(),12,stock,0,true));

    WeaponSlot slots[] = {{7,0},{8,0}};
    SlotReplica clients[] = {{life,7},{life,8}};
    std::unique_ptr<WeaponTransfer> held[2];
    for (int i : {0,1}) assert(clients[i].Accept({life,slots[i]}));
    const PickupIntent inputs[] = {clients[0].ObservePickup(11,0).value(),
                                   clients[1].ObservePickup(11,0).value()};
    int winner = -1;
    double deadline = 0;
    double now = 0;
    // Events 0/2 and 1/3 are duplicate requests. Event 4 is obstructed,
    // event 5 is from the previous life. Process on one server thread.
    for (int event : order) {
        now += 1;
        const int player = event % 2;
        auto input = inputs[player];
        if (event == 5) input.command.request.life = 1;
        auto checks = clear;
        if (event == 4) checks.unobstructed = false;
        const auto result = TakeFromSupply(source,input,life,now,slots[player],
                                           checks,held[player]);
        if (winner < 0 && event < 4) {
            assert(result == Transfer::Applied);
            winner = player;
            deadline = now + 10;
        } else {
            assert(result != Transfer::Applied);
        }
        assert(source.Available() == (winner < 0 ? 11u : 0u));
        for (int i : {0,1}) {
            assert(bool(held[i]) == (i == winner));
            assert(slots[i].weapon == (i == winner ? 11u : 0u));
            assert(slots[i].version == (i == winner ? 1u : 0u));
        }
    }
    assert(winner >= 0);
    const int loser = 1 - winner;
    assert(!source.Ready(deadline-0.01) && source.Ready(deadline));
    auto replacement = std::make_unique<WeaponTransfer>(12);
    assert(replacement->InitializeAmmo({5,5,0}));
    assert(source.PlacePrepared(source.Ticket(),12,replacement,deadline,true));
    // The losing slot is still empty at version zero. Only item identity
    // protects the replacement from the original losing request.
    assert(TakeFromSupply(source,inputs[loser],life,deadline,slots[loser],clear,
                          held[loser]) == Transfer::Stale);
    assert(source.Available()==12 && !held[loser]);
    const auto fresh = clients[loser].ObservePickup(12,0).value();
    assert(TakeFromSupply(source,fresh,life,deadline+1,slots[loser],clear,
                          held[loser]) == Transfer::Applied);
    assert(!source.Ready(deadline+10) && source.Ready(deadline+11));
    for (int i : {0,1}) {
        assert(held[i]->Owner()==slots[i].player);
        assert(held[i]->Id()==(i==winner ? 11u : 12u));
        assert(clients[i].Accept({life,slots[i]}));
        WeaponReplica replica(12,held[i]->Id());
        assert(replica.Accept(WeaponSnapshot::Capture(12,*held[i])));
        const auto ammo = clients[i].VisibleAmmo(replica).value();
        assert(ammo.loaded==(i==winner ? 3u : 5u));
        assert(ammo.reserve==(i==winner ? 8u : 0u));
    }
}

int main() {
    std::array<int,6> order{0,1,2,3,4,5};
    unsigned count = 0;
    do {
        Race(order);
        ++count;
    } while (std::next_permutation(order.begin(),order.end()));
    assert(count==720);
}
