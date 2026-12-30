#include "SpawnSpace.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    SpatialReservations book;
    SpawnVolume v{9,10,20,92,40,90};
    const SpawnCandidate safe{101,true,true,true};
    auto reserve=[&]{return book.Reserve({{1,1}},{v},{{5,100,{safe}}}).value();};
    auto ticket=reserve().at(0);
    for (auto bad:{SpawnCandidate{101,false,true,true},SpawnCandidate{101,true,false,true},
                   SpawnCandidate{101,true,true,false},SpawnCandidate{100,true,true,true},
                   SpawnCandidate{NAN,true,true,true}}) {
        assert(!book.Recheck(ticket,100,[&](auto){return bad;}));
        assert(!book.Current(ticket));
        auto stale=ticket;
        ticket=reserve().at(0);
        assert(!book.Recheck(stale,100,[&](auto){assert(false);return safe;}));
        assert(book.Current(ticket));
    }
    // A callback cancelling and replacing the ticket must retain the new hold.
    assert(!book.Recheck(ticket,100,[&](auto){
        assert(book.Finish(ticket,false));
        ticket=reserve().at(0);
        return safe;
    }));
    assert(book.Current(ticket));
    v.x=500;
    auto ready=book.Recheck(ticket,100,[&](const SpawnVolume& held){
        assert(held.x==10 && held.id==9);
        return safe;
    });
    assert(ready && ready->x==10 && book.Current(ticket));
    assert(reserve().empty());
    assert(book.Finish(ticket,true));
    assert(reserve().empty());
}
