#include "PawnEconomy.h"
#include "LifeCycle.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    LifeCycle clock(0);
    PawnEconomy player(3,{100,200});
    const Meter hp{100,100}, stamina{1,1};
    const auto prior=clock.Life();
    assert(player.Spawn(prior,0,hp,stamina));
    assert(player.Advance(prior,100,true,true)->exhausted);
    CorpseTimer corpse{};
    assert(clock.Die(prior,1,corpse) && player.Die(prior));
    assert(!clock.CommitSpawn(prior,5.999,true));
    assert(!clock.CommitSpawn(prior,6,false));
    assert(!player.Advance(prior,6000,false,false));
    assert(clock.CommitSpawn(prior,7,true));
    assert(player.Spawn(clock.Life(),7000,hp,stamina));
    assert(player.Advance(clock.Life(),7025,true,true)->sprintMs==25);
    assert(corpse.Due(prior,11));
    assert(!player.Die(prior));
    assert(!player.Advance(prior,11000,true,true));
    assert(player.Advance(clock.Life(),11000,true,true)->sprintMs==75);
}
