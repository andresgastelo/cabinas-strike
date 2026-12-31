#include "MatchSlots.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    MatchSlots room(2);
    room.ConfigureBots(10,BotDifficulty::Hard);
    auto active=room.Next(), pending=room.Next();
    assert(room.Activate(active.ticket));
    auto a=room.Reserve(7).value();
    assert(!room.Reserve(7) && !room.Reserve(0));
    auto b=room.Reserve(8).value();
    assert(!room.Reserve(9));
    auto cancel=room.Next(), retire=room.Next();
    assert(cancel.action==BotAction::Cancel && cancel.ticket==pending.ticket);
    assert(retire.action==BotAction::Retire && retire.ticket==active.ticket);
    assert(!room.Activate(pending.ticket) && !room.Admit(a));
    assert(room.Gone(active.ticket) && !room.Admit(b));
    assert(room.Gone(pending.ticket) && room.Admit(a) && room.Admit(b));
    assert(!room.Admit(a) && room.Next().action==BotAction::None);
    assert(room.Leave(a));
    auto reconnect=room.Reserve(7).value();
    assert(!room.Leave(a) && !room.Admit(a) && room.Admit(reconnect));
    assert(room.Leave(b));
    auto replacement=room.Next();
    assert(replacement.action==BotAction::Spawn && replacement.difficulty==BotDifficulty::Hard);
    auto waiting=room.Reserve(9).value();
    assert(room.Next().action==BotAction::Cancel);
    assert(room.Leave(waiting) && !room.Admit(waiting));
    assert(room.Next().action==BotAction::None);
    assert(room.Gone(replacement.ticket) && room.Next().action==BotAction::Spawn);
    assert(!MatchSlots(0).Reserve(1));
}
