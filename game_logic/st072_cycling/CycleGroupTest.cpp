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
    assert(AdvanceGroup(lane,east,{},1)->empty());
    assert(!AdvanceGroup(lane,east,{},0));
    assert(!AdvanceGroup(lane,east,{{{1,0},false},{{3,0},false}},1));
    assert(!AdvanceGroup(lane,east,{{{1,0},false},{{4,0},false},{{NAN,0},false}},1));
    assert(!AdvanceGroup(lane,east,{{{1,1},true}},1));
    const auto close=AdvanceGroup(lane,east,{{{5,0},true},{{1,6},false}},1).value();
    assert(close[1].emergencyStop && close[1].next.station==1);
    std::mt19937 rng(180);
    for (auto direction : {east,Direction::Decreasing}) {
        const int sign=direction==east ? 1 : -1;
        for (int trial=0;trial<100;++trial) {
            std::vector<LaneMember> riders;
            for (int i=0;i<8;++i)
                riders.push_back({{sign>0 ? 1.+4*i : 119.-4*i,0},i==7});
            std::vector<unsigned> order{0,1,2,3,4,5,6,7};
            for (int tick=0;tick<500;++tick) {
                if (tick==100) riders.back().blocked=false;
                const double dt=(1+rng()%200)/1000.;
                std::shuffle(order.begin(),order.end(),rng);
                std::vector<LaneMember> shuffled;
                for (auto i:order) shuffled.push_back(riders[i]);
                auto next=AdvanceGroup(lane,direction,riders,dt).value();
                auto other=AdvanceGroup(lane,direction,shuffled,dt).value();
                for (unsigned j=0;j<order.size();++j) {
                    auto i=order[j];
                    assert(next[i].next.station==other[j].next.station);
                    assert(next[i].next.speed==other[j].next.speed);
                    assert(!next[i].emergencyStop);
                    assert(sign*(next[i].next.station-riders[i].current.station)>=0);
                    if (i) assert(sign*(next[i].next.station-next[i-1].next.station)>=3-1e-9);
                    riders[i].current=next[i].next;
                }
                if (tick==99) assert(riders.front().current.speed==0 && riders.back().current.speed==0);
            }
            assert(riders.back().current.station==(sign>0?119:1));
            assert(std::abs(riders.front().current.station-(sign>0?98:22))<1e-8);
        }
    }
}
