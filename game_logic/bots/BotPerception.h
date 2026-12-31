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
        pending_.reset();
        if (now<lastNow_ || captured<lastCapture_ || captured>now || now-captured>age_) {
            focus_.Update(lastCapture_, {});
            if (now>lastNow_) lastNow_=now;
            return std::nullopt;
        }
        lastNow_=now;
        lastCapture_=captured;
        if (skipped) focus_.Update(captured, {});
        auto choice=focus_.Update(captured,contacts);
        if (choice && choice->ready) pending_=choice;
        return choice;
    }

    // Consume at most once, on the server game thread immediately before use.
    // Pass the observed target session and its current authoritative life.
    bool Consume(Id self, Id life, Id sequence, Id now, Id target,
                 Id currentLife, bool visibleAndEligible) {
        if (!pending_ || self!=self_ || life!=life_ || sequence!=sequence_ ||
            target!=pending_->session) return false;
        const auto expectedLife=pending_->life;
        pending_.reset();
        const bool fresh=now>=lastNow_ && now-lastCapture_<=age_;
        if (now>lastNow_) lastNow_=now;
        if (!fresh || currentLife!=expectedLife || !visibleAndEligible) {
            focus_.Update(lastCapture_, {});
            return false;
        }
        return true;
    }

private:
    Id self_, life_, age_, sequence_=0, lastNow_=0, lastCapture_=0;
    BotFocus focus_;
    std::optional<BotFocus::Choice> pending_;
};
}
