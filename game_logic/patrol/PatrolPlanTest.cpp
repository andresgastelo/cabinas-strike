#include "PatrolPlan.h"
#include <cassert>
#include <random>

#ifdef NDEBUG
#error Enable assertions
#endif

using namespace Cabinas;

int main() {
    static_assert(PatrolTarget(0)==0 && PatrolTarget(7)==0 && PatrolTarget(8)==1);
    static_assert(PatrolTarget(50)==4 && PatrolTarget(200)==14);
    static_assert(PatrolTarget(UINT32_MAX)==300647711);
    assert(!PlanPatrol(10,11,1));
    assert(!PlanPatrol(10,9,10));

    // Exhaustive small populations including overfilled and starved rosters.
    for (unsigned n=0; n<=200; ++n) {
        for (unsigned kept=0; kept<=n; ++kept) {
            for (unsigned officers=0; officers<=kept; ++officers) {
                const auto plan = PlanPatrol(n,kept,officers).value();
                assert(plan.target == (n*7+50)/100);
                assert(plan.patrolSpawns+plan.otherSpawns == n-kept);
                const auto actual = officers+plan.patrolSpawns;
                if (actual < plan.target) assert(plan.otherSpawns == 0);
                if (actual > plan.target) assert(plan.patrolSpawns == 0);
                assert(plan.excessPatrol == (actual>plan.target ? actual-plan.target : 0u));
                assert(plan.shortfall == (actual<plan.target ? plan.target-actual : 0u));
            }
        }
    }

    // Existing reservations count once. A failed patrol spawn frees one slot.
    auto plan = PlanPatrol(200,199,13).value();
    assert(plan.patrolSpawns==1 && plan.otherSpawns==0);
    assert(PlanPatrol(200,200,14)->patrolSpawns==0);
    assert(PlanPatrol(100,90,14)->excessPatrol==7);

    for (unsigned seed=0; seed<300; ++seed) {
        std::mt19937 rng(seed);
        for (unsigned n : {0u,1u,7u,50u,100u,200u,333u}) {
            PatrolBatch batch(PlanPatrol(n,0,0).value());
            unsigned count=0;
            assert(!batch.Take(n) && batch.Remaining()==n);
            for (unsigned i=0; i<n; ++i) {
                auto draw = std::uniform_int_distribution<unsigned>(0,batch.Remaining()-1)(rng);
                if (batch.Take(draw).value()==SpawnRole::Patrol) ++count;
            }
            assert(!batch.Remaining() && !batch.Take(0));
            assert(count==PatrolTarget(n));
        }
    }
}
