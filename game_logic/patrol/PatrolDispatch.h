#pragma once
#include <algorithm>
#include <utility>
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

    struct Call { Id incident; std::vector<Candidate> routes; };

    // One lead per uncovered call. Earlier calls win contention for scarce units.
    std::optional<std::vector<Assignment>> Cover(std::vector<Call> calls) {
        std::set<Id> covered, unique;
        for (const auto& entry : active_) covered.insert(entry.second.incident);
        for (auto& call : calls) {
            if (!open_.count(call.incident) || !unique.insert(call.incident).second)
                return std::nullopt;
            std::set<Id> seen;
            for (const auto& c : call.routes)
                if (!c.officer || !seen.insert(c.officer).second) return std::nullopt;
            auto& routes = call.routes;
            routes.erase(std::remove_if(routes.begin(),routes.end(),[&](const Candidate& c){
                return !c.available || !c.reachable || active_.count(c.officer) ||
                       !std::isfinite(c.travelSeconds) || c.travelSeconds < 0;
            }),routes.end());
            std::sort(routes.begin(),routes.end(),[](const Candidate& a,const Candidate& b){
                return a.travelSeconds == b.travelSeconds ? a.officer < b.officer
                                                         : a.travelSeconds < b.travelSeconds;
            });
        }

        // Follow alternating routes to move tentative leads only when necessary.
        std::map<Id,std::size_t> owner;
        std::vector<Id> lead(calls.size());
        for (std::size_t root=0; root<calls.size(); ++root) {
            if (covered.count(calls[root].incident)) continue;
            std::vector<std::size_t> queue{root};
            std::map<Id,std::size_t> via;
            for (std::size_t i=0; i<queue.size() && !lead[root]; ++i) {
                const auto row=queue[i];
                for (const auto& c : calls[row].routes) {
                    Id unit=c.officer;
                    if (!via.emplace(unit,row).second) continue;
                    const auto held=owner.find(unit);
                    if (held!=owner.end()) {
                        queue.push_back(held->second);
                        continue;
                    }
                    while (unit) {
                        const auto target=via.at(unit);
                        owner[unit]=target;
                        std::swap(unit,lead[target]);
                    }
                    break;
                }
            }
        }
        if (owner.size() > (std::numeric_limits<Id>::max)()-serial_) return std::nullopt;
        std::vector<Assignment> result;
        for (std::size_t i=0; i<lead.size(); ++i) {
            if (!lead[i]) continue;
            result.push_back({calls[i].incident,lead[i],++serial_});
            active_.emplace(lead[i],result.back());
        }
        return result;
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
