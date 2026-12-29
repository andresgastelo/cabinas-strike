#include "CycleLane.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas::Cycling;
int main() {
    constexpr Limits lane{1,119,6,2,3,3};
    constexpr auto east=Direction::Increasing, west=Direction::Decreasing;
    assert(!Advance(lane,east,{0,0},1));
    assert(!Advance(lane,east,{1,0},0));
    assert(!Advance(lane,east,{1,0},1,NAN));
    assert(!Advance(lane,east,{1,0},1,3));
    assert(!Advance({1,120.4,6,2,3,3},east,{1,0},1));
    const auto panic=Advance(lane,east,{50,6},1,54).value();
    assert(panic.emergencyStop && panic.next.station==50 && panic.next.speed==0);
    const auto waiting=Advance(lane,east,{50,0},1,53).value();
    assert(!waiting.atBoundary && waiting.next.station==50);
    assert(Advance(lane,east,waiting.next,1,60)->next.station==51);
    assert(Advance(lane,east,{1,0},100)->atBoundary);
    assert(Advance(lane,west,{119,0},100)->next.station==1);
    assert(Advance(lane,east,{1,9},1)->next.speed==6);
    std::mt19937 rng(72);
    for (int i=0;i<10000;++i) {
        const double leader=8+rng()%111;
        const double dt=(1+rng()%30000)/1000.0;
        const Rider start{1,0};
        auto pass=Advance(lane,east,start,dt,leader).value();
        auto reverse=Advance(lane,west,{119,0},dt,120-leader).value();
        assert(pass.next.station<=leader-3 && !pass.emergencyStop);
        assert(std::abs(pass.next.station+reverse.next.station-120)<1e-8);
        assert(std::abs(pass.next.speed-reverse.next.speed)<1e-8);
        Rider stepped=start;
        for (int j=0;j<10;++j) {
            auto move=Advance(lane,east,stepped,dt/10,leader).value();
            assert(!move.emergencyStop && move.next.station>=stepped.station);
            stepped=move.next;
        }
        assert(std::abs(stepped.station-pass.next.station)<1e-7);
        assert(std::abs(stepped.speed-pass.next.speed)<1e-7);
    }
}
