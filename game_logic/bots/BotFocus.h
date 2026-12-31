#pragma once
#include "BotReaction.h"
#include <optional>
#include <cmath>
#include <set>
#include <vector>

namespace Cabinas {

// One complete authoritative perception snapshot per update, one row per session.
class BotFocus {
    using Id = std::uint64_t;
public:
    struct Contact {
        Id session, life;
        double distanceCm;
        bool visible, eligible;
    };
    struct Choice { Id session, life; bool ready; };

    BotFocus(Id self, BotDifficulty level, BotReaction::Delays delays,
             Id maxGapMs, double switchMarginCm)
        : self_(self), gap_(maxGapMs), margin_(switchMarginCm),
          reaction_(level,delays,maxGapMs) {}

    std::optional<Choice> Update(Id now, const std::vector<Contact>& contacts) {
        if (!self_ || !gap_ || !std::isfinite(margin_) || margin_<0 || now<last_)
            return Clear(now);
        if (now-last_ > gap_) focus_=0;
        last_=now;
        const Contact* nearest=nullptr;
        const Contact* current=nullptr;
        std::set<Id> seen;
        for (const auto& c:contacts) {
            if (!c.session || c.session==self_) continue;
            if (!seen.insert(c.session).second) return Clear(now);
            if (!c.visible || !c.eligible || !c.life ||
                !std::isfinite(c.distanceCm) || c.distanceCm<0) continue;
            if (c.session==focus_ && c.life==life_) current=&c;
            if (!nearest || c.distanceCm<nearest->distanceCm ||
                (c.distanceCm==nearest->distanceCm && c.session<nearest->session))
                nearest=&c;
        }
        if (!nearest) return Clear(now);
        const auto* choice=current && current->distanceCm-nearest->distanceCm<=margin_
            ? current : nearest;
        focus_=choice->session;
        life_=choice->life;
        return Choice{focus_,life_,reaction_.Observe(now,focus_,life_,true)};
    }

private:
    std::optional<Choice> Clear(Id now) {
        focus_=0;
        reaction_.Observe(now,0,0,false);
        return std::nullopt;
    }
    Id self_, gap_, last_=0, focus_=0, life_=0;
    double margin_;
    BotReaction reaction_;
};
}
