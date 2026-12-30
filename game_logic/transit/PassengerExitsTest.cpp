#include "PassengerExits.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas::Transit;
int main() {
    const SeatMask last = SeatMask{1} << 63;
    Occupancy bus(last | 7, true);
    bus.PassengerLeft(1);
    auto event = bus.CommitTakeover(5, 0).value();
    assert(event.driver == DriverAction::Resist);
    PassengerExits exits(event);
    unsigned attempts = 0;
    auto attempt = [&](unsigned seat) {
        ++attempts;
        assert(!exits.Advance([](unsigned){ assert(false); return true; }));
        return seat != 0 || attempts >= 4;
    };
    assert(!exits.Advance(attempt));
    assert(exits.Advance(attempt) == 2);
    assert(exits.Advance(attempt) == 63);
    assert(exits.Advance(attempt) == 0);
    assert(!exits.Advance(attempt) && attempts == 4);
    assert(!bus.CommitTakeover(5, 99));

    PassengerExits gone({last | 1, DriverAction::Absent});
    gone.Departed(64);
    assert(!gone.Advance([&](unsigned seat){
        assert(seat == 0);
        gone.Departed(seat);
        return false;
    }));
    assert(gone.Waiting() == last);
    gone.Departed(63);
    assert(!gone.Advance(attempt));

    // Each blocked rider gets one attempt per rotation, then exits once.
    for (unsigned start=0; start<64; ++start) {
        SeatMask seats=0;
        for (unsigned j=0; j<5; ++j) seats |= SeatMask{1} << ((start+13*j)%64);
        PassengerExits q({seats,DriverAction::Flee});
        for (unsigned round=0; round<3; ++round) {
            SeatMask seen=0;
            for (unsigned i=0; i<5; ++i) {
                auto result=q.Advance([&](unsigned s){
                    auto bit=SeatMask{1} << s;
                    assert(!(seen & bit));
                    seen |= bit;
                    return round==2;
                });
                assert(result.has_value()==(round==2));
            }
            assert(seen==seats);
        }
        assert(!q.Waiting());
    }
}
