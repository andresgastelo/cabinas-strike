#pragma once
#include <algorithm>
#include <cmath>
#include <optional>
#include <vector>

namespace Cabinas::Curb {
struct Opening { double start, end; };

// Local centimeters. The mesh origin is at the center of its ground footprint.
// Keep the whole footprint outside openings, including their boundaries.
inline std::optional<std::vector<double>> Layout(double length, double spacing,
    double radius, double clearance, std::vector<Opening> gaps) {
    if (!std::isfinite(length) || !std::isfinite(spacing) || !std::isfinite(radius)
        || !std::isfinite(clearance) || length <= 0 || radius <= 0 || clearance < 0
        || spacing < 2*radius || gaps.size() > 4096) return std::nullopt;
    for (const auto& gap : gaps)
        if (!std::isfinite(gap.start) || !std::isfinite(gap.end) || gap.start < 0
            || gap.end <= gap.start || gap.end > length) return std::nullopt;
    std::vector<double> result;
    const double margin = radius + clearance;
    if (!std::isfinite(margin)) return std::nullopt;
    if (length < 2*margin) return result;
    const double intervals = std::floor((length - 2*margin)/spacing);
    if (intervals >= 4096) return std::nullopt;
    const double first = (length - intervals*spacing)/2;
    std::sort(gaps.begin(), gaps.end(), [](Opening a, Opening b){return a.start < b.start;});
    std::size_t j = 0;
    for (unsigned i=0; i<=static_cast<unsigned>(intervals); ++i) {
        const double x = first + i*spacing;
        while (j < gaps.size() && gaps[j].end < x-margin) ++j;
        if (j == gaps.size() || gaps[j].start > x+margin) result.push_back(x);
    }
    return result;
}
}
