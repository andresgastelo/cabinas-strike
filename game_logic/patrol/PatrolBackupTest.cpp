#include "PatrolDispatch.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    PatrolDispatch book;
    auto a=book.Open().value(), b=book.Open().value(), c=book.Open().value();
    auto first=book.Request(a,1,{{1,1,true,true}}).value();
    auto second=book.Request(b,1,{{2,1,true,true}}).value();
    PatrolDispatch::Call flexible{a,{{1,0,true,true},{3,1,true,true},{4,4,true,true}}};
    PatrolDispatch::Call limited{b,{{3,2,true,true}}};
    PatrolDispatch::Call uncovered{c,{{5,1,true,true}}};
    assert(!book.Reinforce({flexible},0));
    assert(!book.Reinforce({flexible,flexible}));
    auto backup=book.Reinforce({uncovered,flexible,limited}).value();
    assert(backup.size()==2);
    assert(backup[0].incident==a && backup[0].officer==4);
    assert(backup[1].incident==b && backup[1].officer==3);
    assert(book.Current(first) && book.Current(second));
    flexible.routes.push_back({5,1,true,true});
    assert(book.Reinforce({flexible,limited}).value().empty());
    auto extra=book.Reinforce({flexible,limited},2).value();
    assert(extra.size()==1 && extra[0].officer==5);
    assert(book.Release(backup[1]));
    assert(book.Reinforce({limited},2).value().empty());
    auto replacement=book.Reinforce({limited}).value().at(0);
    assert(replacement.officer==3 && !book.Release(backup[1]));
    book.Resolve(b);
    assert(!book.Reinforce({limited}) && book.Current(first));
}
