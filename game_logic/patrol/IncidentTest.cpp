#include "PatrolDispatch.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    PatrolDispatch book;
    const std::vector<PatrolDispatch::Candidate> pool{{7,2,true,true},{8,3,true,true}};
    assert(!book.Request(1,1,pool));
    auto first=book.Open().value();
    auto lead=book.Request(first,1,pool).value();
    book.Resolve(first);
    assert(!book.Request(first,2,pool));
    auto second=book.Open().value();
    assert(second!=first);
    auto next=book.Request(second,1,pool).value();
    assert(next.officer==lead.officer);
    book.Resolve(first);
    assert(!book.Release(lead) && book.Current(next));
    assert(!book.Request(first,2,pool));
    assert(book.Request(second,2,pool).value().officer==8);
    book.Resolve(second);
    for (unsigned i=0;i<10000;++i) {
        auto id=book.Open().value();
        book.Resolve(id);
        assert(!book.Request(id,1,pool));
    }
}
