#pragma once
#include <cstdint>
#include <optional>

namespace Cabinas {

// Nearest integer to 7% of the city NPC population, ties rounded up.
// Matches the design in ivan/fix-pins-and-pnp without floating-point drift.
constexpr std::uint32_t PatrolTarget(std::uint32_t population) {
    return static_cast<std::uint32_t>((7ULL * population + 50) / 100);
}

struct PatrolPlan {
    std::uint32_t target;
    std::uint32_t patrolSpawns;
    std::uint32_t otherSpawns;
    std::uint32_t excessPatrol;
    std::uint32_t shortfall;
};

// Plan from one city-wide snapshot after departures. Count pending reservations
// as retained. This planner never converts or despawns a retained NPC.
inline std::optional<PatrolPlan> PlanPatrol(std::uint32_t population,
                                           std::uint32_t retained,
                                           std::uint32_t retainedPatrol) {
    if (retained > population || retainedPatrol > retained) return std::nullopt;
    const auto target = PatrolTarget(population);
    const auto vacancies = population - retained;
    const auto need = target > retainedPatrol ? target - retainedPatrol : 0u;
    const auto add = need < vacancies ? need : vacancies;
    const auto excess = retainedPatrol > target ? retainedPatrol - target : 0u;
    return PatrolPlan{target, add, vacancies - add, excess, need - add};
}

enum class SpawnRole { Patrol, Other };

// Draw without replacement from the planned vacancies. Supply a uniform
// integer in [0, Remaining()). Reject invalid draws without consuming a slot.
class PatrolBatch {
    std::uint32_t left_;
    std::uint32_t patrol_;
public:
    explicit PatrolBatch(const PatrolPlan& plan)
        : left_(plan.patrolSpawns + plan.otherSpawns), patrol_(plan.patrolSpawns) {}

    std::uint32_t Remaining() const { return left_; }

    std::optional<SpawnRole> Take(std::uint32_t draw) {
        if (draw >= left_) return std::nullopt;
        --left_;
        if (draw < patrol_) {
            --patrol_;
            return SpawnRole::Patrol;
        }
        return SpawnRole::Other;
    }
};
}
