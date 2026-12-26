#pragma once
#include <cstdint>

namespace Cabinas {
enum class Benefit { Health, Stamina };
enum class PurchaseResult { Sold, Stale, Invalid, Unavailable, Full, InsufficientFunds };

struct Meter {
    int value;
    int limit;
    bool Valid() const { return value >= 0 && value <= limit; }
};

struct Product {
    Benefit benefit;
    int amount;
    int price;
};

struct VendorChecks {
    bool vendorAlive;
    bool inReach;
    bool unobstructed;
};

// One server-owned record per buyer session. Persist the sequence across deaths.
// Requests use a reliable ordered channel and positive, increasing sequence IDs.
struct Buyer {
    Meter health;
    Meter stamina;
    int coins;
    std::uint64_t lastRequest = 0;

    PurchaseResult Buy(std::uint64_t request, Product offer, VendorChecks checks) {
        if (request <= lastRequest) return PurchaseResult::Stale;
        // Consume even unsuccessful attempts: a delayed duplicate must not
        // become a purchase after a balance, health or distance change.
        lastRequest = request;
        if (!health.Valid() || !stamina.Valid() || coins < 0 ||
            offer.price <= 0 || offer.amount <= 0) return PurchaseResult::Invalid;
        Meter* meter = nullptr;
        switch (offer.benefit) {
            case Benefit::Health: meter = &health; break;
            case Benefit::Stamina: meter = &stamina; break;
            default: return PurchaseResult::Invalid;
        }
        if (!health.value || !checks.vendorAlive || !checks.inReach ||
            !checks.unobstructed) return PurchaseResult::Unavailable;
        const int room = meter->limit - meter->value;
        if (!room) return PurchaseResult::Full;
        if (coins < offer.price) return PurchaseResult::InsufficientFunds;
        coins -= offer.price;
        meter->value += room < offer.amount ? room : offer.amount;
        return PurchaseResult::Sold;
    }
};
}
