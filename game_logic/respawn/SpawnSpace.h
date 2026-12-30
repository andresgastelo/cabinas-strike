#pragma once
#include "SpawnReservations.h"
#include <array>

namespace Cabinas {
// Upright capsule in world centimeters. Half height includes both end caps.
struct SpawnVolume {
    std::uint64_t id;
    double x, y, z, radius, halfHeight;

    bool Valid() const {
        return id && std::isfinite(x) && std::isfinite(y) && std::isfinite(z) &&
            std::isfinite(radius) && std::isfinite(halfHeight) &&
            radius > 0 && halfHeight >= radius;
    }
};

inline bool SpawnConflict(const SpawnVolume& a, const SpawnVolume& b) {
    if (!a.Valid() || !b.Valid() || a.id == b.id) return true;
    const double vertical = (std::max)(0.0, std::abs(a.z-b.z) -
        (a.halfHeight-a.radius) - (b.halfHeight-b.radius));
    const double distance = std::hypot(a.x-b.x,a.y-b.y,vertical);
    return !std::isfinite(distance) || distance <= a.radius+b.radius;
}

// Use instead of a bare reservation book for overlapping candidate pools.
class SpatialReservations {
    SpawnReservations book_;
    std::set<std::uint64_t> placing_;

    bool Close(const SpawnTicket& ticket, bool committed) {
        if (!book_.Finish(ticket,committed)) return false;
        active_.erase(ticket.slot);
        return true;
    }
    std::map<std::uint64_t,SpawnVolume> active_;

    // Enumerate maximal disjoint sets only for small pools. Any smaller safe
    // set can be extended to a maximal one without losing a feasible match.
    static void SelectPool(const std::vector<SpawnVolume>& volumes,
                           std::vector<RespawnRequest>& rows) {
        const auto n=volumes.size();
        const unsigned all=(1u<<n)-1;
        std::array<unsigned,8> conflicts{};
        for (unsigned i=0;i<n;++i)
            for (unsigned j=0;j<i;++j)
                if (SpawnConflict(volumes[i],volumes[j])) {
                    conflicts[i]|=1u<<j;
                    conflicts[j]|=1u<<i;
                }
        if (std::none_of(conflicts.begin(),conflicts.end(),[](unsigned x){return x!=0;}))
            return;

        // Freeze original probe bits before reusing the same rows for each mask.
        std::array<unsigned,16> clear{};
        for (unsigned i=0;i<rows.size();++i)
            for (unsigned j=0;j<n;++j)
                if (rows[i].points[j].CapsuleClear) clear[i]|=1u<<j;
        auto apply = [&](unsigned mask) {
            for (unsigned i=0;i<rows.size();++i)
                for (unsigned j=0;j<n;++j)
                    rows[i].points[j].CapsuleClear=(clear[i] & mask & (1u<<j))!=0;
        };
        std::array<unsigned,256> candidates{};
        unsigned total=0, upper=0;
        for (unsigned mask=1;mask<=all;++mask) {
            unsigned blocked=0, size=0;
            for (unsigned i=0;i<n;++i)
                if (mask & (1u<<i)) {
                    blocked|=conflicts[i];
                    ++size;
                    if (blocked & mask) break;
                }
            if ((blocked & mask) || (blocked | mask)!=all) continue;
            candidates[total++]=mask;
            upper=(std::max)(upper,size);
        }
        upper=(std::min)(upper,static_cast<unsigned>(rows.size()));
        const unsigned idealPriority=((1u<<upper)-1)<<(rows.size()-upper);
        unsigned best=0, bestCount=0, bestPriority=0;
        for (unsigned k=0;k<total;++k) {
            const unsigned mask=candidates[k];
            apply(mask);
            const auto plan=PlanRespawns(rows).value();
            unsigned count=0, priority=0;
            for (const auto& assignment:plan) {
                priority=(priority<<1) | unsigned(assignment.has_value());
                count+=assignment.has_value();
            }
            if (count>bestCount || (count==bestCount && priority>bestPriority)) {
                best=mask;
                bestCount=count;
                bestPriority=priority;
                // No later layout can seat more players or improve priority.
                if (count==upper && priority==idealPriority) break;
            }
        }
        apply(best);
    }
public:
    bool Current(const SpawnTicket& ticket) const { return book_.Current(ticket) && !placing_.count(ticket.serial); }

