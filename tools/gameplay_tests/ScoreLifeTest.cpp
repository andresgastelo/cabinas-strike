// Integration test for the score, life and safe-placement review headers.
#include "LifeCycle.h"
#include "Respawn.h"
#include "Scoreboard.h"
#include <cassert>

#ifdef NDEBUG
#error This fixture requires assertions
#endif

namespace {
using namespace Cabinas;

struct Competitor {
    std::uint64_t id;
    LifeCycle clock{0};
    CorpseTimer body{};

    Competitor(Scoreboard& board, std::uint64_t player) : id(player) {
        assert(board.Join(id));
        assert(board.Spawn(id,clock.Life()));
    }

    bool Hit(Scoreboard& board, LifeId victimLife, std::uint64_t killer, double now) {
        if (!clock.Die(victimLife,now,body)) return false;
        assert(board.RecordDeath(id,victimLife,killer));
        return true;
    }

    bool TrySpawn(Scoreboard& board, LifeId dead, double now, bool clear, bool placed) {
        if (!clock.Ready(dead,now)) return false;
        const SpawnCandidate probes[] = {{0,true,true,true}, {600,true,clear,true}};
        const auto index = SelectRespawn(now-body.deathSeconds,200,probes,2,
                                         [](std::size_t){return 0u;});
        if (index==2 || !clock.CommitSpawn(dead,now,placed)) return false;
        assert(index==1);
        assert(board.Spawn(id,clock.Life()));
        return true;
    }
};

void Trade(bool reverse) {
    Scoreboard board;
    Competitor a(board,1), b(board,2);
    auto& first = reverse ? b : a;
    auto& last = reverse ? a : b;
    assert(first.Hit(board,1,last.id,1));
    assert(!first.Hit(board,1,0,1)); // simultaneous boundary notification
    assert(last.Hit(board,1,first.id,1.25)); // projectile from the dead player
    assert(!first.TrySpawn(board,1,5.999,true,true));
    assert(!first.TrySpawn(board,1,6,false,true));
    assert(!first.TrySpawn(board,1,6.1,true,false));
    assert(!board.RecordDeath(first.id,1,last.id));
    assert(first.TrySpawn(board,1,6.2,true,true));
    assert(!first.TrySpawn(board,1,6.3,true,true));
    assert(last.TrySpawn(board,1,6.3,true,true));
    assert(!first.Hit(board,1,last.id,7));
    assert(!board.RecordDeath(first.id,1,last.id));
    const auto tied = board.Standings();
    assert(tied.size()==2 && tied[0].player==1);
    for (auto line : tied) assert(line.kills==1 && line.deaths==1);
    assert(first.Hit(board,2,0,8));
    assert(!first.Hit(board,2,last.id,8));
    const auto after = board.Standings();
    assert(after.front().player==last.id && after.front().kills==1);
    assert(after.back().player==first.id && after.back().deaths==2);
    assert(after.back().kills==1 && after.front().deaths==1);
}
}

int main() {
    Trade(false);
    Trade(true);
}
