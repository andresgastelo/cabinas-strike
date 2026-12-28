#include "Transit.h"
#include <cassert>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas::Transit;
int main() {
    constexpr std::uint64_t id=0x0123456789abcdefULL;
    constexpr SeatMask high=SeatMask{1}<<63;
    Occupancy bus(high|3,true);
    bus.PassengerLeft(1);
    bus.DriverLeft();
    const auto bytes=bus.Save(id).value();
    const Occupancy::Record expected{1,0,239,205,171,137,103,69,35,1,1,0,0,0,0,0,0,128};
    assert(bytes==expected);
    assert(!bus.Save(0) && !Occupancy(63,true).Save(id));
    assert(!Occupancy::Load(nullptr,18,id,high|3));
    for (unsigned size=0; size<20; ++size)
        if (size!=18) assert(!Occupancy::Load(bytes.data(),size,id,high|3));
    assert(!Occupancy::Load(bytes.data(),18,id+1,high|3));
    assert(!Occupancy::Load(bytes.data(),18,id,3));
    auto bad=bytes;
    bad[0]=2;
    assert(!Occupancy::Load(bad.data(),18,id,UINT64_MAX));
    bad=bytes; bad[1]=4;
    assert(!Occupancy::Load(bad.data(),18,id,UINT64_MAX));
    bad=bytes; bad[10]=31;
    assert(!Occupancy::Load(bad.data(),18,id,UINT64_MAX));
    for (unsigned mask=0; mask<256; ++mask) {
        if (Count(mask)>5) continue;
        for (unsigned flags=0; flags<4; ++flags) {
            Occupancy original(mask,flags&1);
            if (flags&2) assert(original.CommitTakeover(0,0));
            const auto saved=original.Save(id).value();
            auto copy=Occupancy::Load(saved.data(),saved.size(),id,255);
            assert(copy && copy->Save(id)==saved);
            const auto action=copy->CommitTakeover(100,0);
            if (flags&2) assert(!action);
            else {
                assert(action && action->fleeingPassengers==mask);
                assert(action->driver==((flags&1)?DriverAction::Resist:DriverAction::Absent));
            }
            assert(!copy->CommitTakeover(0,0));
        }
    }
}
