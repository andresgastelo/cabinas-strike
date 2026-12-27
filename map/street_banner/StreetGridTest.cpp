#include "StreetGrid.h"
#include <cassert>
#include <fstream>
#include <iostream>
#include <random>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas;

int main(int argc,char** argv) {
    assert(argc==2);
    std::ifstream input(argv[1]);
    int n=0, cases=0;
    input >> n >> cases;
    assert(n==1852 && cases==3);
    std::vector<Centerline> lines(n);
    for (auto& s:lines) {
        input >> s.id >> s.a.x >> s.a.y >> s.b.x >> s.b.y;
        assert(input && s.id>=1 && s.id<=174);
    }
    StreetGrid grid(lines);
    std::size_t queries=0, checked=0;
    auto verify=[&](StreetPoint p,int current){
        const int expected=StreetBanner(p,lines.data(),lines.size(),current);
        assert(grid.Lookup(p,current)==expected);
        ++queries;
        checked+=grid.Candidates(p).size();
        return expected;
    };
    for (int i=0;i<cases;++i) {
        StreetPoint p{};
        int id=0;
        input >> id >> p.x >> p.y;
        assert(input && verify(p,0)==id);
    }
    for (const auto& s:lines) {
        verify(s.a,s.id);
        verify(s.b,0);
        verify({(s.a.x+s.b.x)/2,(s.a.y+s.b.y)/2},s.id);
    }
    for (int x=-16;x<=16;++x) for (int y=-16;y<=16;++y) {
        verify({x*10000.0,y*10000.0},72);
        verify({x*10000.0-0.01,y*10000.0-0.01},174);
    }
    std::mt19937 random(72);
    std::uniform_real_distribution<double> coordinate(-140000,140000);
    int current=0;
    for (int i=0;i<10000;++i)
        current=verify({coordinate(random),coordinate(random)},current);
    assert(checked<queries*lines.size()/2);
    assert(StreetGrid({}).Lookup({0,0},72)==0);
    assert(grid.Candidates({170000,0}).size()==lines.size());
    std::cout<<queries<<" comparisons, "<<checked<<" candidates vs "
             <<queries*lines.size()<<" full scan\n";
}
