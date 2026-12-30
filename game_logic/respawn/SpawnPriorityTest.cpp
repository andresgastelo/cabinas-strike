#include "SpawnPriority.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    std::mt19937 rng(81);
    SpatialReservations book;
    const SpawnCandidate safe{200,true,true,true}, blocked{200,true,false,true};
    const SpawnVolume a{1,0,0,0,40,90}, b{2,200,0,0,40,90};
    WaitingSpawn young{{1,1},{5,100,{safe}}}, old{{2,1},{12,100,{safe}}};
    auto run=[&](std::vector<WaitingSpawn> entries){
        return ReserveLongestWaiting(book,{a},std::move(entries),rng);
    };
    assert(!run({young,young}));
    auto win=[&](std::vector<WaitingSpawn> entries){
        auto results=run(entries).value();
        assert(results.size()==1);
        assert(book.Finish(results.front(),false));
        return results.front().player.session;
    };
    assert(win({young,old})==2 && win({old,young})==2);
    for (double timer:{double(NAN),double(INFINITY),4.999,-1.}) {
        old.request.elapsedSeconds=timer;
        assert(win({old,young})==1);
    }
    old.request.elapsedSeconds=5;
    std::set<std::uint64_t> winners;
    for (int i=0;i<256;++i) winners.insert(win({young,old}));
    assert(winners.size()==2);
    old.request={15,100,{blocked,safe}};
    young.request.points={safe,blocked};
    auto tickets=ReserveLongestWaiting(book,{a,b},{young,old},rng).value();
    assert(tickets.size()==2);
    for (const auto& t:tickets) assert(t.slot==t.player.session);
}
