#include "SpawnSpace.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    const SpawnVolume a{1,0,0,0,40,90}, b{2,70,0,0,40,90}, c{3,200,0,0,40,90};
    assert(SpawnConflict(a,b));
    assert(SpawnConflict(a,{2,80,0,0,40,90}));
    assert(SpawnConflict(a,{2,0,0,180,40,90}));
    assert(!SpawnConflict(a,{2,0,0,181,40,90}));
    assert(!SpawnConflict(a,{2,70,0,150,40,90}));
    const SpawnCandidate safe{500,true,true,true};
    const RespawnRequest one{5,100,{safe}}, three{5,100,{safe,safe,safe}};
    SpatialReservations book;
    assert(!book.Reserve({{1,1}},{{1,NAN,0,0,40,90}},{one}));
    assert(!book.Reserve({{1,1}},{{1,0,0,0,40,39}},{one}));
    assert(!book.Reserve({{1,1}},{a,b,c},{one}));
    auto pair=book.Reserve({{1,1},{2,1}},{a,b,c},{three,three}).value();
    assert(pair.size()==2 && pair[0].slot==1 && pair[1].slot==3);
    assert(book.Reserve({{3,1}},{b},{one})->empty());
    assert(book.Finish(pair[0],false));
    auto replacement=book.Reserve({{3,1}},{b},{one}).value().at(0);
    assert(!book.Finish(pair[0],true) && book.Current(replacement));
    assert(book.Reserve({{1,1}},{a},{one})->empty());
    std::mt19937 rng(53);
    for (unsigned trial=0;trial<10000;++trial) {
        SpatialReservations round;
        std::vector<SpawnVolume> pool;
        std::vector<DeadPlayer> players;
        std::vector<RespawnRequest> rows;
        for (unsigned i=0;i<8;++i) {
            pool.push_back({i+1,double(rng()%350),double(rng()%150),0,40,90});
            players.push_back({i+1,1});
            rows.push_back({5,100,std::vector<SpawnCandidate>(8,safe)});
        }
        const auto tickets=round.Reserve(players,pool,rows).value();
        assert(!tickets.empty());
        for (auto t:tickets) for (auto u:tickets) if (t.serial!=u.serial) {
            const auto p=pool.at(t.slot-1), q=pool.at(u.slot-1);
            assert((p.x-q.x)*(p.x-q.x)+(p.y-q.y)*(p.y-q.y)>6400);
        }
    }
}
