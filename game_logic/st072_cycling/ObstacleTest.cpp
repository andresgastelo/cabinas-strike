#include "CycleGroup.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas::Cycling;
int main() {
    constexpr Limits lane{1,119,6,2,3,3};
    constexpr auto east=Direction::Increasing;
    for (double invalid : {0., 9., 120., double(NAN)}) {
        assert(!AdvanceGroup(lane,east,{{{10,1},false,invalid}},1));
    }
    const auto sudden=AdvanceGroup(lane,east,{{{10,6},false,11}},1).value();
    assert(sudden[0].emergencyStop && sudden[0].next.station==10);
    const auto held=AdvanceGroup(lane,east,{{{10,0},false,10}},1).value();
    assert(!held[0].emergencyStop && !held[0].atBoundary && held[0].next.speed==0);
    assert(AdvanceGroup(lane,east,{{{119,0},false,119}},1)->front().atBoundary);
    std::mt19937 rng(209);
    for (auto direction : {east,Direction::Decreasing}) {
        const auto station=[&](double x){return direction==east ? x : 120-x;};
        for (int i=0;i<5000;++i) {
            const double wall=25+rng()%50;
            std::vector<LaneMember> members{
                {{station(10),2},false,station(wall)},
                {{station(wall+5),3},false},
                {{station(2),1},false,station(wall)}};
            for (int step=0;step<100;++step) {
                const auto moves=AdvanceGroup(lane,direction,members,0.2+(rng()%50)*0.001).value();
                for (unsigned j=0;j<3;++j) {
                    assert(!moves[j].emergencyStop);
                    members[j].current=moves[j].next;
                }
                assert(station(members[0].current.station)<=wall+1e-9);
                assert(station(members[2].current.station)<=station(members[0].current.station)-3+1e-9);
                assert(!moves[0].atBoundary);
            }
            assert(members[0].current.station==station(wall));
            assert(members[2].current.station==station(wall-3));
            assert(members[1].current.station==station(119));
            members[0].clearTo.reset();
            members[2].clearTo.reset();
            const auto freed=AdvanceGroup(lane,direction,members,1).value();
            assert(freed[0].next.speed>0 && freed[2].next.speed==0);
        }
    }
}
