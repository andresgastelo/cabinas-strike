#include "TimedExits.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas::Transit;

int main() {
    // Lose a different rider's animation callback in each five-seat roster.
    for (unsigned offset=0; offset<64; ++offset) {
        SeatMask seats=0;
        for (unsigned i=0;i<5;++i) seats |= SeatMask{1} << ((offset+11*i)%64);
        auto planned=PlanPassengers(seats,4,{4,3,2,1,0}).value();
        Occupancy bus(planned,true);
        auto event=bus.CommitTakeover(5,offset).value();
        assert(event.driver==(offset<5 ? DriverAction::Resist : DriverAction::Flee));
        TimedExits door(7,offset+1,event);
        SeatMask fled=0;
        std::optional<TimedExits::Ticket> delayed;
        for (unsigned turn=0;turn<6;++turn) {
            auto now=turn*10;
            auto t=door.Begin(now,3).value();
            if (turn==offset%5) {
                delayed=t;
                assert(door.Poll(now+3));
                auto overdue=door.TakeOverdueStop(now+5,2).value();
                assert(!door.Begin(now+6,3));
                assert(door.ConfirmStopped(overdue,false));
                continue;
            }
            if (delayed) assert(!door.Finish(*delayed,true));
            assert(door.Finish(t,true));
            auto bit=SeatMask{1} << t.seat;
            assert((planned & bit) && !(fled & bit));
            fled |= bit;
            bus.PassengerLeft(t.seat);
            assert((planned & ~fled)==door.Remaining());
        }
        assert(fled==seats && !door.Begin(60,3));
        assert(!bus.CommitTakeover(5,99));
    }
}
