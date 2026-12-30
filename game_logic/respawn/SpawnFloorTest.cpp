#include "SpawnFloor.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    const SpawnVolume v{1,10,20,92,40,90};
    const FloorLimits limits{12,10,0.75,0.75};
    auto flat=[](double,double,double start,double end) {
        assert(start==42 && end==-10);
        return std::optional<GroundHit>{{0,1}};
    };
    assert(Supported(v,limits,flat));
    assert(!Supported(v,{12,10,NAN,.75},flat));
    assert(!Supported(v,{12,10,.75,0},flat));
    for (int missing=0;missing<9;++missing) {
        int count=0;
        assert(!Supported(v,limits,[&](double,double,double,double){
            return count++==missing ? std::nullopt : std::optional<GroundHit>{{0,1}};
        }));
    }
    for (auto bad:{GroundHit{0,.74},GroundHit{0,NAN},GroundHit{3,1},
                  GroundHit{-11,1},GroundHit{NAN,1}}) {
        assert(!Supported(v,limits,[&](double,double,double,double){
            return std::optional<GroundHit>{bad};
        }));
    }
    std::mt19937 rng(57);
    for (int i=0;i<10000;++i) {
        double slope=(int(rng()%1001)-500)/1000.;
        const bool ok=Supported(v,limits,[&](double x,double,double,double){
            return std::optional<GroundHit>{{(x-10)*slope,1/std::hypot(1.,slope)}};
        });
        assert(ok==(60*std::abs(slope)<=10));
    }
    const bool ledge=Supported(v,limits,[](double x,double y,double,double){
        return std::optional<GroundHit>{{x>25 && y>35 ? -9. : 2.,1}};
    });
    assert(!ledge);
    const RespawnRequest row{5,100,{{200,ledge,true,true},{200,true,true,true}}};
    SpatialReservations book;
    const auto tickets=book.Reserve({{1,1}},{v,{2,210,20,92,40,90}},{row}).value();
    assert(tickets.size()==1 && tickets[0].slot==2);
}
