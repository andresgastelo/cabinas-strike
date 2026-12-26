#include "Radar.h"
#include <cassert>
#include <limits>

#ifdef NDEBUG
#error Enable assertions for this test
#endif

using namespace Cabinas;
void check(RadarPoint p, double x, double y) {
    assert(std::abs(p.x-x) < 1e-11 && std::abs(p.y-y) < 1e-11);
}

int main() {
    const auto east = Radar::Create(90, false).value();
    check(east.North(), -1, 0);
    check(east.PlayerDirection(), 0, -1);
    check(east.Project(21000,0).value().position, 0, -.5);
    check(east.Project(0,-42000).value().position, 1, 0);
    assert(!east.Project(0,-42000).value().beyondRange);
    const auto fixed = Radar::Create(90,true).value();
    check(fixed.PlayerDirection(), 1, 0);
    check(fixed.North(), 0, -1);
    check(fixed.Project(21000,0).value().position, .5, 0);
    const auto far = fixed.Project(60000,80000).value();
    check(far.position,.6,-.8);
    assert(far.beyondRange);
    const auto zoom = Radar::Create(0,false,21000).value();
    check(zoom.Project(0,21000).value().position,0,-1);
    assert(zoom.Project(0,21001).value().beyondRange);
    const double bad = std::numeric_limits<double>::quiet_NaN();
    assert(!Radar::Create(bad,true));
    assert(!Radar::Create(0,false,0));
    assert(!Radar::Create(0,false,-10));
    assert(!Radar::Create(0,false,bad));
    assert(!fixed.Project(bad,0));
    assert(!fixed.Project(0,std::numeric_limits<double>::infinity()));
    for (int degrees=-720; degrees<=720; ++degrees) {
        double radians = degrees * std::acos(-1.0)/180;
        const double e = std::sin(radians), n = std::cos(radians);
        auto rotated = Radar::Create(degrees,false).value();
        auto northUp = Radar::Create(degrees,true).value();
        check(rotated.Project(0,0).value().position,0,0);
        check(rotated.Project(10500*e,10500*n).value().position,0,-.25);
        check(rotated.Project(84000*n,-84000*e).value().position,1,0);
        check(rotated.North(),-e,-n);
        check(northUp.PlayerDirection(),e,-n);
        check(northUp.Project(0,42000).value().position,0,-1);
    }
}
