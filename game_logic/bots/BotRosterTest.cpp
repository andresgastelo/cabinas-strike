#include "BotRoster.h"
#include <cassert>
#include <climits>

#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;
using A = BotAction;
using D = BotDifficulty;

int main() {
    BotRoster r;
    assert(!r.Activate(0) && !r.Gone(0));
    r.Configure(3,4,1,D::Easy);
    auto a = r.Next(), b = r.Next(), c = r.Next();
    assert(r.Occupied()==3 && r.Next().action==A::None);
    assert(r.Activate(a.ticket) && !r.Activate(a.ticket));
    assert(r.Activate(b.ticket));
    r.Configure(3,4,2,D::Hard);
    auto cancel = r.Next();
    assert(cancel.action==A::Cancel && cancel.ticket==c.ticket);
    assert(!r.Activate(c.ticket) && r.Next().action==A::None);
    assert(r.Occupied()==3);
    r.Configure(3,4,1,D::Hard);
    assert(r.Next().action==A::None);
    assert(r.Gone(c.ticket));
    auto replacement = r.Next();
    assert(replacement.ticket!=c.ticket && replacement.difficulty==D::Hard);
    assert(!r.Gone(c.ticket) && !r.Activate(c.ticket));
    assert(r.Gone(replacement.ticket)); // spawn failed
    auto retry = r.Next();
    assert(retry.action==A::Spawn && r.Activate(retry.ticket));
    r.Configure(0,4,1,D::Normal);
    for (int i=0;i<3;++i) {
        auto retire = r.Next();
        assert(retire.action==A::Retire && r.Gone(retire.ticket));
    }
    assert(!r.Occupied() && r.Next().action==A::None);

    for (unsigned cap=0;cap<=32;++cap)
        for (unsigned humans=0;humans<=33;++humans)
            for (unsigned requested=0;requested<=15;++requested) {
                BotRoster roster;
                roster.Configure(requested,cap,humans,D::Normal);
                unsigned count=0;
                for (;;) {
                    auto order = roster.Next();
                    if (order.action==A::None) break;
                    assert(order.action==A::Spawn && ++count<=10);
                    assert(roster.Activate(order.ticket));
                }
                assert(count==roster.Occupied() && count<=requested);
                assert(humans>=cap ? count==0 : count+humans<=cap);
                assert(count==10 || count==requested || count+humans>=cap);
            }
    r.Configure(UINT_MAX,UINT_MAX,0,D::Easy);
    for (int i=0;i<10;++i) assert(r.Next().action==A::Spawn);
    assert(r.Next().action==A::None);
    r.Configure(UINT_MAX,1,UINT_MAX,D::Easy);
    for (int i=0;i<10;++i) assert(r.Next().action==A::Cancel);
    assert(r.Next().action==A::None);
}
