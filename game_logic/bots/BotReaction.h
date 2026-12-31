#pragma once
#include "BotRoster.h"

namespace Cabinas {

// One per active bot life. All timestamps use server simulation milliseconds.
class BotReaction {
public:
    struct Delays { std::uint64_t easy, normal, hard; };

    BotReaction(BotDifficulty level, Delays delays, std::uint64_t maxGapMs)
        : gap_(maxGapMs) {
        if (!delays.hard || delays.hard > delays.normal || delays.normal > delays.easy)
            return;
        switch (level) {
            case BotDifficulty::Easy: delay_=delays.easy; break;
            case BotDifficulty::Normal: delay_=delays.normal; break;
            case BotDifficulty::Hard: delay_=delays.hard; break;
        }
    }

    // A true result permits a decision on this sample only. A loss of sight,
    // new life or stale perception stream requires a fresh reaction interval.
    bool Observe(std::uint64_t now, std::uint64_t target, std::uint64_t life,
                 bool visibleAndEligible) {
        if (!delay_ || !gap_) return false;
        if (now < last_) {
            target_=0;
            return false;
        }
        const bool stale=now-last_ > gap_;
        last_=now;
        if (!target || !life || !visibleAndEligible) {
            target_=0;
            return false;
        }
        if (stale || target!=target_ || life!=life_) {
            target_=target;
            life_=life;
            since_=now;
        }
        return now-since_ >= delay_;
    }

private:
    std::uint64_t delay_=0, gap_, target_=0, life_=0, since_=0, last_=0;
};
}
