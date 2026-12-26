#pragma once
#include <algorithm>
#include <cstdint>
#include <map>
#include <vector>

namespace Cabinas {
using LookId = std::uint32_t;

struct Outfit {
    LookId look;  // Canonical visual identity, independent of asset aliases.
    std::uint32_t role;
    std::uint32_t rig;
    bool ready;
};

// Called once per spawn on the authoritative side. The caller supplies a
// uniform draw in [0,n) from the match stream. Zero means no eligible look.
template<class Draw>
LookId SelectOutfit(std::uint32_t role, std::uint32_t rig,
                    const std::vector<Outfit>& catalog,
                    const std::vector<LookId>& nearby, Draw draw) {
    if (!role || !rig) return 0;
    std::map<LookId, std::size_t> counts;
    for (const auto& item : catalog) {
        if (item.ready && item.look && item.role == role && item.rig == rig)
            counts.emplace(item.look, 0);
    }
    if (counts.empty()) return 0;
    for (LookId look : nearby) {
        auto it = counts.find(look);
        if (it != counts.end()) ++it->second;
    }
    std::size_t minimum = nearby.size();
    for (const auto& entry : counts) minimum = (std::min)(minimum, entry.second);
    std::vector<LookId> tied;
    for (const auto& entry : counts) {
        if (entry.second == minimum) tied.push_back(entry.first);
    }
    if (tied.size() == 1) return tied.front();
    const std::size_t index = draw(tied.size());
    return index < tied.size() ? tied[index] : 0;
}
}
