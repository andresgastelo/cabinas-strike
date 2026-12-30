#pragma once
#include "SpawnReservations.h"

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
    std::map<std::uint64_t,SpawnVolume> active_;

    // Enumerate maximal disjoint sets only for small pools. Any smaller safe
    // set can be extended to a maximal one without losing a feasible match.
    static void SelectPool(const std::vector<SpawnVolume>& volumes,
                           std::vector<RespawnRequest>& rows) {
        const auto n=volumes.size();
        const unsigned all=(1u<<n)-1;
        std::vector<unsigned> conflicts(n);
        for (unsigned i=0;i<n;++i)
            for (unsigned j=0;j<i;++j)
                if (SpawnConflict(volumes[i],volumes[j])) {
                    conflicts[i]|=1u<<j;
                    conflicts[j]|=1u<<i;
                }
        unsigned best=0, bestCount=0, bestPriority=0;
        for (unsigned mask=1;mask<=all;++mask) {
            unsigned blocked=0;
            for (unsigned i=0;i<n;++i)
                if (mask & (1u<<i)) blocked|=conflicts[i];
            if ((blocked & mask) || (blocked | mask)!=all) continue;
            auto trial=rows;
            for (auto& row:trial)
                for (unsigned j=0;j<n;++j)
                    if (!(mask & (1u<<j))) row.points[j].CapsuleClear=false;
            const auto plan=PlanRespawns(trial).value();
            unsigned count=0, priority=0;
            for (const auto& assignment:plan) {
                priority=(priority<<1) | unsigned(assignment.has_value());
                count+=assignment.has_value();
            }
            if (count>bestCount || (count==bestCount && priority>bestPriority)) {
                best=mask;
                bestCount=count;
                bestPriority=priority;
            }
        }
        for (auto& row:rows)
            for (unsigned j=0;j<n;++j)
                if (!(best & (1u<<j))) row.points[j].CapsuleClear=false;
    }
public:
    bool Current(const SpawnTicket& ticket) const { return book_.Current(ticket); }

    bool Finish(const SpawnTicket& ticket, bool committed) {
        if (!book_.Finish(ticket,committed)) return false;
        active_.erase(ticket.slot);
        return true;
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
