#include "BotPerception.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    BotPerception bot(1,2,BotDifficulty::Hard,{300,200,100},150,10,25);
    auto observe=[&](unsigned seq,unsigned time){
        return bot.Receive(1,2,seq,time,time,{{3,4,100,true,true}}).value().ready;
    };
    assert(!observe(1,0) && observe(2,100));
    assert(!bot.Consume(1,2,2,101,3,4,false));
    assert(!bot.Consume(1,2,2,102,3,4,true));
    assert(!observe(3,110) && observe(4,210));
    assert(!bot.Consume(1,2,4,211,3,5,true));
    assert(!observe(5,220) && observe(6,320));
    assert(!bot.Consume(1,2,6,346,3,4,true));
    assert(!observe(7,350) && observe(8,450));
    assert(observe(9,460));
    assert(!bot.Consume(1,2,8,461,3,4,true));
    assert(!bot.Consume(1,1,9,462,3,4,true));
    assert(!bot.Consume(1,2,9,463,9,4,true));
    assert(bot.Consume(1,2,9,485,3,4,true));
    assert(!bot.Consume(1,2,9,485,3,4,true));
    assert(observe(10,500));
    assert(!bot.Receive(1,2,11,501,501,{}));
    assert(!bot.Consume(1,2,10,502,3,4,true));
    assert(!observe(12,510) && observe(13,610));
    assert(!bot.Consume(1,2,13,609,3,4,true));
}
