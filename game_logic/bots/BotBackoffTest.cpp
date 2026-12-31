#include "MatchSlots.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    MatchSlots room(2);
    room.ConfigureBots(2,BotDifficulty::Hard);
    auto active=room.Next();
    assert(room.Activate(active.ticket) && !room.SpawnFailed(active.ticket));
    for (unsigned delay : {1u,2u,4u,8u,16u,32u,64u,64u}) {
        auto t=room.Next();
        assert(t.action==BotAction::Spawn && room.SpawnFailed(t.ticket));
        assert(!room.SpawnFailed(t.ticket) && !room.Activate(t.ticket));
        for (unsigned i=0;i<delay;++i) {
            assert(room.Next().action==BotAction::None);
            assert(room.Next().action==BotAction::None);
            room.RetryTick();
        }
    }
    auto recovered=room.Next();
    assert(room.Activate(recovered.ticket) && room.Gone(recovered.ticket));
    assert(room.SpawnFailed(room.Next().ticket));
    room.RetryTick();
    assert(room.SpawnFailed(room.Next().ticket));
    auto a=room.Reserve(1).value(), b=room.Reserve(2).value();
    assert(room.Next().action==BotAction::Retire);
    assert(room.Admit(a) && !room.Admit(b));
    assert(room.Gone(active.ticket) && room.Admit(b));

    MatchSlots batch(3);
    batch.ConfigureBots(3,BotDifficulty::Normal);
    auto x=batch.Next(), y=batch.Next(), z=batch.Next();
    assert(batch.SpawnFailed(x.ticket) && batch.SpawnFailed(y.ticket));
    auto human=batch.Reserve(5).value();
    assert(batch.Admit(human));
    batch.ConfigureBots(0,BotDifficulty::Normal);
    assert(batch.Next().action==BotAction::Cancel);
    assert(!batch.SpawnFailed(z.ticket) && batch.Gone(z.ticket));
    batch.ConfigureBots(2,BotDifficulty::Normal);
    batch.RetryTick();
    assert(batch.Next().action==BotAction::Spawn);
}