    // Synchronous game-thread probe. Keep the reservation until placement
    // finishes, or release immediately if the world changed underneath it.
    template<class Probe>
    std::optional<SpawnVolume> Recheck(SpawnTicket ticket, double exclusionCm, Probe probe) {
        if (!Current(ticket)) return std::nullopt;
        const SpawnVolume held=active_.at(ticket.slot);
        const auto fresh=probe(held);
        if (!Current(ticket)) return std::nullopt;
        if (!SafeRespawnPoint(fresh,exclusionCm)) {
            Finish(ticket,false);
            return std::nullopt;
        }
        return held;
    }

    bool Finish(const SpawnTicket& ticket, bool committed) {
        return Current(ticket) && Close(ticket,committed);
    }

    // Single game thread. Hold the slot across both callbacks, including
    // synchronous events fired while constructing or possessing a pawn.
    template<class Probe, class Commit>
    bool TryPlace(SpawnTicket ticket, double exclusionCm, Probe probe, Commit commit) {
        if (!Current(ticket)) return false;
        const SpawnVolume held=active_.at(ticket.slot);
        placing_.insert(ticket.serial);
        struct Guard {
            std::set<std::uint64_t>& busy;
            std::uint64_t serial;
            ~Guard() { busy.erase(serial); }
        } guard{placing_,ticket.serial};
        const bool placed=SafeRespawnPoint(probe(held),exclusionCm) &&
                          commit(ticket.player,held);
        return Close(ticket,placed) && placed;
    }

    std::optional<std::vector<SpawnTicket>> Reserve(
        const std::vector<DeadPlayer>& players, const std::vector<SpawnVolume>& volumes,
        std::vector<RespawnRequest> rows) {
        std::map<std::uint64_t,std::size_t> index;
        std::vector<std::uint64_t> ids;
        for (const auto& v : volumes) {
            if (!v.Valid() || !index.emplace(v.id,ids.size()).second) return std::nullopt;
            ids.push_back(v.id);
        }
        for (const auto& row : rows)
            if (row.points.size()!=volumes.size()) return std::nullopt;
        auto exclude = [&](std::size_t j) {
            for (auto& row : rows) row.points[j].CapsuleClear=false;
        };
        for (std::size_t j=0;j<volumes.size();++j)
            for (const auto& held : active_)
                if (SpawnConflict(volumes[j],held.second)) { exclude(j); break; }

        if (players.size()!=rows.size()) return std::nullopt;
        if (volumes.size()<=8 && rows.size()<=16 && rows.size()>1) {
            for (std::size_t i=0;i<rows.size();++i)
                if (!book_.WaitingAllowed(players[i]))
                    for (auto& point:rows[i].points) point.CapsuleClear=false;
            SelectPool(volumes,rows);
        }
        // Each retry removes at least one conflicting column. No ticket escapes
        // until all tentative placements are mutually compatible.
        for (;;) {
            auto tickets=book_.Reserve(players,ids,rows);
            if (!tickets) return std::nullopt;
            std::vector<std::size_t> accepted;
            for (const auto& ticket : *tickets) {
                auto j=index.at(ticket.slot);
                const bool clash=std::any_of(accepted.begin(),accepted.end(),
                    [&](std::size_t k){ return SpawnConflict(volumes[j],volumes[k]); });
                if (clash) exclude(j);
                else accepted.push_back(j);
            }
            if (accepted.size()==tickets->size()) {
                for (auto j : accepted) active_.emplace(ids[j],volumes[j]);
                return tickets;
            }
            for (const auto& ticket : *tickets) book_.Finish(ticket,false);
        }
    }
};
}
