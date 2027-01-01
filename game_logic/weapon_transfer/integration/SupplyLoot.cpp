#include "WeaponSupply.h"
#include "PendingLoot.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main(){
    WeaponSupply pad(12,5,10);
    auto item=std::make_unique<WeaponTransfer>(11);
    assert(item->InitializeAmmo({5,3,8}));
    assert(pad.PlacePrepared(pad.Ticket(),12,item,0,true));
    WeaponSlot slot{7,0};
    assert(pad.TryTake(12,12,7,1,1,{0,0},11,0,1,slot,{true,true,true},item)==Transfer::Applied);
    assert(item->CommitAmmo(slot,{12,1},{12,{7,1,11,1}},true,WeaponTransfer::AmmoEvent::Shot)==Transfer::Applied);
    PendingLoot loot;
    WeaponCommand death{12,{7,1,11,2}};
    assert(loot.Capture(death,{12,1},slot,item));
    assert(loot.Place(death,12,false,item)==Transfer::Blocked);
    assert(pad.Place(pad.Ticket(),12,12,11,true));
    assert(loot.Place(death,12,true,item)==Transfer::Applied);
    assert(item->Id()==11 && item->Ammo()->loaded==2 && item->Ammo()->reserve==8 && pad.Available()==12);
}
