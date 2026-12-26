#include "LifeCycle.h"
#include <cassert>

int main() {
    Cabinas::LifeCycle player(10);
    Cabinas::CorpseTimer first{}, second{};
    const double bad = std::numeric_limits<double>::quiet_NaN();
    assert(!player.Die(1, bad, first));
    assert(!player.Die(1, 9, first));
    assert(player.Die(1, 12, first));
    assert(!player.Die(1, 13, second));
    assert(!second.life);
    assert(!player.Ready(1, bad));
    assert(!player.CommitSpawn(1, 16.999, true));
    assert(player.Ready(1, 17));
    assert(!player.CommitSpawn(1, 17, false));
    assert(!player.Alive());
    assert(player.CommitSpawn(1, 17.1, true));
    assert(player.Life() == 2 && player.Alive());
    assert(!player.CommitSpawn(1, 18, true));
    assert(!player.Die(1, 18, second));
    assert(player.Die(2, 19, second));
    assert(!first.Due(1, 21.999));
    assert(first.Due(1, 22));
    assert(!first.Due(2, 22));
    assert(!second.Due(2, 22));
    assert(!player.CommitSpawn(1, 24, true));
    assert(player.CommitSpawn(2, 24, true));
    assert(second.Due(2, 29));
    assert(!second.Due(player.Life(), 29));
}
