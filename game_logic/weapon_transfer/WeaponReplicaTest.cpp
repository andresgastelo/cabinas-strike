#include "WeaponReplica.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

int main() {
    WeaponTransfer gun(7);
    assert(gun.InitializeAmmo({5,3,8}));
    WeaponReplica first(11,7), late(11,7);
    auto ground = WeaponSnapshot::Capture(11,gun);
    assert(!first.Accept({11,7,1,0,ground.ammo}));
    assert(!first.State());
    assert(first.Accept(ground));
    WeaponSlot a{1,0}, b{2,0};
    assert(gun.Pickup(a,0,{true,true,true}) == Transfer::Applied);
    auto held = WeaponSnapshot::Capture(11,gun);
    assert(first.Accept(held));
    assert(gun.CommitAmmo(a,{12,1},{12,{1,1,7,1}},true,WeaponTransfer::AmmoEvent::Shot)
           == Transfer::Applied);
    auto shot = WeaponSnapshot::Capture(11,gun);
    assert(gun.Drop(a,2,true,true) == Transfer::Applied);
    auto dropped = WeaponSnapshot::Capture(11,gun);
    assert(gun.Pickup(b,3,{true,true,true}) == Transfer::Applied);
    auto current = WeaponSnapshot::Capture(11,gun);
    // An adjacent pickup or release cannot also fire or reload the weapon.
    for (bool legacy : {false,true}) {
        WeaponReplica stream(11,7);
        assert(stream.Accept(ground));
        auto pickup = held;
        if (legacy) pickup.pickupRevision = 0;
        auto mixed = pickup;
        mixed.ammo = shot.ammo;
        assert(!stream.Accept(mixed));
        assert(stream.State()->revision == ground.revision);
        assert(stream.Accept(pickup));
        assert(stream.Accept(shot));
        mixed = dropped;
        --mixed.ammo->reserve;
        assert(!stream.Accept(mixed));
        assert(stream.State()->owner == a.player);
        assert(stream.Accept(dropped));
        assert(stream.Accept(current));

        WeaponReplica loss(11,7);
        assert(loss.Accept(ground));
        assert(loss.Accept(shot)); // missing pickup
        WeaponReplica missedShot(11,7);
        assert(missedShot.Accept(pickup));
        assert(missedShot.Accept(dropped)); // missing shot
    }
    // A legacy owner change still needs both release and pickup revisions.
    for (bool legacyStart : {false,true}) {
        WeaponReplica stream(11,7);
        auto start = shot;
        if (legacyStart) start.pickupRevision = 0;
        assert(stream.Accept(start));
        auto swapped = current;
        swapped.pickupRevision = 0;
        swapped.revision = dropped.revision;
        assert(!stream.Accept(swapped));
        assert(stream.State()->owner == a.player && stream.State()->revision == shot.revision);
        assert(stream.Accept(dropped)); // corrected packet at the same revision
        assert(stream.Accept(current));
        WeaponReplica skipped(11,7);
        assert(skipped.Accept(start));
        swapped.revision = current.revision;
        assert(skipped.Accept(swapped)); // release packet lost
    }
    for (auto client : {&first,&late}) {
        assert(client->Accept(current));
        for (auto old : {dropped,ground,shot,held,current})
            assert(!client->Accept(old));
        assert(!client->Accept({11,7,0,4,ground.ammo}));
        assert(!client->Accept({11,8,0,5,ground.ammo}));
        assert(!client->Accept({11,7,0,5,std::nullopt}));
        assert(!client->Accept({11,7,0,5,WeaponAmmo{5,6,0}}));
        assert(!client->Accept({11,7,0,5,WeaponAmmo{6,1,0}}));
        auto state = client->State().value();
        assert(state.owner == 2 && state.revision == 4 && state.ammo->loaded == 2);
    }
    assert(gun.CommitAmmo(b,{12,1},{12,{2,1,7,4}},true,WeaponTransfer::AmmoEvent::Reload)
           == Transfer::Applied);
    assert(first.Accept(WeaponSnapshot::Capture(11,gun)));
    assert(first.State()->ammo->loaded == 5 && first.State()->ammo->reserve == 5);
    WeaponReplica plain(11,9);
    assert(plain.Accept({11,9,0,0,std::nullopt}));
    assert(plain.Accept({11,9,2,1,std::nullopt}));
    assert(!plain.Accept({11,9,2,2,ground.ammo}));

    // The next match reuses both IDs. A delayed reload must not seed
    // the new replica or supersede its lower revision after pickup.
    const auto delayed = WeaponSnapshot::Capture(11,gun);
    WeaponTransfer fresh(7);
    assert(fresh.InitializeAmmo({5,1,0}));
    WeaponReplica restarted(12,7);
    assert(!restarted.Accept(delayed));
    assert(!restarted.State());
    assert(restarted.Accept(WeaponSnapshot::Capture(12,fresh)));
    WeaponSlot player{2,0};
    assert(fresh.Pickup(player,0,{true,true,true}) == Transfer::Applied);
    assert(restarted.Accept(WeaponSnapshot::Capture(12,fresh)));
    assert(!restarted.Accept(delayed));
    assert(!restarted.Accept(WeaponSnapshot::Capture(13,gun)));
    const auto after = restarted.State().value();
    assert(after.match == 12 && after.owner == 2 && after.revision == 1);
    assert(after.ammo->loaded == 1 && after.ammo->reserve == 0);
    WeaponReplica unbound(0,7);
    assert(!unbound.Accept(WeaponSnapshot::Capture(0,fresh)));
}
