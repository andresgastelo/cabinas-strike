#include "MatchSlots.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    MatchSlots room(1);
    for (unsigned i=0; i<1000; ++i) {
        auto stalled=room.Reserve(5).value();
        assert(room.ExpirePending(stalled));
        assert(!room.Admit(stalled) && !room.ExpirePending(stalled));
        auto fresh=room.Reserve(5).value();
        assert(!room.ExpirePending(stalled));
        assert(room.Admit(fresh));
        assert(!room.ExpirePending(fresh) && !room.Reserve(6));
        assert(room.Leave(fresh));
    }
    room.ConfigureBots(1,BotDifficulty::Hard);
    auto bot=room.Next();
    assert(room.Activate(bot.ticket));
    auto join=room.Reserve(7).value();
    assert(room.Next().action==BotAction::Retire);
    assert(!room.Admit(join) && room.ExpirePending(join));
    assert(room.Next().action==BotAction::None);
    assert(room.Gone(bot.ticket));
    auto refill=room.Next();
    assert(refill.action==BotAction::Spawn && refill.difficulty==BotDifficulty::Hard);
    assert(!room.Admit(join) && room.Activate(refill.ticket));
}
