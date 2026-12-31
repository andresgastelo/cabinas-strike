#include "PatrolDispatch.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    // Only the first two calls compete. Extra isolated calls must not
    // change their optimal 2+2 assignment at the eight-call boundary.
    for (unsigned n : {8u,9u,32u}) {
        PatrolDispatch book;
        std::vector<PatrolDispatch::Call> calls{
            {book.Open().value(),{{1,1,true,true},{2,2,true,true}}},
            {book.Open().value(),{{1,2,true,true},{2,90,true,true}}}};
        for (unsigned i=3;i<=n;++i)
            calls.push_back({book.Open().value(),{{i,3,true,true},{1,1,true,false}}});
        auto plan=book.Cover(calls).value();
        assert(plan.size()==n);
        assert(plan[0].officer==2 && plan[1].officer==1);
        for (const auto& t:plan) assert(book.Current(t));
    }
    // Shared spare units connect groups even if initially unassigned.
    PatrolDispatch book;
    std::vector<PatrolDispatch::Call> calls;
    for (unsigned i=1;i<=9;++i)
        calls.push_back({book.Open().value(),{{i,1,true,true},{10,2,true,true}}});
    calls.push_back({book.Open().value(),{{11,1,true,true},{12,2,true,true}}});
    calls.push_back({book.Open().value(),{{11,2,true,true},{12,90,true,true}}});
    auto plan=book.Cover(calls).value();
    assert(plan.size()==11 && plan[9].officer==12 && plan[10].officer==11);
    for (const auto& t:plan) assert(book.Current(t));
}
