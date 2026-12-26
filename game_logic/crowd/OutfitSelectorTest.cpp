#include "OutfitSelector.h"
#include <cassert>
#include <random>

#ifdef NDEBUG
#error Enable assertions for this test
#endif

using namespace Cabinas;

int main() {
    std::vector<Outfit> pool = {
        {101,1,2,true}, {103,1,2,true}, {102,1,2,true}, {102,1,2,true},
        {0,1,2,true}, {201,2,2,true}, {301,1,3,true}, {401,1,2,false}
    };
    auto noRoll = [](std::size_t) { assert(false); return 0u; };
    assert(SelectOutfit(0,2,pool,{},noRoll)==0);
    assert(SelectOutfit(1,0,pool,{},noRoll)==0);
    assert(SelectOutfit(1,7,pool,{},noRoll)==0);
    assert(SelectOutfit(2,2,pool,{201,201},noRoll)==201);
    assert(SelectOutfit(1,2,pool,{101,102,101,999},noRoll)==103);
    assert(SelectOutfit(1,2,pool,{101,102,103,103,101},noRoll)==102);
    assert(SelectOutfit(1,2,pool,{},[](std::size_t n){return n;})==0);
    for (std::size_t i=0; i<3; ++i) {
        auto nth = [i](std::size_t n){ assert(n==3); return i; };
        assert(SelectOutfit(1,2,pool,{},nth)==101+i);
        std::reverse(pool.begin(),pool.end());
        assert(SelectOutfit(1,2,pool,{},nth)==101+i);
    }
    auto second = [](std::size_t n){ assert(n==2); return 1u; };
    assert(SelectOutfit(1,2,pool,{102},second)==103);

    // Vary tie order and reserve each look immediately within a spawn batch.
    for (unsigned seed=0; seed<1000; ++seed) {
        std::mt19937 rng(seed);
        auto draw = [&rng](std::size_t n) {
            return std::uniform_int_distribution<std::size_t>(0,n-1)(rng);
        };
        std::vector<LookId> visible;
        int uses[3]{};
        for (int i=0; i<60; ++i) {
            const auto id = SelectOutfit(1,2,pool,visible,draw);
            assert(id>=101 && id<=103);
            visible.push_back(id);
            ++uses[id-101];
            for (int count : uses) assert(count>=(i+1)/3 && count<=(i+3)/3);
        }
        visible.erase(std::find(visible.begin(),visible.end(),102));
        assert(SelectOutfit(1,2,pool,visible,noRoll)==102);
    }
}
