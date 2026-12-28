#include "VehicleSessions.h"
#include <cassert>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas;
int main() {
    Traffic::VehicleSessions world(Traffic::PlateRegistry::Restore({"TST-001","TST-002"}).value());
    assert(!world.Begin(1,0,0,{}));
    assert(world.Plates().empty());
    auto first=world.Begin(1,7,2,{}).value();
    auto other=world.Begin(2,1,0,{}).value();
    assert(first.plate!=other.plate);
    assert(!world.Begin(1,7,2,{}));
    assert(!world.Begin(3,7,2,{}));
    assert(!world.Retire({2,first.ticket.generation}));
    auto old=first.ticket;
    for (unsigned n=0;n<10000;++n) {
        assert(world.EndRoster(old));
        assert(!world.Begin(3,7,2,{}));
        auto next=world.Begin(1,7,2,{}).value();
        assert(next.plate==first.plate && next.seated==7);
        world.PassengerLeft(old,0);
        world.DriverLeft(old);
        assert(!world.Takeover(old,100,0));
        assert(!world.Retire(old));
        world.PassengerLeft(next.ticket,1);
        auto response=world.Takeover(next.ticket,0,0).value();
        assert(response.fleeingPassengers==5);
        assert(response.driver==Transit::DriverAction::Flee);
        assert(!world.Takeover(next.ticket,0,0));
        old=next.ticket;
    }
    assert(world.EndRoster(old));
    assert(!world.EndRoster(old));
    assert(!world.Begin(1,0,0,{}));
    assert(!world.Takeover(old,100,0));
    assert(world.Retire(old));
    assert(world.Begin(3,1,0,{})->plate==first.plate);
    assert(!world.Retire(old));
    world.DriverLeft(other.ticket);
    assert(world.Takeover(other.ticket,100,0)->driver==Transit::DriverAction::Absent);
}
