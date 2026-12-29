#include "SweepLimit.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas::Cycling;
int main() {
    constexpr Limits lane{1,119,6,2,3,3};
    constexpr auto east=Direction::Increasing;
    for (auto state : {SweepState::Unavailable,SweepState::Overlap})
        assert(!FromSweep(lane,east,{10,1},state,0,0));
    for (double t : {-1.,1.1,double(NAN),double(INFINITY)})
        assert(!FromSweep(lane,east,{10,1},SweepState::Hit,t,0));
    assert(!FromSweep(lane,east,{10,1},SweepState::Hit,1,-1));
    assert(!FromSweep(lane,east,{10,1},SweepState::Clear,1,NAN));
    assert(!FromSweep(lane,east,{10,1},SweepState::Clear,1,0)->clearTo);
    auto close=FromSweep(lane,east,{10,2},SweepState::Hit,0,1).value();
    assert(AdvanceGroup(lane,east,{close},1)->front().emergencyStop);
    std::mt19937 rng(218);
    for (int i=0;i<10000;++i) {
        const double t=(rng()%1001)/1000.;
        const double buffer=(rng()%301)/100.;
        const double expected=(std::max)(0.,100*t-buffer);
        for (auto direction : {east,Direction::Decreasing}) {
            const double x=direction==east?19:101;
            auto member=FromSweep(lane,direction,{x,0},SweepState::Hit,t,buffer).value();
            auto stop=AdvanceGroup(lane,direction,{member},100).value().front();
            assert(std::abs(std::abs(stop.next.station-x)-expected)<1e-8);
            assert(stop.next.speed==0 && !stop.emergencyStop);
        }
    }
}
