#include "PatrolDispatch.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
unsigned optimum(unsigned mask,unsigned row=0,unsigned used=0) {
    if (row==3) return 0;
    unsigned best=optimum(mask,row+1,used);
    for (unsigned j=0;j<3;++j)
        if (!(used&(1u<<j)) && (mask&(1u<<(3*row+j))))
            best=std::max(best,1+optimum(mask,row+1,used|(1u<<j)));
    return best;
}
int main() {
    for (unsigned mask=0;mask<512;++mask) {
        PatrolDispatch book;
        std::vector<PatrolDispatch::Call> calls;
        for (unsigned i=0;i<3;++i) {
            calls.push_back({book.Open().value(),{}});
            for (unsigned j=0;j<3;++j)
                calls.back().routes.push_back({j+1,double(j),true,bool(mask&(1u<<(3*i+j)))});
        }
        auto tickets=book.Cover(calls).value();
        assert(tickets.size()==optimum(mask));
        std::set<unsigned> assigned;
        for (auto t:tickets) {
            assert(book.Current(t) && assigned.insert(t.incident).second);
            assert(mask&(1u<<(3*(t.incident-1)+t.officer-1)));
        }
        assert(book.Cover(calls).value().empty());
    }
    PatrolDispatch book;
    auto a=book.Open().value(), b=book.Open().value();
    PatrolDispatch::Call first{a,{{1,1,true,true},{2,2,true,true}}};
    PatrolDispatch::Call second{b,{{1,1,true,true}}};
    assert(!book.Cover({first,first}));
    auto both=book.Cover({first,second}).value();
    assert(both.size()==2 && both[0].officer==2 && both[1].officer==1);
    book.Resolve(a);
    assert(!book.Cover({first,second}) && book.Current(both[1]));
}
