#include "StreetBanner.h"
#include <cassert>
#include <limits>

int main() {
    using namespace Cabinas;
    const double bad = std::numeric_limits<double>::quiet_NaN();
    const Centerline lines[] = {
        {72, {-1000,0}, {1000,0}}, {5, {0,-1000}, {0,1000}},
        {72, {0,2000}, {0,2100}}, {0, {1,1}, {2,2}},
        {175, {0,0}, {1,1}}, {1, {0,0}, {0,0}}, {2, {0,bad}, {1,1}}
    };
    assert(StreetBanner({0,0},lines,7,0)==5);
    assert(StreetBanner({0,0},lines,7,72)==72);
    assert(StreetBanner({0,299},lines,7,72)==72);
    assert(StreetBanner({0,300},lines,7,72)==5);
    assert(StreetBanner({0,2050},lines,7,5)==72);
    assert(StreetBanner({0,1980},lines,7,72)==72);
    assert(StreetBanner({0,1},lines+1,1,72)==5);
    assert(StreetBanner({bad,1},lines,7,72)==0);
    assert(StreetBanner({0,0},lines+3,4,5)==0);
    assert(StreetBanner({0,0},nullptr,0,72)==0);
}
