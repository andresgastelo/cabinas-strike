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
    assert(!ProbeFraction(lane,east,{19,2},0,1));
    assert(!ProbeFraction(lane,east,{19,2},NAN,1));
    assert(!ProbeFraction(lane,east,{19,2},1,-1));
    assert(ProbeFraction(lane,east,{119,0},1,0)==1.);
    assert(ProbeFraction(lane,east,{118,2},1,0)==1.);
    assert(ProbeFraction(lane,east,{19,2},100,0)==1.);
    assert(std::abs(*ProbeFraction(lane,east,{19,2},1./60,1)-0.071)<1e-12);
    std::mt19937 rng(218);
    for (int i=0;i<50000;++i) {
        const double room=1+(rng()%11700)/100.;
        const double dt=(1+rng()%2000)/1000.;
        const double buffer=(rng()%300)/100.;
        const double v=(rng()%1200)/100.;
        for (auto dir:{east,Direction::Decreasing}) {
            const Rider rider{dir==east?119-room:1+room,v};
            const auto f=ProbeFraction(lane,dir,rider,dt,buffer).value();
            assert(f>0 && f<=1);
            const double hit=i%3==0?f:(rng()%10001)/10000.;
            const auto full=FromSweep(lane,dir,rider,SweepState::Hit,hit,buffer).value();
            const auto shortProbe=hit<=f
                ? FromSweep(lane,dir,rider,SweepState::Hit,(hit/f)*f,buffer).value()
                : FromSweep(lane,dir,rider,SweepState::Clear,1,buffer).value();
            const auto a=AdvanceGroup(lane,dir,{full},dt).value().front();
            const auto b=AdvanceGroup(lane,dir,{shortProbe},dt).value().front();
            assert(std::abs(a.next.station-b.next.station)<1e-8);
            assert(std::abs(a.next.speed-b.next.speed)<1e-8);
            assert(a.atBoundary==b.atBoundary && a.emergencyStop==b.emergencyStop);
        }
    }
}
