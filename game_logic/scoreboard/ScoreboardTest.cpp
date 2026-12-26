#include "Scoreboard.h"
#include <cassert>
#ifdef NDEBUG
#error Assertions required
#endif

int main() {
    Cabinas::Scoreboard board;
    assert(!board.Join(0));
    assert(board.Join(2) && board.Join(1) && !board.Join(1));
    assert(board.Standings().front().player == 1);
    assert(!board.Spawn(3,1) && !board.Spawn(2,0));
    assert(board.Spawn(1,1) && board.Spawn(2,1));
    assert(!board.Spawn(1,2));
    assert(!board.RecordDeath(99,1,1));
    for (unsigned life=1; life<=10000; ++life) {
        assert(board.RecordDeath(1,life,2));
        assert(!board.RecordDeath(1,life,2));
        assert(!board.RecordDeath(1,life,0));
        assert(board.RecordDeath(2,life,1)); // projectile arrives after attacker death
        for (unsigned id : {1u,2u}) {
            assert(!board.Spawn(id,life));
            assert(board.Spawn(id,life+1));
            assert(!board.RecordDeath(id,life,3-id));
            assert(!board.RecordDeath(id,life+2,3-id));
        }
    }
    for (auto line : board.Standings())
        assert(line.kills == 10000 && line.deaths == 10000);
    assert(board.RecordDeath(1,10001,0));
    assert(board.Standings().front().player == 2);
    assert(board.RecordDeath(2,10001,2));
    assert(board.Standings().front().player == 1);
    assert(board.Spawn(2,10002));
    assert(board.RecordDeath(2,10002,99));
    assert(board.Standings().size() == 2);
    assert(board.Standings().back().deaths == 10002);
    assert(board.Standings().back().kills == 10000);
}
