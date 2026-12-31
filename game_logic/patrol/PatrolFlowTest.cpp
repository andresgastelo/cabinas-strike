#include "PatrolDispatch.h"
#include "PatrolPlan.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    PatrolDispatch book;
    std::mt19937 rng(79);
    using Route=PatrolDispatch::Candidate;
    for (unsigned trial=0; trial<256; ++trial) {
        const auto a=book.Open().value(), b=book.Open().value();
        std::vector<Route> pool;
        for (unsigned i=1;i<=PatrolTarget(100);++i)
            pool.push_back({i,double(i),true,true});
        std::shuffle(pool.begin(),pool.end(),rng);
        auto plan=book.Cover({{a,pool},{b,pool}}).value();
        assert(plan.size()==2);
        const auto blocked=plan[trial%2];
        for (auto& route:pool)
            if (route.officer==blocked.officer) route.reachable=false;
        std::set<std::uint64_t> moving;
        auto probe=[&](auto t) {
            for (auto r:pool) if (r.officer==t.officer) return r;
            return Route{0,0,false,false};
        };
        auto send=[&](auto t) {
            assert(moving.insert(t.officer).second);
            return true;
        };
        for (auto t:plan)
            assert(book.Issue(t,probe,send)==(t.officer!=blocked.officer));
        auto retry=book.Cover({{b,pool},{a,pool}}).value();
        assert(retry.size()==1 && retry[0].incident==blocked.incident);
        assert(book.Issue(retry[0],probe,send));
        assert(!book.Issue(blocked,probe,send));
        auto backup=book.Reinforce({{a,pool},{b,pool}}).value();
        assert(backup.size()==2);
        for (auto t:backup) assert(book.Issue(t,probe,send));
        assert(moving.size()==4 && !moving.count(blocked.officer));
        book.Resolve(a);
        for (auto t:backup) assert(book.Current(t)==(t.incident==b));
        book.Resolve(b);
        for (auto t:backup) assert(!book.Current(t));
    }
}
