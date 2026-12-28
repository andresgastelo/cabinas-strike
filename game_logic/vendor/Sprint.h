#pragma once
#include "Vendor.h"
#include <optional>

namespace Cabinas {

// One per pawn life. The caller supplies elapsed simulation time, never client time.
class Sprint {
    unsigned usedMs_ = 0;
    unsigned restMs_ = 0;
    bool exhausted_ = false;
public:
    struct Step {
        unsigned sprintMs;
        bool exhausted;
    };

    // A point funds drainMs of sprint. A full restMs earns one point.
    // Pass the same immutable tuning throughout a life.
    struct Tuning { unsigned drainMs; unsigned restMs; };
    std::optional<Step> Advance(Buyer& buyer, Tuning tuning, unsigned elapsedMs,
                                bool held, bool canSprint) {
        auto& meter = buyer.stamina;
        if (!buyer.health.Valid() || !buyer.health.value || !meter.Valid()
            || !tuning.drainMs || !tuning.restMs || usedMs_ >= tuning.drainMs
            || restMs_ >= tuning.restMs) return std::nullopt;
        if (!held) exhausted_ = false;
        if (held && canSprint) {
            if (!meter.value) exhausted_ = true;
            if (exhausted_) return Step{0,true};
            if (elapsedMs) restMs_ = 0;
            const std::uint64_t available =
                std::uint64_t(meter.value) * tuning.drainMs - usedMs_;
            const unsigned run = available < elapsedMs ? unsigned(available) : elapsedMs;
            const auto total = std::uint64_t(usedMs_) + run;
            meter.value -= static_cast<int>(total / tuning.drainMs);
            usedMs_ = total % tuning.drainMs;
            exhausted_ = !meter.value;
            return Step{run, exhausted_};
        }
        // Cancel fractional drain before adding whole points. Round up the
        // time needed to recover that fraction only once per transition.
        if (usedMs_) {
            const auto required = (std::uint64_t(usedMs_) * tuning.restMs
                                   + tuning.drainMs - 1) / tuning.drainMs;
            const auto accumulated = std::uint64_t(restMs_) + elapsedMs;
            if (accumulated < required) {
                restMs_ = static_cast<unsigned>(accumulated);
                return Step{0,exhausted_};
            }
            elapsedMs = static_cast<unsigned>(accumulated - required);
            usedMs_ = restMs_ = 0;
        }
        const auto total = std::uint64_t(restMs_) + elapsedMs;
        const auto room = static_cast<unsigned>(meter.limit - meter.value);
        const auto earned = total / tuning.restMs;
        meter.value += static_cast<int>(earned < room ? earned : room);
        restMs_ = meter.value == meter.limit ? 0 : total % tuning.restMs;
        return Step{0,exhausted_};
    }
};
}
