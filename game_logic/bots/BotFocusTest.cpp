#include "BotFocus.h"
#include <algorithm>
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    BotFocus bot(1,BotDifficulty::Normal,{300,200,100},100,20);
    using C=BotFocus::Contact;
    C a{2,1,200,true,true}, b{3,1,200,true,true};
    std::vector<C> rows{b,a,{1,1,0,true,true},{4,1,1,false,true},
        {5,1,1,true,false},{6,1,NAN,true,true},{7,1,-1,true,true},{8,0,1,true,true}};
    std::mt19937 rng(85);
    for (unsigned tick=0;tick<500;++tick) {
        std::shuffle(rows.begin(),rows.end(),rng);
        for (auto& c:rows) if (c.session==3) c.distanceCm=tick%2 ? 180 : 200;
        auto result=bot.Update(tick,rows).value();
        assert(result.session==2 && result.ready==(tick>=200));
    }
    b.distanceCm=179;
    auto changed=bot.Update(500,{a,b}).value();
    assert(changed.session==3 && !changed.ready);
    assert(!bot.Update(600,{a,b}).value().ready);
    assert(bot.Update(700,{a,b}).value().ready);
    b.visible=false;
    auto fallback=bot.Update(701,{a,b}).value();
    assert(fallback.session==2 && !fallback.ready);
    assert(!bot.Update(702,{a,a}));
    assert(!bot.Update(703,{}));
    assert(!bot.Update(704,{a}).value().ready);
    assert(!bot.Update(804,{a}).value().ready);
    assert(bot.Update(904,{a}).value().ready);
    a.life=2;
    assert(!bot.Update(905,{a}).value().ready);
    b.visible=true;
    b.distanceCm=199;
    auto fresh=bot.Update(1006,{a,b}).value();
    assert(fresh.session==3 && !fresh.ready);
    assert(!bot.Update(1005,{a}));
    assert(!bot.Update(1007,{a,b}).value().ready);
}
