#include "PlateRegistry.h"
#include <algorithm>
#include <cassert>
#include <random>
#include <set>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace Cabinas::Traffic;
int main() {
    using Registry = PlateRegistry;
    const std::vector<std::string> pool{"TST-003","TST-002","TST-001"};
    assert(!Registry::Restore({"TST-001","tst 001"}));
    assert(!Registry::Restore({"---"}));
    assert(!Registry::Restore({"TST/001"}));
    assert(!Registry::Restore(pool,{{1,"TST-001"},{2,"TST-001"}}));
    assert(!Registry::Restore(pool,{{1,"TST-004"}}));
    assert(!Registry::Restore(pool,{{0,"TST-001"}}));
    auto registry=Registry::Restore(pool).value();
    assert(!registry.Assign(0));
    auto first=registry.Assign(1).value();
    registry.Assign(2);
    registry.Assign(3);
    assert(!registry.Assign(4));
    assert(registry.Assign(1)==first);
    auto reversed=pool;
    std::reverse(reversed.begin(),reversed.end());
    auto restored=Registry::Restore(reversed,registry.Snapshot()).value();
    assert(restored.Snapshot()==registry.Snapshot());
    assert(restored.Retire(1) && !restored.Retire(1));
    assert(restored.Assign(4)==first);

    std::mt19937 rng(42);
    Registry::Bindings expected=restored.Snapshot();
    for (int n=0;n<10000;++n) {
        auto id=1+rng()%8;
        if (rng()%3==0) {
            assert(restored.Retire(id)==(expected.erase(id)!=0));
        } else {
            auto label=restored.Assign(id);
            if (expected.count(id)) assert(label==expected.at(id));
            else if (expected.size()==pool.size()) assert(!label);
            else {
                assert(label && std::find(pool.begin(),pool.end(),*label)!=pool.end());
                expected[id]=*label;
            }
        }
        if (n%17==0) restored=Registry::Restore(pool,restored.Snapshot()).value();
        assert(restored.Snapshot()==expected);
        std::set<std::string> seen;
        for (auto& entry:expected) assert(seen.insert(PlateKey(entry.second)).second);
    }
}
