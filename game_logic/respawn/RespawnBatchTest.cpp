#include "RespawnBatch.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;

int best(unsigned mask, unsigned row, unsigned used) {
    if (row == 4) return 0;
    int n=best(mask,row+1,used);
    for (unsigned i=0;i<4;++i)
        if (!(used & (1u<<i)) && (mask & (1u<<(4*row+i))))
            n=(std::max)(n,1+best(mask,row+1,used|(1u<<i)));
    return n;
}

int main() {
    const SpawnCandidate safe{101,true,true,true};
    const SpawnCandidate near{100,true,true,true};
    const RespawnRequest flexible{5,100,{safe,safe}}, limited{5,100,{safe,near}};
    const auto moved=PlanRespawns({flexible,limited}).value();
    assert(moved[0]==1 && moved[1]==0);
    assert(!PlanRespawns({flexible,{5,100,{safe}}}));
    assert(PlanRespawns({})->empty());
    assert(!PlanRespawns({{5,0,{}}})->front());
    auto bad=PlanRespawns({{4.999,0,{safe}},{NAN,0,{safe}},{5,-1,{safe}},
                           {5,NAN,{safe}},{5,0,{{101,true,false,true}}},{5,0,{safe}}}).value();
    for (unsigned i=0;i<5;++i) assert(!bad[i]);
    assert(bad.back()==0);
    std::vector<RespawnRequest> rows(4,{5,100,std::vector<SpawnCandidate>(4,safe)});
    for (unsigned mask=0;mask<65536;++mask) {
        for (unsigned i=0;i<16;++i) rows[i/4].points[i%4].CapsuleClear=mask&(1u<<i);
        const auto result=PlanRespawns(rows).value();
        unsigned used=0;
        int assigned=0;
        for (unsigned i=0;i<4;++i) if (result[i]) {
            const auto j=*result[i];
            assert(j<4 && (mask&(1u<<(4*i+j))) && !(used&(1u<<j)));
            used|=1u<<j;
            ++assigned;
        }
        assert(assigned==best(mask,0,0));
    }
}
