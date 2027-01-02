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
    WeaponTransfer gun(7);
    WeaponSlot slot{1,0};
    assert(gun.InitializeAmmo({5,3,2}));
    std::array<SlotSnapshot,3> slots{};
    std::array<WeaponSnapshot,4> weapons{};
    assert(gun.Pickup(slot,0,clear)==Transfer::Applied);
    slots[0] = {life,slot};
    weapons[0] = WeaponSnapshot::Capture(12,gun);
    assert(gun.CommitAmmo(slot,life,{12,{1,1,7,1}},true,
                          WeaponTransfer::AmmoEvent::Shot)==Transfer::Applied);
    weapons[1] = WeaponSnapshot::Capture(12,gun);
    assert(gun.Drop(slot,2,true,true)==Transfer::Applied);
    slots[1] = {life,slot};
    weapons[2] = WeaponSnapshot::Capture(12,gun);
    assert(gun.Pickup(slot,3,clear)==Transfer::Applied);
    slots[2] = {life,slot};
    weapons[3] = WeaponSnapshot::Capture(12,gun);

    // Slot versions 1..3 and weapon revisions 1..4 travel independently.
    std::array<unsigned,7> order{0,1,2,3,4,5,6};
    unsigned schedules = 0;
    do {
        SlotReplica inventory(life,1);
        WeaponReplica item(12,7);
        unsigned version = 0, revision = 0;
        for (unsigned packet : order) {
            if (packet < slots.size()) {
                const auto& update = slots[packet];
                assert(inventory.Accept(update) == (packet+1 > version));
                assert(!inventory.Accept(update));
                version = std::max(version,packet+1);
            } else {
                const unsigned index = packet-3;
                const auto& update = weapons[index];
                assert(item.Accept(update) == (index+1 > revision));
                assert(!item.Accept(update));
                revision = std::max(revision,index+1);
            }
            // Derive visibility from the event timeline, independent of pickup IDs.
            const bool first = version==1 && (revision==1 || revision==2);
            const bool second = version==3 && revision==4;
            const auto ammo = inventory.VisibleAmmo(item);
            assert(ammo.has_value() == (first || second));
            if (ammo) {
                assert(ammo->loaded == (revision==1 ? 3u : 2u));
                assert(ammo->reserve == 2 && ammo->capacity == 5);
            }
        }
        assert(inventory.VisibleAmmo(item).value().loaded == 2);
        ++schedules;
    } while (std::next_permutation(order.begin(),order.end()));
    assert(schedules == 5040);
}
