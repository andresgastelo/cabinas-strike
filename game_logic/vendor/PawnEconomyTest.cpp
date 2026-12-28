#include "PawnEconomy.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    PawnEconomy player(10000,{100,150});
    const VendorChecks nearby{true,true,true};
    const Product drink{Benefit::Stamina,1,1};
    const Meter hp{100,100}, energy{1,1};
    assert(!player.Spawn(0,0,hp,energy));
    for (std::uint64_t life=1; life<=10000; ++life) {
        const auto start=life*6000;
        assert(player.Spawn(life,start,hp,energy));
        assert(!player.Spawn(life+1,start,hp,energy));
        assert(!player.Die(life-1));
        assert(!player.Damage(life-1,100));
        assert(!player.Advance(life-1,start+500,true,true));
        assert(!player.Advance(life,UINT64_MAX,true,true));
        assert(player.Advance(life,start+99,true,true)->sprintMs==99);
        assert(!player.Advance(life,start+99,false,false));
        assert(!player.Advance(life,start+98,false,false));
        assert(player.Advance(life,start+110,true,true)->sprintMs==1);
        assert(player.Buy(life-1,life+1,drink,nearby)==PurchaseResult::Unavailable);
        assert(player.Buy(life,life-1,drink,nearby)==PurchaseResult::Stale);
        assert(player.Buy(life,life,drink,nearby)==PurchaseResult::Sold);
        assert(player.State().coins==10000-static_cast<int>(life));
        if (life%2) {
            assert(player.Advance(life,start+111,false,false));
            assert(player.Advance(life,start+180,true,true)->sprintMs==69);
        }
        assert(player.Damage(life,99));
        assert(player.State().health.value==1);
        assert(player.Damage(life,1));
        assert(!player.Die(life));
        assert(!player.Advance(life,start+300,false,false));
        assert(player.Buy(life,life+1,drink,nearby)==PurchaseResult::Unavailable);
        assert(!player.Spawn(life,start+400,hp,energy));
    }
}
