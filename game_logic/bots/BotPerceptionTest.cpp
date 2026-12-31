#include "BotPerception.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    BotPerception bot(1,4,BotDifficulty::Hard,{300,200,100},150,10,25);
    std::vector<BotFocus::Contact> frame{{2,7,100,true,true}};
    auto receive=[&](unsigned n,unsigned capture,unsigned now){
        return bot.Receive(1,4,n,capture,now,frame);
    };
    assert(!receive(1,0,0).value().ready);
    assert(!receive(1,0,100));
    assert(!bot.Receive(1,3,99,100,100,frame));
    assert(!bot.Receive(2,4,99,100,100,frame));
    assert(receive(2,100,125).value().ready);
    frame[0].life=8;
    assert(!receive(3,130,130).value().ready);
    assert(!receive(2,100,131));
    assert(receive(4,230,230).value().ready);
    assert(!receive(6,240,240).value().ready);
    assert(!receive(5,235,241));
    assert(!receive(7,320,346));
    assert(!receive(8,350,350).value().ready);
    assert(!receive(9,401,400));
    assert(!receive(10,450,450).value().ready);
    assert(!receive(11,449,451));
    assert(!receive(12,550,550).value().ready);
    assert(!receive(13,625,650).value().ready);
    assert(receive(14,650,651).value().ready);
    assert(!receive(15,650,650));
    assert(!receive(16,750,750).value().ready);
}
