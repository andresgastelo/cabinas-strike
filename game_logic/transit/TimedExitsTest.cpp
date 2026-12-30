#include "TimedExits.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas::Transit;
int main() {
    TimedExits q(1,2,{3,DriverAction::Flee});
    assert(!q.Begin(0,0) && !q.Begin(UINT64_MAX,1));
    auto first=q.Begin(10,5).value();
    assert(!q.ConfirmStopped(first,false));
    assert(!q.Poll(14) && !q.Poll(12));
    assert(q.Poll(15).value().attempt==first.attempt);
    assert(!q.Poll(16) && !q.Finish(first,true) && !q.Begin(17,5));
    assert(q.ConfirmStopped(first,false));
    assert(!q.Begin(16,5));
    auto other=q.Begin(17,5).value();
    assert(other.seat==1 && q.Finish(other,true));
    auto retry=q.Begin(18,2).value();
    assert(retry.seat==0 && q.Poll(25));
    assert(!q.ConfirmStopped(first,true));
    assert(q.ConfirmStopped(retry,true) && !q.ConfirmStopped(retry,true));
    assert(!q.Remaining() && !q.Begin(26,5));

    TimedExits gone(3,4,{3,DriverAction::Absent});
    auto t=gone.Begin(0,1).value();
    assert(gone.Poll(1));
    gone.Departed(3,5,0);
    assert(!gone.Begin(2,1));
    gone.Departed(3,4,0);
    assert(!gone.ConfirmStopped(t,false));
    auto next=gone.Begin(3,1).value();
    assert(next.seat==1 && gone.Finish(next,false));
    assert(!gone.Poll(5) && gone.Remaining()==2);
}
