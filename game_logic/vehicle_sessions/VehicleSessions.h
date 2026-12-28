#pragma once
#include "Transit.h"
#include "PlateRegistry.h"
#include <limits>
#include <utility>

namespace Cabinas::Traffic {

// Own one instance for the lifetime of the authoritative world, outside cells.
class VehicleSessions {
public:
    using Vehicle = PlateRegistry::Vehicle;
    struct Ticket { Vehicle vehicle; std::uint64_t generation; };
    struct Spawn { Ticket ticket; std::string plate; Transit::SeatMask seated; };

    explicit VehicleSessions(PlateRegistry registry) : plates_(std::move(registry)) {}
    VehicleSessions(const VehicleSessions&) = delete;
    VehicleSessions& operator=(const VehicleSessions&) = delete;

    // Only for a new NPC roster. Cell reloads must reattach to the existing roster.
    std::optional<Spawn> Begin(Vehicle id, Transit::SeatMask usable, unsigned countDraw,
                               const std::array<unsigned,5>& draws) {
        const auto existing = sessions_.find(id);
        if ((existing != sessions_.end() && existing->second.roster) || generation_ == (std::numeric_limits<std::uint64_t>::max)())
            return std::nullopt;
        const auto seated = Transit::PlanPassengers(usable, countDraw, draws);
        if (!seated) return std::nullopt;
        const auto plate = plates_.Assign(id);
        if (!plate) return std::nullopt;
        const Ticket ticket{id, ++generation_};
        if (existing != sessions_.end()) sessions_.erase(existing);
        sessions_.try_emplace(id, ticket.generation, *seated);
        return Spawn{ticket, *plate, *seated};
    }

    void PassengerLeft(Ticket ticket, unsigned seat) {
        if (auto* current = Find(ticket)) current->PassengerLeft(seat);
    }
    void DriverLeft(Ticket ticket) {
        if (auto* current = Find(ticket)) current->DriverLeft();
    }
    std::optional<Transit::Evacuation> Takeover(Ticket ticket, unsigned chance, unsigned roll) {
        auto* current = Find(ticket);
        return current ? current->CommitTakeover(chance, roll) : std::nullopt;
    }
    bool EndRoster(Ticket ticket) {
        if (!Find(ticket)) return false;
        sessions_.at(ticket.vehicle).roster.reset();
        return true;
    }
    bool Retire(Ticket ticket) {
        const auto it = sessions_.find(ticket.vehicle);
        if (it == sessions_.end() || it->second.generation != ticket.generation) return false;
        sessions_.erase(it);
        return plates_.Retire(ticket.vehicle);
    }
    const PlateRegistry::Bindings& Plates() const { return plates_.Snapshot(); }

private:
    struct Session {
        std::uint64_t generation;
        std::optional<Transit::Occupancy> roster;
        Session(std::uint64_t g, Transit::SeatMask seats) : generation(g), roster(std::in_place, seats, true) {}
    };
    Transit::Occupancy* Find(Ticket ticket) {
        auto it = sessions_.find(ticket.vehicle);
        if (it == sessions_.end() || it->second.generation != ticket.generation) return nullptr;
        return it->second.roster ? &*it->second.roster : nullptr;
    }
    PlateRegistry plates_;
    std::map<Vehicle,Session> sessions_;
    std::uint64_t generation_ = 0;
};
}
