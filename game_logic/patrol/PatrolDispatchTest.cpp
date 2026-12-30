#include "PatrolDispatch.h"
#include "PatrolPlan.h"
#include <algorithm>
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    PatrolDispatch book;
    std::vector<PatrolDispatch::Candidate> pool{
        {1,0,false,true},{2,1,true,false},{3,NAN,true,true},{4,-1,true,true},
        {5,7,true,true},{6,7,true,true},{7,9,true,true}};
    assert(pool.size()==PatrolTarget(100));
    assert(!book.Request(0,1,pool) && !book.Request(1,0,pool));
    auto duplicate=pool;
    duplicate.push_back(pool[4]);
    assert(!book.Request(1,1,duplicate));
    std::mt19937 rng(29);
    for (int i=0;i<500;++i) {
        std::shuffle(pool.begin(),pool.end(),rng);
        auto lead=book.Request(1,1,pool).value();
        assert(lead.officer==5 && !book.Request(1,1,pool));
        auto other=book.Request(2,1,pool).value();
        assert(other.officer==6);
        auto backup=book.Request(1,2,pool).value();
        assert(backup.officer==7 && !book.Request(3,1,pool));
        assert(book.Release(lead));
        auto replacement=book.Request(1,2,pool).value();
        assert(replacement.officer==5 && !book.Release(lead));
        assert(book.Current(replacement));
        book.Resolve(1);
        assert(!book.Current(backup) && !book.Current(replacement) && book.Current(other));
        assert(book.Release(other));
    }
}
