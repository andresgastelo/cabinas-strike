#include "SpawnSpace.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    std::vector<SpawnVolume> pool{{1,70,0,0,40,90},{2,0,0,0,40,90},{3,140,0,0,40,90}};
    const RespawnRequest row{5,100,std::vector<SpawnCandidate>(3,{101,true,true,true})};
    do {
        SpatialReservations book;
        auto assigned=book.Reserve({{1,1},{2,1}},pool,{row,row}).value();
        assert(assigned.size()==2 && assigned[0].slot!=1 && assigned[1].slot!=1);
    } while (std::next_permutation(pool.begin(),pool.end(),
        [](auto a,auto b){return a.id<b.id;}));

    // Independent brute force: players may use the middle alone or either end.
    for (unsigned mask=0;mask<512;++mask) {
        std::vector<RespawnRequest> rows(3,row);
        for (unsigned i=0;i<9;++i) rows[i/3].points[i%3].CapsuleClear=mask&(1u<<i);
        unsigned best=0;
        for (unsigned i=0;i<3;++i) {
            if (mask&(7u<<(3*i))) best=(std::max)(best,8u+(4u>>i));
            for (unsigned j=0;j<3;++j)
                if (i!=j && (mask&(2u<<(3*i))) && (mask&(4u<<(3*j))))
                    best=(std::max)(best,16u+(4u>>i)+(4u>>j));
        }
        SpatialReservations book;
        auto tickets=book.Reserve({{1,1},{2,1},{3,1}},pool,rows).value();
        unsigned score=0;
        for (auto t:tickets) score+=8u+(4u>>(t.player.session-1));
        assert(score==best);
    }
}
