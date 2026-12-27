#include "Transit.h"
#include <cassert>
#ifdef NDEBUG
#error Tests require assertions
#endif
using namespace Cabinas::Transit;

int main() {
    constexpr SeatMask high = SeatMask{1} << 63;
    assert(!PlanPassengers(0, 0, {}));
    assert(!PlanPassengers(1, 1, {}));
    assert(!PlanPassengers(UINT64_MAX, 5, {}));
    assert(!PlanPassengers(3, 1, {0,1}));
    assert(PlanPassengers(UINT64_MAX, 0, {63}).value() == high);
    assert(PlanPassengers(high | 1, 1, {1,0}).value() == (high | 1));

    // Enumerate every ordered draw for all six-slot layouts. Each subset
    // should appear exactly k! times when selecting k passengers.
    for (unsigned mask=1; mask<64; ++mask) {
        unsigned factorial=1;
        for (unsigned k=1; k<=5 && k<=Count(mask); ++k) {
            factorial *= k;
            std::array<unsigned,64> hits{};
            std::array<unsigned,5> draws{};
            auto visit = [&](auto& self, unsigned i) -> void {
                if (i==k) {
                    const auto result=PlanPassengers(mask,k-1,draws).value();
                    assert((result & ~SeatMask{mask})==0 && Count(result)==k);
                    ++hits[result];
                    return;
                }
                for (unsigned j=0; j<Count(mask)-i; ++j) {
                    draws[i]=j;
                    self(self,i+1);
                }
            };
            visit(visit,0);
            for (unsigned sub=0; sub<64; ++sub)
                assert(hits[sub]==((sub & ~mask)==0 && Count(sub)==k ? factorial : 0));
        }
    }
    for (unsigned chance=0; chance<=100; ++chance) {
        unsigned resist=0;
        for (unsigned roll=0; roll<100; ++roll) {
            Occupancy bus(high | 3, true);
            bus.PassengerLeft(1);
            bus.PassengerLeft(64);
            assert(!bus.CommitTakeover(101,roll));
            assert(!bus.CommitTakeover(chance,100));
            auto result=bus.CommitTakeover(chance,roll).value();
            assert(result.fleeingPassengers==(high | 1));
            assert(result.driver!=DriverAction::Absent);
            resist+=result.driver==DriverAction::Resist;
            assert(!bus.CommitTakeover(chance,roll));
        }
        assert(resist==chance);
    }
    Occupancy parked(0,true);
    parked.DriverLeft();
    auto empty=parked.CommitTakeover(100,0).value();
    assert(empty.driver==DriverAction::Absent && !empty.fleeingPassengers);
}
