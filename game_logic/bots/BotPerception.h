#pragma once
#include "BotFocus.h"

namespace Cabinas {

// One instance per bot life. Stamp complete snapshots at capture on the server.
class BotPerception {
    using Id = std::uint64_t;
public:
    BotPerception(Id self, Id life, BotDifficulty level, BotReaction::Delays delays,
                  Id gapMs, double marginCm, Id maxAgeMs)
        : self_(self), life_(life), age_(maxAgeMs),
          focus_(self, level, delays, gapMs, marginCm) {}

    std::optional<BotFocus::Choice> Receive(
        Id self, Id life, Id sequence, Id captured, Id now,
        const std::vector<BotFocus::Contact>& contacts) {
        if (!life_ || self!=self_ || life!=life_ || !sequence || sequence<=sequence_)
            return std::nullopt;

        // A missed snapshot may have contained an occlusion. Never carry
        // reaction progress across a gap, even within the normal time window.
        const bool skipped = sequence-sequence_ > 1;
        sequence_=sequence;
        if (now<lastNow_ || captured<lastCapture_ || captured>now || now-captured>age_) {
            focus_.Update(lastCapture_, {});
            if (now>lastNow_) lastNow_=now;
            return std::nullopt;
        }
        lastNow_=now;
        lastCapture_=captured;
        if (skipped) focus_.Update(captured, {});
        return focus_.Update(captured,contacts);
    }

private:
    Id self_, life_, age_, sequence_=0, lastNow_=0, lastCapture_=0;
    BotFocus focus_;
};
}
