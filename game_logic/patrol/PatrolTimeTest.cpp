#include "PatrolDispatch.h"
#include <cassert>
#include <random>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    PatrolDispatch book;
    auto a=book.Open().value(), b=book.Open().value();
    auto result=book.Cover({{a,{{1,1,true,true},{2,2,true,true}}},
                            {b,{{1,2,true,true},{2,90,true,true}}}}).value();
    assert(result.size()==2 && result[0].officer==2 && result[1].officer==1);
    book.Resolve(a);
    book.Resolve(b);

    std::mt19937 rng(75);
    for (int trial=0;trial<1000;++trial) {
        std::vector<PatrolDispatch::Call> calls;
        for (unsigned i=0;i<3;++i) {
            calls.push_back({book.Open().value(),{}});
            for (unsigned j=0;j<4;++j)
                calls.back().routes.push_back({j+1,double(rng()%100),true,i==j || rng()%2!=0});
        }
        std::array<unsigned,4> order{0,1,2,3};
        double best=1000;
        do {
            double cost=0;
            for (unsigned i=0;i<3;++i) {
                const auto& route=calls[i].routes[order[i]];
                cost+=route.reachable ? route.travelSeconds : 1000;
            }
            best=std::min(best,cost);
        } while (std::next_permutation(order.begin(),order.end()));
        const auto plan=book.Cover(calls).value();
        assert(plan.size()==3);
        double actual=0;
        for (unsigned i=0;i<3;++i) {
            const auto& route=calls[i].routes.at(plan[i].officer-1);
            assert(route.reachable && book.Current(plan[i]));
            actual+=route.travelSeconds;
        }
        assert(actual==best);
        for (const auto& call:calls) book.Resolve(call.incident);
    }
}
