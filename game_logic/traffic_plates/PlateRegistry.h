#pragma once
#include <cstdint>
#include <map>
#include <optional>
#include <string>
#include <vector>

namespace Cabinas::Traffic {

// Input labels come from a reviewed fictional plate pool. Normalize visual
// separators and ASCII case for uniqueness, preserving the display spelling.
inline std::string PlateKey(const std::string& label) {
    std::string key;
    for (char c : label) {
        if (c == ' ' || c == '-') continue;
        if (c >= 'a' && c <= 'z') c = static_cast<char>(c - 'a' + 'A');
        if (!(c >= 'A' && c <= 'Z') && !(c >= '0' && c <= '9')) return {};
        key.push_back(c);
    }
    return key;
}

class PlateRegistry {
public:
    using Vehicle = std::uint64_t;
    using Bindings = std::map<Vehicle, std::string>;

    // Build a replacement off to the side. Failed restores leave live state intact.
    static std::optional<PlateRegistry> Restore(const std::vector<std::string>& pool,
                                                const Bindings& saved = {}) {
        PlateRegistry registry;
        for (const auto& label : pool) {
            auto key = PlateKey(label);
            if (key.empty() || !registry.free_.emplace(key, label).second)
                return std::nullopt;
        }
        for (const auto& entry : saved) {
            auto it = registry.free_.find(PlateKey(entry.second));
            if (!entry.first || it == registry.free_.end() || it->second != entry.second)
                return std::nullopt;
            registry.free_.erase(it);
        }
        registry.active_ = saved;
        return registry;
    }

    // Call on the authoritative game thread with a persistent, nonzero ID.
    std::optional<std::string> Assign(Vehicle id) {
        if (!id) return std::nullopt;
        auto found = active_.find(id);
        if (found != active_.end()) return found->second;
        if (free_.empty()) return std::nullopt;
        auto it = free_.begin();
        auto result = active_.emplace(id, it->second);
        free_.erase(it);
        return result.first->second;
    }

    // Retirement is permanent. Streaming out never releases a plate.
    bool Retire(Vehicle id) {
        auto it = active_.find(id);
        if (it == active_.end()) return false;
        free_.emplace(PlateKey(it->second), it->second);
        active_.erase(it);
        return true;
    }

    const Bindings& Snapshot() const { return active_; }

private:
    PlateRegistry() = default;
    std::map<std::string, std::string> free_;
    Bindings active_;
};
}
