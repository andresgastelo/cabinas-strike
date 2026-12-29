#include "SpawnReservations.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas;
int main() {
    SpawnReservations book;
    const RespawnRequest row{5,100,{{200,true,true,true},{300,true,true,true}}};
    assert(!book.Reserve({{1,1}},{7,7},{row}));
    assert(!book.Reserve({{1,1},{1,2}},{7,8},{row,row}));
    assert(!book.Reserve({{1,1}},{7},{row}));
    auto a=book.Reserve({{1,1}},{7,8},{row}).value().at(0);
    auto b=book.Reserve({{1,1},{2,1}},{8,7},{row,row}).value();
    assert(b.size()==1 && b[0].slot!=a.slot && b[0].player.session==2);
    assert(book.Reserve({{3,1}},{7,8},{row})->empty());
    assert(book.Finish(a,false));
    auto retry=book.Reserve({{1,1}},{8,7},{row}).value().at(0);
    assert(retry.slot==a.slot && retry.serial!=a.serial);
    assert(!book.Finish(a,true) && book.Current(retry));
    assert(book.Finish(retry,true) && !book.Finish(retry,true));
    assert(book.Reserve({{1,1}},{7,8},{row})->empty());
    assert(book.Finish(b[0],false));

    std::mt19937 rng(52);
    std::vector<std::uint64_t> ids{7,8};
    std::vector<SpawnTicket> pending;
    std::uint64_t lives[]={2,1,1};
    for (unsigned tick=0;tick<10000;++tick) {
        std::shuffle(ids.begin(),ids.end(),rng);
        auto added=book.Reserve({{1,lives[0]},{2,lives[1]},{3,lives[2]}},
                                ids,{row,row,row}).value();
        pending.insert(pending.end(),added.begin(),added.end());
        assert(pending.size()==2 && pending[0].slot!=pending[1].slot);
        assert(pending[0].player.session!=pending[1].player.session);
        for (const auto& t:pending) assert(book.Current(t));
        std::shuffle(pending.begin(),pending.end(),rng);
        auto done=pending.back();
        pending.pop_back();
        bool success=rng()%2;
        assert(book.Finish(done,success));
        assert(!book.Finish(done,!success));
        if (success) ++lives[done.player.session-1];
    }
}
