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
    // Each successful pickup or release toggles occupancy exactly once.
    SlotReplica corrected(life,7);
    assert(corrected.Accept(occupied));
    assert(!corrected.Accept({life,{7,22,2,1}}));
    assert(corrected.State()->weapon == 11);
    assert(corrected.Accept(released));
    assert(!corrected.Accept({life,{7,0,3}}));
    assert(corrected.ObservePickup(22,0)->observedSlotVersion == 2);
    assert(corrected.Accept(history.back()));

    // Check relative version gaps, including first contact mid-life.
    for (const auto& start : {empty,occupied}) {
        for (unsigned gap = 1; gap <= 16; ++gap) {
            SlotReplica stream(life,7);
            assert(stream.Accept(start));
            const auto version = start.slot.version + gap;
            const bool busy = bool(start.slot.weapon) != bool(gap % 2);
            const WeaponSlot freeSlot{7,0,version};
            const WeaponSlot heldSlot{7,22,version,1};
            assert(!stream.Accept({life,busy ? freeSlot : heldSlot}));
            assert(stream.State()->version == start.slot.version);
            assert(stream.Accept({life,busy ? heldSlot : freeSlot}));
        }
    }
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
