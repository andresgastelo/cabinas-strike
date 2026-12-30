#include "SpawnPool.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    std::mt19937 rng(81);
    SpatialReservations book;
    std::vector<SpawnVolume> pool;
    std::vector<WaitingSpawn> rows;
    const SpawnCandidate clear{101,true,true,true}, near{100,true,true,true};
    for (unsigned i=0;i<4;++i) {
        pool.push_back({10+i,200.*i,0,92,40,90});
        rows.push_back({{1+i,1},{5,100,{near,near,near,near}}});
        rows.back().request.points[i]=clear;
    }
    auto malformed=rows;
    malformed.back().request.points.pop_back();
    const auto before=rng;
    assert(!ReserveRandomPool(book,pool,malformed,rng) && rng==before);
    for (unsigned round=0;round<512;++round) {
        auto batch=ReserveRandomPool(book,pool,rows,rng).value();
        assert(batch.size()==4);
        for (auto t:batch) {
            assert(t.slot==t.player.session+9);
            assert(book.Finish(t,false));
        }
    }
    WaitingSpawn any{{7,1},{12,100,{clear,clear,clear,clear}}};
    std::set<std::uint64_t> seen;
    for (unsigned i=0;i<512;++i) {
        auto t=ReserveRandomPool(book,pool,{any},rng).value().at(0);
        seen.insert(t.slot);
        assert(book.Finish(t,false));
    }
    assert(seen.size()==4);
    auto held=ReserveRandomPool(book,pool,{rows[0]},rng).value().at(0);
    auto retry=ReserveRandomPool(book,pool,{any},rng).value().at(0);
    assert(retry.slot!=held.slot);
    assert(book.Finish(held,false) && book.Finish(retry,true));
    assert(ReserveRandomPool(book,pool,{any},rng).value().empty());
}
