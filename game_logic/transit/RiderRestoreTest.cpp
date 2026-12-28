#include "RiderRestore.h"
#include <algorithm>
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas::Transit;
int main() {
    constexpr auto high = SeatMask{1} << 63;
    Occupancy bus(high | 5, true);
    bus.PassengerLeft(2);
    assert(bus.CommitTakeover(0,1));
    const SavedRoster a{10,bus.Save(10).value(),1,{{63,2},{0,3}}};
    const SavedRoster b{11,Occupancy(2,false).Save(11).value(),0,{{1,4}}};
    const std::map<PersistentId,SeatMask> layouts{{10,high|5},{11,2}};
    const std::set<PersistentId> actors{1,2,3,4,5};
    auto valid = PrepareRiders({b,a},layouts,actors).value();
    assert(valid.size()==4 && !valid.at(1).seat && valid.at(1).vehicle==10);
    assert(valid.at(2).seat==63 && valid.at(3).seat==0);
    assert(valid.at(4).vehicle==11 && valid.at(4).seat==1);
    assert(!PrepareRiders({a},layouts,actors));
    assert(!PrepareRiders({a,a},layouts,actors));
    assert(!PrepareRiders({a,b},layouts,{1,2,3}));
    auto reject = [&](SavedRoster edited) {
        assert(!PrepareRiders({b,edited},layouts,actors));
    };
    auto bad=a; bad.driver=0; reject(bad);
    bad=a; bad.driver=4; reject(bad);
    bad=a; bad.passengers[0].actor=1; reject(bad);
    bad=a; bad.passengers[0].actor=0; reject(bad);
    bad=a; bad.passengers[0].seat=64; reject(bad);
    bad=a; bad.passengers[0].seat=0; reject(bad);
    bad=a; bad.passengers[0].seat=2; reject(bad);
    bad=a; bad.occupancy=b.occupancy; reject(bad);
    bad=a; bad.passengers.pop_back(); reject(bad);
    const SavedRoster empty{12,Occupancy(0,false).Save(12).value(),0,{}};
    assert(PrepareRiders({empty},{{12,7}},{}).value().empty());

    // Round-trip all five-passenger assignments and both driver states.
    std::vector<unsigned> seats{0,1,2,3,63};
    do {
        for (unsigned driver=0;driver<2;++driver) {
            SavedRoster row{9,Occupancy(high|15,driver!=0).Save(9).value(),driver,{}};
            for (unsigned i=0;i<5;++i) row.passengers.push_back({seats[i],i+2});
            auto index=PrepareRiders({row},{{9,high|15}},{1,2,3,4,5,6}).value();
            assert(index.size()==5+driver);
            for (unsigned i=0;i<5;++i) assert(index.at(i+2).seat==seats[i]);
        }
    } while (std::next_permutation(seats.begin(),seats.end()));
}
