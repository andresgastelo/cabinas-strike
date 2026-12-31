#include "BotReaction.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
using D=BotDifficulty;
int main() {
    constexpr BotReaction::Delays delays{500,300,150};
    for (auto level:{D::Easy,D::Normal,D::Hard}) {
        BotRoster roster;
        roster.Configure(1,1,0,level);
        auto order=roster.Next();
        assert(roster.Activate(order.ticket));
        BotReaction bot(order.difficulty,delays,50);
        const unsigned threshold=level==D::Easy ? 500 : level==D::Normal ? 300 : 150;
        for (unsigned ms=0;ms<=600;++ms)
            assert(bot.Observe(ms,1,1,true)==(ms>=threshold));
        assert(!bot.Observe(601,1,1,false));
        assert(!bot.Observe(602,1,1,true));
    }
    BotReaction bot(D::Hard,delays,200);
    assert(!bot.Observe(0,1,1,true));
    assert(!bot.Observe(149,2,1,true));
    assert(!bot.Observe(299,2,2,true));
    assert(bot.Observe(449,2,2,true));
    assert(!bot.Observe(650,2,2,true));
    assert(!bot.Observe(640,2,2,true));
    assert(!bot.Observe(800,2,2,true));
    assert(bot.Observe(950,2,2,true));
    assert(!bot.Observe(951,0,2,true));
    assert(!bot.Observe(952,2,0,true));
    assert(!bot.Observe(UINT64_MAX-150,2,2,true));
    assert(bot.Observe(UINT64_MAX,2,2,true));
    for (BotReaction invalid : {BotReaction(D::Hard,{1,2,3},200),
                                BotReaction(D::Hard,delays,0),
                                BotReaction(static_cast<D>(99),delays,200)}) {
        assert(!invalid.Observe(0,1,1,true));
        assert(!invalid.Observe(200,1,1,true));
    }
}
