// Portable server-side integration fixture. See README for pinned headers.
#include "LifeCycle.h"
#include "Respawn.h"
#include "WeaponTransfer.h"
#include <cassert>

#ifdef NDEBUG
#error MatchTest requires assertions enabled
#endif

using namespace Cabinas;

namespace {
struct PawnKey {
    EntityId player;
    LifeId life;
};

struct Body {
    EntityId player = 0;
    CorpseTimer timer{};
    bool Due(PawnKey pawn, double now) const {
        return player == pawn.player && timer.Due(pawn.life, now);
    }
};

// The player ID matters: each player's first life is numbered 1.
struct Player {
    LifeCycle clock{0};
    WeaponSlot held;
    unsigned deaths = 0;
    explicit Player(EntityId id) : held{id, 0} {}

    PawnKey Key() const { return {held.player, clock.Life()}; }
    bool Matches(PawnKey key) const {
        return held.player == key.player && clock.Life() == key.life;
    }

    bool Kill(PawnKey key, double now, Body& body) {
        if (!Matches(key) || !clock.Die(key.life, now, body.timer)) return false;
        body.player = key.player;
        ++deaths;
        return true;
    }

    bool ReleaseLoot(PawnKey key, WeaponTransfer& gun, std::uint64_t revision,
                     bool placementReady) {
        return Matches(key) && !clock.Alive() &&
               gun.DeathLoot(held, revision, placementReady) == Transfer::Applied;
    }

    bool Respawn(PawnKey key, const Body& body, double now,
                 const SpawnCandidate* probes, std::size_t count, bool placementReady) {
        if (!Matches(key) || body.player != key.player ||
            body.timer.life != key.life || !clock.Ready(key.life, now))
            return false;
        const auto index = SelectRespawn(now - body.timer.deathSeconds, 200.0, probes, count,
                                        [](std::size_t n) { return n - 1; });
        if (index == count) return false;
        return clock.CommitSpawn(key.life, now, placementReady);
    }
};

void Round(bool reverse) {
    Player a(1), b(2);
    Player& victim = reverse ? b : a;
    Player& other = reverse ? a : b;
    const auto dead = victim.Key();
    const auto rival = other.Key();
    WeaponTransfer gun(99);
    const PickupChecks valid{true,true,true};
    assert(gun.Pickup(victim.held,0,valid) == Transfer::Applied);
    assert(gun.Pickup(other.held,0,valid) == Transfer::Stale);
    Body body{}, duplicate{};
    assert(!victim.Kill(rival,1,duplicate));
    assert(victim.Kill(dead,1,body));
    const auto deathRevision = gun.Revision();
    assert(!victim.Kill(dead,1,duplicate));
    assert(victim.deaths == 1 && duplicate.timer.life == 0);
    assert(!victim.ReleaseLoot(dead,gun,deathRevision,false));
    assert(victim.held.weapon == 99 && gun.Owner() == dead.player);
    assert(victim.ReleaseLoot(dead,gun,deathRevision,true));
    assert(!victim.ReleaseLoot(dead,gun,deathRevision,true));
    assert(!victim.held.weapon && !gun.Owner());
    assert(gun.Pickup(other.held,gun.Revision(),valid) == Transfer::Applied);

    const SpawnCandidate probes[] = {{0,true,true,true}, {400,true,false,true},
                                     {600,true,true,true}};
    assert(!victim.Respawn(dead,body,5.999,probes,3,true));
    assert(!victim.Respawn(dead,body,6,probes,2,true));
    assert(!victim.Respawn(dead,body,6,probes,3,false));
    assert(victim.Respawn(dead,body,6.25,probes,3,true));
    assert(!victim.Respawn(dead,body,6.5,probes,3,true));
    assert(gun.Drop(other.held,gun.Revision(),true,true) == Transfer::Applied);
    assert(gun.Pickup(victim.held,gun.Revision(),valid) == Transfer::Applied);
    assert(!victim.Kill(dead,7,duplicate));
    assert(!victim.ReleaseLoot(dead,gun,deathRevision,true));
    assert(gun.Owner() == dead.player && victim.held.weapon == 99);

    // A second death before the first pawn expires. Old callbacks must
    // not release the newly acquired gun even with a fresh revision.
    const auto next = victim.Key();
    Body second{};
    assert(victim.Kill(next,8,second));
    assert(!victim.ReleaseLoot(dead,gun,gun.Revision(),true));
    assert(!victim.ReleaseLoot(next,gun,deathRevision,true));
    assert(victim.ReleaseLoot(next,gun,gun.Revision(),true));
    assert(body.Due(dead,11) && !body.Due(next,11));
    assert(!body.Due(rival,11));
    assert(!second.Due(next,11));
    assert(victim.Respawn(next,second,13,probes,3,true));
    assert(second.Due(next,18) && !second.Due(victim.Key(),18));
    assert(victim.deaths == 2 && other.deaths == 0);
    assert(!gun.Owner() && !a.held.weapon && !b.held.weapon);
}
}

int main() {
    Round(false);
    Round(true);
}
