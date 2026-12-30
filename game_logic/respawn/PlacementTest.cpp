#include "SpawnSpace.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    SpatialReservations book;
    const SpawnVolume v{3,10,20,92,40,90};
    const SpawnCandidate safe{101,true,true,true};
    auto reserve=[&](unsigned session){
        return book.Reserve({{session,1}},{v},{{5,100,{safe}}}).value();
    };
    auto t=reserve(1).at(0);
    int probes=0, commits=0;
    auto probe=[&](SpawnVolume){++probes; return safe;};
    auto commit=[&](DeadPlayer,SpawnVolume){++commits; return true;};
    auto duplicate=[&]{
        assert(!book.TryPlace(t,100,probe,commit));
        assert(!book.Finish(t,false) && !book.Finish(t,true));
        assert(!book.Recheck(t,100,probe));
        assert(reserve(2).empty());
    };
    assert(!book.TryPlace(t,101,probe,commit));
    assert(commits==0);
    t=reserve(1).at(0);
    assert(!book.TryPlace(t,100,probe,[](DeadPlayer,SpawnVolume){return false;}));
    t=reserve(1).at(0);
    assert(book.TryPlace(t,100,[&](SpawnVolume held){
        duplicate();
        return probe(held);
    },[&](DeadPlayer player,SpawnVolume held){
        duplicate();
        assert(player.session==1 && player.life==1 && held.id==3);
        return commit(player,held);
    }));
    assert(!book.TryPlace(t,100,probe,commit));
    assert(probes==3 && commits==1);
    assert(reserve(1).empty() && reserve(2).size()==1);
}
