#include "AnimatedExits.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas::Transit;
int main() {
    Occupancy bus(5, true);
    auto event = bus.CommitTakeover(5, 50).value();
    AnimatedExits q(7,1,event);
    auto first = q.Begin().value();
    assert(first.seat == 0 && !q.Begin() && q.Remaining() == 5);
    assert(q.Finish(first,false));
    auto second = q.Begin().value();
    assert(second.seat == 2 && !q.Finish(first,true));
    assert(q.Finish(second,true) && !q.Finish(second,true));
    auto retry = q.Begin().value();
    assert(retry.seat == first.seat && !q.Finish(first,true));
    q.Departed(8,1,0);
    q.Departed(7,2,0);
    assert(q.Current(retry));
    q.Departed(7,1,0);
    assert(!q.Finish(retry,true) && !q.Begin() && !q.Remaining());

    AnimatedExits replacement(7,2,event), other(8,1,event);
    for (auto* queue : {&replacement,&other}) {
        auto t = queue->Begin().value();
        assert(t.seat == first.seat && t.attempt == first.attempt);
        assert(!queue->Finish(first,true));
        auto wrong = t;
        wrong.seat = 2;
        assert(!queue->Finish(wrong,true));
        queue->Departed(t.vehicle,t.generation,2);
        assert(queue->Current(t) && queue->Finish(t,true));
        assert(!queue->Remaining());
    }
    assert(!AnimatedExits(0,1,event).Begin());
    assert(!AnimatedExits(7,0,event).Begin());
}
