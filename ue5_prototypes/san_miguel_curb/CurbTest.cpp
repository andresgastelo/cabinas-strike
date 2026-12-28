#include "CurbLayout.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas::Curb;
int main() {
    assert(!Layout(NAN,100,10,5,{}));
    assert(!Layout(500,15,10,0,{}));
    assert(!Layout(500,100,10,0,{{200,100}}));
    assert(!Layout(100000,20,10,0,{}));
    assert(Layout(10,50,10,0,{})->empty());
    assert(Layout(500,100,10,10,{{170,230}}).value()==std::vector<double>({50,350,450}));
    std::mt19937 rng(41);
    for (int trial=0;trial<10000;++trial) {
        std::vector<Opening> gaps;
        for (unsigned j=0;j<10;++j) {
            double start=rng()%4500;
            gaps.push_back({start,start+1+rng()%500});
        }
        const auto all=Layout(5000,125,12,30,{}).value();
        std::vector<double> expected;
        for (double x:all) {
            assert(x>=42 && x<=4958);
            bool allowed=true;
            for (auto gap:gaps)
                if (x+42>=gap.start && x-42<=gap.end) allowed=false;
            if (allowed) expected.push_back(x);
        }
        assert(Layout(5000,125,12,30,gaps).value()==expected);
    }
}
