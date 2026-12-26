#pragma once
#include <algorithm>
#include <cstdint>
#include <map>
#include <vector>

namespace Cabinas {
struct ScoreLine {
    std::uint64_t player;
    std::uint64_t kills;
    std::uint64_t deaths;
};

// One instance per match. Only the server registers competitors and records
// confirmed deaths. Zero is reserved for an environmental or non-player kill.
class Scoreboard {
    struct Entry {
        ScoreLine line;
        std::uint64_t life;
        bool alive;
    };
    std::map<std::uint64_t, Entry> entries_;
public:
    bool Join(std::uint64_t player) {
        return player && entries_.emplace(player, Entry{{player,0,0},0,false}).second;
    }

    bool Spawn(std::uint64_t player, std::uint64_t life) {
        auto it = entries_.find(player);
        if (it == entries_.end() || it->second.alive || life <= it->second.life)
            return false;
        it->second.life = life;
        it->second.alive = true;
        return true;
    }

    bool RecordDeath(std::uint64_t victim, std::uint64_t life, std::uint64_t killer) {
        auto it = entries_.find(victim);
        if (it == entries_.end() || !it->second.alive || it->second.life != life)
            return false;
        it->second.alive = false;
        ++it->second.line.deaths;
        auto attacker = entries_.find(killer);
        if (attacker != entries_.end() && killer != victim && attacker->second.life)
            ++attacker->second.line.kills;
        return true;
    }

    std::vector<ScoreLine> Standings() const {
        std::vector<ScoreLine> lines;
        lines.reserve(entries_.size());
        for (const auto& pair : entries_) lines.push_back(pair.second.line);
        std::sort(lines.begin(), lines.end(), [](const ScoreLine& a, const ScoreLine& b){
            if (a.kills != b.kills) return a.kills > b.kills;
            if (a.deaths != b.deaths) return a.deaths < b.deaths;
            return a.player < b.player;
        });
        return lines;
    }
};
}
