#pragma once
#include "RespawnBatch.h"
#include <cstdint>
#include <limits>
#include <map>
#include <set>

namespace Cabinas {
struct DeadPlayer {
    std::uint64_t session, life;
};
struct SpawnTicket {
    DeadPlayer player;
    std::uint64_t slot, serial;
};

// Single authoritative match, game thread only. Slot IDs survive pool shuffling.
class SpawnReservations {
    using Id = std::uint64_t;
    std::map<Id,SpawnTicket> pending_;
    std::map<Id,Id> completed_;
    std::set<Id> held_;
    Id serial_ = 0;
public:
    SpawnReservations() = default;
    SpawnReservations(const SpawnReservations&) = delete;
    SpawnReservations& operator=(const SpawnReservations&) = delete;

    bool WaitingAllowed(DeadPlayer p) const {
        const auto last=completed_.find(p.session);
        return !pending_.count(p.session) && (last==completed_.end() || last->second<p.life);
    }

    bool Current(const SpawnTicket& t) const {
        const auto it = pending_.find(t.player.session);
        return it != pending_.end() && it->second.serial == t.serial &&
            it->second.player.life == t.player.life && it->second.slot == t.slot;
    }

    // Supply server-observed dead lives only. Reserve before dispatching any work.
    std::optional<std::vector<SpawnTicket>> Reserve(
        const std::vector<DeadPlayer>& players, const std::vector<Id>& slots,
        std::vector<RespawnRequest> rows) {
        if (players.size()!=rows.size()) return std::nullopt;
        std::set<Id> unique;
        for (Id id : slots) if (!id || !unique.insert(id).second) return std::nullopt;
        unique.clear();
        for (std::size_t i=0;i<players.size();++i) {
            const auto p = players[i];
            if (!p.session || !p.life || !unique.insert(p.session).second ||
                rows[i].points.size()!=slots.size()) return std::nullopt;
            const bool skip=!WaitingAllowed(p);
            for (std::size_t j=0;j<slots.size();++j)
                if (skip || held_.count(slots[j])) rows[i].points[j].CapsuleClear=false;
        }
        const auto plan=PlanRespawns(rows);
        if (!plan) return std::nullopt;
        std::vector<SpawnTicket> tickets;
        Id next=serial_;
        for (std::size_t i=0;i<players.size();++i) {
            if (!(*plan)[i]) continue;
            if (next==(std::numeric_limits<Id>::max)()) return std::nullopt;
            tickets.push_back({players[i],slots[*(*plan)[i]],++next});
        }
        for (const auto& t : tickets) {
            pending_.emplace(t.player.session,t);
            held_.insert(t.slot);
        }
        serial_=next;
        return tickets;
    }

    // Only mark success after placement and authoritative life commit.
    bool Finish(const SpawnTicket& t, bool committed) {
        if (!Current(t)) return false;
        if (committed) completed_[t.player.session]=t.player.life;
        held_.erase(t.slot);
        pending_.erase(t.player.session);
        return true;
    }
};
}
