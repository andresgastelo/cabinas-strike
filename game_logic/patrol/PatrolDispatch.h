#pragma once
#include <array>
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
        return AllocateRound(std::move(calls), 0);
    }

    // Only incidents with exactly prior responders can receive this round.
    // Replaying the same round cannot add a second backup to a covered call.
    std::optional<std::vector<Assignment>> Reinforce(std::vector<Call> calls,
                                                     unsigned prior = 1) {
        if (!prior) return std::nullopt;
        return AllocateRound(std::move(calls), prior);
    }

private:
    std::optional<std::vector<Assignment>> AllocateRound(std::vector<Call> calls,
                                                        unsigned prior) {
        std::map<Id,std::size_t> assigned;
        std::set<Id> unique;
        for (const auto& entry : active_) ++assigned[entry.second.incident];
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
            if (assigned[calls[root].incident] != prior) continue;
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
        // Split covered calls by shared reachable officers, including spares.
        // Consume each adjacency list once so a popular unit cannot cause
        // repeated scans of every call.
        std::map<Id,std::vector<std::size_t>> adjacent;
        for (std::size_t i=0; i<lead.size(); ++i)
            if (lead[i])
                for (const auto& c : calls[i].routes)
                    adjacent[c.officer].push_back(i);
        std::vector<bool> visited(lead.size());
        for (std::size_t root=0; root<lead.size(); ++root) {
            if (!lead[root] || visited[root]) continue;
            std::vector<std::size_t> rows{root};
            visited[root]=true;
            for (std::size_t i=0; i<rows.size(); ++i) {
                for (const auto& c : calls[rows[i]].routes) {
                    auto it=adjacent.find(c.officer);
                    if (it==adjacent.end()) continue;
                    for (auto row : it->second) {
                        if (visited[row]) continue;
                        visited[row]=true;
                        rows.push_back(row);
                    }
                    adjacent.erase(it);
                }
            }
            if (rows.size()<2 || rows.size()>8) continue;
            std::sort(rows.begin(),rows.end());
            std::map<Id,std::vector<std::pair<unsigned,double>>> routes;
            for (unsigned bit=0; bit<rows.size(); ++bit)
                for (const auto& c : calls[rows[bit]].routes)
                    routes[c.officer].emplace_back(bit,c.travelSeconds);
            // Descending masks prevent assigning one officer twice.
            struct Plan {
                double seconds=std::numeric_limits<double>::infinity();
                std::array<Id,8> units{};
            };
            const unsigned full=(1u<<rows.size())-1;
            std::vector<Plan> dp(full+1);
            dp[0].seconds=0;
            for (const auto& unit : routes) {
                for (unsigned mask=full; mask-- > 0;) {
                    if (!std::isfinite(dp[mask].seconds)) continue;
                    for (const auto& route : unit.second) {
                        const unsigned bit=1u<<route.first;
                        if (mask & bit) continue;
                        auto& next=dp[mask|bit];
                        const double cost=dp[mask].seconds+route.second;
                        if (cost >= next.seconds) continue;
                        next=dp[mask];
                        next.seconds=cost;
                        next.units[route.first]=unit.first;
                    }
                }
            }
            if (std::isfinite(dp[full].seconds))
                for (std::size_t i=0; i<rows.size(); ++i)
                    lead[rows[i]]=dp[full].units[i];
        }
        std::vector<Assignment> result;
        for (std::size_t i=0; i<lead.size(); ++i) {
            if (!lead[i]) continue;
            result.push_back({calls[i].incident,lead[i],++serial_});
            active_.emplace(lead[i],result.back());
        }
        return result;
    }

public:
    bool Current(Assignment t) const {
        const auto it = active_.find(t.officer);
        return it != active_.end() && it->second.incident == t.incident &&
               it->second.serial == t.serial;
    }

    // Synchronous server callbacks. Claim the order before calling out to AI.
    // Recheck identity after either callback in case it closed or replaced it.
    template<class Probe, class Send>
    bool Issue(Assignment t, Probe probe, Send send) {
        if (!Current(t) || !issued_.insert(t.serial).second) return false;
        const Candidate fresh=probe(t);
        if (!Current(t)) return false;
        if (fresh.officer!=t.officer || !fresh.available || !fresh.reachable ||
            !std::isfinite(fresh.travelSeconds) || fresh.travelSeconds<0 || !send(t)) {
            Release(t);
            return false;
        }
        return Current(t);
    }

    bool Release(Assignment t) {
        if (!Current(t)) return false;
        issued_.erase(t.serial);
        active_.erase(t.officer);
        return true;
    }

    void Resolve(Id incident) {
        if (!open_.erase(incident)) return;
        for (auto it = active_.begin(); it != active_.end();) {
            if (it->second.incident == incident) {
                issued_.erase(it->second.serial);
                it = active_.erase(it);
            }
            else ++it;
        }
    }

    PatrolDispatch() = default;
    PatrolDispatch(const PatrolDispatch&) = delete;
    PatrolDispatch& operator=(const PatrolDispatch&) = delete;
private:
    std::map<Id,Assignment> active_;
    std::set<Id> open_, issued_;
    Id lastIncident_ = 0;
    Id serial_ = 0;
};
}
