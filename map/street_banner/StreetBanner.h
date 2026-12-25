#pragma once
#include <cmath>
#include <cstddef>

namespace Cabinas {
struct StreetPoint { double x, y; }; // planar world centimeters
struct Centerline { int id; StreetPoint a, b; };

// Return 0 to clear the banner when no valid segment is available.
// Caller supplies the previous return value and a span of nearby segments,
// including segments of the current street for hysteresis at junctions.
inline int StreetBanner(StreetPoint player, const Centerline* lines,
                        std::size_t count, int current) {
    if (!lines || !std::isfinite(player.x) || !std::isfinite(player.y)) return 0;
    int best = 0;
    double nearest = 0, previous = -1;
    for (std::size_t i = 0; i < count; ++i) {
        const auto& s = lines[i];
        if (s.id < 1 || s.id > 174) continue;
        const double dx = s.b.x - s.a.x, dy = s.b.y - s.a.y;
        const double length2 = dx*dx + dy*dy;
        if (!std::isfinite(length2) || length2 <= 0) continue;
        const double x = player.x - s.a.x, y = player.y - s.a.y;
        const double t = (x*dx + y*dy) / length2;
        if (!std::isfinite(t)) continue;
        const double u = t < 0 ? 0 : (t > 1 ? 1 : t);
        const double d = std::hypot(x - u*dx, y - u*dy);
        if (!std::isfinite(d)) continue;
        if (s.id == current && (previous < 0 || d < previous)) previous = d;
        if (!best || d < nearest || (d == nearest && s.id < best)) {
            best = s.id;
            nearest = d;
        }
    }
    return previous >= 0 && previous - nearest < 300.0 ? current : best;
}
}
