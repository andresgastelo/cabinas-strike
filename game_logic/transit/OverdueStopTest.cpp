#include "TimedExits.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas::Transit;
int main() {
    TimedExits q(7,4,{3,DriverAction::Flee});
    auto first=q.Begin(0,5).value();
    assert(!q.TakeOverdueStop(4,1));
    assert(q.Poll(100)); // delayed server tick
    assert(!q.TakeOverdueStop(99,1));
    assert(!q.TakeOverdueStop(100,0));
    assert(!q.TakeOverdueStop(104,5));
    auto alert=q.TakeOverdueStop(105,5).value();
    assert(alert.attempt==first.attempt && alert.seat==first.seat);
    assert(!q.TakeOverdueStop(106,5) && !q.Begin(106,1));
    assert(!q.Finish(first,true) && q.Remaining()==3);
    assert(q.ConfirmStopped(alert,false));
    auto second=q.Begin(107,1).value();
    assert(second.seat==1 && q.Poll(108));
    assert(!q.ConfirmStopped(alert,true));
    assert(q.TakeOverdueStop(109,1).value().attempt==second.attempt);
    q.Departed(7,4,1);
    assert(!q.TakeOverdueStop(120,1));
    assert(q.Begin(UINT64_MAX-3,1));
    assert(q.Poll(UINT64_MAX-2));
    assert(!q.TakeOverdueStop(UINT64_MAX,3));
    assert(q.TakeOverdueStop(UINT64_MAX,2).has_value());
}
