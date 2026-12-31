#include "MatchSlots.h"
#include "BotPerception.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    MatchSlots room(2);
    const auto host=room.Reserve(100000).value();
    assert(room.Admit(host));
    for (unsigned i=0;i<300;++i) {
        const auto level=static_cast<BotDifficulty>(i%3);
        room.ConfigureBots(1,level);
        auto bot=room.Next();
        assert(bot.action==BotAction::Spawn && bot.difficulty==level);
        assert(room.Activate(bot.ticket));
        auto human=room.Reserve(42).value();
        assert(room.Next().action==BotAction::Retire && !room.Admit(human));
        assert(room.Gone(bot.ticket) && room.Admit(human));
        assert(!room.ExpirePending(human) && room.Leave(human));
        auto replacement=room.Next();
        assert(room.Activate(replacement.ticket) && !room.Gone(bot.ticket));
        BotPerception ai(replacement.ticket,1,replacement.difficulty,{300,200,100},100,5,20);
        std::vector<BotFocus::Contact> contacts{{100000,1,400,true,true}};
        const unsigned delay=300-100*(i%3);
        for (unsigned now=0;now<=delay;now+=100) {
            const auto seq=now/100+1;
            assert(!ai.Receive(bot.ticket,1,seq,now,now,contacts));
            auto choice=ai.Receive(replacement.ticket,1,seq,now,now,contacts).value();
            assert(choice.ready==(now==delay));
            assert(!ai.Consume(bot.ticket,1,seq,now,100000,1,true));
            assert(ai.Consume(replacement.ticket,1,seq,now,100000,1,true)==choice.ready);
        }
        assert(room.Gone(replacement.ticket));
    }
}
