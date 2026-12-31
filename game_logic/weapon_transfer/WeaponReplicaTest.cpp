#include "WeaponReplica.h"
#include <cassert>

using namespace Cabinas;

int main() {
    WeaponTransfer gun(7);
    assert(gun.InitializeAmmo({5,3,8}));
    WeaponReplica first(7), late(7);
    auto ground = WeaponSnapshot::Capture(gun);
    assert(!first.Accept({7,1,0,ground.ammo}));
    assert(!first.State());
    assert(first.Accept(ground));
    WeaponSlot a{1,0}, b{2,0};
    assert(gun.Pickup(a,0,{true,true,true}) == Transfer::Applied);
    auto held = WeaponSnapshot::Capture(gun);
    assert(first.Accept(held));
    assert(gun.CommitAmmo(a,1,{1,1,7,1},true,WeaponTransfer::AmmoEvent::Shot)
           == Transfer::Applied);
    auto shot = WeaponSnapshot::Capture(gun);
    assert(gun.Drop(a,2,true,true) == Transfer::Applied);
    auto dropped = WeaponSnapshot::Capture(gun);
    assert(gun.Pickup(b,3,{true,true,true}) == Transfer::Applied);
    auto current = WeaponSnapshot::Capture(gun);
    for (auto client : {&first,&late}) {
        assert(client->Accept(current));
        for (auto old : {dropped,ground,shot,held,current})
            assert(!client->Accept(old));
        assert(!client->Accept({7,0,4,ground.ammo}));
        assert(!client->Accept({8,0,5,ground.ammo}));
        assert(!client->Accept({7,0,5,std::nullopt}));
        assert(!client->Accept({7,0,5,WeaponAmmo{5,6,0}}));
        assert(!client->Accept({7,0,5,WeaponAmmo{6,1,0}}));
        auto state = client->State().value();
        assert(state.owner == 2 && state.revision == 4 && state.ammo->loaded == 2);
    }
    assert(gun.CommitAmmo(b,1,{2,1,7,4},true,WeaponTransfer::AmmoEvent::Reload)
           == Transfer::Applied);
    assert(first.Accept(WeaponSnapshot::Capture(gun)));
    assert(first.State()->ammo->loaded == 5 && first.State()->ammo->reserve == 5);
    WeaponReplica plain(9);
    assert(plain.Accept({9,0,0,std::nullopt}));
    assert(plain.Accept({9,2,1,std::nullopt}));
    assert(!plain.Accept({9,2,2,ground.ammo}));
}
