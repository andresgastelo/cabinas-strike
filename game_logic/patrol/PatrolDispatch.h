#pragma once
#include <cmath>
#include <cstdint>
#include <limits>
#include <map>
#include <optional>
#include <set>
#include <vector>

namespace Cabinas {

// Server game thread. Candidates are existing officers from the city roster.
class PatrolDispatch {
    using Id = std::uint64_t;
public:
    struct Candidate {
        Id officer;
        double travelSeconds;
        bool available, reachable;
    };
    struct Assignment { Id incident, officer, serial; };

    // Issue IDs once per world. Retain only open incidents.
    std::optional<Id> Open() {
        if (lastIncident_ == (std::numeric_limits<Id>::max)()) return std::nullopt;
        open_.insert(++lastIncident_);
        return lastIncident_;
    }

    // Request one additional responder. An empty result means retry later
    // or the requested total is already covered. Invalid snapshots fail closed.
    std::optional<Assignment> Request(Id incident, unsigned desired,
                                      const std::vector<Candidate>& candidates) {
        if (!open_.count(incident) || !desired || serial_ == (std::numeric_limits<Id>::max)())
            return std::nullopt;
        unsigned assigned = 0;
        for (const auto& entry : active_)
            if (entry.second.incident == incident && ++assigned >= desired)
                return std::nullopt;
        const Candidate* best = nullptr;
        std::set<Id> seen;
        for (const auto& c : candidates) {
            if (!c.officer || !seen.insert(c.officer).second) return std::nullopt;
            if (!c.available || !c.reachable || active_.count(c.officer) ||
                !std::isfinite(c.travelSeconds) || c.travelSeconds < 0) continue;
            if (!best || c.travelSeconds < best->travelSeconds ||
                (c.travelSeconds == best->travelSeconds && c.officer < best->officer))
                best = &c;
        }
        if (!best) return std::nullopt;
        Assignment ticket{incident,best->officer,++serial_};
        active_.emplace(ticket.officer,ticket);
        return ticket;
    }

    bool Current(Assignment t) const {
        const auto it = active_.find(t.officer);
        return it != active_.end() && it->second.incident == t.incident &&
               it->second.serial == t.serial;
    }

    bool Release(Assignment t) {
        if (!Current(t)) return false;
        active_.erase(t.officer);
        return true;
    }

    void Resolve(Id incident) {
        if (!open_.erase(incident)) return;
        for (auto it = active_.begin(); it != active_.end();) {
            if (it->second.incident == incident) it = active_.erase(it);
            else ++it;
        }
    }

    PatrolDispatch() = default;
    PatrolDispatch(const PatrolDispatch&) = delete;
    PatrolDispatch& operator=(const PatrolDispatch&) = delete;
private:
    std::map<Id,Assignment> active_;
    std::set<Id> open_;
    Id lastIncident_ = 0;
    Id serial_ = 0;
};
}
