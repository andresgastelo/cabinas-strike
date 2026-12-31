#include "PendingLoot.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
using Event=WeaponTransfer::AmmoEvent;
int main() {
    WeaponSlot a{7,0}, b{8,0};
    auto item=std::make_unique<WeaponTransfer>(11);
    assert(!item->InitializeAmmo({0,0,0}));
    assert(!item->InitializeAmmo({5,6,1}));
    assert(item->InitializeAmmo({5,2,4}));
    assert(!item->InitializeAmmo({5,5,4}));
    assert(item->Pickup(a,0,{true,true,true})==Transfer::Applied);
    WeaponRequest shot{7,1,11,1};
    assert(item->CommitAmmo(a,{12,2},{12,shot},true,Event::Shot)==Transfer::Stale);
    assert(item->CommitAmmo(a,{12,1},{12,shot},false,Event::Shot)==Transfer::Blocked);
    assert(item->CommitAmmo(a,{12,1},{12,shot},true,Event::Shot)==Transfer::Applied);
    assert(item->CommitAmmo(a,{12,1},{12,shot},true,Event::Shot)==Transfer::Stale);
    PendingLoot pending;
    WeaponRequest death{7,1,11,2};
    assert(pending.Capture({12,death},{12,1},a,item));
    assert(pending.Place({12,death},12,false,item)==Transfer::Blocked);
    assert(pending.Place({12,death},12,true,item)==Transfer::Applied);
    assert(item->Ammo()->loaded==1 && item->Ammo()->reserve==4);
    assert(item->Pickup(b,3,{true,true,true})==Transfer::Applied);
    assert(!item->InitializeAmmo({5,5,4}));
    auto update=[&](Event event){
        return item->CommitAmmo(b,{12,1},{12,{8,1,11,item->Revision()}},true,event);
    };
    assert(update(Event::Shot)==Transfer::Applied);
    assert(update(Event::Shot)==Transfer::Blocked);
    assert(update(Event::Reload)==Transfer::Applied);
    assert(update(Event::Reload)==Transfer::Blocked);
    assert(item->Ammo()->loaded==4 && item->Ammo()->reserve==0);
    assert(item->Drop(b,6,true,true)==Transfer::Applied);
    assert(item->Pickup(a,7,{true,true,true})==Transfer::Applied);
    assert(item->Ammo()->loaded==4 && item->Ammo()->reserve==0);
    assert(item->CommitAmmo(b,{12,1},{12,{8,1,11,8}},true,Event::Shot)==Transfer::NotOwner);
}
