#include "Vendor.h"
#include <cassert>
#include <climits>

using namespace Cabinas;
using R = PurchaseResult;
constexpr Product food{Benefit::Health, 25, 5};
constexpr VendorChecks ok{true,true,true};

int main() {
    Buyer buyer{{90,100},{0,50},10};
    assert(buyer.Buy(1,food,ok) == R::Sold);
    assert(buyer.health.value == 100 && buyer.stamina.value == 0 && buyer.coins == 5);
    assert(buyer.Buy(2,food,ok) == R::Full);
    buyer.health.value = 30;
    assert(buyer.Buy(2,food,ok) == R::Stale);
    assert(buyer.Buy(1,food,ok) == R::Stale);
    assert(buyer.Buy(3,{Benefit::Stamina,INT_MAX,5},ok) == R::Sold);
    assert(buyer.stamina.value == 50 && buyer.coins == 0 && buyer.health.value == 30);
    assert(buyer.Buy(4,food,ok) == R::InsufficientFunds);
    buyer.coins = 10;
    assert(buyer.Buy(4,food,ok) == R::Stale);
    assert(buyer.Buy(5,{static_cast<Benefit>(42),1,1},ok) == R::Invalid);
    assert(buyer.Buy(6,{Benefit::Health,-1,1},ok) == R::Invalid);
    assert(buyer.Buy(7,{Benefit::Health,1,-1},ok) == R::Invalid);
    assert(buyer.Buy(8,food,{true,true,false}) == R::Unavailable);
    assert(buyer.Buy(9,food,{true,false,true}) == R::Unavailable);
    assert(buyer.Buy(10,food,{false,true,true}) == R::Unavailable);
    assert(buyer.coins == 10 && buyer.health.value == 30);
    buyer.health.value = 0;
    assert(buyer.Buy(11,food,ok) == R::Unavailable);
    assert(buyer.coins == 10);
    buyer.health = {INT_MAX-1,INT_MAX};
    assert(buyer.Buy(12,{Benefit::Health,INT_MAX,1},ok) == R::Sold);
    assert(buyer.health.value == INT_MAX && buyer.coins == 9);

    for (int hp=0; hp<=100; ++hp)
        for (int money=0; money<=10; ++money)
            for (int qty=1; qty<=120; ++qty) {
                Buyer b{{hp,100},{2,10},money};
                const bool sale = hp>0 && hp<100 && money>=5;
                const auto result = b.Buy(1,{Benefit::Health,qty,5},ok);
                assert((result == R::Sold) == sale);
                assert(b.Buy(1,food,ok) == R::Stale);
                assert(b.coins == money - (sale ? 5 : 0));
                assert(b.health.value == (sale ? (hp+qty>100 ? 100 : hp+qty) : hp));
                assert(b.stamina.value == 2);
            }
}
