#include "Respawn.h"
#include <cassert>
#include <limits>

int main() {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const Cabinas::SpawnCandidate points[] = {
        {0,true,true,true}, {200,true,true,true}, {300,false,true,true},
        {300,true,false,true}, {300,true,true,false}, {nan,true,true,true},
        {201,true,true,true}, {400,true,true,true}, {800,true,true,true}
    };
    auto first = [](std::size_t n) { return n-1; };
    using Cabinas::SelectRespawn;
    assert(SelectRespawn(4.999,200,points,9,first)==9);
    assert(SelectRespawn(nan,200,points,9,first)==9);
    assert(SelectRespawn(5,200,points,6,first)==6);
    assert(SelectRespawn(5,200,points,9,first)==6);
    assert(SelectRespawn(6,0,nullptr,0,first)==0);
    int hits[9] = {};
    for (unsigned a=0; a<2; ++a) for (unsigned b=0; b<3; ++b) {
        auto roll = [=](std::size_t n) { return n==2 ? a : b; };
        auto index = SelectRespawn(5,200,points,9,roll);
        assert(index<9);
        ++hits[index];
    }
    assert(hits[6]==2 && hits[7]==2 && hits[8]==2);
}
