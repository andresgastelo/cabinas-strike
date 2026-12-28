#include "CurbLayout.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas::Curb;
int main() {
    const auto xs=Layout(500,100,10,10,{{170,230}}).value();
    assert(Elevations(500,xs,{}).value()==std::vector<double>({0,0,0}));
    const std::vector<SurveyPoint> hill{{0,0},{250,25},{500,-25}};
    const auto z=Elevations(500,xs,hill).value();
    assert(z.size()==3 && std::abs(z[0]-5)<1e-9 &&
           std::abs(z[1]-5)<1e-9 && std::abs(z[2]+15)<1e-9);
    assert(Elevations(500,{0,250,500},hill).value()==std::vector<double>({0,25,-25}));
    assert(!Elevations(500,xs,{{0,0}}));
    assert(!Elevations(500,xs,{{0,0},{499,5}}));
    assert(!Elevations(500,xs,{{0,0},{0,1},{500,2}}));
    assert(!Elevations(500,xs,{{0,0},{300,1},{200,4},{500,2}}));
    assert(!Elevations(500,xs,{{0,NAN},{500,1}}));
    assert(!Elevations(500,{501},hill));
    assert(!Elevations(500,{1,0},hill));
    assert(!Elevations(500,{NAN},hill));
    std::mt19937 rng(42);
    for (unsigned trial=0;trial<10000;++trial) {
        std::vector<SurveyPoint> profile;
        for (unsigned i=0;i<=20;++i)
            profile.push_back({i*25.0, double(rng()%101)-50});
        auto stations=Layout(500,10+rng()%40,4,1,{{60,100},{310,350}}).value();
        const auto heights=Elevations(500,stations,profile).value();
        assert(heights.size()==stations.size());
        for (std::size_t i=0;i<stations.size();++i) {
            const auto k=static_cast<unsigned>(stations[i]/25);
            const double a=profile[k].elevation, b=profile[k+1].elevation;
            assert(std::abs(heights[i]-(a+(b-a)*(stations[i]-25*k)/25))<1e-9);
        }
    }
}
