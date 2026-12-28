#include "Sprint.h"
#include <cassert>
#include <climits>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas;
int main() {
    constexpr Sprint::Tuning rates{73,127};
    for (unsigned chunk=1; chunk<=1000; ++chunk) {
        Buyer b{{100,100},{10,10},8};
        Sprint s;
        auto simulate = [&](unsigned ms, bool held, bool allowed=true) {
            unsigned run=0;
            while (ms) {
                unsigned dt=ms<chunk?ms:chunk;
                run+=s.Advance(b,rates,dt,held,allowed).value().sprintMs;
                ms-=dt;
            }
            return run;
        };
        assert(simulate(900,true)==730 && !b.stamina.value);
        assert(b.Buy(1,{Benefit::Stamina,4,2},{true,true,true})==PurchaseResult::Sold);
        assert(simulate(10,true)==0 && b.stamina.value==4);
        simulate(127,false);
        assert(b.stamina.value==5);
        assert(simulate(98,true)==98 && b.stamina.value==4);
        simulate(44,false); // ceil(25 * 127 / 73) to recover partial point
        assert(simulate(500,true)==292);
        simulate(2000,false);
        assert(b.stamina.value==10);
        assert(simulate(990,true,false)==0);
        assert(simulate(500,true)==500);
        assert(simulate(500,true)==230);
    }
    Buyer b{{1,1},{1,1},0};
    Sprint s;
    assert(!s.Advance(b,{0,1},1,true,true));
    assert(!s.Advance(b,{1,0},1,true,true));
    b.health.value=0;
    assert(!s.Advance(b,rates,99,true,true));
    b.health.value=1;
    assert(s.Advance(b,rates,72,true,true)->sprintMs==72);
    s.Advance(b,rates,1,false,false);
    assert(s.Advance(b,rates,50,true,true)->sprintMs==1);
    Sprint huge;
    b.stamina={INT_MAX,INT_MAX};
    assert(huge.Advance(b,{UINT_MAX,UINT_MAX},UINT_MAX,true,true)->sprintMs==UINT_MAX);
    assert(b.stamina.value==INT_MAX-1);
    huge.Advance(b,{UINT_MAX,UINT_MAX},UINT_MAX,false,false);
    assert(b.stamina.value==INT_MAX);
}
