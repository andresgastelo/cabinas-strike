#include "SlotReplica.h"
#include <algorithm>
#include <array>
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

int main() {
    constexpr WeaponContext life{12,1};
    constexpr PickupChecks clear{true,true,true};
    WeaponSlot slot{7,0};
    WeaponTransfer other(11), target(22);
    const SlotSnapshot empty{life,slot};
    SlotReplica client(life,7);
    assert(!client.ObservePickup(22,0));
    assert(!client.Accept({{11,1},{7,0,99}}));
    assert(!client.Accept({{12,2},{7,0,99}}));
    assert(!client.Accept({life,{8,0,99}}));
    assert(client.Accept(empty));
    assert(!client.ObservePickup(0,0));
    auto delayed = client.ObservePickup(22,0).value();
    assert(other.Pickup(slot,0,clear)==Transfer::Applied);
    const SlotSnapshot occupied{life,slot};
    assert(client.Accept(occupied));
    assert(!client.ObservePickup(22,0));
    assert(other.Drop(slot,1,true,true)==Transfer::Applied);
    const SlotSnapshot released{life,slot};
    assert(client.Accept(released));
    assert(!client.Accept({life,{7,11,2}}));
    assert(target.TryPickup(slot,life,delayed.command,delayed.observedSlotVersion,clear)
           ==Transfer::Stale);
    auto fresh = client.ObservePickup(22,0).value();
    assert(target.TryPickup(slot,life,fresh.command,fresh.observedSlotVersion,clear)
           ==Transfer::Applied);
    const std::array<SlotSnapshot,4> history{empty,occupied,released,{life,slot}};
    std::array<unsigned,4> order{0,1,2,3};
    do {
        SlotReplica receiver(life,7);
        unsigned latest = 0;
        for (auto index : order) {
            const bool expected = !receiver.State() || index > latest;
            assert(receiver.Accept(history[index]) == expected);
            assert(!receiver.Accept(history[index]));
            latest = std::max(latest,index);
            assert(receiver.State()->version == latest);
            assert(receiver.State()->weapon == history[latest].slot.weapon);
        }
    } while (std::next_permutation(order.begin(),order.end()));
    SlotReplica respawn({12,2},7);
    assert(!respawn.Accept(history.back()));
    assert(respawn.Accept({{12,2},{7,0,0}}));
    assert(respawn.ObservePickup(11,2).value().observedSlotVersion==0);
}
