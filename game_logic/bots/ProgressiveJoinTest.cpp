#include "MatchSlots.h"
#include <cassert>
#include <vector>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    for (unsigned n=2;n<=10;++n) {
        MatchSlots room(n);
        room.ConfigureBots(n,BotDifficulty::Normal);
        for (unsigned i=0;i<n;++i) assert(room.Activate(room.Next().ticket));
        std::vector<MatchSlots::Join> joins;
        std::vector<std::uint64_t> leaving;
        for (unsigned i=0;i<n;++i) joins.push_back(room.Reserve(n-i).value());
        for (unsigned i=0;i<n;++i) leaving.push_back(room.Next().ticket);
        for (unsigned i=0;i<n;++i) {
            assert(!room.Admit(joins[i]));
            assert(room.Gone(leaving[n-1-i]));
            assert(!room.Gone(leaving[n-1-i]));
            for (unsigned j=i+1;j<n;++j) assert(!room.Admit(joins[j]));
            assert(room.Admit(joins[i]));
            assert(!room.ExpirePending(joins[i]));
        }
    }
    MatchSlots room(3);
    room.ConfigureBots(1,BotDifficulty::Easy);
    auto bot=room.Next();
    assert(room.Activate(bot.ticket));
    auto a=room.Reserve(9).value(), b=room.Reserve(8).value(), c=room.Reserve(7).value();
    assert(room.Admit(b) && !room.Admit(c));
    assert(room.ExpirePending(a) && room.Admit(c));
    auto retry=room.Reserve(9).value();
    assert(!room.Admit(retry) && !room.Admit(a));
    assert(room.Leave(b) && room.Admit(retry));
}
